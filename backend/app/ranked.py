"""Partite classificate (ranked) del Duello a basi: leghe, MMR, piazzamento, fantasmi, settimana.

Dalla milestone 80 si gioca col proprio mazzo a basi da 14 carte (punti e classifica ripartiti da
zero con la migrazione `c8e0a2b4d6f8`). L'avversario è il mazzo a basi di un altro giocatore di
livello simile, guidato dalla CPU: un «fantasma». Se non ce n'è nessuno vicino, uno sfidante con
un mazzo pronto. Serve un account (nome utente).
"""

import random
import secrets
import threading
import time
from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select

from app.basi_api import (
    PARTITE,
    RUN_TTL,
    BasiState,
    PartitaBasi,
    carte_di,
    crea_partita,
    stato_di,
)
from app.db.models import ProfileRow, RankedGhost, RankedSettimana
from app.db.session import session_scope
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI
from app.engine.models import Model
from app.esiti_basi import RankedEsito
from app.profilo import UUID_RE
from app.tempo import adesso_italia

router = APIRouter(prefix="/api/ranked")

MMR_INIZIALE = 1000
PIAZZAMENTO = 5
K_PIAZZAMENTO = 48
K_NORMALE = 24
MAX_FANTASMI = 6  # per profilo (i più recenti)
RAGGIO_FANTASMA = 250
SOGLIE_SETTIMANA = {5: 100, 10: 150, 15: 250}  # partite → crediti
TOP = 20

LEGHE = ("Bronzo", "Argento", "Oro", "Platino", "Diamante", "Campione")
DIVISIONI = ("IV", "III", "II", "I")


# ---------- regole pure ----------
def gradino(mmr: int) -> int:
    """Gradino da 0 a 20: ogni 50 punti da 700 (Bronzo IV) fino a 1700 (Campione)."""
    return max(0, min(20, (mmr - 700) // 50))


def lega_di(mmr: int) -> tuple[str, str | None]:
    """(lega, divisione): 5 leghe da 4 divisioni (200 punti ciascuna) e Campione da 1700."""
    g = gradino(mmr)
    if g >= 20:
        return LEGHE[5], None
    return LEGHE[g // 4], DIVISIONI[g % 4]


def nuovo_mmr(mio: int, avversario: int, esito: float, partite: int) -> int:
    k = K_PIAZZAMENTO if partite < PIAZZAMENTO else K_NORMALE
    atteso = 1 / (1 + 10 ** ((avversario - mio) / 400))
    return max(100, round(mio + k * (esito - atteso)))


def settimana_di(giorno: datetime | None = None) -> str:
    d = giorno or adesso_italia()
    anno, sett, _ = d.isocalendar()
    return f"{anno}-W{sett:02d}"


def livello_cpu(mmr_avv: int) -> str:
    """La CPU ragiona sempre al meglio («normale» del Duello a basi), tranne in Bronzo."""
    return "normale" if mmr_avv >= 800 else "facile"


# ---------- modelli ----------
class AvversarioView(Model):
    nome: str
    mmr: int
    lega: str
    divisione: str | None
    fantasma: bool  # False = sfidante generato


class SogliaView(Model):
    partite: int
    crediti: int
    raggiunta: bool
    ritirata: bool


class RigaClassifica(Model):
    nome: str
    mmr: int
    lega: str
    divisione: str | None


class RankedStato(Model):
    mmr: int
    lega: str
    divisione: str | None
    partite: int
    in_piazzamento: bool
    piazzamento_rimaste: int
    settimana: str
    partite_settimana: int
    soglie: list[SogliaView]
    classifica: list[RigaClassifica]
    serve_account: bool


class RankedStartIn(Model):
    indice: int = Field(default=0, ge=0, le=9)  # quale dei propri mazzi a basi
    forme: dict[str, str] = Field(default_factory=dict)  # campione -> forma scelta


class RankedStart(Model):
    avversario: AvversarioView
    partita: BasiState


def _avv_view(nome: str, mmr: int, fantasma: bool) -> AvversarioView:
    lega, div = lega_di(mmr)
    return AvversarioView(nome=nome, mmr=mmr, lega=lega, divisione=div, fantasma=fantasma)


def scegli_avversario(pid: str, mmr: int, seed: int) -> tuple[AvversarioView, list[B.Carta2]]:
    """Un fantasma di livello simile (di un altro giocatore) o, in mancanza, uno sfidante."""
    from app.mazzi_basi_api import giocabile

    with session_scope() as s:
        g = s.scalars(
            select(RankedGhost)
            .where(
                RankedGhost.profile_id != pid,
                RankedGhost.mmr >= mmr - RAGGIO_FANTASMA,
                RankedGhost.mmr <= mmr + RAGGIO_FANTASMA,
            )
            .order_by(RankedGhost.id.desc())
            .limit(30)
        ).all()
        if g:
            ghost = random.Random(f"ghost:{seed}").choice(list(g))
            ids = list(ghost.mazzo)
            if len(ids) == B.MAZZO and all(giocabile(c) for c in ids):
                return _avv_view(ghost.name, ghost.mmr, True), carte_di(ids)
    # nessun fantasma: uno sfidante con un mazzo pronto, con livello vicino al tuo
    k = random.Random(f"sfidante:{seed}").choice(ORDINE_MAZZI_BASI)
    nome, ids = MAZZI_PRONTI_BASI[k]
    return _avv_view(f"Sfidante · {nome}", max(MMR_INIZIALE - 100, mmr), False), carte_di(ids)


def _stato(pid: str) -> RankedStato:
    sett = settimana_di()
    with session_scope() as s:
        row = s.get(ProfileRow, pid)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        w = s.scalar(
            select(RankedSettimana).where(
                RankedSettimana.profile_id == pid, RankedSettimana.settimana == sett
            )
        )
        n = w.partite if w else 0
        ritirati = set(w.ritirati or []) if w else set()
        top = s.scalars(
            select(ProfileRow)
            .where(ProfileRow.username.is_not(None), ProfileRow.ranked_partite >= PIAZZAMENTO)
            .order_by(ProfileRow.mmr.desc(), ProfileRow.id)
            .limit(TOP)
        ).all()
        lega, div = lega_di(row.mmr)
        return RankedStato(
            mmr=row.mmr,
            lega=lega,
            divisione=div,
            partite=row.ranked_partite,
            in_piazzamento=row.ranked_partite < PIAZZAMENTO,
            piazzamento_rimaste=max(0, PIAZZAMENTO - row.ranked_partite),
            settimana=sett,
            partite_settimana=n,
            soglie=[
                SogliaView(partite=k, crediti=c, raggiunta=n >= k, ritirata=k in ritirati)
                for k, c in SOGLIE_SETTIMANA.items()
            ],
            classifica=[
                RigaClassifica(
                    nome=p.name, mmr=p.mmr, lega=lega_di(p.mmr)[0], divisione=lega_di(p.mmr)[1]
                )
                for p in top
            ],
            serve_account=row.username is None,
        )


_AVVIO = threading.Lock()


def in_corso(profile_id: str) -> PartitaBasi | None:
    """La classificata non finita di questo profilo, se è ancora in memoria e non scaduta."""
    adesso = time.time()
    for p in list(PARTITE.values()):
        if (
            p.ranked
            and p.profile_id == profile_id
            and not p.stato.finita
            and adesso - p.creata <= RUN_TTL
        ):
            return p
    return None


# ---------- API ----------
@router.get("/{profile_id}")
def stato(profile_id: str) -> RankedStato:
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    return _stato(profile_id)


@router.post("/{profile_id}/start")
def start(profile_id: str, body: RankedStartIn) -> RankedStart:
    """Inizia subito la partita col proprio mazzo; poi si gioca con /api/basi/{id}/turno."""
    from app.mazzi_basi_api import mazzo_basi_di

    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        if row.username is None:
            raise HTTPException(
                403, "per giocare classificate serve un account: registrati dal profilo"
            )
    _, mio = mazzo_basi_di(profile_id, body.indice)
    seed = secrets.randbelow(2**31)
    with _AVVIO:
        # una classificata alla volta: chi ne ha una in corso la ritrova, non ne apre un'altra
        # (aprirne tante senza giocarle faceva scendere di punti a piacere, verso rivali facili)
        aperta = in_corso(profile_id)
        if aperta is not None:
            avv = AvversarioView(**aperta.ranked["opp"])  # type: ignore[index]
            return RankedStart(avversario=avv, partita=stato_di(aperta, avv.nome))
        with session_scope() as s:
            row = s.get(ProfileRow, profile_id, with_for_update=True)
            assert row is not None
            avv, suo = scegli_avversario(profile_id, row.mmr, seed)
            # chi abbandona una partita persa non deve restare impunito: la sconfitta si registra
            # subito e a fine partita si corregge con il risultato vero
            mmr = row.mmr
            prov = nuovo_mmr(row.mmr, avv.mmr, 0.0, row.ranked_partite) - row.mmr
            row.mmr += prov
            row.ranked_partite += 1
        info = {"opp": avv.model_dump(), "mmr": mmr, "prov": prov}
        p = crea_partita(
            seed, mio, suo, body.forme, livello_cpu(avv.mmr), ["classificata", avv.nome],
            random.Random(f"ranked:{seed}"), profile_id=profile_id, mazzo=[c.id for c in mio],
            ranked=info,
        )  # fmt: skip
    return RankedStart(avversario=avv, partita=stato_di(p, avv.nome))


def chiudi(profile_id: str, vinto: bool | None, mazzo: list[str], info: dict) -> RankedEsito:  # type: ignore[type-arg]
    """Applica il risultato di una partita classificata: MMR, settimana e fantasma."""
    opp = AvversarioView(**info["opp"])
    esito = 0.5 if vinto is None else (1.0 if vinto else 0.0)
    sett = settimana_di()
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id, with_for_update=True)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        row.mmr -= int(info.get("prov", 0))  # si toglie la sconfitta provvisoria dell'inizio
        row.ranked_partite -= 1 if "prov" in info else 0
        prima = row.mmr
        lega_p, div_p = lega_di(prima)
        in_piaz = row.ranked_partite < PIAZZAMENTO
        row.mmr = nuovo_mmr(prima, opp.mmr, esito, row.ranked_partite)
        row.ranked_partite += 1
        lega_d, div_d = lega_di(row.mmr)
        w = s.scalar(
            select(RankedSettimana).where(
                RankedSettimana.profile_id == profile_id, RankedSettimana.settimana == sett
            )
        )
        if w is None:
            s.add(RankedSettimana(profile_id=profile_id, settimana=sett, partite=1, ritirati=[]))
        else:
            w.partite += 1
        # il mazzo diventa un fantasma per gli altri (si tengono i più recenti)
        s.add(RankedGhost(profile_id=profile_id, name=row.name, mmr=row.mmr, mazzo=list(mazzo)))
        s.flush()
        vecchi = s.scalars(
            select(RankedGhost)
            .where(RankedGhost.profile_id == profile_id)
            .order_by(RankedGhost.id.desc())
            .offset(MAX_FANTASMI)
        ).all()
        for g in vecchi:
            s.delete(g)
        g_prima, g_dopo = gradino(prima), gradino(row.mmr)
        return RankedEsito(
            mmr_prima=prima,
            mmr_dopo=row.mmr,
            lega_prima=lega_p,
            divisione_prima=div_p,
            lega_dopo=lega_d,
            divisione_dopo=div_d,
            promosso=g_dopo > g_prima,
            retrocesso=g_dopo < g_prima,
            in_piazzamento=in_piaz,
            avversario=opp.nome,
        )


class RitiraIn(Model):
    partite: int


class RitiraOut(Model):
    crediti: int  # guadagnati ora
    saldo: int


@router.post("/{profile_id}/ritira")
def ritira(profile_id: str, body: RitiraIn) -> RitiraOut:
    """Incassa il premio settimanale di una soglia raggiunta (una volta sola)."""
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    if body.partite not in SOGLIE_SETTIMANA:
        raise HTTPException(422, "soglia sconosciuta")
    sett = settimana_di()
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id, with_for_update=True)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        w = s.scalar(
            select(RankedSettimana).where(
                RankedSettimana.profile_id == profile_id, RankedSettimana.settimana == sett
            )
        )
        if w is None or w.partite < body.partite:
            raise HTTPException(409, "soglia non ancora raggiunta")
        if body.partite in (w.ritirati or []):
            raise HTTPException(409, "premio già ritirato")
        w.ritirati = [*(w.ritirati or []), body.partite]
        row.crediti += SOGLIE_SETTIMANA[body.partite]
        return RitiraOut(crediti=SOGLIE_SETTIMANA[body.partite], saldo=row.crediti)
