"""API del Duello contro la CPU: draft di 8 carte e partite a sessione (in memoria, 2 ore)."""

import random
import secrets
import threading
import time
import zlib
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.data_loader import load_carte_duello, load_characters, load_forms, load_ruleset
from app.db.models import DuelloGiorno
from app.db.session import session_scope
from app.draft import build_deck, forms_by_base, hand
from app.duello import ai
from app.duello.carte import Carta, descr_mossa, descr_passiva
from app.duello.luoghi import LUOGHI
from app.duello.motore import (
    CORSIE,
    MossaNonValida,
    Stato,
    arena_da_scegliere,
    azioni_forma,
    corsie_vinte,
    costo_in,
    energia,
    gioca_turno,
    membro_attivo,
    nuovo,
    ponte_possibile,
    potenze_corsia,
    riserva,
    tecnica_possibile,
    totali,
)
from app.duello.prova import ARENA, FORME, RISVEGLIO, STAFFETTA, TECNICA, carta_evoluta, carta_prova
from app.engine.models import Character, Model
from app.profilo import Premio, assegna_premio_duello
from app.tempo import giorno_italia

router = APIRouter(prefix="/api/duello")

MAZZO = 8
RILANCI = 2
MANI = MAZZO + RILANCI
RUN_TTL = 2 * 3600


# ---------- carte e viste ----------
@lru_cache
def _tutte() -> dict[str, tuple[Carta, str | None]]:
    out: dict[str, tuple[Carta, str | None]] = {}
    carte = load_carte_duello()
    for c in [*load_characters().values(), *load_forms().values()]:
        out[c.id] = (carte[c.id], c.immagine_url)
    return out


def _pool() -> list[Carta]:
    return [c for c, _ in _tutte().values()]


@lru_cache
def _legami() -> tuple[frozenset[frozenset[str]], frozenset[frozenset[str]]]:
    r = load_ruleset()
    return (
        frozenset(frozenset({d.a, d.b}) for d in r.duos),
        frozenset(frozenset({d.a, d.b}) for d in r.rivalita),
    )


class CartaView(Model):
    id: str
    nome: str
    anime: str
    arch: str
    potenza: int
    costo: int
    mossa: str
    passiva: str
    testo_mossa: str
    testo_passiva: str
    forma: str | None
    rating: int
    immagine_url: str | None
    dal_turno: int | None = None  # Duello sperimentale: forma giocabile dalla mano da questo turno
    costi: list[int] | None = None  # carte in mano: energia per corsia (Gravità, amico in campo)


class LuogoView(Model):
    id: str
    nome: str
    regola: str
    favorisce: list[str]


class IstanzaView(Model):
    uid: int
    carta: CartaView
    lato: int
    corsia: int
    potenza: int
    mod: int


class SegnaleView(Model):
    """Duello sperimentale: un segnale pubblico (lo vedono entrambi i giocatori)."""

    tipo: str  # trappola | portale | temporale | pozione
    lato: int  # 0 = tuo, 1 = dell'avversario
    corsia: int
    verso: int | None
    da: int
    scade: int
    fonte: int


class PreavvisoView(Model):
    """Duello sperimentale: una forma annunciata, es. Gear 5 (pubblico)."""

    lato: int
    uid: int
    turno: int
    scambio: list[int] | None
    forma: str = ""  # id della forma annunciata
    nome_forma: str = ""  # es. «Gear 5»


class AzioneFormaView(Model):
    """Duello sperimentale: un'azione di forma che puoi fare in questo turno."""

    uid: int
    forma: str  # azione della scheda: gear4, gear5, super_saiyan, ...
    costo: int
    nome: str = ""  # nome della forma, es. «Super Saiyan»
    potenza: int = 0  # potenza della forma raggiunta
    effetto: str = "-"  # salto | scambio | colpo | orgoglio | condivisione | energia | -
    preavviso: bool = False  # si annuncia e si completa il turno dopo
    corsie: list[int] = []  # salto: dove può stare dopo la trasformazione
    bersagli: list[int] = []  # scambio: carte che si possono scambiare


class TecnicaView(Model):
    """Upgrade A: una tecnica preparata. Il rivale vede dove e quando, non se è vera."""

    lato: int  # 0 = tua, 1 = del rivale
    corsia: int
    turno: int  # quando scatta (a fine turno)
    vera: bool | None = None  # solo per chi l'ha preparata


class TecnicaPossibileView(Model):
    corsie: list[int]  # dove puoi prepararla ora
    costo: int
    danno: int
    restanti: int  # quante altre ne puoi preparare in questa partita


class ArenaView(Model):
    """Upgrade C: chi sceglie la forma dell'arena centrale e cosa puoi fare ora."""

    turno_scelta: int  # a fine di questo turno chi tiene il centro sceglie
    sceglie: int | None = None  # 0 = tu, 1 = il rivale (nel turno della scelta)
    da_scegliere: bool = False  # tocca a te, ora
    ponte: list[int] = []  # le tue carte che possono attraversare il ponte
    costo_ponte: int
    energia_porto: int


class StaffettaView(Model):
    """Upgrade E: la squadra di chi guarda. Membri: 0 = chi gioca i turni dispari, 1 i pari."""

    membro: int  # chi guarda
    attivo: int  # chi della squadra gioca questo turno
    tocca_a_te: bool
    carte_compagno: int  # quante carte ha in mano il compagno
    costo_passaggio: int
    nomi: list[list[str]] = []  # [[tua squadra], [squadra rivale]], dalla stanza
    svolte: list[list[int]]  # corsie girate: [[tua squadra per membro], [rivale per membro]]


class RisveglioView(Model):
    """Upgrade B: il contatore pubblico di entrambi (0 = tuo, 1 = del rivale)."""

    soglia: int
    punti: list[int]


class StatoView(Model):
    turno: int
    turni: int
    energia: int  # del giocatore in questo turno
    energia_cpu: int
    mano: list[CartaView]
    mano_cpu: int
    mazzo: int
    mazzo_cpu: int
    luoghi: list[LuogoView]
    corsie: list[list[list[IstanzaView]]]  # [corsia][lato] (lato 0 = giocatore, 1 = CPU)
    totali: list[list[int]]
    corsie_vinte: list[int]
    finita: bool
    vincitore: int | None
    prova: bool = False
    riserva: int = 0  # energia già impegnata per Gear 5 in questo turno
    segnali: list[SegnaleView] = []
    preavvisi: list[PreavvisoView] = []
    azioni: list[AzioneFormaView] = []
    tecniche: list[TecnicaView] = []  # upgrade A: tecniche preparate in attesa
    tecnica: TecnicaPossibileView | None = None  # upgrade A: se e dove puoi prepararne una
    risveglio: RisveglioView | None = None  # upgrade B: contatore pubblico (se attivo)
    arena: ArenaView | None = None  # upgrade C: arene trasformabili (se attive)
    staffetta: StaffettaView | None = None  # upgrade E: staffetta due contro due


def vista_carta(c: Carta) -> CartaView:
    return CartaView(
        id=c.id,
        nome=c.nome,
        anime=c.anime,
        arch=c.arch,
        potenza=c.potenza,
        costo=c.costo,
        mossa=c.mossa,
        passiva=c.passiva,
        testo_mossa=descr_mossa(c.mossa, c.magnitudo),
        testo_passiva=descr_passiva(c.passiva, c.magnitudo),
        forma=c.forma,
        rating=c.rating,
        immagine_url=(_tutte().get(c.id) or (None, None))[1],
        dal_turno=FORME[c.id].dal_turno if c.mossa == "diretta" and c.id in FORME else None,
    )


def _flip(lato: int, x: int) -> int:
    """Indice dal punto di vista di `lato`: 0 = chi guarda, 1 = l'avversario."""
    return x if lato == 0 else 1 - x


def vista_stato(
    stato: Stato, lato: int = 0, membro: int | None = None, nomi: list[list[str]] | None = None
) -> StatoView:
    """La plancia vista da `lato` (0 = chi guarda sempre a sinistra). Mano e mazzo: solo i suoi.

    Nella staffetta `membro` dice chi della squadra guarda: chi aspetta vede la sua mano e
    nessuna azione possibile."""
    attivo = membro_attivo(stato)
    aspetta = stato.staffetta and membro is not None and membro != attivo
    L = stato.lati[lato]
    mia_mano = (L.compagno or []) if aspetta else L.mano
    altro = 1 - lato
    corsie: list[list[list[IstanzaView]]] = []
    for c in range(CORSIE):
        eff, _ = potenze_corsia(stato, c)
        corsie.append(
            [
                [
                    IstanzaView(
                        uid=i.uid,
                        carta=vista_carta(i.carta),
                        lato=_flip(lato, i.lato),
                        corsia=i.corsia,
                        potenza=eff[i.uid],
                        mod=i.mod,
                    )
                    for i in stato.corsie[c][l]
                ]
                for l in (lato, altro)  # noqa: E741
            ]
        )
    v = corsie_vinte(stato)
    return StatoView(
        turno=stato.turno,
        turni=6,
        energia=energia(stato, lato),
        energia_cpu=energia(stato, altro),
        mano=[
            vista_carta(c).model_copy(
                update={"costi": [costo_in(stato, c, k, lato) for k in range(CORSIE)]}
            )
            for c in mia_mano
        ],
        mano_cpu=len(stato.lati[altro].mano),
        mazzo=len(stato.lati[lato].mazzo),
        mazzo_cpu=len(stato.lati[altro].mazzo),
        luoghi=[
            LuogoView(
                id=LUOGHI[i].id,
                nome=LUOGHI[i].nome,
                regola=LUOGHI[i].regola,
                favorisce=sorted(LUOGHI[i].favorisce),
            )
            for i in stato.luoghi
        ],
        corsie=corsie,
        totali=[[t[lato], t[altro]] for t in totali(stato)],
        corsie_vinte=[v[lato], v[altro]],
        finita=stato.finita,
        vincitore=None if stato.vincitore is None else _flip(lato, stato.vincitore),
        prova=stato.prova,
        riserva=riserva(stato, lato),
        segnali=[
            SegnaleView(
                tipo=s.tipo,
                lato=_flip(lato, s.lato),
                corsia=s.corsia,
                verso=s.verso,
                da=s.da,
                scade=s.scade,
                fonte=s.fonte,
            )
            for s in stato.segnali
        ],
        preavvisi=[
            PreavvisoView(
                lato=_flip(lato, p.lato),
                uid=p.uid,
                turno=p.turno,
                scambio=list(p.scambio) if p.scambio else None,
                forma=p.forma,
                nome_forma=_tutte()[p.forma][0].forma or "" if p.forma in _tutte() else "",
            )
            for p in stato.preavvisi
        ],
        azioni=[] if aspetta else [AzioneFormaView(**a) for a in azioni_forma(stato, lato)],
        risveglio=(
            RisveglioView(
                soglia=RISVEGLIO.soglia,
                punti=[stato.risveglio_punti[lato], stato.risveglio_punti[1 - lato]],
            )
            if stato.risveglio
            else None
        ),
        tecniche=[
            TecnicaView(
                lato=0 if d.lato == lato else 1,
                corsia=d.corsia,
                turno=d.turno,
                vera=d.vera if d.lato == lato or lato in stato.svela else None,
            )
            for d in stato.dichiarazioni
        ],
        arena=(
            ArenaView(
                turno_scelta=ARENA.turno_scelta,
                sceglie=(
                    None
                    if stato.arena_di is None or stato.turno != ARENA.turno_scelta + 1
                    else (0 if stato.arena_di == lato else 1)
                ),
                da_scegliere=arena_da_scegliere(stato, lato),
                ponte=ponte_possibile(stato, lato),
                costo_ponte=ARENA.costo_ponte,
                energia_porto=ARENA.energia_porto,
            )
            if stato.arene
            else None
        ),
        staffetta=(
            StaffettaView(
                membro=attivo if membro is None else membro,
                attivo=attivo,
                tocca_a_te=not aspetta,
                carte_compagno=len(L.mano if aspetta else (L.compagno or [])),
                costo_passaggio=STAFFETTA.costo_passaggio,
                nomi=nomi or [],
                svolte=[list(stato.svolte[lato]), list(stato.svolte[1 - lato])],
            )
            if stato.staffetta
            else None
        ),
        tecnica=None
        if aspetta
        else (
            TecnicaPossibileView(
                corsie=corsie_t,
                costo=TECNICA.preparazione,
                danno=TECNICA.danno,
                restanti=TECNICA.massimo - stato.tecniche_usate[lato],
            )
            if (corsie_t := tecnica_possibile(stato, lato))
            else None
        ),
    )


def eventi_per_lato(
    eventi: list[dict[str, Any]], lato: int, prova: bool = False
) -> list[dict[str, Any]]:
    """Gli eventi del turno dal punto di vista di `lato`, con i dati delle carte svelate."""
    out: list[dict[str, Any]] = []
    for e in eventi:
        e = dict(e)
        if e.get("lato") is not None:  # arena_pronta senza chi tiene il centro: None
            e["lato"] = _flip(lato, e["lato"])
        if "primo" in e:
            e["primo"] = _flip(lato, e["primo"])
        if e.get("t") in ("rivela", "forma"):
            c = _tutte()[e["carta"]][0]
            if prova:  # la forma raggiunta sul campo ha la scheda evoluta, non quella diretta
                c = carta_evoluta(c) if e["t"] == "forma" else carta_prova(c)
            e["carta_view"] = vista_carta(c).model_dump()
        if prova and isinstance(e.get("forma"), str) and e["forma"] in FORME:
            e["nome_forma"] = _tutte()[e["forma"]][0].forma or ""
        if e.get("t") == "punteggi":
            e["corsie"] = [[t[lato], t[1 - lato]] for t in e["corsie"]]
        if e.get("t") == "fine":
            if e["vincitore"] is not None:
                e["vincitore"] = _flip(lato, e["vincitore"])
            e["corsie_vinte"] = [e["corsie_vinte"][lato], e["corsie_vinte"][1 - lato]]
            e["corsie"] = [[t[lato], t[1 - lato]] for t in e["corsie"]]
        out.append(e)
    return out


# ---------- draft ----------
class DraftDuello(Model):
    seed: int
    mazzo: int
    rilanci: int
    mani: list[list[CartaView]]


class PickIn(Model):
    id: str
    hand: int = Field(ge=0)


def _deck_ch(seed: int) -> list[Character]:
    chars = list(load_characters().values())
    return build_deck(seed, chars, forms_by_base(load_forms()))


def _deck(seed: int) -> list[Carta]:
    return [_tutte()[c.id][0] for c in _deck_ch(seed)]


def _mano(seed: int, h: int) -> list[Carta]:
    return [_tutte()[c.id][0] for c in hand(_deck_ch(seed), h)]


@router.get("/draft")
def draft(seed: int | None = None) -> DraftDuello:
    seed = seed if seed is not None else random.randint(1, 2**31 - 1)
    return DraftDuello(
        seed=seed,
        mazzo=MAZZO,
        rilanci=RILANCI,
        mani=[[vista_carta(c) for c in _mano(seed, h)] for h in range(MANI)],
    )


def _valida_draft(seed: int, picks: list[PickIn]) -> list[Carta]:
    if len(picks) != MAZZO:
        raise HTTPException(422, f"servono {MAZZO} carte")
    out: list[Carta] = []
    prev = -1
    for pk in picks:
        if pk.hand <= prev or pk.hand >= MANI:
            raise HTTPException(422, "mano non valida")
        card = next((c for c in _mano(seed, pk.hand) if c.id == pk.id), None)
        if card is None:
            raise HTTPException(422, f"{pk.id} non è nella mano {pk.hand}")
        out.append(card)
        prev = pk.hand
    if prev - (MAZZO - 1) > RILANCI:
        raise HTTPException(422, f"troppi rilanci (massimo {RILANCI})")
    return out


def mazzo_bilanciato(seed: int, escludi: frozenset[str] = frozenset()) -> list[Carta]:
    """8 carte con una buona curva di costi (per la CPU e per il rompicapo del giorno)."""
    deck = [c for c in _deck(seed)[:60] if c.id not in escludi][:40]
    obiettivo = {1: 1, 2: 2, 3: 2, 4: 2, 5: 1}
    scelte: list[Carta] = []
    for costo, n in obiettivo.items():
        candidate = sorted(
            (c for c in deck if c.costo == costo and c not in scelte),
            key=lambda c: (-c.potenza, c.id),
        )
        scelte += candidate[:n]
    for c in sorted(deck, key=lambda c: (-c.potenza, c.id)):
        if len(scelte) >= MAZZO:
            break
        if c not in scelte:
            scelte.append(c)
    return scelte[:MAZZO]


def mazzo_cpu(seed: int, escludi: frozenset[str] = frozenset()) -> list[Carta]:
    return mazzo_bilanciato(seed + 1, escludi)


# ---------- partite ----------
@dataclass
class Partita:
    id: str
    stato: Stato
    livello: str
    rng: random.Random
    mazzo: list[Carta]
    profile_id: str | None
    premio: Premio | None = None
    personale: bool = False  # mazzo dell'album o ranked: non vale per l'ELO contro la CPU
    ranked: dict | None = None  # type: ignore[type-arg]  # partita classificata: info avversario
    ranked_esito: Any = None
    scala: str | None = None  # id della corsa della Scala (roguelike)
    scala_esito: Any = None
    giocate: int = 0  # carte giocate dal giocatore: senza, nessun premio
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    giorno: str | None = None  # rompicapo del giorno: giorno e nome del giocatore
    nome: str | None = None
    creata: float = field(default_factory=time.time)


PARTITE: dict[str, Partita] = {}


def _pulisci() -> None:
    t = time.time()
    for k in [k for k, p in PARTITE.items() if t - p.creata > RUN_TTL]:
        PARTITE.pop(k, None)


class StartIn(Model):
    seed: int
    picks: list[PickIn] = Field(min_length=MAZZO, max_length=MAZZO)
    livello: str = "normale"
    profile_id: str | None = None
    rivincita: bool = False  # stessa partita di prima: non cambia l'ELO (niente ripetizioni)


class StartPersonaleIn(Model):
    profile_id: str
    mazzo: int = Field(ge=0, le=9)
    livello: str = "normale"


class MossaIn(Model):
    carta: str  # id della carta; nel Duello sperimentale anche «!gear4» / «!gear5»
    corsia: int
    # Duello sperimentale: corsia del segnale (trappola, portale, temporale) oppure, per le
    # forme, l'uid di Luffy seguito dagli uid delle due carte da scambiare (Gear 5)
    opzione: list[int] = Field(default_factory=list, max_length=3)

    def chiave(self) -> str:
        return "|".join([self.carta, *map(str, self.opzione)])


class TurnoIn(Model):
    mosse: list[MossaIn] = Field(default_factory=list, max_length=12)


class DuelloState(Model):
    id: str
    livello: str
    stato: StatoView


class TurnoOut(Model):
    id: str
    eventi: list[dict[str, Any]]
    stato: StatoView
    mosse_cpu: list[MossaIn]
    finita: bool
    vinto: bool | None
    premio: Premio | None = None
    ranked: Any = None  # esito classificato (RankedEsito) se è una partita ranked
    scala: Any = None  # esito del gradino (ScalaEsito) se è una corsa della Scala


@router.post("/start")
def start(body: StartIn) -> DuelloState:
    _pulisci()
    if body.livello not in ai.LIVELLI:
        raise HTTPException(422, "livello non valido")
    mazzo = _valida_draft(body.seed, body.picks)
    leg, riv = _legami()
    stato = nuovo(body.seed, mazzo, mazzo_cpu(body.seed), leg, riv)
    p = Partita(
        id=secrets.token_urlsafe(9),
        stato=stato,
        livello=body.livello,
        rng=random.Random(f"cpu:{body.seed}"),
        mazzo=mazzo,
        profile_id=body.profile_id,
        personale=body.rivincita,
    )
    PARTITE[p.id] = p
    return DuelloState(id=p.id, livello=p.livello, stato=vista_stato(stato))


@router.post("/start-personale")
def start_personale(body: StartPersonaleIn) -> DuelloState:
    """Partita con un proprio mazzo dell'album: niente ELO (il ranked è sempre a draft)."""
    from app.album import mazzo_di_profilo

    _pulisci()
    if body.livello not in ai.LIVELLI:
        raise HTTPException(422, "livello non valido")
    mazzo = mazzo_di_profilo(body.profile_id, body.mazzo)
    seed = random.randint(1, 2**31 - 1)
    leg, riv = _legami()
    stato = nuovo(seed, mazzo, mazzo_cpu(seed), leg, riv)
    p = Partita(
        id=secrets.token_urlsafe(9),
        stato=stato,
        livello=body.livello,
        rng=random.Random(f"cpu:{seed}"),
        mazzo=mazzo,
        profile_id=body.profile_id,
        personale=True,
    )
    PARTITE[p.id] = p
    return DuelloState(id=p.id, livello=p.livello, stato=vista_stato(stato))


@router.get("/{partita_id}")
def leggi(partita_id: str) -> DuelloState:
    p = PARTITE.get(partita_id)
    if p is None:
        raise HTTPException(404, "partita non trovata o scaduta")
    return DuelloState(id=p.id, livello=p.livello, stato=vista_stato(p.stato))


def _eventi_con_carte(stato: Stato, eventi: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggiunge ai 'rivela' i dati della carta: la vista li usa per l'animazione."""
    out = []
    for e in eventi:
        e = dict(e)
        if e.get("t") == "rivela":
            c = _tutte()[e["carta"]][0]
            e["carta_view"] = vista_carta(c).model_dump()
        out.append(e)
    return out


@router.post("/{partita_id}/turno")
def turno(partita_id: str, body: TurnoIn) -> TurnoOut:
    p = PARTITE.get(partita_id)
    if p is None:
        raise HTTPException(404, "partita non trovata o scaduta")
    with p.lock:  # due richieste insieme sulla stessa partita non devono sovrapporsi
        return _turno(p, body)


def _turno(p: Partita, body: TurnoIn) -> TurnoOut:
    s = p.stato
    if s.finita:
        raise HTTPException(409, "la partita è finita")
    mie = [(m.carta, m.corsia) for m in body.mosse]
    cpu = ai.scegli(s, 1, p.livello, p.rng, _pool())
    try:
        eventi = gioca_turno(s, mie, cpu)
    except MossaNonValida as e:
        raise HTTPException(422, str(e)) from e
    p.giocate += len(mie)
    vinto: bool | None = None
    if s.finita:
        vinto = None if s.vincitore is None else s.vincitore == 0
        if p.premio is None:
            if p.giocate > 0:
                p.premio = assegna_premio_duello(
                    p.profile_id,
                    vinto,
                    p.livello,
                    [c.id for c in p.mazzo],
                    conta_elo=not p.personale,
                )
            if p.giorno and p.nome:
                _registra_giorno(p, s)
            if p.scala and p.scala_esito is None:
                from app.scala_duelli import chiudi as chiudi_scala

                try:
                    p.scala_esito = chiudi_scala(p.scala, vinto)
                except HTTPException:  # corsa scaduta: il duello si chiude comunque
                    p.scala = None
            if p.ranked and p.profile_id and p.ranked_esito is None:
                from app.ranked import chiudi

                p.ranked_esito = chiudi(p.profile_id, vinto, p.mazzo, p.ranked)
    return TurnoOut(
        id=p.id,
        eventi=_eventi_con_carte(s, eventi),
        stato=vista_stato(s),
        mosse_cpu=[MossaIn(carta=c, corsia=k) for c, k in cpu],
        finita=s.finita,
        vinto=vinto,
        premio=p.premio,
        ranked=p.ranked_esito,
        scala=p.scala_esito,
    )


# ---------- rompicapo del giorno ----------
GIORNO_LIVELLO = "normale"
TOP = 20


def oggi() -> str:
    return giorno_italia()


def seed_giorno(day: str) -> int:
    return zlib.crc32(f"duello:{day}".encode()) & 0x7FFFFFFF


class GiornoRiga(Model):
    nome: str
    stelle: int
    punteggio: int


class GiornoInfo(Model):
    day: str
    mazzo: list[CartaView]
    mazzo_cpu: list[CartaView]
    classifica: list[GiornoRiga]


class GiornoStart(Model):
    name: str = Field(min_length=1, max_length=24)
    profile_id: str | None = None


class GiornoEsito(Model):
    stelle: int
    punteggio: int
    posizione: int
    classifica: list[GiornoRiga]


def classifica(day: str) -> list[GiornoRiga]:
    with session_scope() as s:
        rows = s.scalars(
            select(DuelloGiorno)
            .where(DuelloGiorno.day == day)
            .order_by(DuelloGiorno.stelle.desc(), DuelloGiorno.punteggio.desc(), DuelloGiorno.id)
        ).all()
        return [GiornoRiga(nome=r.name, stelle=r.stelle, punteggio=r.punteggio) for r in rows]


def stelle_e_punteggio(stato: Stato) -> tuple[int, int]:
    """0 = sconfitta, 1 = pareggio, 2 = vittoria, 3 = vittoria con tutte e 3 le corsie."""
    tot = totali(stato)
    margine = sum(t[0] - t[1] for t in tot)
    if stato.vincitore is None:
        return 1, margine
    if stato.vincitore != 0:
        return 0, margine
    return (3 if corsie_vinte(stato)[0] == 3 else 2), margine


def _registra_giorno(p: Partita, stato: Stato) -> None:
    assert p.giorno and p.nome
    stelle, margine = stelle_e_punteggio(stato)
    try:
        with session_scope() as s:
            s.add(
                DuelloGiorno(
                    day=p.giorno,
                    name=p.nome,
                    name_key=p.nome.lower(),
                    stelle=stelle,
                    punteggio=margine,
                )
            )
    except IntegrityError:
        pass


def _mazzo_cpu_giorno(seed: int) -> list[Carta]:
    return mazzo_cpu(seed, frozenset(c.id for c in mazzo_bilanciato(seed)))


@router.get("/giorno/info")
def giorno_info() -> GiornoInfo:
    day = oggi()
    seed = seed_giorno(day)
    return GiornoInfo(
        day=day,
        mazzo=[vista_carta(c) for c in mazzo_bilanciato(seed)],
        mazzo_cpu=[vista_carta(c) for c in _mazzo_cpu_giorno(seed)],
        classifica=classifica(day)[:TOP],
    )


@router.post("/giorno/start")
def giorno_start(body: GiornoStart) -> DuelloState:
    _pulisci()
    day = oggi()
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "serve un nome")
    with session_scope() as s:
        if s.scalar(
            select(DuelloGiorno).where(
                DuelloGiorno.day == day, DuelloGiorno.name_key == name.lower()
            )
        ):
            raise HTTPException(409, "hai già giocato il rompicapo di oggi con questo nome")
    seed = seed_giorno(day)
    leg, riv = _legami()
    mio = mazzo_bilanciato(seed)
    stato = nuovo(seed, mio, _mazzo_cpu_giorno(seed), leg, riv)
    p = Partita(
        id=secrets.token_urlsafe(9),
        stato=stato,
        livello=GIORNO_LIVELLO,
        rng=random.Random(f"cpu:{seed}"),
        mazzo=mio,
        profile_id=body.profile_id,
        giorno=day,
        nome=name,
    )
    PARTITE[p.id] = p
    return DuelloState(id=p.id, livello=p.livello, stato=vista_stato(stato))


@router.get("/giorno/{partita_id}/esito")
def giorno_esito(partita_id: str) -> GiornoEsito:
    p = PARTITE.get(partita_id)
    if p is None or not p.giorno or not p.nome:
        raise HTTPException(404, "partita non trovata")
    if not p.stato.finita:
        raise HTTPException(409, "la partita non è finita")
    stelle, margine = stelle_e_punteggio(p.stato)
    board = classifica(p.giorno)
    pos = next((i for i, r in enumerate(board, 1) if r.nome.lower() == p.nome.lower()), 0)
    return GiornoEsito(stelle=stelle, punteggio=margine, posizione=pos, classifica=board[:TOP])
