"""Duello a basi 2 (proposta milestone 70, prototipo da misurare). Funzioni pure e deterministiche.

Stesso campo del Duello a basi (3 corsie, 3 posti per lato, una base per corsia, poteri di corsia),
regole del combattimento rifatte perché si capiscano a colpo d'occhio:

- Ogni carta ha Attacco, Difesa e Vita. Il colpo fa Attacco meno Difesa (almeno 1) e i danni
  restano; a 0 la carta cade e torna in fondo al mazzo. Le cure non superano la Vita piena.
- Alla base il colpo fa tutto l'Attacco (le basi non hanno difesa).
- Ogni carta ha una passiva (sempre attiva) e un'attiva (un ordine «abilità» che costa energia).
  Le abilità non guardano la Difesa: «4 danni» sono 4 danni.
- Il turno si scopre per fasi, sempre nello stesso ordine: trasformazioni, movimenti, entrate,
  abilità (prima chi ha l'iniziativa, che passa di mano a ogni turno), colpi (tutti insieme),
  fine turno.
- Ordini (al massimo due, uno per carta, solo a carte già in campo): attacca, difendi, sposta,
  ritirata, abilità, trasforma.
- Energia (milestone 83): 3 al primo turno, poi +2 a turno; quella non spesa resta tutta. Rimonta,
  assedio e poteri di corsia come nel Duello a basi.

Tutti i numeri sono valori di prova, da misurare con `scripts/misura_basi2.py`.

Milestone 90: le regole che cambiano fra «classiche» e «nuove» stanno in `Regole` (dentro lo
stato). Le nuove, di prova: energia a crescendo con poca riserva, 9 turni, carte più fragili, mossa
gratis una volta per carta, pista conquistata, risveglio al posto della trasformazione comprata.
"""

import random
from dataclasses import dataclass, field, replace
from typing import Any

from app.duello.ranghi_basi import (
    EFFETTI_DALLA_MANO,
    EFFETTO_NUMERO,
    NOME_EFFETTO,
    con_indole,
    costo_di,
    numeri_larghi,
)
from app.duello.ruoli_basi import CINQUE, ruolo_di

CORSIE = 3
POSTI = 3
MAZZO = 14
MANO_INIZIALE = 4
MANO_MAX = 7
VITA_BASE = 14
ENERGIA_INIZIALE = 3
ENERGIA_PER_TURNO = 2
RIMONTA_ENERGIA = 2
ORDINI_PER_TURNO = 2
ASSEDIO_DAL = 10
TURNI_MAX = 12
TORRE = 2

ORDINI = ("attacca", "difendi", "sposta", "ritirata", "abilita", "trasforma")
POTERI: dict[str, str] = {
    "vulcano": "Chi colpisce questa base perde 1 Vita.",
    "tempio": "+1 energia a ogni turno.",
    "torre": f"Fine turno: {TORRE} danni alla carta nemica con più Vita della pista.",
    "sorgente": "Fine turno: +1 Vita a ogni tua carta della pista.",
    "fortezza": f"La base ha {VITA_BASE + 6} di vita invece di {VITA_BASE}.",
    "accademia": "Fine turno: se hai meno di 3 carte in mano, peschi una carta.",
    "dojo": "Le tue carte schierate in questa pista entrano con +2 Vita.",
    "santuario": f"Quando cade, la rimonta dà +{RIMONTA_ENERGIA * 2} energia invece di "
    f"+{RIMONTA_ENERGIA}.",
}
NESSUN_POTERE = "-"

# Milestone 92, regole nuove: le piste come nel primo Duello. Una regola per pista, uguale per
# i due lati e valida per tutta la partita (non dipende dalla base), più un ruolo favorito tirato
# a sorte. Sostituiscono i poteri delle basi qui sopra.
LUNA = 1
FAVORITO = 1
PALESTRA = 2
PISTE: dict[str, str] = {
    "torneo": "La prima carta che schieri qui ti dà +1 energia al turno dopo.",
    "lava": "Fine turno: ogni carta qui perde 1 Vita (mai sotto 1).",
    "luna": f"La tua carta con più Attacco qui ha +{LUNA} Attacco.",
    "fonte": "Fine turno: ogni carta qui recupera 1 Vita.",
    "palestra": f"Chi entra qui ha +{PALESTRA} Vita.",
}

# attive con un bersaglio: nemico della corsia, nemico ovunque, alleato della corsia
SU_NEMICO = ("colpo", "stordisci", "assorbi", "esegui")
SU_NEMICO_OVUNQUE = ("cecchino",)
SU_ALLEATO = ("cura", "scudo", "ripristina")


class MossaNonValida(ValueError):
    pass


@dataclass(frozen=True)
class Regole:
    """Le regole che una partita può cambiare (milestone 90). I valori predefiniti sono le regole
    classiche; `NUOVE` sono quelle di prova."""

    nome: str = "classiche"
    # energia: a crescendo arriva turno + 1 (2, 3, 4… fino a ENERGIA_TETTO) invece di 3 e poi +2
    crescendo: bool = False
    # quanta energia non spesa resta al turno dopo (None = tutta)
    riserva: int | None = None
    turni_max: int = TURNI_MAX
    assedio_dal: int = ASSEDIO_DAL
    # Vita delle carte e danni (o soglie) delle mosse, in percentuale di quelli scritti
    vita_pct: int = 100
    mosse_pct: int = 100
    # la mossa (l'attiva) non costa energia, ma ogni carta la usa una volta sola finché resta in
    # campo; trasformandosi ne prende una nuova
    mossa_una: bool = False
    # da una pista dove la base nemica è caduta ci si sposta senza perdere il colpo
    pista_conquistata: bool = False
    # la forma non si paga e non aspetta i turni: si prende quando la carta ha perso metà Vita
    risveglio: bool = False
    # chi ha l'iniziativa al primo turno lo decide il seme della partita (altrimenti il lato 0),
    # così il piccolo vantaggio di chi comincia (51% su 4.800 partite) non va sempre a chi gioca
    # contro la CPU
    iniziativa_a_sorte: bool = False
    # milestone 91, «base semplice»: ogni carta prende i numeri del suo ruolo (`semplice`) e perde
    # la passiva; campioni e forme restano com'erano
    base_semplice: bool = False
    # milestone 92: le piste hanno le regole di `PISTE` e un ruolo favorito (+1 Attacco lì)
    piste: bool = False
    # milestone 92: un campione è un asso, costa almeno tanto e ha i numeri del suo ruolo a quel
    # costo (0: il suo costo scritto). Tanjiro e Zenitsu, scritti a costo 3, cadevano prima del
    # Risveglio; col solo corpo da 5 a costo 3 sarebbero stati uno sconto
    asso: int = 0
    # milestone 93: si piazzano trappole coperte sulle piste
    trappole: bool = False
    # milestone 95: chi difende un alleato può parare tutto il colpo (0 danni se la sua Difesa
    # arriva all'Attacco); in tutti gli altri colpi resta «almeno 1»
    parata_piena: bool = False
    # milestone 95: la ritirata rende metà del costo della carta, arrotondata in su (invece di 1)
    ritirata_meta: bool = False
    # milestone 98, «posizioni»: ogni carta è in attacco o in difesa, e ci resta finché non le si
    # dà l'ordine contrario. A ogni turno ha uno scudo: il suo Attacco se è in attacco, la sua
    # Difesa se è in difesa. I colpi del turno si sommano e passa solo ciò che supera lo scudo
    # (non c'è più «almeno 1»). Chi è in difesa non colpisce e, se cade, l'avanzo del colpo non
    # arriva alla base. Le carte prendono i numeri di `FORMA_RUOLO_POS`
    posizioni: bool = False
    # milestone 98: nessun tetto agli ordini del turno (resta uno per carta)
    ordini_liberi: bool = False
    # milestone 98: chi colpisce una carta in difesa senza superarne lo scudo prende lui la
    # differenza (il «rimbalzo» dei giochi di carte coi mostri in difesa). Approvato dall'utente:
    # è ciò che dà valore ai difensori (senza, un mazzo stava meglio senza di loro)
    rimbalzo: bool = False
    # milestone 99, «ranghi»: il costo e i numeri di una carta vengono dal suo rango (scarsa,
    # media, forte, campione) e non dal costo scritto; l'indole del personaggio li sposta di poco
    ranghi: bool = False
    # milestone 99: l'energia che arriva a ogni turno, scritta turno per turno (vuota: la regola
    # di `crescendo`). Oltre l'ultimo turno scritto vale l'ultimo numero
    energia: tuple[int, ...] = ()
    # milestone 99: anche i danni delle mosse passano dallo scudo del turno, come i colpi: lo
    # consumano e fa male solo ciò che lo supera. Prima lo saltavano, e con la Vita bassa delle
    # posizioni una mossa abbatteva una carta da sola, campioni compresi
    mosse_sullo_scudo: bool = False
    # variante in misura (non accesa in nessuna regola): niente energia. Si schiera una sola
    # carta per turno; scarse e medie entrano gratis, una forte chiede di sacrificare una propria
    # carta in campo, un campione due (`tributi_di`). Trappole e mosse non costano
    tributi: bool = False
    # milestone 100, «scala larga»: Attacco, Difesa e Vita a centinaia, come nei giochi di carte
    # coi mostri (una carta scarsa sui 500, un campione risvegliato oltre 4000). È quanto vale,
    # con queste regole, un punto delle regole del gioco: le basi, i numeri di piste e trappole
    # e quelli di mosse e passive si moltiplicano per questo. Le carte prendono i numeri di
    # `ranghi_basi.numeri_larghi`, che dentro un rango seguono il voto del personaggio
    scala: int = 1
    # milestone 100: la vita di ogni base, in punti (0: `VITA_BASE`); si moltiplica per `scala`
    vita_base: int = 0
    # milestone 101: le carte scarse hanno un effetto (`ranghi_basi.effetto_di`), sul modello
    # delle carte deboli che si giocano per il vantaggio che portano: pescare, fare muro, colpire
    # chi le tocca, tornare in mano se sacrificate, dare forza a un compagno cadendo, oppure
    # essere scartate dalla mano per aiutare una carta in campo (`Piano.scarti`, una per turno)
    effetti: bool = False


ENERGIA_TETTO = 9
CLASSICHE = Regole()
NUOVE = Regole(
    nome="nuove", crescendo=True, riserva=2, turni_max=9, assedio_dal=7, vita_pct=60,
    mosse_pct=60, mossa_una=True, pista_conquistata=True, risveglio=True, iniziativa_a_sorte=True,
    base_semplice=True, piste=True, asso=5, trappole=True, parata_piena=True, ritirata_meta=True,
)  # fmt: skip
# regole di prova (milestone 98): le nuove, con le posizioni e senza il tetto agli ordini.
# Milestone 99: carte a ranghi (costo e numeri dal rango), energia più lenta scritta turno per
# turno (41 in 9 turni invece di 53: un campione da 6 arriva verso il sesto turno), mosse che
# passano dallo scudo coi loro danni interi, assedio dal sesto turno (le partite durano 8 turni e
# 64 su 100 finiscono con due basi abbattute)
POSIZIONI_99 = replace(
    NUOVE,
    nome="posizioni",
    posizioni=True,
    ordini_liberi=True,
    rimbalzo=True,
    ranghi=True,
    energia=(2, 3, 4, 4, 5, 5, 6, 6, 6),
    mosse_sullo_scudo=True,
    mosse_pct=100,
    assedio_dal=6,
)
# Milestone 100, chiesta dall'utente sul modello dei giochi di carte coi mostri: numeri a
# centinaia (un punto di prima vale 500: una scarsa ha sui 500-1500 d'Attacco, un campione
# 2500-3600, risvegliato fino a 4500), basi da 8000, e niente energia: una carta per turno, e
# forti e campioni chiedono un tributo. `POSIZIONI_99` resta com'era la prova prima (per le
# misure e per i test delle sue meccaniche, che non sono cambiate)
POSIZIONI_100 = replace(POSIZIONI_99, scala=500, tributi=True, vita_base=16)
# Milestone 101: gli effetti delle carte scarse
POSIZIONI = replace(POSIZIONI_100, effetti=True)
REGOLE: dict[str, Regole] = {r.nome: r for r in (CLASSICHE, NUOVE, POSIZIONI)}
# le mosse il cui numero è un danno (o una soglia di Vita): si riducono insieme alla Vita
MOSSE_A_DANNO = ("colpo", "cecchino", "raffica", "stordisci", "assorbi", "esegui", "sacrificio")


@dataclass(frozen=True)
class Abilita:
    tipo: str
    n: int = 0
    costo: int = 0  # energia (solo attive)
    k: int = 0  # Vita che la carta perde usandola (solo attive)
    nome: str = ""


NESSUNA = Abilita("-")


@dataclass(frozen=True)
class Carta2:
    id: str
    nome: str
    ruolo: str
    costo: int
    att: int
    dif: int
    pv: int
    passiva: Abilita = NESSUNA
    attiva: Abilita = NESSUNA
    forma: str | None = None  # nome della forma, se è una trasformazione
    # milestone 99, regole a ranghi (`ranghi_basi`): il rango della carta (scarsa, media, forte,
    # campione), il voto del personaggio e la sua indole. Vuoti: la carta non viene dal catalogo
    rango: str = ""
    indole: str = ""
    voto: int = 0
    grado: int = 0  # quanto è marcata l'indole: quanti segni del personaggio la dicono (1-3)
    effetto: str = ""  # milestone 101: l'effetto della carta scarsa (`ranghi_basi.effetto_di`)
    # l'effetto com'è in gioco con la regola «effetti» (lo scrive `adatta`): sta accanto alla
    # passiva, non al suo posto, così un veloce scarso tiene la regola del suo ruolo
    dono: Abilita = NESSUNA


@dataclass(frozen=True)
class Forma2:
    carta: Carta2  # la carta della forma (numeri e abilità nuove)
    supplemento: int
    attesa: int = 1  # turni in campo prima di potersi trasformare


@dataclass(frozen=True)
class TipoTrappola:
    nome: str
    costo: int
    n: int
    testo: str


# Milestone 93: trappole coperte. Non sono carte del mazzo: ognuno le ha tutte, una volta a
# partita ciascuna, una per pista. Il rivale vede che c'è, non quale è. Scattano dal turno dopo.
TRAPPOLE: dict[str, TipoTrappola] = {
    "imboscata": TipoTrappola(
        "Imboscata", 2, 3, "Il primo nemico che entra in questa pista perde 3 Vita."
    ),
    "sostituzione": TipoTrappola(
        "Sostituzione", 1, 0, "La prima tua carta che cadrebbe in questa pista resta a 1 Vita."
    ),
    "muro": TipoTrappola("Muro", 2, 0, "Il primo colpo alla tua base di questa pista è annullato."),
    "finta": TipoTrappola("Finta", 0, 0, "Non fa niente, ma il rivale non lo sa."),
}


@dataclass(frozen=True)
class Trappola:
    tipo: str
    corsia: int


@dataclass(frozen=True)
class Schiera:
    carta: str
    corsia: int
    posto: int
    difesa: bool = False  # regola «posizioni»: la carta entra in difesa (non colpisce)
    # regola «tributi»: le proprie carte in campo sacrificate per schierarla (uid)
    tributi: tuple[int, ...] = ()


@dataclass(frozen=True)
class Ordine:
    tipo: str
    uid: int
    bersaglio: int | None = None
    corsia: int | None = None
    posto: int | None = None


@dataclass(frozen=True)
class Scarto:
    """Regola «effetti»: una carta della mano scartata per il suo effetto «dalla mano», su una
    carta in campo (`bersaglio`: uid). Non conta come la carta schierata del turno."""

    carta: str
    bersaglio: int


@dataclass(frozen=True)
class Piano:
    schiera: tuple[Schiera, ...] = ()
    ordini: tuple[Ordine, ...] = ()
    trappole: tuple[Trappola, ...] = ()
    scarti: tuple[Scarto, ...] = ()


@dataclass
class Istanza:
    uid: int
    carta: Carta2
    lato: int
    corsia: int
    posto: int
    vita: int
    vita_max: int
    entrata: int
    base: Carta2 | None = None
    resiste_usata: bool = False
    mossa_usata: bool = False  # regola «mossa una volta»: l'attiva è già stata usata
    guardia: bool = False  # regola «posizioni»: la carta è in difesa (resta finché non cambia)
    # solo nel turno in corso
    att_extra: int = 0
    dif_extra: int = 0
    stordita: bool = False
    provoca: bool = False
    calma: bool = False
    contrattacco: bool = False
    schiva: bool = False
    riflessi_usati: bool = False
    # regola «mosse sullo scudo»: quanto scudo le hanno già consumato le mosse di questo turno
    # (negativo: un «Riparo» dalla mano gliene ha dato in più)
    scudo_perso: int = 0
    # regola «effetti»: Attacco in più che resta finché la carta è in campo («Sprone»), l'agguato
    # già scattato, e il baluardo già usato in questo turno
    att_bonus: int = 0
    agguato_usato: bool = False
    baluardo_usato: bool = False


@dataclass
class Base:
    potere: str
    vita: int
    contata: bool = False
    massimo: int = 0  # vita piena (le riparazioni non la superano)

    def __post_init__(self) -> None:
        if self.massimo <= 0:
            self.massimo = self.vita

    @property
    def caduta(self) -> bool:
        return self.vita <= 0


@dataclass
class Lato:
    mazzo: list[Carta2]
    mano: list[Carta2]
    basi: list[Base]
    energia: int = 0
    bonus: int = 0


@dataclass
class Stato:
    seed: int
    lati: list[Lato]
    poteri: list[str]
    campo: list[list[list[Istanza | None]]]  # [corsia][lato][posto]
    turno: int = 1
    finita: bool = False
    vincitore: int | None = None
    prossimo_uid: int = 1
    forme: list[dict[str, Forma2]] = field(default_factory=lambda: [{}, {}])
    usate: list[set[str]] = field(default_factory=lambda: [set(), set()])
    regole: Regole = CLASSICHE
    # milestone 92: il ruolo favorito di ogni pista (vuoto: nessuno) e, per lato, le piste dove
    # il Torneo ha già dato la sua energia
    favoriti: list[str] = field(default_factory=list)
    torneo: list[set[int]] = field(default_factory=lambda: [set(), set()])
    # milestone 93: per lato e per pista la trappola coperta (tipo, turno in cui è stata messa),
    # e per lato le trappole già piazzate in questa partita
    trappole: list[list[tuple[str, int] | None]] = field(
        default_factory=lambda: [[None] * CORSIE for _ in range(2)]
    )
    trappole_usate: list[set[str]] = field(default_factory=lambda: [set(), set()])


def altro(lato: int) -> int:
    return 1 - lato


def entrata_energia(turno: int, regole: Regole = CLASSICHE) -> int:
    """L'energia che arriva a inizio turno. Classiche: 3 al primo, poi +2. A crescendo: 2 al
    primo, poi una in più a ogni turno, fino a `ENERGIA_TETTO`. Se le regole la scrivono turno
    per turno (`Regole.energia`) vale quella."""
    if regole.energia:
        return regole.energia[min(turno, len(regole.energia)) - 1]
    if regole.crescendo:
        return min(turno + 1, ENERGIA_TETTO)
    return ENERGIA_INIZIALE if turno == 1 else ENERGIA_PER_TURNO


# Base semplice: Attacco, Difesa e Vita di ogni ruolo, per costo da 1 a 6. I numeri sono già
# quelli che si giocano (non si riducono con `vita_pct`). Misurati con `revisione_misure`.
FORMA_RUOLO: dict[str, tuple[tuple[int, int, int], ...]] = {
    "attaccante": ((2, 0, 1), (3, 0, 3), (5, 0, 4), (6, 0, 7), (7, 0, 8), (8, 0, 11)),
    "lottatore": ((1, 0, 2), (2, 0, 5), (3, 1, 6), (4, 1, 9), (5, 1, 11), (6, 1, 14)),
    "tank": ((1, 2, 1), (1, 2, 3), (2, 3, 4), (3, 3, 6), (4, 3, 8), (5, 4, 9)),
    "veloce": ((1, 0, 1), (3, 0, 3), (4, 0, 5), (5, 0, 8), (6, 0, 9), (7, 0, 12)),
    "supporto": ((1, 0, 3), (1, 0, 7), (2, 1, 8), (3, 1, 11), (4, 1, 13), (5, 1, 16)),
}
# Il campione risvegliato. Con la base semplice ogni campione ha una sola forma, la sua
# trasformazione più forte (le inferiori non si usano: un Ultra Istinto non può valere meno di
# un Super Saiyan). I numeri sono scritti a mano sul personaggio e l'Attacco segue la scala
# degli anime: in cima Goku e Vegeta, in fondo Tanjiro e Zenitsu. La Vita di una forma non è
# mai sotto quella del campione. Il Risveglio non si paga: con i numeri classici delle forme i
# campioni cari valevano troppo (Saiyan 62%, Cacciatori 34%).
RISVEGLIO_FORMA: dict[str, tuple[int, int, int]] = {
    "son-goku--ultra-istinto": (10, 2, 14),
    "vegeta--ultra-ego": (10, 0, 10),
    "roronoa-zoro--re-degli-inferi": (9, 1, 9),
    "sasuke-uchiha--rinnegan": (9, 0, 12),
    "monkey-d-luffy--gear-5": (8, 1, 14),
    "naruto-uzumaki--modalita-kurama": (8, 2, 11),
    "zenitsu-agatsuma--dio-del-tuono": (7, 1, 13),
    "tanjiro-kamado--segno": (6, 2, 15),
}
# una forma che non è nella tabella prende i numeri del suo ruolo «a costo 7»
RISVEGLIO_RUOLO: dict[str, tuple[int, int, int]] = {
    "attaccante": (9, 0, 12),
    "lottatore": (7, 1, 16),
    "tank": (6, 4, 11),
    "veloce": (8, 0, 13),
    "supporto": (6, 1, 18),
}
# Milestone 98, regola «posizioni»: la Difesa è sulla stessa scala dell'Attacco, perché in difesa
# fa da scudo al posto suo. Il difensore in difesa regge molto più di quanto colpisce,
# l'equilibrato regge quanto colpisce, attaccante e veloce quando si fermano sono fragili. Con lo
# scudo i danni sono pochi: la Vita è più bassa di quella di `FORMA_RUOLO`.
# Milestone 99, ranghi: le righe sono i gradini di costo dei ranghi (1 e 2 le scarse, 3 le medie,
# 4 le forti, 6 i campioni senza numeri propri; il 5 resta per le carte senza rango). Rimisurate
# coi mazzi veri, un ruolo contro l'altro: stanno fra 40 e 58 su 100, il mazzo misto è il migliore.
FORMA_RUOLO_POS: dict[str, tuple[tuple[int, int, int], ...]] = {
    "attaccante": ((2, 0, 1), (3, 0, 2), (4, 1, 2), (5, 1, 2), (6, 2, 3), (7, 2, 4)),
    "lottatore": ((1, 1, 2), (2, 2, 3), (3, 3, 4), (4, 4, 5), (5, 5, 6), (6, 6, 8)),
    "tank": ((1, 3, 1), (2, 4, 2), (3, 6, 3), (4, 7, 4), (5, 9, 5), (6, 10, 6)),
    "veloce": ((1, 0, 2), (2, 1, 3), (3, 1, 4), (4, 2, 5), (5, 2, 6), (6, 3, 7)),
    "supporto": ((1, 2, 2), (2, 3, 3), (3, 4, 4), (3, 5, 6), (4, 6, 7), (5, 7, 9)),
}
# i campioni risvegliati con le posizioni, uno per uno: due o tre punti d'Attacco sopra il
# campione di prima (`CAMPIONE_POS`), Difesa scritta sul personaggio
RISVEGLIO_FORMA_POS: dict[str, tuple[int, int, int]] = {
    "son-goku--ultra-istinto": (9, 8, 8),
    "vegeta--ultra-ego": (9, 5, 6),
    "roronoa-zoro--re-degli-inferi": (8, 6, 5),
    "sasuke-uchiha--rinnegan": (8, 6, 6),
    "monkey-d-luffy--gear-5": (8, 6, 9),
    "naruto-uzumaki--modalita-kurama": (8, 7, 7),
    "zenitsu-agatsuma--dio-del-tuono": (7, 3, 7),
    "tanjiro-kamado--segno": (7, 5, 8),
}
RISVEGLIO_RUOLO_POS: dict[str, tuple[int, int, int]] = {
    "attaccante": (8, 3, 6),
    "lottatore": (7, 7, 9),
    "tank": (7, 11, 7),
    "veloce": (7, 3, 7),
    "supporto": (6, 8, 9),
}
# l'unica regola di ruolo: il veloce si sposta e colpisce nello stesso turno
PASSIVA_RUOLO: dict[str, Abilita] = {"veloce": Abilita("fulmineo")}


# Regole a ranghi (milestone 99): i campioni prima del Risveglio, uno per uno. Stesso rango e
# stesso costo, numeri diversi secondo il personaggio; chi ha una passiva che pesa di più (Tanjiro
# ignora gli scudi) ha meno Attacco.
CAMPIONE_POS: dict[str, tuple[int, int, int]] = {
    "son-goku": (6, 6, 7),
    "vegeta": (7, 3, 5),
    "monkey-d-luffy": (6, 5, 8),
    "roronoa-zoro": (7, 3, 5),
    "naruto-uzumaki": (6, 6, 7),
    "sasuke-uchiha": (7, 3, 5),
    "tanjiro-kamado": (5, 4, 6),
    "zenitsu-agatsuma": (5, 3, 6),
}


# Scala larga (milestone 100): i campioni uno per uno, prima e dopo il Risveglio
CAMPIONE_LARGO: dict[str, tuple[int, int, int]] = {
    "son-goku": (3100, 2900, 3400),
    "vegeta": (3600, 1400, 2500),
    "monkey-d-luffy": (2900, 2400, 3700),
    "roronoa-zoro": (3200, 1600, 2600),
    "naruto-uzumaki": (3100, 3100, 3600),
    "sasuke-uchiha": (3500, 1500, 2700),
    "tanjiro-kamado": (2500, 2100, 3000),
    "zenitsu-agatsuma": (2600, 1300, 2900),
}
RISVEGLIO_LARGO: dict[str, tuple[int, int, int]] = {
    "son-goku--ultra-istinto": (4500, 4000, 4000),
    "vegeta--ultra-ego": (4400, 2500, 3100),
    "roronoa-zoro--re-degli-inferi": (4100, 2900, 2500),
    "sasuke-uchiha--rinnegan": (4000, 3000, 3000),
    "monkey-d-luffy--gear-5": (3900, 3000, 4500),
    "naruto-uzumaki--modalita-kurama": (3800, 3600, 3500),
    "zenitsu-agatsuma--dio-del-tuono": (3400, 1500, 3600),
    "tanjiro-kamado--segno": (3300, 2600, 4000),
}
# mosse e passive il cui numero è una quantità di Attacco, Difesa, Vita o danni
MOSSE_A_NUMERO = ("colpo", "cecchino", "raffica", "stordisci", "assorbi", "esegui", "sacrificio",
                  "cura", "cura_tutti", "scudo", "carica", "provoca")  # fmt: skip
PASSIVE_A_NUMERO = ("furia", "solitario", "orgoglio", "crescita", "assalto", "maledetto",
                    "aura_att", "aura_dif", "intimorisce", "rigenera", "medico", "guardiano",
                    "riparatore", "spine", "riflessi", "spazza", "demolitore")  # fmt: skip
# gli effetti delle scarse che hanno un numero: è già nella scala delle regole (`adatta`)
EFFETTI_A_NUMERO = tuple(EFFETTO_NUMERO)


def in_scala(c: Carta2, k: int) -> Carta2:
    """La carta coi numeri di mossa e passiva portati alla scala `k` (i suoi Attacco, Difesa e
    Vita non si toccano)."""
    a, p = c.attiva, c.passiva
    if k == 1:
        return c
    if a.tipo in MOSSE_A_NUMERO or a.k:
        c = replace(c, attiva=replace(a, n=a.n * k if a.tipo in MOSSE_A_NUMERO else a.n, k=a.k * k))
    if p.tipo in PASSIVE_A_NUMERO:
        c = replace(c, passiva=replace(p, n=p.n * k))
    return c


def vita_minima(regole: Regole) -> int:
    """La Vita più piccola che una carta può avere con queste regole."""
    return 100 if regole.scala > 1 else 1


def semplice(c: Carta2, posizioni: bool = False, ranghi: bool = False, scala: int = 1) -> Carta2:
    """La carta con la base semplice: ruolo dall'anime, numeri del ruolo, nessuna passiva (solo
    il veloce ha la regola del suo ruolo). La mossa resta la sua. `posizioni`: i numeri sono
    quelli di `FORMA_RUOLO_POS`. `ranghi`: il costo è quello del rango della carta e l'indole
    del personaggio sposta di poco i numeri (una carta senza rango resta col suo costo)."""
    ruolo = ruolo_di(c.id, c.ruolo)
    tabella = FORMA_RUOLO_POS if posizioni else FORMA_RUOLO
    costo = (costo_di(c.rango, c.voto) if ranghi else 0) or c.costo
    numeri = tabella[ruolo][max(1, min(6, costo)) - 1]
    if ranghi and scala > 1 and c.rango:  # scala larga: a centinaia, seguendo il voto
        numeri = CAMPIONE_LARGO.get(c.id) or numeri_larghi(
            c.rango, c.voto, c.indole, c.grado, tabella[ruolo]
        )
    else:
        if ranghi:  # un campione ha i suoi numeri, scritti a mano: sono già la sua indole
            numeri = CAMPIONE_POS.get(c.id) or con_indole(numeri, c.indole)
        numeri = (numeri[0] * scala, numeri[1] * scala, numeri[2] * scala)
    att, dif, pv = numeri
    passiva = PASSIVA_RUOLO.get(ruolo, NESSUNA)
    return replace(c, ruolo=ruolo, costo=costo, att=att, dif=dif, pv=pv, passiva=passiva)


def adatta(c: Carta2, regole: Regole, campione: bool = False) -> Carta2:
    """La carta come si gioca con queste regole: Vita e danni delle mosse in percentuale, mossa
    gratis se si usa una volta sola. Con le regole classiche è la carta com'è. Con la base
    semplice la carta prende i numeri del suo ruolo e perde la passiva; un campione
    (`campione`) prende i numeri del ruolo ma tiene la sua passiva; una forma tiene i suoi
    numeri (con la base semplice glieli dà `adatta_forma`)."""
    if regole.base_semplice and c.forma is None:
        if campione:
            c = replace(c, costo=max(c.costo, regole.asso))
        s = semplice(c, regole.posizioni, regole.ranghi, regole.scala)
        c = replace(s, passiva=c.passiva) if campione else s
    elif regole.vita_pct != 100:
        if regole.base_semplice:
            c = replace(c, ruolo=ruolo_di(c.id, c.ruolo))
        c = replace(c, pv=max(1, round(c.pv * regole.vita_pct / 100)))
    a = c.attiva
    if a.tipo != "-":
        n = a.n
        if regole.mosse_pct != 100 and a.tipo in MOSSE_A_DANNO:
            n = max(1, round(a.n * regole.mosse_pct / 100))
        costo = 0 if regole.mossa_una else a.costo
        if (n, costo) != (a.n, a.costo):
            c = replace(c, attiva=replace(a, n=n, costo=costo))
    if regole.tributi:  # non c'è energia: chi la dava fa pescare una carta
        if c.attiva.tipo == "energia":
            c = replace(c, attiva=replace(c.attiva, tipo="pesca"))
        if c.passiva.tipo == "energia":
            c = replace(c, passiva=replace(c.passiva, tipo="pesca"))
    c = in_scala(c, regole.scala)
    if regole.effetti and c.effetto and not campione and c.forma is None:
        # il numero è scritto in centinaia: un punto delle regole ne vale cinque
        n = EFFETTO_NUMERO.get(c.effetto, 0) * regole.scala // 5
        c = replace(c, dono=Abilita(c.effetto, n, nome=NOME_EFFETTO.get(c.effetto, "")))
    return c


def potenziata(c: Carta2, b: tuple[int, int, int] | None) -> Carta2:
    """La carta con Attacco, Difesa e Vita in più (`b`, anche in meno), senza toccare il resto.
    La Vita non scende sotto 1, Attacco e Difesa non sotto 0."""
    if not b or not any(b):
        return c
    return replace(c, att=max(0, c.att + b[0]), dif=max(0, c.dif + b[1]), pv=max(1, c.pv + b[2]))


def adatta_forma(f: Forma2, regole: Regole, base: Carta2 | None = None) -> Forma2:
    """La forma con queste regole; col risveglio non costa energia e non aspetta i turni.
    `base`: la carta del campione com'è scritta. Con la base semplice la forma ha i suoi numeri
    del Risveglio (`RISVEGLIO_FORMA`), la sua passiva e la sua mossa."""
    carta = adatta(f.carta, regole)
    if regole.base_semplice and base is not None:
        ruolo = ruolo_di(base.id, base.ruolo)
        if regole.posizioni and regole.scala > 1:
            k = regole.scala
            att, dif, pv = RISVEGLIO_LARGO.get(f.carta.id) or tuple(
                x * k for x in RISVEGLIO_RUOLO_POS[ruolo]
            )
        elif regole.posizioni:
            att, dif, pv = RISVEGLIO_FORMA_POS.get(f.carta.id) or RISVEGLIO_RUOLO_POS[ruolo]
        else:
            att, dif, pv = RISVEGLIO_FORMA.get(f.carta.id) or RISVEGLIO_RUOLO[ruolo]
        carta = replace(carta, ruolo=ruolo, att=att, dif=dif, pv=pv)
        if regole.ranghi:  # la forma resta del rango del suo campione
            carta = replace(carta, rango=base.rango, voto=base.voto)
    f = replace(f, carta=carta)
    return replace(f, supplemento=0, attesa=0) if regole.risveglio else f


def iniziativa(s: Stato) -> int:
    """Chi usa per primo le abilità in questo turno: si alterna; comincia il lato 0, oppure
    quello che esce dal seme della partita (`Regole.iniziativa_a_sorte`)."""
    primo = s.seed % 2 if s.regole.iniziativa_a_sorte else 0
    return (s.turno + 1 + primo) % 2


# ---------------------------------------------------------------- creazione


# L'arena disegnata ha sempre le stesse tre piste: lava, ghiaccio, guado. Il potere che ha un
# posto «suo» ci va, così il nome scritto sulla pista non contraddice il disegno.
PISTA_DEL_POTERE = {"vulcano": 0, "sorgente": 2, "lava": 0, "fonte": 2}


def secondo_il_disegno(poteri: list[str]) -> list[str]:
    out: list[str | None] = [None] * len(poteri)
    for p in poteri:
        k = PISTA_DEL_POTERE.get(p)
        if k is not None and k < len(out) and out[k] is None:
            out[k] = p
    resto = iter(p for p in poteri if p not in out)
    return [p if p is not None else next(resto) for p in out]


def nuovo(
    seed: int,
    mazzo0: list[Carta2],
    mazzo1: list[Carta2],
    poteri: list[str] | None = None,
    forme: list[dict[str, Forma2]] | None = None,
    disegno: bool = True,
    regole: Regole = CLASSICHE,
    favoriti: list[str] | None = None,
    bonus: list[dict[str, tuple[int, int, int]]] | None = None,
) -> Stato:
    """`disegno` falso: i poteri restano nell'ordine del sorteggio (registri di prima).
    `regole`: mazzi e forme si passano come sono scritti; li adatta questa funzione.
    `bonus`: per lato, Attacco, Difesa e Vita in più di una carta (i potenziamenti della Scala):
    si sommano dopo l'adattamento alle regole, alla carta e alla sua forma.
    `favoriti`: il ruolo favorito di ogni pista; senza, con `Regole.piste` esce dal seme (ma se
    i poteri sono dati a mano non ce n'è nessuno: serve alle prove)."""
    if len(mazzo0) != MAZZO or len(mazzo1) != MAZZO:
        raise MossaNonValida(f"servono mazzi da {MAZZO} carte")
    if regole != CLASSICHE:
        forme = forme or [{}, {}]
        # un campione è una carta che in questa partita ha una forma da prendere
        scritte = [{c.id: c for c in m} for m in (mazzo0, mazzo1)]
        mazzo0 = [adatta(c, regole, c.id in forme[0]) for c in mazzo0]
        mazzo1 = [adatta(c, regole, c.id in forme[1]) for c in mazzo1]
        forme = [
            {k: adatta_forma(f, regole, scritte[lato].get(k)) for k, f in fs.items()}
            for lato, fs in enumerate(forme)
        ]
    if bonus and any(bonus):
        forme = forme or [{}, {}]
        sc = regole.scala

        def piu(lato: int, k: str) -> tuple[int, int, int] | None:
            b = bonus[lato].get(k)
            return (b[0] * sc, b[1] * sc, b[2] * sc) if b else None

        mazzo0 = [potenziata(c, piu(0, c.id)) for c in mazzo0]
        mazzo1 = [potenziata(c, piu(1, c.id)) for c in mazzo1]
        forme = [
            {k: replace(f, carta=potenziata(f.carta, piu(lato, k))) for k, f in fs.items()}
            for lato, fs in enumerate(forme)
        ]
    rng = random.Random(seed)
    if favoriti is None:
        favoriti = []
        if regole.piste and poteri is None:  # un seme a parte: non tocca il mescolamento
            favoriti = random.Random(seed * 31 + 7).sample(sorted(CINQUE), CORSIE)
    if poteri is None:
        poteri = rng.sample(sorted(PISTE if regole.piste else POTERI), CORSIE)
        if disegno:
            poteri = secondo_il_disegno(poteri)
    lati = []
    for m in (mazzo0, mazzo1):
        mazzo = list(m)
        rng.shuffle(mazzo)
        vita = (regole.vita_base or VITA_BASE) * regole.scala
        basi = [Base(p, vita + (6 * regole.scala if p == "fortezza" else 0)) for p in poteri]
        lati.append(Lato(mazzo[MANO_INIZIALE:], mazzo[:MANO_INIZIALE], basi))
    s = Stato(
        seed=seed,
        lati=lati,
        poteri=list(poteri),
        campo=[[[None] * POSTI for _ in range(2)] for _ in range(CORSIE)],
        forme=[dict(f) for f in forme] if forme else [{}, {}],
        regole=regole,
        favoriti=list(favoriti),
    )
    for lato in (0, 1):
        s.lati[lato].energia = _energia_del_turno(s, lato, 0)
    return s


def _energia_del_turno(s: Stato, lato: int, avanzo: int) -> int:
    L = s.lati[lato]
    tempio = sum(1 for b in L.basi if b.potere == "tempio" and not b.caduta)
    if s.regole.riserva is not None:
        avanzo = min(avanzo, s.regole.riserva)
    return entrata_energia(s.turno, s.regole) + avanzo + L.bonus + tempio


# ---------------------------------------------------------------- lettura


def carte_in_campo(s: Stato, lato: int | None = None) -> list[Istanza]:
    return [
        i
        for c in range(CORSIE)
        for la in ((0, 1) if lato is None else (lato,))
        for i in s.campo[c][la]
        if i is not None
    ]


def trova(s: Stato, uid: int | None) -> Istanza | None:
    if uid is None:
        return None
    return next((i for i in carte_in_campo(s) if i.uid == uid), None)


def in_campo(s: Stato, i: Istanza) -> bool:
    return s.campo[i.corsia][i.lato][i.posto] is i


def alleati(s: Stato, i: Istanza) -> list[Istanza]:
    return [x for x in s.campo[i.corsia][i.lato] if x is not None and x.uid != i.uid]


def nemici(s: Stato, i: Istanza) -> list[Istanza]:
    return [x for x in s.campo[i.corsia][altro(i.lato)] if x is not None]


def di_fronte(s: Stato, i: Istanza) -> Istanza | None:
    return s.campo[i.corsia][altro(i.lato)][i.posto]


def bersaglio_naturale(s: Stato, i: Istanza) -> Istanza | None:
    """Chi colpisce senza ordini: chi provoca, poi chi ha davanti, poi il nemico più vicino della
    corsia. La base (None) solo quando nella corsia non resta nessun nemico in piedi."""
    return _bersaglio(s, i, None)


def _bersaglio(s: Stato, i: Istanza, mira: Istanza | None) -> Istanza | None:
    vivi = [x for x in nemici(s, i) if x.vita > 0]
    if prov := [x for x in vivi if x.provoca]:
        return prov[0]
    if mira is not None and mira in vivi:
        return mira
    if (f := di_fronte(s, i)) is not None and f.vita > 0:
        return f
    vicini = sorted(vivi, key=lambda x: (abs(x.posto - i.posto), x.posto))
    return vicini[0] if vicini else None


def bonus_pista(s: Stato, c: Carta2, lato: int, corsia: int, i: Istanza | None = None) -> int:
    """L'Attacco in più che la pista dà alla carta: ruolo favorito e Luna rossa. `i`: la carta
    se è già in campo; senza, quello che avrebbe entrando adesso (serve alla CPU)."""
    n = 0
    k = s.regole.scala
    if s.favoriti and s.favoriti[corsia] == c.ruolo:
        n += FAVORITO * k
    if s.poteri[corsia] == "luna":
        mie = [x for x in s.campo[corsia][lato] if x is not None and x is not i]
        # la più forte per Attacco scritto; a parità quella più a sinistra (chi c'era già)
        if i is not None:
            prima = max([i, *mie], key=lambda x: (x.carta.att, -x.posto))
            n += LUNA * k if prima is i else 0
        elif all(c.att > x.carta.att for x in mie):
            n += LUNA * k
    return n


def attacco(s: Stato, i: Istanza) -> int:
    """L'Attacco della carta adesso, con passive, aure e malus."""
    c, p = i.carta, i.carta.passiva
    a = c.att + i.att_extra + i.att_bonus
    if p.tipo == "furia":
        mia, sua = s.lati[i.lato].basi[i.corsia], s.lati[altro(i.lato)].basi[i.corsia]
        if mia.vita < sua.vita:
            a += p.n
    elif p.tipo == "solitario" and not alleati(s, i):
        a += p.n
    elif p.tipo == "orgoglio" and any(e.vita > i.vita for e in nemici(s, i)):
        a += p.n
    elif p.tipo == "crescita":
        a += min(p.n, (s.turno - i.entrata) * s.regole.scala)
    elif p.tipo == "assalto" and i.entrata == s.turno:
        a += p.n
    elif p.tipo == "maledetto":
        a += p.n
    elif p.tipo == "ego":  # +1 Attacco ogni 3 Vita persa, nella scala delle regole
        a += max(0, i.vita_max - i.vita) // (3 * s.regole.scala) * s.regole.scala
    if c.dono.tipo == "assalto" and i.entrata == s.turno:
        a += c.dono.n
    for x in alleati(s, i):
        if x.carta.passiva.tipo == "aura_att":
            a += x.carta.passiva.n
    a += bonus_pista(s, i.carta, i.lato, i.corsia, i)
    for x in nemici(s, i):
        if x.carta.passiva.tipo == "intimorisce":
            a -= x.carta.passiva.n
    return max(1, a)


def difesa(s: Stato, i: Istanza) -> int:
    d = i.carta.dif + i.dif_extra
    for x in alleati(s, i):
        if x.carta.passiva.tipo == "aura_dif":
            d += x.carta.passiva.n
    return max(0, d)


def scudo(s: Stato, i: Istanza) -> int:
    """Regola «posizioni»: quanto la carta assorbe in un turno, sommando i colpi: il suo Attacco
    se è in attacco, la sua Difesa se è in difesa."""
    return difesa(s, i) if i.guardia else attacco(s, i)


def ordini_max(regole: Regole) -> int:
    """Quanti ordini si possono dare in un turno (sempre uno per carta)."""
    return CORSIE * POSTI if regole.ordini_liberi else ORDINI_PER_TURNO


def danno_colpo(s: Stato, i: Istanza, b: Istanza) -> int:
    """Quanto fa il colpo di i su b (prima di riflessi e calma). Con le posizioni: se è il solo
    colpo che b prende nel turno."""
    a = attacco(s, i)
    if i.carta.passiva.tipo == "perfora":
        return a
    if s.regole.posizioni:
        return max(0, a - scudo(s, b))
    return max(1, a - difesa(s, b))


def originale(i: Istanza) -> Carta2:
    return i.base or i.carta


def resa_ritirata(s: Stato, i: Istanza) -> int:
    """L'energia che torna al turno dopo a chi ritira la carta: 1, oppure metà del suo costo
    arrotondata in su (`Regole.ritirata_meta`). Senza energia (`Regole.tributi`), niente."""
    if s.regole.tributi:
        return 0
    return (originale(i).costo + 1) // 2 if s.regole.ritirata_meta else 1


def forma_di(s: Stato, i: Istanza) -> Forma2 | None:
    if i.base is not None or i.carta.id in s.usate[i.lato]:
        return None
    return s.forme[i.lato].get(i.carta.id)


def motivo_forma(s: Stato, i: Istanza) -> str | None:
    f = forma_di(s, i)
    if f is None:
        return "questa carta non ha una forma da prendere"
    if s.regole.risveglio:
        if i.vita * 2 > i.vita_max:
            return "si risveglia quando ha perso metà della Vita"
        return None
    if s.turno - i.entrata < f.attesa:
        return f"serve stare in campo da {f.attesa} turni"
    return None


def costo_ordine(s: Stato, o: Ordine) -> int:
    i = trova(s, o.uid)
    if i is None:
        return 0
    if o.tipo == "abilita":
        return i.carta.attiva.costo
    if o.tipo == "trasforma" and (f := forma_di(s, i)) is not None:
        return f.supplemento
    return 0


# regola «tributi»: quante proprie carte in campo costa schierare una carta di ogni rango
TRIBUTI_RANGO: dict[str, int] = {"forte": 1, "campione": 1}


def tributi_di(c: Carta2) -> int:
    """Regola «tributi»: quante proprie carte in campo vanno sacrificate per schierare questa
    (dal rango; per una carta senza rango, dal costo)."""
    if c.rango:
        return TRIBUTI_RANGO.get(c.rango, 0)
    return 1 if c.costo >= 4 else 0


def costo_piano(s: Stato, lato: int, piano: Piano) -> int:
    if s.regole.tributi:  # non c'è energia da spendere
        return 0
    mano = {c.id: c for c in s.lati[lato].mano}
    n = sum(mano[x.carta].costo for x in piano.schiera if x.carta in mano)
    n += sum(TRAPPOLE[t.tipo].costo for t in piano.trappole if t.tipo in TRAPPOLE)
    return n + sum(costo_ordine(s, o) for o in piano.ordini)


# ---------------------------------------------------------------- validazione


def valida(s: Stato, lato: int, piano: Piano) -> None:
    if s.finita:
        raise MossaNonValida("la partita è finita")
    L = s.lati[lato]
    if not s.regole.ordini_liberi and len(piano.ordini) > ORDINI_PER_TURNO:
        raise MossaNonValida(f"al massimo {ORDINI_PER_TURNO} ordini per turno")
    if len({o.uid for o in piano.ordini}) != len(piano.ordini):
        raise MossaNonValida("un solo ordine per carta")
    occupati = {(c, p) for c in range(CORSIE) for p in range(POSTI) if s.campo[c][lato][p]}
    for o in piano.ordini:
        i = trova(s, o.uid)
        if o.tipo not in ORDINI:
            raise MossaNonValida("ordine sconosciuto")
        if i is None or i.lato != lato:
            raise MossaNonValida("gli ordini si danno alle proprie carte in campo")
        b = trova(s, o.bersaglio)
        if o.tipo == "abilita" and s.regole.mossa_una and i.mossa_usata:
            raise MossaNonValida("questa carta ha già usato la sua mossa")
        if o.tipo == "trasforma":
            if (m := motivo_forma(s, i)) is not None:
                raise MossaNonValida(m)
        elif o.tipo in ("attacca", "difendi") and s.regole.posizioni and o.bersaglio is None:
            pass  # solo il cambio di posizione: torna in attacco, o si mette in difesa
        elif o.tipo == "attacca":
            if b is None or b.lato == lato or b.corsia != i.corsia:
                raise MossaNonValida("si attacca un nemico della stessa pista")
        elif o.tipo == "difendi":
            if b is None or b.lato != lato or b.corsia != i.corsia or b.uid == i.uid:
                raise MossaNonValida("si difende un alleato della stessa pista")
        elif o.tipo == "sposta" or (o.tipo == "abilita" and i.carta.attiva.tipo == "balzo"):
            vicina = o.tipo == "sposta"
            if o.corsia is None or o.posto is None or not (0 <= o.corsia < CORSIE):
                raise MossaNonValida("posto non valido")
            if vicina and abs(o.corsia - i.corsia) != 1:
                raise MossaNonValida("si sposta in una pista vicina")
            if not (0 <= o.posto < POSTI) or (o.corsia, o.posto) in occupati:
                raise MossaNonValida("posto occupato")
            occupati.add((o.corsia, o.posto))
        elif o.tipo == "abilita":
            t = i.carta.attiva.tipo
            if t == "-":
                raise MossaNonValida("questa carta non ha un'abilità")
            if t in SU_NEMICO and (b is None or b.lato == lato or b.corsia != i.corsia):
                raise MossaNonValida("serve un nemico della stessa pista")
            if t in SU_NEMICO_OVUNQUE and (b is None or b.lato == lato):
                raise MossaNonValida("serve un nemico")
            if t in SU_ALLEATO and (b is None or b.lato != lato or b.corsia != i.corsia):
                raise MossaNonValida("serve un alleato della stessa pista")
            if t == "sacrificio" and o.bersaglio is not None:
                if b is None or b.lato == lato or b.corsia != i.corsia:
                    raise MossaNonValida("serve un nemico della stessa pista")
    for o in piano.ordini:
        i = trova(s, o.uid)
        assert i is not None
        if o.tipo in ("sposta", "ritirata") or (
            o.tipo == "abilita" and i.carta.attiva.tipo == "balzo"
        ):
            occupati.discard((i.corsia, i.posto))
    mano = [c.id for c in L.mano]
    if s.regole.tributi and len(piano.schiera) > 1:
        raise MossaNonValida("si schiera una sola carta per turno")
    con_ordini = {o.uid for o in piano.ordini}
    for x in piano.schiera:
        if x.carta not in mano:
            raise MossaNonValida("carta non in mano")
        mano.remove(x.carta)
        if s.regole.tributi:
            serve = tributi_di(next(c for c in L.mano if c.id == x.carta))
            if len(x.tributi) != serve or len(set(x.tributi)) != serve:
                raise MossaNonValida(f"per questa carta servono {serve} tributi")
            for u in x.tributi:
                sacr = trova(s, u)
                if sacr is None or sacr.lato != lato:
                    raise MossaNonValida("si sacrificano le proprie carte in campo")
                if u in con_ordini:
                    raise MossaNonValida("una carta sacrificata non riceve ordini")
                occupati.discard((sacr.corsia, sacr.posto))
        elif x.tributi:
            raise MossaNonValida("con queste regole non ci sono tributi")
        if not (0 <= x.corsia < CORSIE and 0 <= x.posto < POSTI):
            raise MossaNonValida("posto non valido")
        if (x.corsia, x.posto) in occupati:
            raise MossaNonValida("posto occupato")
        if x.difesa and not s.regole.posizioni:
            raise MossaNonValida("con queste regole non si entra in difesa")
        occupati.add((x.corsia, x.posto))
    if piano.scarti:
        if not s.regole.effetti:
            raise MossaNonValida("con queste regole non si scarta dalla mano")
        if len(piano.scarti) > 1:
            raise MossaNonValida("un solo effetto dalla mano per turno")
        sacrificate = {u for x in piano.schiera for u in x.tributi}
        for sc in piano.scarti:
            if sc.carta not in mano:
                raise MossaNonValida("carta non in mano")
            mano.remove(sc.carta)
            verso = EFFETTI_DALLA_MANO.get(next(c for c in L.mano if c.id == sc.carta).dono.tipo)
            if verso is None:
                raise MossaNonValida("questa carta non ha un effetto dalla mano")
            b = trova(s, sc.bersaglio)
            if b is None or (b.lato == lato) != (verso == "alleato"):
                raise MossaNonValida(
                    "serve una tua carta in campo" if verso == "alleato" else "serve un nemico"
                )
            if b.uid in sacrificate:
                raise MossaNonValida("questa carta sarà sacrificata")
    if piano.trappole and not s.regole.trappole:
        raise MossaNonValida("con queste regole non ci sono trappole")
    for k, tr in enumerate(piano.trappole):
        prima = piano.trappole[:k]
        if tr.tipo not in TRAPPOLE or not (0 <= tr.corsia < CORSIE):
            raise MossaNonValida("trappola non valida")
        if tr.tipo in s.trappole_usate[lato] or any(y.tipo == tr.tipo for y in prima):
            raise MossaNonValida("ogni trappola si piazza una volta a partita")
        if s.trappole[lato][tr.corsia] is not None or any(y.corsia == tr.corsia for y in prima):
            raise MossaNonValida("in questa pista hai già una trappola")
    if costo_piano(s, lato, piano) > L.energia:
        raise MossaNonValida("energia insufficiente")


# ---------------------------------------------------------------- danni e cure


def _cade(s: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    if not in_campo(s, i):
        return
    s.campo[i.corsia][i.lato][i.posto] = None
    L = s.lati[i.lato]
    p = i.carta.dono
    pescata = False
    if p.tipo == "lascito" and L.mazzo and len(L.mano) < MANO_MAX:  # prima di tornare nel mazzo
        L.mano.append(L.mazzo.pop(0))
        pescata = True
    if i.carta.passiva.tipo == "fuga" and len(L.mano) < MANO_MAX:
        L.mano.append(originale(i))
    else:
        L.mazzo.append(originale(i))
    # posto e carta servono alla plancia per lasciare il segno «KO» dove la carta è caduta
    ev.append({"t": "cade", "uid": i.uid, "lato": i.lato, "corsia": i.corsia, "posto": i.posto,
               "carta": i.carta.id})  # fmt: skip
    if pescata:
        ev.append({"t": "effetto", "tipo": "lascito", "uid": i.uid, "lato": i.lato})
    if p.tipo == "sprone":
        # il compagno più forte della pista (a parità il più a sinistra) si prende la sua forza
        vivi = [x for x in s.campo[i.corsia][i.lato] if x is not None and x.vita > 0]
        if vivi:
            erede = max(vivi, key=lambda x: (attacco(s, x), -x.posto))
            erede.att_bonus += p.n
            ev.append({"t": "effetto", "tipo": "sprone", "uid": i.uid, "lato": i.lato,
                       "per": erede.uid, "n": p.n})  # fmt: skip


def _ferisci(s: Stato, b: Istanza, n: int, ev: list[dict[str, Any]], fonte: str) -> int:
    """Toglie n Vita a b (già calcolati); restituisce i danni fatti."""
    if not in_campo(s, b) or n <= 0:
        return 0
    resta = min(b.vita, vita_minima(s.regole))  # «resta a 1 Vita» (100 con la scala larga)
    tiene = "resiste" in (b.carta.passiva.tipo, b.carta.dono.tipo)
    if b.vita - n <= 0 and tiene and not b.resiste_usata:
        b.resiste_usata = True
        n = b.vita - resta
        ev.append({"t": "resiste", "uid": b.uid})
    if b.vita - n <= 0 and _scatta(s, b.lato, b.corsia, "sostituzione", ev, b.uid):
        n = b.vita - resta
    b.vita -= n
    ev.append({"t": "danno", "uid": b.uid, "n": n, "vita": b.vita, "fonte": fonte})
    return n


def _danno_mossa(s: Stato, b: Istanza, n: int, ev: list[dict[str, Any]]) -> int:
    """Il danno di una mossa su b; restituisce i danni fatti. Con `mosse_sullo_scudo` consuma
    prima lo scudo del turno, come un colpo: i colpi che arrivano dopo trovano lo scudo ridotto."""
    if s.regole.mosse_sullo_scudo and in_campo(s, b) and n > 0:
        para = min(n, max(0, scudo(s, b) - b.scudo_perso))
        if para:
            b.scudo_perso += para
            ev.append({"t": "scudo", "uid": b.uid, "n": para, "passa": n - para})
        n -= para
    return _ferisci(s, b, n, ev, "abilita")


def _scatta(
    s: Stato, lato: int, corsia: int, tipo: str, ev: list[dict[str, Any]], uid: int | None = None
) -> bool:
    """Se `lato` ha in quella pista la trappola `tipo`, messa prima di questo turno, la fa
    scattare (e la toglie): vero se è scattata."""
    t = s.trappole[lato][corsia]
    if t is None or t[0] != tipo or t[1] >= s.turno:
        return False
    s.trappole[lato][corsia] = None
    ev.append({"t": "scatta", "lato": lato, "corsia": corsia, "tipo": tipo, "uid": uid})
    return True


def _imboscata(s: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    """`i` è appena entrata in una pista: se il rivale ci ha un'imboscata, la prende."""
    if _scatta(s, altro(i.lato), i.corsia, "imboscata", ev, i.uid):
        _ferisci(s, i, TRAPPOLE["imboscata"].n * s.regole.scala, ev, "imboscata")
        _morti(s, ev)


def _cura(i: Istanza, n: int, ev: list[dict[str, Any]]) -> None:
    n = min(n, i.vita_max - i.vita)
    if n > 0:
        i.vita += n
        ev.append({"t": "cura", "uid": i.uid, "n": n, "vita": i.vita})


def _danno_base(s: Stato, lato: int, corsia: int, n: int, ev: list[dict[str, Any]]) -> None:
    base = s.lati[lato].basi[corsia]
    if base.caduta or n <= 0:
        return
    if _scatta(s, lato, corsia, "muro", ev):
        return
    n *= _assedio(s)
    base.vita -= n
    ev.append({"t": "base", "lato": lato, "corsia": corsia, "n": n, "vita": max(base.vita, 0)})


def _morti(s: Stato, ev: list[dict[str, Any]]) -> None:
    for i in carte_in_campo(s):
        if i.vita <= 0:
            _cade(s, i, ev)


def _forti(xs: list[Istanza]) -> list[Istanza]:
    return sorted(xs, key=lambda x: (-x.vita, x.uid))


# ---------------------------------------------------------------- fasi del turno


def _trasforma(s: Stato, i: Istanza, f: Forma2, ev: list[dict[str, Any]]) -> None:
    s.usate[i.lato].add(i.carta.id)
    aumento = max(0, f.carta.pv - i.carta.pv)
    i.base, i.carta = i.carta, f.carta
    i.mossa_usata = False  # la forma porta una mossa nuova
    i.vita += aumento
    i.vita_max += aumento
    ev.append({"t": "trasforma", "uid": i.uid, "lato": i.lato, "forma": f.carta.id,
               "nome": f.carta.forma, "n": aumento, "vita": i.vita})  # fmt: skip


def _abilita(s: Stato, i: Istanza, o: Ordine, ev: list[dict[str, Any]]) -> None:
    a = i.carta.attiva
    t, n = a.tipo, a.n
    b = trova(s, o.bersaglio)
    i.mossa_usata = True
    ev.append({"t": "abilita", "uid": i.uid, "lato": i.lato, "tipo": t, "nome": a.nome,
               "bersaglio": o.bersaglio})  # fmt: skip
    if a.k:
        _ferisci(s, i, a.k, ev, "abilita")
    if t in ("colpo", "cecchino") and b is not None:
        _danno_mossa(s, b, n, ev)
    elif t == "stordisci" and b is not None:
        b.stordita = True
        _danno_mossa(s, b, n, ev)
    elif t == "assorbi" and b is not None:
        _cura(i, _danno_mossa(s, b, n, ev), ev)
    elif t == "esegui" and b is not None:
        if b.vita <= n:
            ev.append({"t": "esegue", "uid": b.uid})
            b.vita = 0
    elif t == "sacrificio":
        if b is not None and (b.lato == i.lato or b.corsia != i.corsia):
            b = None  # il bersaglio vale solo se è un nemico della stessa corsia
        if b := (b or next(iter(_forti(nemici(s, i))), None)):
            _danno_mossa(s, b, n, ev)
        i.vita = 0
    elif t == "raffica":
        for e in nemici(s, i):
            _danno_mossa(s, e, n, ev)
    elif t == "cura" and b is not None:
        _cura(b, n, ev)
    elif t == "cura_tutti":
        for x in carte_in_campo(s, i.lato):
            _cura(x, n, ev)
    elif t == "ripristina" and b is not None:
        _cura(b, b.vita_max, ev)
    elif t == "scudo" and b is not None:
        b.dif_extra += n
    elif t == "carica":
        i.att_extra += n
    elif t == "provoca":
        i.provoca = True
        i.dif_extra += n
    elif t == "calma":
        i.calma = True
    elif t == "contrattacco":
        i.contrattacco = True
    elif t == "schiva":
        i.schiva = True
    elif t == "pesca":
        L = s.lati[i.lato]
        if L.mazzo and len(L.mano) < MANO_MAX:
            L.mano.append(L.mazzo.pop(0))
    elif t == "energia":
        s.lati[i.lato].bonus += n
    _morti(s, ev)


def gioca_turno(s: Stato, piano0: Piano, piano1: Piano) -> list[dict[str, Any]]:
    piani = (piano0, piano1)
    for lato in (0, 1):
        valida(s, lato, piani[lato])
    ev: list[dict[str, Any]] = [{"t": "turno", "turno": s.turno, "iniziativa": iniziativa(s)}]
    spesa = [costo_piano(s, lato, piani[lato]) for lato in (0, 1)]
    # quanto costa ogni abilità ordinata: se poi non parte, l'energia torna
    costi = {
        (lato, o.uid): costo_ordine(s, o)
        for lato in (0, 1)
        for o in piani[lato].ordini
        if o.tipo == "abilita"
    }
    for lato in (0, 1):
        s.lati[lato].bonus = 0
    i: Istanza | None
    for i in carte_in_campo(s):
        i.att_extra = i.dif_extra = 0
        i.stordita = i.provoca = i.calma = i.contrattacco = i.schiva = False
        i.riflessi_usati = False
        i.baluardo_usato = False
        i.scudo_perso = 0
    primo = iniziativa(s)
    ordine_lati = (primo, altro(primo))

    # 0. trappole: si mettono coperte, scattano dal turno dopo
    for lato in ordine_lati:
        for tr in piani[lato].trappole:
            s.trappole[lato][tr.corsia] = (tr.tipo, s.turno)
            s.trappole_usate[lato].add(tr.tipo)
            ev.append({"t": "trappola", "lato": lato, "corsia": tr.corsia, "tipo": tr.tipo})

    # 0b. effetti dalla mano: la carta scartata torna in fondo al mazzo
    for lato in ordine_lati:
        L = s.lati[lato]
        for sc in piani[lato].scarti:
            carta = next(c for c in L.mano if c.id == sc.carta)
            L.mano.remove(carta)
            L.mazzo.append(carta)
            b = trova(s, sc.bersaglio)
            assert b is not None
            eff = carta.dono
            ev.append({"t": "scarto", "lato": lato, "carta": carta.id, "tipo": eff.tipo,
                       "bersaglio": b.uid, "n": eff.n})  # fmt: skip
            if eff.tipo == "mano_blocca":
                b.stordita = True
            elif eff.tipo == "mano_cura":
                _cura(b, eff.n, ev)
            elif eff.tipo == "mano_riparo":
                b.scudo_perso -= eff.n

    # 1. trasformazioni
    for lato in ordine_lati:
        for o in piani[lato].ordini:
            if o.tipo == "trasforma" and (i := trova(s, o.uid)) and (f := forma_di(s, i)):
                _trasforma(s, i, f, ev)

    # 2. movimenti: ritirata, sposta, balzo
    ferme: set[int] = set()  # chi si sposta non colpisce (salvo «fulmineo» e «balzo»)
    for lato in ordine_lati:
        for o in piani[lato].ordini:
            i = trova(s, o.uid)
            if i is None:
                continue
            balzo = o.tipo == "abilita" and i.carta.attiva.tipo == "balzo"
            if o.tipo == "ritirata":
                s.campo[i.corsia][lato][i.posto] = None
                L = s.lati[lato]
                (L.mano if len(L.mano) < MANO_MAX else L.mazzo).append(originale(i))
                resa = resa_ritirata(s, i)
                L.bonus += resa
                ev.append({"t": "ritirata", "uid": i.uid, "lato": lato,
                           **({} if s.regole.tributi else {"n": resa})})  # fmt: skip
            elif o.tipo == "sposta" or balzo:
                assert o.corsia is not None and o.posto is not None
                s.campo[i.corsia][lato][i.posto] = None
                ev.append({"t": "sposta", "uid": i.uid, "da": i.corsia, "a": o.corsia})
                # pista conquistata: di là non c'è più niente da colpire, il colpo non si perde
                libera = s.regole.pista_conquistata and s.lati[altro(lato)].basi[i.corsia].caduta
                i.corsia, i.posto = o.corsia, o.posto
                s.campo[i.corsia][lato][i.posto] = i
                if balzo:
                    i.mossa_usata = True
                elif i.carta.passiva.tipo != "fulmineo" and not libera:
                    ferme.add(i.uid)
                _imboscata(s, i, ev)

    # 3. entrate
    for lato in ordine_lati:
        L = s.lati[lato]
        for x in piani[lato].schiera:
            carta = next(c for c in L.mano if c.id == x.carta)
            L.mano.remove(carta)
            # i tributi lasciano il campo prima che la carta entri e tornano in fondo al mazzo,
            # come chi cade
            for u in x.tributi:
                if (t := trova(s, u)) is not None:
                    s.campo[t.corsia][lato][t.posto] = None
                    torna = t.carta.dono.tipo == "ritorno" and len(L.mano) < MANO_MAX
                    (L.mano if torna else L.mazzo).append(originale(t))
                    ev.append({"t": "tributo", "uid": u, "lato": lato, "per": carta.id,
                               **({"torna": True} if torna else {})})  # fmt: skip
            dojo = s.poteri[x.corsia] == "dojo" and not L.basi[x.corsia].caduta
            palestra = PALESTRA if s.poteri[x.corsia] == "palestra" else 0
            vita = carta.pv + (2 if dojo else palestra) * s.regole.scala
            i = Istanza(s.prossimo_uid, carta, lato, x.corsia, x.posto, vita, vita, s.turno)
            s.prossimo_uid += 1
            i.guardia = x.difesa
            s.campo[x.corsia][lato][x.posto] = i
            ev.append({"t": "schiera", "uid": i.uid, "lato": lato, "corsia": x.corsia,
                       "posto": x.posto, "carta": carta.id, "vita": vita,
                       **({"guardia": True} if x.difesa else {})})  # fmt: skip
            if s.poteri[x.corsia] == "torneo" and x.corsia not in s.torneo[lato]:
                s.torneo[lato].add(x.corsia)
                if not s.regole.tributi:
                    L.bonus += 1
                elif L.mazzo and len(L.mano) < MANO_MAX:  # senza energia: una carta
                    L.mano.append(L.mazzo.pop(0))
                ev.append({"t": "potere", "lato": lato, "potere": "torneo", "corsia": x.corsia})
            p = carta.passiva.tipo
            if p == "energia":
                L.bonus += 1
            elif p == "pesca" and L.mazzo and len(L.mano) < MANO_MAX:
                L.mano.append(L.mazzo.pop(0))
            if carta.dono.tipo == "pesca" and L.mazzo and len(L.mano) < MANO_MAX:
                L.mano.append(L.mazzo.pop(0))
                ev.append({"t": "effetto", "tipo": "pesca", "uid": i.uid, "lato": lato})
            _imboscata(s, i, ev)

    # 4. abilità, prima chi ha l'iniziativa
    for lato in ordine_lati:
        for o in piani[lato].ordini:
            if o.tipo != "abilita":
                continue
            i = trova(s, o.uid)
            if i is not None and i.carta.attiva.tipo == "balzo":
                continue  # già fatto fra i movimenti
            if i is not None and not i.stordita:
                _abilita(s, i, o, ev)
                continue
            # la carta è caduta o è stordita prima di usarla: l'abilità non parte e non si paga
            reso = costi.get((lato, o.uid), 0)
            spesa[lato] -= reso
            ev.append({"t": "abilita_persa", "uid": o.uid, "lato": lato, "n": reso,
                       "motivo": "caduta" if i is None else "stordita"})  # fmt: skip

    # 5. colpi, tutti insieme
    difese: dict[int, int] = {}
    mira: dict[int, int] = {}
    for lato in (0, 1):
        for o in piani[lato].ordini:
            i = trova(s, o.uid)
            if i is None:
                continue
            if s.regole.posizioni and o.tipo in ("attacca", "difendi"):
                if i.guardia != (o.tipo == "difendi"):  # la posizione resta finché non cambia
                    i.guardia = o.tipo == "difendi"
                    ev.append({"t": "posizione", "uid": i.uid, "guardia": i.guardia})
            if o.tipo == "difendi" and trova(s, o.bersaglio) and o.bersaglio is not None:
                difese[o.bersaglio] = i.uid
                ferme.add(i.uid)
            elif o.tipo == "attacca" and o.bersaglio is not None:
                mira[i.uid] = o.bersaglio
    # chi colpisce: tutte le carte in campo all'inizio della fase (anche se cadono durante la fase);
    # i colpi arrivano uno alla volta: prima le coppie di carte una di fronte all'altra, posto per
    # posto, e in ogni coppia colpisce prima chi ha l'iniziativa; poi chi non ha nessuno davanti.
    # Una carta che cade prima del suo colpo non colpisce più.
    forza = {i.uid: attacco(s, i) for i in carte_in_campo(s)}
    posizioni = s.regole.posizioni
    # posizioni: lo scudo di ogni carta in questo turno, e quanto ne resta colpo dopo colpo
    scudi0 = {i.uid: scudo(s, i) for i in carte_in_campo(s)} if posizioni else {}
    # (le mosse del turno possono averne già consumato una parte)
    scudi = (
        {c.uid: max(0, scudi0[c.uid] - c.scudo_perso) for c in carte_in_campo(s)}
        if posizioni
        else {}
    )
    attaccanti = [
        i
        for i in carte_in_campo(s)
        if i.uid not in ferme and not i.stordita and not i.schiva and not i.guardia
    ]
    attaccanti.sort(key=lambda i: (di_fronte(s, i) is None, i.corsia, i.posto, i.lato != primo))
    spazzate: list[tuple[Istanza, int]] = []
    for i in attaccanti:
        if i.vita <= 0:
            continue
        b = _bersaglio(s, i, trova(s, mira.get(i.uid)))
        minimo = 1  # un colpo fa almeno 1 danno; chi difende un alleato può pararlo tutto
        if b is not None and b.uid in difese:
            d = trova(s, difese[b.uid])
            if d is not None and d.corsia == b.corsia and d.vita > 0:
                ev.append({"t": "difende", "uid": d.uid, "per": b.uid})
                b = d
                minimo = 0 if s.regole.parata_piena else 1
        sua_base = s.lati[altro(i.lato)].basi[i.corsia]
        if b is None:
            if sua_base.caduta:
                continue
            n = forza[i.uid] + _demolitore(i)
            ev.append({"t": "colpo", "uid": i.uid, "bersaglio": None, "n": n * _assedio(s),
                       "base": True, "corsia": i.corsia})  # fmt: skip
            _danno_base(s, altro(i.lato), i.corsia, n, ev)
            if sua_base.potere == "vulcano":
                _ferisci(s, i, s.regole.scala, ev, "vulcano")
            continue
        a = forza[i.uid]
        perfora = i.carta.passiva.tipo == "perfora"
        if posizioni:  # passa solo ciò che supera lo scudo rimasto (chi perfora lo ignora)
            dif_b = 0 if perfora else scudi.get(b.uid, 0)
            pieno = n = max(0, a - dif_b)
        else:
            dif_b = 0 if perfora else difesa(s, b)
            pieno = n = max(minimo, a - dif_b)
        if b.schiva:
            ev.append({"t": "colpo", "uid": i.uid, "bersaglio": b.uid, "n": 0, "base": False})
            ev.append({"t": "schiva", "uid": b.uid})
            continue
        if b.guardia and b.carta.dono.tipo == "agguato" and not b.agguato_usato:
            # la prima carta che la colpisce mentre è in difesa si fa male (una volta sola)
            b.agguato_usato = True
            ev.append({"t": "effetto", "tipo": "agguato", "uid": b.uid, "lato": b.lato,
                       "per": i.uid, "n": b.carta.dono.n})  # fmt: skip
            _ferisci(s, i, b.carta.dono.n, ev, "agguato")
        if posizioni and not perfora:
            scudi[b.uid] = max(0, dif_b - a)
            if s.regole.rimbalzo and b.guardia and dif_b > a:
                ev.append({"t": "colpo", "uid": i.uid, "bersaglio": b.uid, "n": 0, "base": False,
                           "att": a, "dif": dif_b, "scudo": scudi0.get(b.uid, 0),
                           "guardia": True})  # fmt: skip
                _ferisci(s, i, dif_b - a, ev, "rimbalzo")
                continue
        # perché il colpo fa meno di Attacco meno Difesa: lo dice il racconto
        motivi: list[str] = []
        if b.carta.passiva.tipo == "riflessi" and not b.riflessi_usati:
            b.riflessi_usati = True
            n = max(0, n - b.carta.passiva.n)
            motivi.append("riflessi")
        if b.calma and n > s.regole.scala:
            n = s.regole.scala
            motivi.append("calma")
        if b.guardia and b.carta.dono.tipo == "baluardo" and n > 0 and not b.baluardo_usato:
            # in difesa, il primo colpo del turno che le fa male non può abbatterla
            b.baluardo_usato = True
            if n >= b.vita:
                n = b.vita - min(b.vita, vita_minima(s.regole))
                motivi.append("baluardo")
        prima = b.vita
        qui = len(ev)
        fatti = _ferisci(s, b, n, ev, "colpo") if n else 0
        if any(e["t"] == "resiste" for e in ev[qui:]):
            motivi.append("resiste")
        # l'evento del colpo porta i danni davvero fatti (prima portava quelli senza riduzioni)
        colpo: dict[str, Any] = {"t": "colpo", "uid": i.uid, "bersaglio": b.uid, "n": fatti,
                                 "base": False}  # fmt: skip
        if motivi:
            colpo |= {"pieno": pieno, "motivi": motivi}
        if s.regole.base_semplice:  # il conto si mostra: Attacco − Difesa = danni
            colpo |= {"att": a, "dif": dif_b}
        if posizioni:  # lo scudo intero del turno e la posizione di chi è colpito
            colpo |= {"scudo": scudi0.get(b.uid, 0), "guardia": b.guardia}
        ev.insert(qui, colpo)
        if posizioni and b.guardia and b.vita <= 0 and n > prima:
            # chi cade in difesa ferma il colpo: l'avanzo non arriva alla base
            ev.append({"t": "argine", "uid": b.uid, "n": n - prima, "corsia": i.corsia})
        elif b.vita <= 0 and n > prima and not sua_base.caduta:  # l'avanzo sfonda alla base
            ev.append({"t": "sfonda", "uid": i.uid, "n": (n - prima) * _assedio(s),
                       "corsia": i.corsia})  # fmt: skip
            _danno_base(s, altro(i.lato), i.corsia, n - prima, ev)
        if b.contrattacco and fatti:
            _ferisci(s, i, fatti, ev, "contrattacco")
        if b.carta.passiva.tipo == "spine":
            _ferisci(s, i, b.carta.passiva.n, ev, "spine")
        if i.carta.passiva.tipo == "vampiro" and fatti:
            _cura(i, fatti // 2, ev)
        if i.carta.passiva.tipo == "spazza":
            for e in nemici(s, i):
                if e is not b:
                    spazzate.append((e, i.carta.passiva.n))
    for e, n in spazzate:
        _ferisci(s, e, n, ev, "spazza")
    _morti(s, ev)

    # 6. fine turno
    for i in carte_in_campo(s):
        pas = i.carta.passiva
        if pas.tipo == "rigenera":
            _cura(i, pas.n, ev)
        elif pas.tipo == "medico":
            feriti = [y for y in [i, *alleati(s, i)] if y.vita < y.vita_max]
            if feriti:
                _cura(min(feriti, key=lambda y: (y.vita - y.vita_max, y.uid)), pas.n, ev)
        elif pas.tipo == "guardiano":
            for y in alleati(s, i):
                _cura(y, pas.n, ev)
        elif pas.tipo == "riparatore":
            base = s.lati[i.lato].basi[i.corsia]
            ripara = min(pas.n, base.massimo - base.vita)
            if not base.caduta and ripara > 0:
                base.vita += ripara
                ev.append({"t": "ripara", "lato": i.lato, "corsia": i.corsia, "n": ripara})
        elif pas.tipo == "maledetto":
            _ferisci(s, i, s.regole.scala, ev, "maledetto")
    k = s.regole.scala
    for c in range(CORSIE):
        if s.poteri[c] in ("lava", "fonte"):
            for viva in [x for fila in s.campo[c] for x in fila if x is not None and x.vita > 0]:
                if s.poteri[c] == "fonte":
                    _cura(viva, k, ev)
                elif viva.vita > vita_minima(s.regole):  # mai sotto il minimo
                    _ferisci(s, viva, min(k, viva.vita - vita_minima(s.regole)), ev, "lava")
        for lato in (0, 1):
            base = s.lati[lato].basi[c]
            if base.caduta:
                continue
            if base.potere == "torre":
                if forti := _forti([y for y in s.campo[c][altro(lato)] if y is not None]):
                    _ferisci(s, forti[0], TORRE * k, ev, "torre")
            elif base.potere == "sorgente":
                for mia in s.campo[c][lato]:
                    if mia is not None:
                        _cura(mia, k, ev)
            elif base.potere == "accademia":
                L = s.lati[lato]
                if len(L.mano) < 3 and L.mazzo:
                    L.mano.append(L.mazzo.pop(0))
    _morti(s, ev)

    # 7. basi cadute, rimonta, fine partita
    for lato in (0, 1):
        L = s.lati[lato]
        for c, base in enumerate(L.basi):
            if base.caduta and not base.contata:
                base.contata = True
                L.bonus += RIMONTA_ENERGIA * (2 if base.potere == "santuario" else 1)
                if L.mazzo and len(L.mano) < MANO_MAX:
                    L.mano.append(L.mazzo.pop(0))
                ev.append({"t": "caduta_base", "lato": lato, "corsia": c})
    cadute = [sum(b.caduta for b in s.lati[lato].basi) for lato in (0, 1)]
    if max(cadute) >= 2 or s.turno >= s.regole.turni_max:
        _fine(s, cadute, ev)
        return ev

    s.turno += 1
    for lato in (0, 1):
        L = s.lati[lato]
        L.energia = _energia_del_turno(s, lato, L.energia - spesa[lato])
        if L.mazzo and len(L.mano) < MANO_MAX:
            L.mano.append(L.mazzo.pop(0))
    return ev


def _assedio(s: Stato) -> int:
    """Per quanto si moltiplicano i danni alle basi in questo turno."""
    return 2 if s.turno >= s.regole.assedio_dal else 1


def anteprima(s: Stato, lato: int, piano: Piano) -> list[dict[str, Any]]:
    """Gli eventi del turno se `lato` gioca `piano` e l'altro non fa nulla. Lo stato non cambia."""
    valida(s, lato, piano)
    copia = clona(s)
    piani = [Piano(), Piano()]
    piani[lato] = piano
    return gioca_turno(copia, piani[0], piani[1])


def _demolitore(i: Istanza) -> int:
    p = i.carta.passiva
    return p.n if p.tipo == "demolitore" else 0


def _fine(s: Stato, cadute: list[int], ev: list[dict[str, Any]]) -> None:
    s.finita = True
    if cadute[0] != cadute[1] and max(cadute) >= 2:
        s.vincitore = 0 if cadute[1] > cadute[0] else 1
    else:
        vita = [sum(max(b.vita, 0) for b in s.lati[lato].basi) for lato in (0, 1)]
        s.vincitore = None if vita[0] == vita[1] else (0 if vita[0] > vita[1] else 1)
    ev.append({"t": "fine", "vincitore": s.vincitore})


# ---------------------------------------------------------------- testi


def _danni(n: int) -> str:
    return f"{n} danno" if n == 1 else f"{n} danni"


def testo_pista(nome: str, regole: Regole) -> str:
    """La regola della pista (o il potere della base) coi numeri di queste regole."""
    k, vm = regole.scala, vita_minima(regole)
    if not regole.piste or (k == 1 and not regole.tributi):
        return POTERI.get(nome) or PISTE.get(nome, "")
    return {
        "torneo": "La prima carta che schieri qui ti fa pescare una carta."
        if regole.tributi
        else PISTE["torneo"],
        "lava": f"Fine turno: ogni carta qui perde {k} Vita (mai sotto {vm}).",
        "luna": f"La tua carta con più Attacco qui ha +{LUNA * k} Attacco.",
        "fonte": f"Fine turno: ogni carta qui recupera {k} Vita.",
        "palestra": f"Chi entra qui ha +{PALESTRA * k} Vita.",
    }.get(nome, "")


def testo_trappola(tipo: str, regole: Regole) -> str:
    k, vm = regole.scala, vita_minima(regole)
    if k == 1:
        return TRAPPOLE[tipo].testo
    return {
        "imboscata": f"Il primo nemico che entra in questa pista perde {TRAPPOLE[tipo].n * k} "
        "Vita.",
        "sostituzione": f"La prima tua carta che cadrebbe in questa pista resta a {vm} Vita.",
    }.get(tipo, TRAPPOLE[tipo].testo)


def testo_passiva(p: Abilita, k: int = 1) -> str:
    """`k`: la scala delle regole (i numeri della passiva sono già in scala)."""
    n = p.n
    vm = 100 if k > 1 else 1
    return {
        "furia": f"+{n} Attacco se la tua base della pista ha meno vita di quella nemica.",
        "solitario": f"+{n} Attacco se è la sola tua carta della pista.",
        "orgoglio": f"+{n} Attacco se nella pista c'è un nemico con più Vita.",
        "crescita": f"+{k} Attacco per ogni turno passato in campo (al massimo +{n}).",
        "assalto": f"+{n} Attacco nel turno in cui entra.",
        "maledetto": f"+{n} Attacco, ma a fine turno perde {k} Vita.",
        "ego": f"+{k} Attacco ogni {3 * k} Vita persa.",
        "aura_att": f"Le tue altre carte della pista hanno +{n} Attacco.",
        "aura_dif": f"Le tue altre carte della pista hanno +{n} Difesa.",
        "intimorisce": f"I nemici della pista hanno {n} Attacco in meno.",
        "rigenera": f"Fine turno: +{n} Vita.",
        "medico": f"Fine turno: +{n} Vita alla tua carta più ferita della pista.",
        "guardiano": f"Fine turno: +{n} Vita alle tue altre carte della pista.",
        "riparatore": f"Fine turno: +{n} vita alla tua base della pista (non oltre il massimo).",
        "spine": f"Chi la colpisce perde {n} Vita.",
        "perfora": "I suoi colpi non guardano la Difesa.",
        "vampiro": "Recupera metà dei danni che fa con i colpi.",
        "resiste": f"La prima volta che cadrebbe, resta a {vm} Vita.",
        "riflessi": f"Il primo colpo che riceve in ogni turno fa {_danni(n)} in meno.",
        "energia": "Quando entra: +1 energia al prossimo turno.",
        "pesca": "Quando entra: peschi una carta.",
        "spazza": f"Il suo colpo fa anche {_danni(n)} agli altri nemici della pista.",
        "fuga": "Se cade, torna in mano invece che nel mazzo.",
        "demolitore": f"I suoi colpi alla base fanno +{n}.",
        "fulmineo": "Può spostarsi e colpire nello stesso turno.",
        "lascito": "Quando cade: peschi una carta.",
        "baluardo": "In difesa, il primo colpo di ogni turno non può abbatterla.",
        "agguato": f"In difesa, la prima carta che la colpisce perde {n} Vita (una volta sola).",
        "ritorno": "Se la sacrifichi come tributo, torna in mano invece che nel mazzo.",
        "sprone": f"Quando cade: la tua carta con più Attacco della pista ha +{n} Attacco "
        "finché resta in campo.",
        "mano_blocca": "Dalla mano: scartala e un nemico in campo, in questo turno, non colpisce "
        "e non usa la mossa.",
        "mano_cura": f"Dalla mano: scartala e una tua carta in campo recupera {n} Vita.",
        "mano_riparo": f"Dalla mano: scartala e una tua carta in campo ha +{n} di scudo in "
        "questo turno.",
    }.get(p.tipo, "")


def testo_attiva(a: Abilita, k: int = 1) -> str:
    n = a.n
    t = {
        "colpo": f"{_danni(n)} a un nemico della pista.",
        "cecchino": f"{_danni(n)} a un nemico di qualsiasi pista.",
        "raffica": f"{_danni(n)} a ogni nemico della pista.",
        "stordisci": f"{_danni(n)} a un nemico della pista, che in questo turno non colpisce.",
        "assorbi": f"{_danni(n)} a un nemico della pista; recupera la Vita tolta.",
        "esegui": f"Un nemico della pista con {n} Vita o meno cade.",
        "sacrificio": f"{_danni(n)} a un nemico della pista, poi questa carta cade.",
        "cura": f"+{n} Vita a una tua carta della pista.",
        "cura_tutti": f"+{n} Vita a tutte le tue carte.",
        "ripristina": "Una tua carta della pista torna a Vita piena.",
        "scudo": f"Una tua carta della pista ha +{n} Difesa in questo turno.",
        "carica": f"+{n} Attacco in questo turno.",
        "provoca": f"In questo turno i nemici della pista colpiscono lei; +{n} Difesa.",
        "calma": f"In questo turno ogni colpo le fa al massimo {_danni(k)}.",
        "contrattacco": "In questo turno chi la colpisce subisce gli stessi danni.",
        "schiva": "In questo turno non viene colpita e non colpisce.",
        "balzo": "Va in un posto libero di qualsiasi pista e colpisce lo stesso.",
        "pesca": "Peschi una carta.",
        "energia": f"+{n} energia al prossimo turno.",
    }.get(a.tipo, "")
    if a.k:
        t += f" Perde {a.k} Vita."
    return t


def clona(s: Stato) -> Stato:
    """Copia veloce dello stato (le carte sono immutabili e si condividono)."""
    from dataclasses import replace as _r

    campo = [[[None if i is None else _r(i) for i in fila] for fila in c] for c in s.campo]
    lati = [
        Lato(list(L.mazzo), list(L.mano), [_r(b) for b in L.basi], L.energia, L.bonus)
        for L in s.lati
    ]
    return Stato(s.seed, lati, list(s.poteri), campo, s.turno, s.finita, s.vincitore,
                 s.prossimo_uid, s.forme, [set(u) for u in s.usate], s.regole,
                 list(s.favoriti), [set(t) for t in s.torneo],
                 [list(t) for t in s.trappole], [set(t) for t in s.trappole_usate])  # fmt: skip


def senza_trappole_rivali(s: Stato, lato: int) -> Stato:
    """La partita come la conosce `lato`: le trappole del rivale ci sono ma non si sa quali
    siano, quindi qui spariscono. La CPU ragiona su questa copia, così non sbircia."""
    t = clona(s)
    t.trappole[altro(lato)] = [None] * CORSIE
    return t
