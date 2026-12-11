"""La Scala del Duello a basi (milestone 80): si sale gradino dopo gradino col proprio mazzo.

Si parte da uno dei propri mazzi a basi da 14 carte. Gli avversari sono i mazzi pronti, guidati
dalla CPU e sempre più forti (Vita in più su ogni carta, ogni 4 gradini un boss con Attacco in
più). Dopo ogni vittoria si sceglie 1 potenziamento su 3 per una propria carta, valido solo per
la corsa: +Vita, +Attacco o +Difesa. Si perde (o si pareggia) e la corsa finisce; il premio
(XP e monete) si paga alla fine. Le corse vivono in memoria per 2 ore, come le partite.

Dalla milestone 94 si gioca con le regole del gioco (le «nuove»): i numeri in più si sommano in
partita, dopo che le carte hanno preso i numeri del loro ruolo. Lì la Vita è più bassa, quindi i
numeri della Scala sono stati rimisurati (200 partite fra CPU per gradino): con +2 Vita di
potenziamento, +1 Vita ai rivali ogni 3 gradini e i primi due rivali a −1 Vita, la CPU che ragiona
vince in media 2 gradini, come con le regole di prima (prima 83-81% ai primi due gradini e
20-29% ai boss; adesso 83-79% e 16-24%).
"""

import random
import secrets
import threading
import time
from dataclasses import dataclass, field

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.basi_api import (
    BasiState,
    CartaBasiView,
    carta_del_gioco,
    carte_di,
    crea_partita,
    stato_di,
    vista_carta_basi,
)
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI
from app.engine.models import Model
from app.esiti_basi import PotenziamentoView, ScalaEsito
from app.profilo import UUID_RE, Premio, assegna_premio_scala

router = APIRouter(prefix="/api/scala-basi")

MAX_GRADINI = 12
BOSS_OGNI = 4
RUN_TTL = 2 * 3600
# potenziamenti: (tipo, quanto); uno per tipo a ogni vittoria, su carte diverse
POTENZIAMENTI = (("vita", 2), ("attacco", 1), ("difesa", 1))
NOMI_TIPO = {"vita": "Vita", "attacco": "Attacco", "difesa": "Difesa"}


# ---------- regole pure ----------
def e_boss(gradino: int) -> bool:
    return gradino % BOSS_OGNI == 0


def livello_cpu(gradino: int) -> str:
    return "facile" if gradino <= 2 else "normale"


def vita_rivale(gradino: int) -> int:
    """Vita in più su ogni carta avversaria: +1 ogni 3 gradini (da 0 a 3). I primi due rivali,
    guidati dalla CPU facile, ne hanno 1 in meno: sono i gradini per imparare."""
    return (gradino - 1) // 3 - (1 if gradino <= 2 else 0)


def attacco_rivale(gradino: int) -> int:
    """I boss hanno +1 Attacco su ogni carta."""
    return 1 if e_boss(gradino) else 0


def rivale_di(seed: int, gradino: int) -> str:
    """Il mazzo pronto del gradino: i quattro a rotazione, in un ordine che dipende dal seme."""
    ordine = list(ORDINE_MAZZI_BASI)
    random.Random(f"scala-basi:{seed}").shuffle(ordine)
    return ordine[(gradino - 1) % len(ordine)]


def bonus_rivale(seed: int, gradino: int) -> dict[str, tuple[int, int, int]]:
    """Attacco, Difesa e Vita in più di ogni carta del rivale del gradino. Si sommano in
    partita, dopo che le carte hanno preso i numeri delle regole del gioco."""
    b = (attacco_rivale(gradino), 0, vita_rivale(gradino))
    return {i: b for i in MAZZI_PRONTI_BASI[rivale_di(seed, gradino)][1]} if any(b) else {}


def mazzo_rivale(seed: int, gradino: int) -> list[B.Carta2]:
    """Il mazzo del rivale com'è scritto (i suoi numeri in più sono in `bonus_rivale`)."""
    return carte_di(MAZZI_PRONTI_BASI[rivale_di(seed, gradino)][1])


# ---------- modelli ----------
class StartIn(Model):
    profile_id: str
    indice: int = Field(default=0, ge=0, le=9)
    forme: dict[str, str] = Field(default_factory=dict)


class SceltaIn(Model):
    indice: int = Field(ge=0, le=len(POTENZIAMENTI) - 1)


class RunBasiView(Model):
    run_id: str
    nome_mazzo: str
    gradino: int
    max_gradini: int
    vinti: int
    finita: bool
    boss: bool
    rivale: str  # nome del mazzo pronto del prossimo gradino
    vita_rivale: int
    attacco_rivale: int
    mazzo: list[CartaBasiView]  # con i potenziamenti presi
    potenziate: dict[str, str]  # carta -> «+3 Vita, +1 Attacco»
    offerte: list[PotenziamentoView]
    premio: Premio | None


# ---------- corse ----------
@dataclass
class Corsa:
    id: str
    seed: int
    profile_id: str
    nome_mazzo: str
    mazzo: list[str]
    forme: dict[str, str]
    bonus: dict[str, tuple[int, int, int]] = field(default_factory=dict)  # att, dif, vita
    gradino: int = 1
    vinti: int = 0
    offerte: list[tuple[str, str, int]] = field(default_factory=list)  # (tipo, carta, quanto)
    finita: bool = False
    partita_id: str | None = None
    premio: Premio | None = None
    creata: float = field(default_factory=time.time)


CORSE: dict[str, Corsa] = {}
MAX_CORSE = 2000  # tetto di corse in memoria: oltre, escono le più vecchie
# una richiesta alla volta apre o chiude un gradino: dodici insieme non valgono dodici vittorie
_GRADINO = threading.Lock()


def _pulisci() -> None:
    t = time.time()
    for k in [k for k, c in CORSE.items() if t - c.creata > RUN_TTL]:
        CORSE.pop(k, None)
    troppe = len(CORSE) - MAX_CORSE + 1
    if troppe > 0:
        for c in sorted(CORSE.values(), key=lambda c: c.creata)[:troppe]:
            CORSE.pop(c.id, None)


def mie_carte(c: Corsa) -> list[B.Carta2]:
    """Le mie carte come entrano in partita: i numeri del gioco più i potenziamenti presi."""
    return [B.potenziata(carta_del_gioco(x), c.bonus.get(x.id)) for x in carte_di(c.mazzo)]


def offerte_per(c: Corsa) -> list[tuple[str, str, int]]:
    """Tre potenziamenti (uno per tipo) su tre carte diverse, deterministici dal seme."""
    rnd = random.Random(f"potenziamenti:{c.seed}:{c.gradino}")
    carte = rnd.sample(c.mazzo, len(POTENZIAMENTI))
    return [(t, cid, q) for (t, q), cid in zip(POTENZIAMENTI, carte, strict=True)]


def _testo_bonus(b: tuple[int, int, int]) -> str:
    att, dif, pv = b
    parti = [f"+{pv} Vita"] * bool(pv) + [f"+{att} Attacco"] * bool(att)
    return ", ".join(parti + [f"+{dif} Difesa"] * bool(dif))


def _offerta_view(o: tuple[str, str, int], nomi: dict[str, str]) -> PotenziamentoView:
    tipo, cid, q = o
    return PotenziamentoView(tipo=tipo, carta_id=cid, carta_nome=nomi.get(cid, cid), quanto=q,
                             testo=f"{nomi.get(cid, cid)}: +{q} {NOMI_TIPO[tipo]}")  # fmt: skip


def _vista(c: Corsa) -> RunBasiView:
    carte = mie_carte(c)
    nomi = {x.id: x.nome for x in carte}
    return RunBasiView(
        run_id=c.id,
        nome_mazzo=c.nome_mazzo,
        gradino=c.gradino,
        max_gradini=MAX_GRADINI,
        vinti=c.vinti,
        finita=c.finita,
        boss=e_boss(c.gradino),
        rivale=MAZZI_PRONTI_BASI[rivale_di(c.seed, c.gradino)][0],
        vita_rivale=vita_rivale(c.gradino),
        attacco_rivale=attacco_rivale(c.gradino),
        mazzo=[vista_carta_basi(x) for x in carte],
        potenziate={k: _testo_bonus(b) for k, b in c.bonus.items() if any(b)},
        offerte=[_offerta_view(o, nomi) for o in c.offerte],
        premio=c.premio,
    )


def _corsa(run_id: str) -> Corsa:
    c = CORSE.get(run_id)
    if c is None:
        raise HTTPException(404, "corsa non trovata o scaduta")
    return c


# ---------- API ----------
@router.post("/start")
def start(body: StartIn) -> RunBasiView:
    from app.mazzi_basi_api import mazzo_basi_di

    if not UUID_RE.match(body.profile_id):
        raise HTTPException(422, "id profilo non valido")
    nome, carte = mazzo_basi_di(body.profile_id, body.indice)
    _pulisci()
    c = Corsa(id=secrets.token_urlsafe(9), seed=secrets.randbelow(2**31),
              profile_id=body.profile_id, nome_mazzo=nome, mazzo=[x.id for x in carte],
              forme=dict(body.forme))  # fmt: skip
    CORSE[c.id] = c
    return _vista(c)


@router.get("/{run_id}")
def leggi(run_id: str) -> RunBasiView:
    return _vista(_corsa(run_id))


@router.post("/{run_id}/gioca")
def gioca(run_id: str) -> BasiState:
    """Inizia la partita del gradino attuale (poi si gioca con /api/basi/{id}/turno)."""
    from app.basi_api import PARTITE

    c = _corsa(run_id)
    with _GRADINO:
        if c.finita:
            raise HTTPException(409, "la corsa è finita")
        if c.offerte:
            raise HTTPException(409, "scegli prima un potenziamento")
        if c.partita_id in PARTITE and not PARTITE[c.partita_id].stato.finita:
            raise HTTPException(409, "c'è già una partita in corso")
        seed = c.seed * 31 + c.gradino
        rivale = rivale_di(c.seed, c.gradino)
        p = crea_partita(
            seed, carte_di(c.mazzo), mazzo_rivale(c.seed, c.gradino), c.forme,
            livello_cpu(c.gradino), [c.nome_mazzo, rivale], random.Random(f"scala-cpu:{seed}"),
            bonus=[dict(c.bonus), bonus_rivale(c.seed, c.gradino)], scala=run_id,
        )  # fmt: skip
        c.partita_id = p.id
    return stato_di(p, MAZZI_PRONTI_BASI[rivale][0])


def chiudi(run_id: str, vinto: bool | None, partita_id: str | None = None) -> ScalaEsito:
    """Registra l'esito della partita del gradino (chiamato dal turno finale). Conta solo la
    partita in corso della corsa: una partita vecchia o doppia non fa salire di gradino."""
    c = _corsa(run_id)
    with _GRADINO:
        if partita_id is not None and c.partita_id != partita_id:
            raise HTTPException(409, "questa partita non è il gradino in corso")
        return _chiudi_gradino(c, vinto)


def _chiudi_gradino(c: Corsa, vinto: bool | None) -> ScalaEsito:
    c.partita_id = None
    giocato = c.gradino
    if vinto:
        c.vinti += 1
        if giocato >= MAX_GRADINI:
            c.finita = True
        else:
            c.gradino += 1
            c.offerte = offerte_per(c)
    else:  # sconfitta o pareggio: la corsa finisce
        c.finita = True
    if c.finita and c.premio is None:
        c.premio = assegna_premio_scala(c.profile_id, c.vinti, c.mazzo)
    nomi = {x.id: x.nome for x in carte_di(c.mazzo)}
    return ScalaEsito(
        gradino=giocato,
        vinto=vinto,
        finita=c.finita,
        completata=bool(vinto) and giocato >= MAX_GRADINI,
        vinti=c.vinti,
        offerte=[_offerta_view(o, nomi) for o in c.offerte],
        premio=c.premio if c.finita else None,
    )


@router.post("/{run_id}/scegli")
def scegli(run_id: str, body: SceltaIn) -> RunBasiView:
    c = _corsa(run_id)
    if not c.offerte:
        raise HTTPException(409, "nessun potenziamento da scegliere")
    tipo, cid, q = c.offerte[body.indice]
    att, dif, pv = c.bonus.get(cid, (0, 0, 0))
    c.bonus[cid] = (
        att + (q if tipo == "attacco" else 0),
        dif + (q if tipo == "difesa" else 0),
        pv + (q if tipo == "vita" else 0),
    )
    c.offerte = []
    return _vista(c)
