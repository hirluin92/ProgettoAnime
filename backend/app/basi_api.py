"""API del Duello a basi (milestone 62, Duello sperimentale) contro la CPU, e viste condivise con
le stanze fra amici. Partite in memoria per 2 ore, come il Duello."""

import random
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.album import mazzo_salvato
from app.duello import basi as B
from app.duello.ai_basi import piano_cpu, piano_pensato
from app.duello.carte import Carta
from app.duello.forme_basi import FORME_BASI, forma_basi, scheda
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI, in_basi
from app.duello_api import _legami, _tutte
from app.engine.models import Model

router = APIRouter(prefix="/api/basi")
RUN_TTL = 2 * 3600
LIVELLI_BASI = ("facile", "normale")


# ---------- viste ----------
class CartaBasiView(Model):
    id: str
    nome: str
    anime: str
    potenza: int
    costo: int
    testo_mossa: str
    testo_passiva: str
    immagine_url: str | None
    rating: int
    forma: str | None


class FormaView(Model):
    """Una forma di un campione: la scheda per la lobby e per il pulsante «Trasformati»."""

    id: str
    nome: str  # nome della forma (es. «Gear 4»)
    supplemento: int
    aumento: int
    potenza: int  # potenza della forma (base + aumento)
    annuncio: bool
    attesa: int
    balzo: bool  # può balzare in una corsia vicina (Gear 4)
    testo_effetto: str
    testo_passiva: str
    immagine_url: str | None = None  # ritratto della forma (milestone 68)


class CampioneView(Model):
    """Un campione del mazzo con le forme fra cui scegliere (la prima è quella proposta)."""

    id: str
    nome: str
    forme: list[FormaView]


class IstanzaView(Model):
    uid: int
    carta: CartaBasiView
    vita: int
    puo_schivare: bool
    entrata: int
    forma: FormaView | None = None  # solo per le proprie carte: la forma che può ancora prendere
    annunciata: str | None = None  # nome della forma annunciata (visibile a tutti e due)
    trasformata: bool = False


class BaseView(Model):
    vita: int
    vita_max: int
    caduta: bool


class CorsiaView(Model):
    potere: str
    testo_potere: str
    basi: list[BaseView]  # [mia, sua]
    posti: list[list[IstanzaView | None]]  # [mia, sua][posto]


class StatoBasiView(Model):
    turno: int
    turni_max: int
    assedio_dal: int
    energia: int
    energia_rivale: int
    riserva_max: int
    ordini_max: int
    mano: list[CartaBasiView]
    mano_rivale: int
    mazzo: list[int]  # carte nel mazzo [mio, suo]
    corsie: list[CorsiaView]
    finita: bool
    vincitore: int | None  # 0 = chi guarda


class MazzoBasiView(Model):
    id: str
    nome: str
    carte: list[CartaBasiView]
    campioni: list[CampioneView] = Field(default_factory=list)


# Ritratti delle forme (milestone 68): illustrazioni nostre generate con IA, servite dal sito
# (`frontend/public/forme/`). AniList ha un'immagine sola per personaggio, senza le forme.
RITRATTI_FORME: frozenset[str] = frozenset(s.id for v in FORME_BASI.values() for s in v)


def immagine_di(c: Carta) -> str | None:
    if c.id in RITRATTI_FORME:
        return f"/forme/{c.id}.webp"
    return (_tutte().get(c.id) or (None, None))[1]


def vista_carta_basi(c: Carta) -> CartaBasiView:
    return CartaBasiView(
        id=c.id,
        nome=c.nome,
        anime=c.anime,
        potenza=c.potenza,
        costo=c.costo,
        testo_mossa=B.descr_mossa(c.mossa, c.magnitudo),
        testo_passiva=B.descr_passiva(c.passiva, c.magnitudo),
        immagine_url=immagine_di(c),
        rating=c.rating,
        forma=c.forma,
    )


def vista_forma(f: B.Forma) -> FormaView:
    c = f.carta
    return FormaView(
        id=c.id,
        nome=c.forma or c.nome,
        supplemento=f.supplemento,
        aumento=f.aumento,
        potenza=c.potenza,
        annuncio=f.annuncio,
        attesa=f.attesa,
        balzo=f.effetto == "salto",
        testo_effetto=B.descr_effetto_forma(f),
        testo_passiva=B.descr_passiva(c.passiva, c.magnitudo),
        immagine_url=immagine_di(c),
    )


def _vista_istanza(s: B.Stato, i: B.Istanza | None, mia: bool) -> IstanzaView | None:
    if i is None:
        return None
    f = B.forma_di(s, i) if mia else None
    annunciata = None
    if i.annuncio is not None and i.base is None:
        fa = s.forme[i.lato].get(i.carta.id)
        annunciata = fa.carta.forma if fa else None
    return IstanzaView(
        uid=i.uid,
        carta=vista_carta_basi(i.carta),
        vita=i.vita,
        puo_schivare=i.schivato_al != s.turno - 1,
        entrata=i.entrata,
        forma=vista_forma(f) if f else None,
        annunciata=annunciata,
        trasformata=i.base is not None,
    )


def forme_per(carte: list[Carta], scelte: dict[str, str] | None = None) -> dict[str, B.Forma]:
    """Le forme dei campioni presenti nel mazzo: quella scelta, altrimenti la prima."""
    tutte = _tutte()
    out = {}
    for c in carte:
        sc = scheda(c.id, (scelte or {}).get(c.id))
        if sc is not None and sc.id in tutte:
            out[c.id] = forma_basi(c, tutte[sc.id][0], sc)
    return out


def forme_a_caso(carte: list[Carta], rng: random.Random) -> dict[str, B.Forma]:
    scelte = {c.id: rng.choice(FORME_BASI[c.id]).id for c in carte if c.id in FORME_BASI}
    return forme_per(carte, scelte)


def campioni_di(carte: list[Carta]) -> list[CampioneView]:
    tutte = _tutte()
    out = []
    for c in carte:
        if c.id not in FORME_BASI:
            continue
        forme = [forma_basi(c, tutte[sc.id][0], sc) for sc in FORME_BASI[c.id] if sc.id in tutte]
        out.append(CampioneView(id=c.id, nome=c.nome, forme=[vista_forma(f) for f in forme]))
    return out


def vista_basi(s: B.Stato, lato: int) -> StatoBasiView:
    """Lo stato dal punto di vista di `lato` (0 = chi guarda, 1 = il rivale)."""
    io, lui = s.lati[lato], s.lati[B.altro(lato)]
    corsie = []
    for c in range(B.CORSIE):
        basi = []
        for L in (io, lui):
            b = L.basi[c]
            vmax = B.VITA_BASE + (6 if b.potere == "fortezza" else 0)
            basi.append(BaseView(vita=max(b.vita, 0), vita_max=vmax, caduta=b.caduta))
        posti = [
            [_vista_istanza(s, x, la == lato) for x in s.campo[c][la]]
            for la in (lato, B.altro(lato))
        ]
        corsie.append(CorsiaView(potere=s.poteri[c], testo_potere=B.POTERI.get(s.poteri[c], ""),
                                 basi=basi, posti=posti))  # fmt: skip
    vinc = None if s.vincitore is None else (0 if s.vincitore == lato else 1)
    return StatoBasiView(
        turno=s.turno,
        turni_max=B.TURNI_MAX,
        assedio_dal=B.ASSEDIO_DAL,
        energia=io.energia,
        energia_rivale=lui.energia,
        riserva_max=B.RISERVA_MAX,
        ordini_max=B.ORDINI_PER_TURNO,
        mano=[vista_carta_basi(c) for c in io.mano],
        mano_rivale=len(lui.mano),
        mazzo=[len(io.mazzo), len(lui.mazzo)],
        corsie=corsie,
        finita=s.finita,
        vincitore=vinc,
    )


_CON_LATO = ("schiera", "cade", "ritirata", "ordine", "potere", "caduta_base", "base", "ripresa",
             "barriera", "trasforma", "annuncia")  # fmt: skip


def eventi_basi(eventi: list[dict[str, Any]], lato: int) -> list[dict[str, Any]]:
    """Gli eventi visti da `lato`: lato 0 = chi guarda; le carte schierate con la loro scheda."""
    out = []
    for e in eventi:
        e = dict(e)
        if e["t"] in _CON_LATO and "lato" in e:
            e["lato"] = 0 if e["lato"] == lato else 1
        if e["t"] == "fine" and e["vincitore"] is not None:
            e["vincitore"] = 0 if e["vincitore"] == lato else 1
        if e["t"] == "trasforma":
            e["carta_view"] = vista_carta_basi(_tutte()[e["forma"]][0]).model_dump()
        if e["t"] == "schiera":
            e["carta_view"] = vista_carta_basi(in_basi(_tutte()[e["carta"]][0])).model_dump()
        out.append(e)
    return out


# ---------- mazzi ----------
def carte_di(ids: list[str]) -> list[Carta]:
    return [in_basi(_tutte()[i][0]) for i in ids]


def mazzi_pronti() -> list[MazzoBasiView]:
    out = []
    for k in ORDINE_MAZZI_BASI:
        carte = carte_di(MAZZI_PRONTI_BASI[k][1])
        out.append(MazzoBasiView(id=k, nome=MAZZI_PRONTI_BASI[k][0],
                                 carte=[vista_carta_basi(c) for c in carte],
                                 campioni=campioni_di(carte)))  # fmt: skip
    return out


def mazzo_personale_basi(profile_id: str, indice: int) -> tuple[str, list[Carta]]:
    """Il mazzo salvato (8 carte) completato a 14 con altre carte possedute: prima quelle da 2-3
    energia, per avere qualcosa da giocare nei primi turni."""
    nome, ids, possedute = mazzo_salvato(profile_id, indice)
    tutte = _tutte()
    extra = sorted(
        (i for i in possedute if i in tutte and i not in ids),
        key=lambda i: (abs(tutte[i][0].costo - 2.5), i),
    )
    if len(ids) + len(extra) < B.MAZZO:
        raise HTTPException(422, f"servono almeno {B.MAZZO} carte nell'album")
    return nome, carte_di([*ids, *extra[: B.MAZZO - len(ids)]])


# ---------- piani ----------
class SchieraIn(Model):
    carta: str
    corsia: int
    posto: int


class OrdineIn(Model):
    tipo: Literal["attacca", "difendi", "schiva", "sposta", "passa", "ritirata", "trasforma",
                  "annuncia"]  # fmt: skip
    uid: int
    bersaglio: int | None = None
    corsia: int | None = None
    posto: int | None = None


class PianoIn(Model):
    schiera: list[SchieraIn] = Field(default_factory=list, max_length=7)
    ordini: list[OrdineIn] = Field(default_factory=list, max_length=B.ORDINI_PER_TURNO)


def piano_da(p: PianoIn) -> B.Piano:
    return B.Piano(
        tuple(B.Schiera(x.carta, x.corsia, x.posto) for x in p.schiera),
        tuple(B.Ordine(o.tipo, o.uid, o.bersaglio, o.corsia, o.posto) for o in p.ordini),
    )


def piano_cpu_per(livello: str, s: B.Stato, lato: int, rng: random.Random) -> B.Piano:
    return (piano_pensato if livello == "normale" else piano_cpu)(s, lato, rng)


# ---------- partite contro la CPU ----------
@dataclass
class PartitaBasi:
    id: str
    stato: B.Stato
    livello: str
    rng: random.Random
    lock: threading.Lock = field(default_factory=threading.Lock)
    creata: float = field(default_factory=time.time)


PARTITE: dict[str, PartitaBasi] = {}


def _pulisci() -> None:
    limite = time.time() - RUN_TTL
    for k in [k for k, p in PARTITE.items() if p.creata < limite]:
        PARTITE.pop(k, None)


class StartBasiIn(Model):
    mazzo: str = "ciurma"  # id di un mazzo pronto, oppure "personale"
    indice: int = Field(default=0, ge=0, le=9)  # mazzo personale
    profile_id: str | None = None
    livello: str = "normale"
    seed: int | None = None
    forme: dict[str, str] = Field(default_factory=dict)  # campione -> forma scelta


class BasiState(Model):
    id: str
    livello: str
    stato: StatoBasiView
    mazzo_cpu: str


class TurnoBasiOut(Model):
    id: str
    eventi: list[dict[str, Any]]
    stato: StatoBasiView
    finita: bool
    vinto: bool | None


@router.get("/mazzi")
def get_mazzi() -> list[MazzoBasiView]:
    return mazzi_pronti()


@router.post("/start")
def start(body: StartBasiIn) -> BasiState:
    if body.livello not in LIVELLI_BASI:
        raise HTTPException(422, "livello non valido")
    seed = body.seed if body.seed is not None else secrets.randbelow(2**31)
    if body.mazzo == "personale":
        if not body.profile_id:
            raise HTTPException(422, "serve il profilo")
        _, mio = mazzo_personale_basi(body.profile_id, body.indice)
        scelta = ""
    elif body.mazzo in MAZZI_PRONTI_BASI:
        mio = carte_di(MAZZI_PRONTI_BASI[body.mazzo][1])
        scelta = body.mazzo
    else:
        raise HTTPException(422, "mazzo sconosciuto")
    rng = random.Random(f"basi:{seed}")
    cpu = rng.choice([k for k in ORDINE_MAZZI_BASI if k != scelta])
    leg, riv = _legami()
    suo = carte_di(MAZZI_PRONTI_BASI[cpu][1])
    forme = [forme_per(mio, body.forme), forme_a_caso(suo, rng)]
    stato = B.nuovo(seed, mio, suo, leg, riv, forme=forme)
    _pulisci()
    p = PartitaBasi(secrets.token_urlsafe(9), stato, body.livello, rng)
    PARTITE[p.id] = p
    return BasiState(id=p.id, livello=p.livello, stato=vista_basi(stato, 0),
                     mazzo_cpu=MAZZI_PRONTI_BASI[cpu][0])  # fmt: skip


def _partita(pid: str) -> PartitaBasi:
    p = PARTITE.get(pid)
    if p is None:
        raise HTTPException(404, "partita non trovata")
    return p


@router.get("/{pid}")
def get_partita(pid: str) -> BasiState:
    p = _partita(pid)
    return BasiState(id=p.id, livello=p.livello, stato=vista_basi(p.stato, 0), mazzo_cpu="")


@router.post("/{pid}/turno")
def turno(pid: str, body: PianoIn) -> TurnoBasiOut:
    p = _partita(pid)
    with p.lock:
        s = p.stato
        if s.finita:
            raise HTTPException(409, "la partita è finita")
        mio = piano_da(body)
        try:
            B.valida(s, 0, mio)
        except B.MossaNonValida as e:
            raise HTTPException(422, str(e)) from e
        cpu = piano_cpu_per(p.livello, s, 1, p.rng)
        try:
            ev = B.gioca_turno(s, mio, cpu)
        except B.MossaNonValida:  # piano della CPU non valido: gioca senza
            ev = B.gioca_turno(s, mio, B.Piano())
        vinto = None if not s.finita or s.vincitore is None else s.vincitore == 0
        return TurnoBasiOut(id=p.id, eventi=eventi_basi(ev, 0), stato=vista_basi(s, 0),
                            finita=s.finita, vinto=vinto)  # fmt: skip
