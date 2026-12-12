"""API del Duello a basi contro la CPU, e viste condivise con le stanze fra amici. Dalla milestone
70 usa le regole nuove (`duello/basi2.py`: Attacco, Difesa, Vita, passiva e attiva). Partite in
memoria per 2 ore, come il Duello."""

import random
import secrets
import threading
import time
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app import basi_registro
from app.album import rarita
from app.data_loader import load_characters
from app.duello import basi2 as B
from app.duello import registro_basi as REG
from app.duello.ai_basi2 import piano_cpu, piano_pensato
from app.duello.mazzi_basi import (
    MAZZI_PRONTI_BASI,
    MAZZI_PRONTI_RANGHI,
    ORDINE_MAZZI_BASI,
    mazzo_pronto,
)
from app.duello.ranghi_basi import (
    EFFETTI_DALLA_MANO,
    effetto_di,
    grado_di,
    indole_di,
    livello_di,
    rango_di,
)
from app.duello.schede_basi2 import FORME2, carta2_da_catalogo, forme2
from app.duello_api import _tutte
from app.engine.models import Model
from app.esiti_basi import RankedEsito, ScalaEsito

router = APIRouter(prefix="/api/basi")
RUN_TTL = 2 * 3600
LIVELLI_BASI = ("facile", "normale")
# Le regole del gioco (milestone 94): Classificata e Scala usano solo queste; nel Duello libero e
# nelle stanze sono quelle già scelte, e le classiche restano dietro l'interruttore.
REGOLE_DEL_GIOCO = "nuove"

BersaglioAttiva = Literal["nemico", "nemico_ovunque", "alleato", "posto", "nessuno"]


# ---------- viste ----------
class CartaBasiView(Model):
    id: str
    nome: str
    anime: str
    ruolo: str
    costo: int
    att: int
    dif: int
    vita: int
    passiva: str  # nome della passiva
    testo_passiva: str
    attiva: str  # nome dell'attiva
    testo_attiva: str
    costo_attiva: int
    bersaglio_attiva: BersaglioAttiva
    immagine_url: str | None
    rating: int
    forma: str | None
    # la passiva cambia i colpi che dà ("att") o quelli che riceve ("dif") in un modo che i numeri
    # non dicono: la plancia mette un segno accanto al numero (milestone 87)
    segno_passiva: Literal["att", "dif"] | None = None
    # milestone 99: il rango della carta (scarsa, media, forte, campione) e la sua indole
    # (aggressiva, guardinga, coriacea); contano solo con le regole a ranghi
    rango: str = ""
    indole: str = ""
    # milestone 100: le stelle della carta (1-10, dal rango e dal voto) e quante proprie carte
    # in campo vanno sacrificate per schierarla (solo con le regole a tributi)
    livello: int = 0
    tributi: int = 0
    # milestone 101: l'effetto della carta scarsa (nome e testo; vuoti se non ne ha) e, se si usa
    # scartandola dalla mano, su chi: una propria carta in campo o un nemico
    effetto: str = ""
    testo_effetto: str = ""
    effetto_mano: Literal["alleato", "nemico"] | None = None


class FormaView(Model):
    """Una forma di un campione: la scheda per la lobby e per il pulsante «Trasformati»."""

    id: str
    nome: str  # nome della forma (es. «Gear 4»)
    supplemento: int
    aumento: int  # Vita in più rispetto alla carta di partenza
    att: int
    dif: int
    vita: int
    attesa: int
    passiva: str
    testo_passiva: str
    attiva: str
    testo_attiva: str
    immagine_url: str | None = None  # ritratto della forma (milestone 68)
    livello: int = 0  # le stelle della forma (milestone 100)
    # la stessa forma con le regole nuove (base semplice): solo nella scelta prima della partita
    att_nuove: int | None = None
    dif_nuove: int | None = None
    vita_nuove: int | None = None
    testo_attiva_nuove: str | None = None
    testo_passiva_nuove: str | None = None  # solo se i numeri sono in un'altra scala


class CampioneView(Model):
    """Un campione del mazzo con le forme fra cui scegliere (la prima è quella proposta)."""

    id: str
    nome: str
    forme: list[FormaView]


class TrappolaView(Model):
    tipo: str
    nome: str
    testo: str
    costo: int
    usata: bool  # già piazzata in questa partita


class IstanzaView(Model):
    uid: int
    carta: CartaBasiView
    vita: int
    vita_max: int
    att: int  # Attacco adesso (con passive e aure)
    dif: int  # Difesa adesso
    entrata: int
    forma: FormaView | None = None  # solo per le proprie carte: la forma che può ancora prendere
    trasformata: bool = False
    # milestone 90: perché adesso non può prendere la forma (None = può), e se ha già usato la mossa
    forma_motivo: str | None = None
    mossa_usata: bool = False
    guardia: bool = False  # regole di prova «posizioni»: la carta è in difesa


class BaseView(Model):
    vita: int
    vita_max: int
    caduta: bool


class CorsiaView(Model):
    potere: str
    testo_potere: str
    favorito: str | None = None  # regole nuove: il ruolo che in questa pista ha +1 Attacco
    # milestone 93: la mia trappola coperta qui (il tipo) e se il rivale ne ha una (non quale)
    trappola_mia: str | None = None
    trappola_sua: bool = False
    basi: list[BaseView]  # [mia, sua]
    posti: list[list[IstanzaView | None]]  # [mia, sua][posto]


class StatoBasiView(Model):
    regole: str = "classiche"  # "classiche" o "nuove" (milestone 90)
    # milestone 98, regole di prova: carte in attacco o in difesa, scudo per turno. Sono le
    # nuove con questo in più: `regole` resta "nuove", così testi e pulsanti sono gli stessi
    posizioni: bool = False
    # milestone 100: i numeri sono a centinaia (quanto vale un punto delle regole del gioco) e
    # non c'è energia: una carta per turno, forti e campioni chiedono tributi
    scala: int = 1
    tributi: bool = False
    # milestone 101: le carte scarse hanno un effetto, e alcune si scartano dalla mano
    effetti: bool = False
    mossa_una: bool = False  # la mossa è gratis ma ogni carta la usa una volta
    risveglio: bool = False  # la forma si prende quando la carta ha perso metà Vita
    energia_prossima: int = 0  # quanta ne arriva al prossimo turno
    riserva: int | None = None  # quanta energia non spesa resta (None = tutta)
    trappole: list[TrappolaView] = Field(default_factory=list)  # le mie (vuoto: non si usano)
    turno: int
    turni_max: int
    assedio_dal: int
    energia: int
    energia_rivale: int
    ordini_max: int
    iniziativa: int  # chi usa per primo le abilità in questo turno (0 = chi guarda)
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
RITRATTI_FORME: frozenset[str] = frozenset(f[0] for v in FORME2.values() for f in v)


def immagine_di(cid: str) -> str | None:
    if cid in RITRATTI_FORME:
        return f"/forme/{cid}.webp"
    return (_tutte().get(cid) or (None, None))[1]


def _bersaglio(a: B.Abilita) -> BersaglioAttiva:
    if a.tipo in B.SU_NEMICO:
        return "nemico"
    if a.tipo in B.SU_NEMICO_OVUNQUE:
        return "nemico_ovunque"
    if a.tipo in B.SU_ALLEATO:
        return "alleato"
    return "posto" if a.tipo == "balzo" else "nessuno"


_PASSIVE_SUI_COLPI = {"perfora": "att", "spazza": "att", "vampiro": "att", "demolitore": "att",
                      "riflessi": "dif", "resiste": "dif", "spine": "dif"}  # fmt: skip


def vista_carta_basi(c: B.Carta2, regole: B.Regole | None = None) -> CartaBasiView:
    """`regole`: quelle con cui la carta è stata adattata (senza, quelle del gioco)."""
    cat = _tutte().get(c.id)
    k = regole.scala if regole else 1
    return CartaBasiView(
        id=c.id,
        nome=c.nome,
        anime=cat[0].anime if cat else "",
        ruolo=c.ruolo,
        costo=c.costo,
        att=c.att,
        dif=c.dif,
        vita=c.pv,
        passiva=c.passiva.nome,
        testo_passiva=B.testo_passiva(c.passiva, k),
        attiva=c.attiva.nome,
        testo_attiva=B.testo_attiva(c.attiva, k),
        costo_attiva=c.attiva.costo,
        bersaglio_attiva=_bersaglio(c.attiva),
        immagine_url=immagine_di(c.id),
        rating=cat[0].rating if cat else 0,
        forma=c.forma,
        segno_passiva=_PASSIVE_SUI_COLPI.get(c.passiva.tipo),  # type: ignore[arg-type]
        rango=c.rango,
        indole=c.indole,
        livello=livello_di(c.rango, c.voto, "--" in c.id) if c.rango else 0,
        tributi=B.tributi_di(c) if regole and regole.tributi else 0,
        effetto=c.dono.nome if c.dono.tipo != "-" else "",
        testo_effetto=B.testo_passiva(c.dono, k) if c.dono.tipo != "-" else "",
        effetto_mano=EFFETTI_DALLA_MANO.get(c.dono.tipo),  # type: ignore[arg-type]
    )


def vista_forma(
    f: B.Forma2,
    base: B.Carta2,
    anche_nuove: bool = False,
    regole: B.Regole | None = None,
    nuove_regole: B.Regole = B.NUOVE,
) -> FormaView:
    """`anche_nuove`: `f` e `base` sono com'è scritto; aggiunge i numeri che la forma ha con
    `nuove_regole` (quelle del gioco, o quelle di prova). `regole`: quelle con cui la forma è
    stata adattata (senza, quelle del gioco)."""
    c = f.carta
    k = regole.scala if regole else 1
    nuove: dict[str, Any] = {}
    if anche_nuove:
        R = nuove_regole
        n, b = B.adatta_forma(f, R, base).carta, B.adatta(base, R, campione=True)
        nuove = {
            "att_nuove": n.att,
            "dif_nuove": n.dif,
            "vita_nuove": max(n.pv, b.pv),
            "testo_attiva_nuove": B.testo_attiva(n.attiva, R.scala),
        }
        if R.scala > 1:
            nuove["testo_passiva_nuove"] = B.testo_passiva(n.passiva, R.scala)
    return FormaView(
        **nuove,
        id=c.id,
        nome=c.forma or c.nome,
        supplemento=f.supplemento,
        aumento=max(0, c.pv - base.pv),
        att=c.att,
        dif=c.dif,
        vita=max(c.pv, base.pv),  # la Vita non scende mai prendendo la forma
        attesa=f.attesa,
        passiva=c.passiva.nome,
        testo_passiva=B.testo_passiva(c.passiva, k),
        attiva=c.attiva.nome,
        testo_attiva=B.testo_attiva(c.attiva, k),
        immagine_url=immagine_di(c.id),
        livello=livello_di(base.rango, base.voto, True) if base.rango else 0,
    )


def _vista_istanza(s: B.Stato, i: B.Istanza | None, mia: bool) -> IstanzaView | None:
    if i is None:
        return None
    f = B.forma_di(s, i) if mia else None
    return IstanzaView(
        uid=i.uid,
        carta=vista_carta_basi(i.carta, s.regole),
        vita=i.vita,
        vita_max=i.vita_max,
        att=B.attacco(s, i),
        dif=B.difesa(s, i),
        entrata=i.entrata,
        forma=vista_forma(f, i.carta, regole=s.regole) if f else None,
        trasformata=i.base is not None,
        forma_motivo=B.motivo_forma(s, i) if f else None,
        mossa_usata=s.regole.mossa_una and i.mossa_usata,
        guardia=i.guardia,
    )


def forme_per(carte: list[B.Carta2], scelte: dict[str, str] | None = None) -> dict[str, B.Forma2]:
    """Le forme dei campioni presenti nel mazzo: quella scelta, altrimenti la prima."""
    out = {}
    for c in carte:
        if fs := forme2(c):
            scelta = (scelte or {}).get(c.id)
            out[c.id] = next((f for f in fs if f.carta.id == scelta), fs[0])
    return out


def forme_forti(carte: list[B.Carta2]) -> dict[str, B.Forma2]:
    """Regole nuove: ogni campione ha una sola forma, la sua trasformazione più forte (quella
    che con le regole classiche costa di più). Le forme inferiori lì non si usano."""
    return {c.id: max(fs, key=lambda f: f.supplemento) for c in carte if (fs := forme2(c))}


def carta_del_gioco(c: B.Carta2, regole: str = REGOLE_DEL_GIOCO) -> B.Carta2:
    """La carta come si gioca con queste regole, per le schermate fuori dalla partita: è un
    campione (costo e passiva da campione) se ha una forma da prendere."""
    return B.adatta(c, B.REGOLE[regole], campione=bool(forme2(c)))


def forme_a_caso(carte: list[B.Carta2], rng: random.Random) -> dict[str, B.Forma2]:
    return {c.id: rng.choice(fs) for c in carte if (fs := forme2(c))}


def campioni_di(carte: list[B.Carta2], regole: str = REGOLE_DEL_GIOCO) -> list[CampioneView]:
    """I campioni del mazzo con le loro forme, coi numeri che hanno con queste regole."""
    R = B.REGOLE[regole] if B.REGOLE[regole].base_semplice else B.NUOVE
    return [
        CampioneView(
            id=c.id,
            nome=c.nome,
            forme=[vista_forma(f, c, True, nuove_regole=R) for f in fs],
        )
        for c in carte
        if (fs := forme2(c))
    ]


def vista_basi(s: B.Stato, lato: int) -> StatoBasiView:
    """Lo stato dal punto di vista di `lato` (0 = chi guarda, 1 = il rivale)."""
    io, lui = s.lati[lato], s.lati[B.altro(lato)]
    corsie = []
    for c in range(B.CORSIE):
        basi = []
        for L in (io, lui):
            b = L.basi[c]
            basi.append(BaseView(vita=max(b.vita, 0), vita_max=b.massimo, caduta=b.caduta))
        posti = [
            [_vista_istanza(s, x, la == lato) for x in s.campo[c][la]]
            for la in (lato, B.altro(lato))
        ]
        p = s.poteri[c]
        corsie.append(CorsiaView(potere=p, testo_potere=B.testo_pista(p, s.regole),
                                 favorito=s.favoriti[c] if s.favoriti else None,
                                 trappola_mia=(tm := s.trappole[lato][c]) and tm[0],
                                 trappola_sua=s.trappole[B.altro(lato)][c] is not None,
                                 basi=basi, posti=posti))  # fmt: skip
    trappole = [
        TrappolaView(
            tipo=k,
            nome=t.nome,
            testo=B.testo_trappola(k, s.regole),
            costo=0 if s.regole.tributi else t.costo,
            usata=k in s.trappole_usate[lato],
        )  # fmt: skip
        for k, t in B.TRAPPOLE.items()
        if s.regole.trappole
    ]
    vinc = None if s.vincitore is None else (0 if s.vincitore == lato else 1)
    return StatoBasiView(
        regole="nuove" if s.regole.posizioni else s.regole.nome,
        posizioni=s.regole.posizioni,
        scala=s.regole.scala,
        tributi=s.regole.tributi,
        effetti=s.regole.effetti,
        mossa_una=s.regole.mossa_una,
        risveglio=s.regole.risveglio,
        energia_prossima=B.entrata_energia(s.turno + 1, s.regole),
        riserva=s.regole.riserva,
        trappole=trappole,
        turno=s.turno,
        turni_max=s.regole.turni_max,
        assedio_dal=s.regole.assedio_dal,
        energia=io.energia,
        energia_rivale=lui.energia,
        ordini_max=B.ordini_max(s.regole),
        iniziativa=0 if B.iniziativa(s) == lato else 1,
        mano=[vista_carta_basi(c, s.regole) for c in io.mano],
        mano_rivale=len(lui.mano),
        mazzo=[len(io.mazzo), len(lui.mazzo)],
        corsie=corsie,
        finita=s.finita,
        vincitore=vinc,
    )


_CON_LATO = ("schiera", "cade", "ritirata", "potere", "caduta_base", "base", "trasforma",
             "abilita", "abilita_persa", "ripara", "turno", "trappola",
             "scatta", "tributo", "scarto", "effetto")  # fmt: skip


def eventi_basi(
    eventi: list[dict[str, Any]],
    lato: int,
    carte: dict[str, B.Carta2] | None = None,
    regole: B.Regole | None = None,
) -> list[dict[str, Any]]:
    """Gli eventi visti da `lato`: lato 0 = chi guarda; le carte schierate con la loro scheda."""
    out = []
    for e in eventi:
        e = dict(e)
        if e["t"] == "trappola" and e["lato"] != lato:
            del e["tipo"]  # la trappola del rivale è coperta: si sa dov'è, non quale è
        if e["t"] in _CON_LATO and "lato" in e:
            e["lato"] = 0 if e["lato"] == lato else 1
        if e["t"] == "turno":
            e["iniziativa"] = 0 if e["iniziativa"] == lato else 1
        if e["t"] == "fine" and e["vincitore"] is not None:
            e["vincitore"] = 0 if e["vincitore"] == lato else 1
        if e["t"] in ("schiera", "trasforma", "cade", "scarto") and carte is not None:
            cid = e["forma"] if e["t"] == "trasforma" else e["carta"]
            if cid in carte:
                e["carta_view"] = vista_carta_basi(carte[cid], regole).model_dump()
        out.append(e)
    return out


def carte_note(s: B.Stato) -> dict[str, B.Carta2]:
    """Tutte le carte (e le forme) della partita, per id: servono a descrivere gli eventi."""
    out: dict[str, B.Carta2] = {}
    for lato in (0, 1):
        L = s.lati[lato]
        for c in [*L.mazzo, *L.mano, *_in_campo(s, lato)]:
            out[c.id] = c
        for f in s.forme[lato].values():
            out[f.carta.id] = f.carta
    return out


def _in_campo(s: B.Stato, lato: int) -> list[B.Carta2]:
    return [x for i in B.carte_in_campo(s, lato) for x in (i.carta, B.originale(i))]


# ---------- anteprima del turno (milestone 87) ----------
class ColpoPrevisto(Model):
    uid: int  # chi colpisce
    bersaglio: int | None  # la carta colpita; None = la base della pista
    corsia: int
    n: int


class AnteprimaView(Model):
    """Cosa succede in questo turno se il rivale non fa nulla: danni, cadute, colpi alle basi."""

    turno: int
    danni: dict[int, int]  # uid -> Vita persa (al netto delle cure)
    cadono: list[int]
    nuove: dict[int, list[int]]  # uid delle mie carte schierate -> [corsia, posto]
    colpi: list[ColpoPrevisto]
    basi: list[list[int]]  # danni alle basi: [corsia][mia, sua]
    basi_cadute: list[list[bool]]


def anteprima_basi(s: B.Stato, lato: int, piano: B.Piano) -> AnteprimaView:
    """Simula il turno con il piano di `lato` e il rivale fermo. Non usa niente di nascosto: la mano
    e le forme del rivale non entrano in un piano vuoto."""
    ev = B.anteprima(B.senza_trappole_rivali(s, lato), lato, piano)
    danni: dict[int, int] = {}
    cadono: list[int] = []
    nuove: dict[int, list[int]] = {}
    colpi: list[ColpoPrevisto] = []
    basi = [[0, 0] for _ in range(B.CORSIE)]
    cadute = [[s.lati[la].basi[c].caduta for la in (lato, B.altro(lato))] for c in range(B.CORSIE)]
    dove = {i.uid: i.corsia for i in B.carte_in_campo(s)}
    for e in ev:
        t = e["t"]
        if t == "schiera":
            dove[e["uid"]] = e["corsia"]
            if e["lato"] == lato:
                nuove[e["uid"]] = [e["corsia"], e["posto"]]
        elif t == "sposta":
            dove[e["uid"]] = e["a"]
        elif t == "danno":
            danni[e["uid"]] = danni.get(e["uid"], 0) + e["n"]
        elif t == "cura":
            danni[e["uid"]] = danni.get(e["uid"], 0) - e["n"]
        elif t in ("cade", "esegue") and e["uid"] not in cadono:
            cadono.append(e["uid"])
        elif t == "colpo":
            colpi.append(ColpoPrevisto(uid=e["uid"], bersaglio=e["bersaglio"],
                                       corsia=dove.get(e["uid"], 0), n=e["n"]))  # fmt: skip
        elif t == "base":
            basi[e["corsia"]][0 if e["lato"] == lato else 1] += e["n"]
        elif t == "caduta_base":
            cadute[e["corsia"]][0 if e["lato"] == lato else 1] = True
    return AnteprimaView(turno=s.turno, danni={k: v for k, v in danni.items() if v}, cadono=cadono,
                         nuove=nuove, colpi=colpi, basi=basi, basi_cadute=cadute)  # fmt: skip


# ---------- mazzi ----------
def carte_di(ids: list[str]) -> list[B.Carta2]:
    """Le carte del Duello a basi con questi id, ognuna col suo rango (dalla rarità), il voto e
    l'indole (dai segni del personaggio): servono alle regole a ranghi, le altre non li usano."""
    tutte = _tutte()
    personaggi = load_characters()
    out = []
    for i in ids:
        c = carta2_da_catalogo(
            i, tutte[i][0].nome, tutte[i][0].costo, tutte[i][0].mossa, tutte[i][0].passiva
        )  # fmt: skip
        if (p := personaggi.get(i)) is not None:
            c = replace(c, rango=rango_di(rarita(p.rating), bool(forme2(c))), voto=p.rating,
                        indole=indole_di(p.tags), grado=grado_di(p.tags))  # fmt: skip
            c = replace(c, effetto=effetto_di(i, c.rango, p.tags))
        out.append(c)
    return out


def mazzo_per_regole(ids: list[str], regole: str) -> list[str]:
    """Le carte con cui si gioca davvero questo mazzo. Con le regole a ranghi un mazzo pronto
    ancora com'era si gioca nella sua versione a ranghi (stessa serie, stessa ricetta di ranghi
    degli altri): altrimenti chi lo ha avuto in regalo partirebbe con meno carte forti."""
    if B.REGOLE[regole].ranghi:
        for k, (_, v) in MAZZI_PRONTI_BASI.items():
            if v == ids:
                return mazzo_pronto(k, True)
    return ids


def mazzo_pronto_di(ids: list[str]) -> str:
    """Il mazzo pronto che ha proprio queste carte (in una delle sue versioni), o ""."""
    return next(
        (k for k, (_, v) in MAZZI_PRONTI_BASI.items() if ids in (v, MAZZI_PRONTI_RANGHI.get(k))),
        "",
    )


def mazzi_pronti(regole: str = REGOLE_DEL_GIOCO) -> list[MazzoBasiView]:
    """I mazzi pronti, con le carte come si giocano con queste regole (quelle del gioco)."""
    out = []
    for k in ORDINE_MAZZI_BASI:
        carte = carte_di(mazzo_pronto(k, B.REGOLE[regole].ranghi))
        viste = [vista_carta_basi(carta_del_gioco(c, regole), B.REGOLE[regole]) for c in carte]
        out.append(MazzoBasiView(id=k, nome=MAZZI_PRONTI_BASI[k][0], carte=viste,
                                 campioni=campioni_di(carte, regole)))  # fmt: skip
    return out


# ---------- piani ----------
class SchieraIn(Model):
    carta: str
    corsia: int
    posto: int
    difesa: bool = False  # regole «posizioni»: la carta entra in difesa
    # regole a tributi: le proprie carte in campo sacrificate per schierarla (uid)
    tributi: list[int] = Field(default_factory=list, max_length=3)


class OrdineIn(Model):
    tipo: Literal["attacca", "difendi", "sposta", "ritirata", "abilita", "trasforma"]
    uid: int
    bersaglio: int | None = None
    corsia: int | None = None
    posto: int | None = None


class TrappolaIn(Model):
    tipo: str = Field(max_length=20)
    corsia: int


class ScartoIn(Model):
    carta: str
    bersaglio: int


class PianoIn(Model):
    schiera: list[SchieraIn] = Field(default_factory=list, max_length=7)
    # quanti ordini si possono dare lo dicono le regole della partita (`B.valida`)
    ordini: list[OrdineIn] = Field(default_factory=list, max_length=B.CORSIE * B.POSTI)
    trappole: list[TrappolaIn] = Field(default_factory=list, max_length=B.CORSIE)
    # regola «effetti»: la carta della mano scartata per il suo effetto (una per turno)
    scarti: list[ScartoIn] = Field(default_factory=list, max_length=1)


def piano_da(p: PianoIn) -> B.Piano:
    return B.Piano(
        tuple(B.Schiera(x.carta, x.corsia, x.posto, x.difesa, tuple(x.tributi)) for x in p.schiera),
        tuple(B.Ordine(o.tipo, o.uid, o.bersaglio, o.corsia, o.posto) for o in p.ordini),
        tuple(B.Trappola(t.tipo, t.corsia) for t in p.trappole),
        tuple(B.Scarto(x.carta, x.bersaglio) for x in p.scarti),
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
    codice: str = ""  # codice del registro (milestone 71)
    registro: dict[str, Any] = field(default_factory=dict)
    # milestone 80: partita della Classificata (info avversario e MMR) o di una corsa della Scala
    profile_id: str | None = None
    mazzo: list[str] = field(default_factory=list)
    ranked: dict[str, Any] | None = None
    ranked_esito: RankedEsito | None = None
    scala: str | None = None
    scala_esito: ScalaEsito | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)
    creata: float = field(default_factory=time.time)


PARTITE: dict[str, PartitaBasi] = {}
# Tetto di partite tenute in memoria (ognuna pesa qualche decina di KB e il server ne ha 512 MB):
# oltre, escono le più vecchie, prima quelle libere e finite, per ultime Classificata e Scala.
MAX_PARTITE = 2000


def _pulisci() -> None:
    limite = time.time() - RUN_TTL
    for k in [k for k, p in PARTITE.items() if p.creata < limite]:
        PARTITE.pop(k, None)
    troppe = len(PARTITE) - MAX_PARTITE + 1
    if troppe > 0:
        ordine = sorted(
            PARTITE.values(),
            key=lambda p: (bool(p.ranked or p.scala) and not p.stato.finita, p.creata),
        )
        for p in ordine[:troppe]:
            PARTITE.pop(p.id, None)


class StartBasiIn(Model):
    mazzo: str = "ciurma"  # id di un mazzo pronto, oppure "personale"
    indice: int = Field(default=0, ge=0, le=9)  # mazzo personale
    profile_id: str | None = None
    livello: str = "normale"
    seed: int | None = None
    forme: dict[str, str] = Field(default_factory=dict)  # campione -> forma scelta
    # le classiche e quelle di prova («posizioni», milestone 98): solo se si chiedono
    regole: Literal["classiche", "nuove", "posizioni"] = "nuove"


class BasiState(Model):
    id: str
    livello: str
    stato: StatoBasiView
    mazzo_cpu: str
    codice: str = ""  # codice del registro, per «Segnala un problema»


class TurnoBasiOut(Model):
    id: str
    eventi: list[dict[str, Any]]
    stato: StatoBasiView
    finita: bool
    vinto: bool | None
    ranked: RankedEsito | None = None  # Classificata: punti e lega dopo la partita
    scala: ScalaEsito | None = None  # Scala: esito del gradino e potenziamenti da scegliere


@router.get("/mazzi")
def get_mazzi(regole: str = REGOLE_DEL_GIOCO) -> list[MazzoBasiView]:
    if regole not in B.REGOLE:
        raise HTTPException(422, "regole sconosciute")
    return mazzi_pronti(regole)


@router.post("/start")
def start(body: StartBasiIn) -> BasiState:
    if body.livello not in LIVELLI_BASI:
        raise HTTPException(422, "livello non valido")
    seed = body.seed if body.seed is not None else secrets.randbelow(2**31)
    if body.mazzo == "personale":
        if not body.profile_id:
            raise HTTPException(422, "serve il profilo")
        from app.mazzi_basi_api import mazzo_basi_di

        _, mio = mazzo_basi_di(body.profile_id, body.indice, body.regole)
        # un mazzo pronto ancora com'era: la CPU ne sceglie un altro
        scelta = mazzo_pronto_di([c.id for c in mio])
    elif body.mazzo in MAZZI_PRONTI_BASI:
        mio = carte_di(mazzo_pronto(body.mazzo, B.REGOLE[body.regole].ranghi))
        scelta = body.mazzo
    else:
        raise HTTPException(422, "mazzo sconosciuto")
    rng = random.Random(f"basi:{seed}")
    cpu = rng.choice([k for k in ORDINE_MAZZI_BASI if k != scelta])
    suo = carte_di(mazzo_pronto(cpu, B.REGOLE[body.regole].ranghi))
    p = crea_partita(seed, mio, suo, body.forme, body.livello, [scelta, cpu], rng,
                     regole=body.regole)  # fmt: skip
    return stato_di(p, MAZZI_PRONTI_BASI[cpu][0])


def crea_partita(
    seed: int,
    mio: list[B.Carta2],
    suo: list[B.Carta2],
    forme_mie: dict[str, str],
    livello: str,
    nomi: list[str],
    rng: random.Random,
    regole: str = REGOLE_DEL_GIOCO,
    bonus: list[dict[str, tuple[int, int, int]]] | None = None,
    **campi: Any,
) -> PartitaBasi:
    """Una partita contro la CPU (anche di Classificata e Scala), con il suo registro.
    `regole`: quelle del gioco, oppure "classiche" (solo il Duello libero). `bonus`: per lato, i
    potenziamenti delle carte (la Scala); i mazzi si passano come sono scritti."""
    if B.REGOLE[regole].base_semplice:
        forme = [forme_forti(mio), forme_forti(suo)]
    else:
        forme = [forme_per(mio, forme_mie), forme_a_caso(suo, rng)]
    stato = B.nuovo(seed, mio, suo, forme=forme, regole=B.REGOLE[regole], bonus=bonus)
    _pulisci()
    extra: dict[str, Any] = {"livello": livello, "mazzi_nomi": nomi, "regole": regole,
                             "piste": B.REGOLE[regole].piste}  # fmt: skip
    if bonus and any(bonus):
        extra["bonus"] = [{k: list(v) for k, v in b.items()} for b in bonus]
    registro = REG.nuovo_registro("cpu", seed, [mio, suo], stato.poteri, forme, extra)
    p = PartitaBasi(secrets.token_urlsafe(9), stato, livello, rng,
                    basi_registro.nuovo_codice(), registro, **campi)  # fmt: skip
    basi_registro.salva(p.codice, registro)
    PARTITE[p.id] = p
    return p


def stato_di(p: PartitaBasi, rivale: str) -> BasiState:
    return BasiState(id=p.id, livello=p.livello, stato=vista_basi(p.stato, 0), mazzo_cpu=rivale,
                     codice=p.codice)  # fmt: skip


def _partita(pid: str) -> PartitaBasi:
    p = PARTITE.get(pid)
    if p is None or time.time() - p.creata > RUN_TTL:  # scaduta: non si gioca più
        raise HTTPException(404, "partita non trovata")
    return p


@router.get("/{pid}")
def get_partita(pid: str) -> BasiState:
    p = _partita(pid)
    return BasiState(id=p.id, livello=p.livello, stato=vista_basi(p.stato, 0), mazzo_cpu="",
                     codice=p.codice)  # fmt: skip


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
        carte = carte_note(s)
        try:
            ev = B.gioca_turno(s, mio, cpu)
        except B.MossaNonValida:  # piano della CPU non valido: gioca senza
            cpu = B.Piano()
            ev = B.gioca_turno(s, mio, cpu)
        if p.registro:
            REG.aggiungi_turno(p.registro, mio, cpu, s)
            basi_registro.salva(p.codice, p.registro)
        vinto = None if not s.finita or s.vincitore is None else s.vincitore == 0
        if s.finita:
            _chiudi(p, vinto)
        return TurnoBasiOut(id=p.id, eventi=eventi_basi(ev, 0, carte, s.regole),
                            stato=vista_basi(s, 0),
                            finita=s.finita, vinto=vinto, ranked=p.ranked_esito,
                            scala=p.scala_esito)  # fmt: skip


@router.post("/{pid}/anteprima")
def anteprima(pid: str, body: PianoIn) -> AnteprimaView:
    """Cosa succederebbe con questo piano se il rivale non facesse nulla. Non cambia la partita."""
    p = _partita(pid)
    with p.lock:
        if p.stato.finita:
            raise HTTPException(409, "la partita è finita")
        try:
            return anteprima_basi(p.stato, 0, piano_da(body))
        except B.MossaNonValida as e:
            raise HTTPException(422, str(e)) from e


def _chiudi(p: PartitaBasi, vinto: bool | None) -> None:
    """Fine partita: punti della Classificata o gradino della Scala (una volta sola)."""
    if p.ranked and p.profile_id and p.ranked_esito is None:
        from app.ranked import chiudi

        p.ranked_esito = chiudi(p.profile_id, vinto, p.mazzo, p.ranked)
    if p.scala and p.scala_esito is None:
        from app.scala_basi import chiudi as chiudi_scala

        try:
            p.scala_esito = chiudi_scala(p.scala, vinto, p.id)
        except HTTPException:  # corsa scaduta: la partita resta valida, senza esito
            p.scala = None


# ---------- registro e segnalazioni (milestone 71) ----------
class SegnalaIn(Model):
    codice: str = Field(min_length=4, max_length=8)
    nota: str = Field(default="", max_length=500)


@router.post("/segnala")
def segnala(body: SegnalaIn) -> dict[str, bool]:
    if not basi_registro.segnala(body.codice, body.nota.strip()):
        raise HTTPException(404, "registro non trovato")
    return {"ok": True}


@router.get("/registro/{codice}")
def registro(codice: str) -> dict[str, Any]:
    """Il registro di una partita SEGNALATA, per rigiocarla (scripts/rigioca_basi.py). Mostra seme,
    mazzi e forme di tutti e due: finché la partita si può ancora giocare non si legge, altrimenti
    chi la segnala a metà potrebbe calcolarsi a tavolino le mosse del rivale (milestone 88)."""
    r = basi_registro.leggi_segnalato(codice)
    if r is None:
        raise HTTPException(404, "registro non trovato o non segnalato")
    agg = r.updated_at if r.updated_at.tzinfo else r.updated_at.replace(tzinfo=UTC)
    if not r.finita and datetime.now(UTC) - agg < timedelta(seconds=RUN_TTL):
        raise HTTPException(409, "partita ancora in corso")
    return {"codice": r.codice, "nota": r.nota, "turni": r.turni, "dati": r.dati}
