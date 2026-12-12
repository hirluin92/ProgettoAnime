"""Mazzi personali del Duello a basi (milestone 78).

Un mazzo è di 14 carte diverse, tutte possedute nell'album, senza forme (le forme arrivano dai
campioni in partita). Chi non ha ancora un mazzo riceve in regalo, una volta sola, uno dei mazzi
pronti: le sue carte entrano nella collezione e il mazzo diventa suo, da modificare a piacere.
"""

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.basi_api import (
    REGOLE_DEL_GIOCO,
    CampioneView,
    CartaBasiView,
    campioni_di,
    carta_del_gioco,
    carte_di,
    mazzo_per_regole,
    vista_carta_basi,
)
from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.duello.ranghi_basi import errori_ranghi
from app.duello_api import _tutte
from app.engine.models import Model
from app.profilo import UUID_RE
from app.ritirate import ripulisci

router = APIRouter(prefix="/api/basi/miei")

MAX_MAZZI_BASI = 5


def giocabile(cid: str) -> bool:
    """Una carta che può stare in un mazzo a basi: nel catalogo e non una forma."""
    return "--" not in cid and cid in _tutte()


def errori_mazzo_basi(ids: list[str], possedute: set[str]) -> list[str]:
    """Le ragioni per cui un mazzo a basi non è valido (lista vuota = valido)."""
    err: list[str] = []
    if len(ids) != B.MAZZO:
        err.append(f"servono esattamente {B.MAZZO} carte (ora {len(ids)})")
    if len(set(ids)) != len(ids):
        err.append("ci sono carte ripetute")
    if any(not giocabile(i) for i in ids):
        err.append("ci sono carte che non si possono usare")
    elif any(i not in possedute for i in ids):
        err.append("puoi usare solo carte che possiedi")
    return err


class MazzoBasiIn(Model):
    nome: str = Field(min_length=1, max_length=24)
    carte: list[str] = Field(max_length=B.MAZZO)


class MazzoMioView(Model):
    nome: str
    carte: list[str]
    errori: list[str]
    campioni: list[CampioneView]
    # milestone 99: con le regole a ranghi un mazzo pronto ancora com'era si gioca nella sua
    # versione a ranghi; `carte` sono già quelle
    a_ranghi: bool = False


class MieiBasiOut(Model):
    carte: list[CartaBasiView]  # le carte possedute che si possono mettere nel mazzo
    mazzi: list[MazzoMioView]
    regalo: str | None  # il mazzo pronto già ricevuto in regalo (None: si può ancora scegliere)
    mazzo: int  # carte per mazzo
    max_mazzi: int


class MazziBasiIn(Model):
    mazzi: list[MazzoBasiIn] = Field(max_length=MAX_MAZZI_BASI)


class RegaloIn(Model):
    mazzo: str


def _riga(s, profile_id: str) -> ProfileRow:  # type: ignore[no-untyped-def]
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    row = s.get(ProfileRow, profile_id)
    if row is None:
        raise HTTPException(404, "profilo non trovato")
    ripulisci(row)
    return row  # type: ignore[no-any-return]


def errori_per_regole(
    ids: list[str], possedute: set[str], regole: str
) -> tuple[list[str], list[str]]:
    """Le carte con cui questo mazzo si gioca con queste regole e le ragioni per cui non si può
    (lista vuota: si può). Con le regole a ranghi un mazzo pronto ancora com'era si gioca nella
    sua versione a ranghi, anche se non tutte quelle carte sono nell'album; gli altri mazzi
    rispettano i tetti dei ranghi."""
    veri = mazzo_per_regole(ids, regole)
    if veri != ids:
        return veri, []
    err = errori_mazzo_basi(ids, possedute)
    if not err and B.REGOLE[regole].ranghi:
        err = [
            "con le regole di prova: " + e for e in errori_ranghi([c.rango for c in carte_di(ids)])
        ]
    return ids, err


def _vista(row: ProfileRow, regole: str = REGOLE_DEL_GIOCO) -> MieiBasiOut:
    possedute = set(row.collezione or [])
    ids = sorted(i for i in possedute if giocabile(i))
    # le carte come si giocano con queste regole (un campione costa da campione)
    viste = (vista_carta_basi(carta_del_gioco(c, regole), B.REGOLE[regole]) for c in carte_di(ids))
    carte = sorted(viste, key=lambda c: (c.costo, c.nome))
    mazzi = []
    for m in row.mazzi_basi or []:
        mids = [i for i in m.get("carte", []) if i in _tutte()]
        veri, err = errori_per_regole(mids, possedute, regole)
        validi = [i for i in veri if giocabile(i)]
        mazzi.append(
            MazzoMioView(
                nome=str(m.get("nome", "")),
                carte=veri,
                errori=err,
                campioni=campioni_di(carte_di(validi), regole),
                a_ranghi=veri != mids,
            )
        )
    return MieiBasiOut(carte=carte, mazzi=mazzi, regalo=row.regalo_basi,
                       mazzo=B.MAZZO, max_mazzi=MAX_MAZZI_BASI)  # fmt: skip


@router.get("/{profile_id}")
def miei(profile_id: str, regole: str = REGOLE_DEL_GIOCO) -> MieiBasiOut:
    """I mazzi del profilo. `regole`: con quali regole li si vuole giocare (numeri delle carte,
    versione a ranghi dei mazzi pronti, tetti dei ranghi); senza, quelle del gioco."""
    if regole not in B.REGOLE:
        raise HTTPException(422, "regole sconosciute")
    with session_scope() as s:
        return _vista(_riga(s, profile_id), regole)


@router.put("/{profile_id}")
def salva(profile_id: str, body: MazziBasiIn) -> MieiBasiOut:
    with session_scope() as s:
        row = _riga(s, profile_id)
        possedute = set(row.collezione or [])
        for m in body.mazzi:
            if err := errori_mazzo_basi(m.carte, possedute):
                raise HTTPException(422, f"«{m.nome}»: " + "; ".join(err))
        row.mazzi_basi = [m.model_dump() for m in body.mazzi]
        return _vista(row)


@router.post("/{profile_id}/regalo")
def regalo(profile_id: str, body: RegaloIn) -> MieiBasiOut:
    """Il primo mazzo: uno dei mazzi pronti, una volta sola per profilo."""
    if body.mazzo not in MAZZI_PRONTI_BASI:
        raise HTTPException(422, "mazzo sconosciuto")
    with session_scope() as s:
        row = _riga(s, profile_id)
        if row.regalo_basi:
            raise HTTPException(409, "hai già ricevuto il mazzo in regalo")
        nome, ids = MAZZI_PRONTI_BASI[body.mazzo]
        coll = list(row.collezione or [])
        row.collezione = [*coll, *(i for i in ids if i not in coll)]
        mazzi = list(row.mazzi_basi or [])
        if len(mazzi) >= MAX_MAZZI_BASI:
            raise HTTPException(422, f"hai già {MAX_MAZZI_BASI} mazzi")
        row.mazzi_basi = [*mazzi, {"nome": nome, "carte": list(ids)}]
        row.regalo_basi = body.mazzo
        return _vista(row)


def mazzo_basi_di(
    profile_id: str, indice: int, regole: str = REGOLE_DEL_GIOCO
) -> tuple[str, list[B.Carta2]]:
    """Il mazzo a basi `indice` di un profilo, già validato (per le partite), con le carte con
    cui si gioca con queste regole."""
    with session_scope() as s:
        row = _riga(s, profile_id)
        mazzi = row.mazzi_basi or []
        if not 0 <= indice < len(mazzi):
            raise HTTPException(404, "mazzo non trovato")
        nome, ids = str(mazzi[indice]["nome"]), list(mazzi[indice]["carte"])
        ids, err = errori_per_regole(ids, set(row.collezione or []), regole)
        if err:
            raise HTTPException(422, f"«{nome}» non è valido: " + "; ".join(err))
    return nome, carte_di(ids)
