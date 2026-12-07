"""Duello sperimentale («Inkiri. Abilità e trasformazioni», Rev. 5, e piano del Duello, punto 2).

Dati puri. Solo qui valgono le schede dedicate: le famiglie con le forme e una carta cambiata per
ciascuna delle quattro coppie di comuni (l'altra resta uguale, come termine di confronto).
Gli id delle carte non cambiano: collezioni e mazzi salvati restano validi. Fuori dal Duello
sperimentale tutte le carte usano la formula di sempre (`carte.carta_da`).

Una forma si raggiunge per due strade:
- **evoluzione**: si schiera la base e poi, dal turno dopo, si paga il supplemento (subito, oppure
  annunciandola: in quel caso il rivale la vede e il supplemento si paga il turno dopo);
- **ingresso diretto**: la forma è nel mazzo e si gioca dalla mano al costo pieno.
Nel mazzo c'è una sola versione per famiglia. Le regole stanno tutte in `FAMIGLIE`: per una
nuova famiglia (Goku, Vegeta, Naruto…) basta aggiungere una voce, il motore non cambia.
"""

from dataclasses import dataclass, replace

from .carte import Carta


@dataclass(frozen=True)
class Forma:
    id: str  # id della forma nella collezione (es. «monkey-d-luffy--gear-5»)
    azione: str  # codice dell'azione sul campo: la mossa si scrive «!<azione>|<uid>…»
    dal_turno: int  # da questo turno la forma può essere in campo (per entrambe le strade)
    # evoluzione dalla base già in campo da almeno un turno
    supplemento: int  # energia aggiuntiva
    preavviso: bool  # True: si annuncia il turno prima e il supplemento si riserva al turno dopo
    potenza_evoluta: int
    # effetto al trasformarsi sul campo:
    #   «salto»: la forma può balzare in una corsia adiacente (es. Gear 4)
    #   «scambio»: dopo il preavviso scambia di corsia due alleati (es. Gear 5)
    #   «colpo»: −2 al nemico più forte della corsia (es. Super Saiyan)
    #   «orgoglio»: +2 se nella corsia c'è un nemico più forte della forma (es. Super Saiyan Blue)
    #   «condivisione»: +1 a ogni altro alleato della corsia (es. Modalità Kurama)
    #   «energia»: +1 energia al turno dopo (es. Modalità Eremita)
    #   «-»: nessuno
    effetto_evoluzione: str
    # ingresso diretto dalla mano
    costo_diretto: int
    potenza_diretta: int
    effetto_diretto: str = "-"  # per ora nessuna forma ha un effetto quando entra dalla mano
    attesa: int = 1  # turni in campo della base prima di poter evolvere (Eremita: 2)
    passiva: str = "-"  # passiva della forma, con entrambe le strade (es. «schivata»)


@dataclass(frozen=True)
class Famiglia:
    base: str  # id della carta base
    costo: int  # scheda della base nel Duello sperimentale
    potenza: int
    forme: tuple[Forma, ...]
    mossa: str = "evolve"  # testo della base (Luffy: «capitano»)


LUFFY = "monkey-d-luffy"
GEAR4 = "monkey-d-luffy--gear-4"
GEAR5 = "monkey-d-luffy--gear-5"
GOKU = "son-goku"
SUPER_SAIYAN = "son-goku--super-saiyan"
ULTRA_ISTINTO = "son-goku--ultra-istinto"
VEGETA = "vegeta"
SUPER_SAIYAN_BLUE = "vegeta--super-saiyan-blue"
NARUTO = "naruto-uzumaki"
EREMITA = "naruto-uzumaki--eremita"
KURAMA = "naruto-uzumaki--modalita-kurama"

FAMIGLIE: dict[str, Famiglia] = {
    LUFFY: Famiglia(
        base=LUFFY,
        costo=3,
        potenza=4,
        forme=(
            Forma(GEAR4, "gear4", dal_turno=4, supplemento=2, preavviso=False,
                  potenza_evoluta=8, effetto_evoluzione="salto",
                  costo_diretto=5, potenza_diretta=8),
            Forma(GEAR5, "gear5", dal_turno=5, supplemento=3, preavviso=True,
                  potenza_evoluta=7, effetto_evoluzione="scambio",
                  costo_diretto=6, potenza_diretta=10),  # 10: valore da collaudare
        ),
        mossa="capitano",
    ),
    # Secondo gruppo (piano del Duello, punto 3): valori di prova, da collaudare.
    # Goku: Super Saiyan subito e colpisce; Ultra Istinto si vede arrivare ma schiva.
    GOKU: Famiglia(
        base=GOKU,
        costo=3,
        potenza=4,
        forme=(
            Forma(SUPER_SAIYAN, "super_saiyan", dal_turno=3, supplemento=2, preavviso=False,
                  potenza_evoluta=7, effetto_evoluzione="colpo",
                  costo_diretto=5, potenza_diretta=7),
            Forma(ULTRA_ISTINTO, "ultra_istinto", dal_turno=5, supplemento=3, preavviso=True,
                  potenza_evoluta=8, effetto_evoluzione="-",
                  costo_diretto=6, potenza_diretta=9, passiva="schivata"),
        ),
    ),
    # Vegeta: una forma sola, che rende di più contro chi è più forte.
    VEGETA: Famiglia(
        base=VEGETA,
        costo=3,
        potenza=5,
        forme=(
            Forma(SUPER_SAIYAN_BLUE, "super_saiyan_blue", dal_turno=4, supplemento=2,
                  preavviso=False, potenza_evoluta=8, effetto_evoluzione="orgoglio",
                  costo_diretto=5, potenza_diretta=8),
        ),
    ),
    # Naruto: Eremita chiede pazienza (due turni fermo) invece di energia; Kurama dà forza
    # alla corsia.
    NARUTO: Famiglia(
        base=NARUTO,
        costo=2,
        potenza=3,
        forme=(
            Forma(EREMITA, "eremita", dal_turno=3, supplemento=0, preavviso=False,
                  potenza_evoluta=6, effetto_evoluzione="energia",
                  costo_diretto=4, potenza_diretta=6, attesa=2),
            Forma(KURAMA, "kurama", dal_turno=5, supplemento=3, preavviso=False,
                  potenza_evoluta=8, effetto_evoluzione="condivisione",
                  costo_diretto=5, potenza_diretta=8),
        ),
    ),
}  # fmt: skip

FORME: dict[str, Forma] = {f.id: f for fam in FAMIGLIE.values() for f in fam.forme}
AZIONI: dict[str, Forma] = {f.azione: f for f in FORME.values()}
FAMIGLIA_DI: dict[str, str] = {
    **{b: b for b in FAMIGLIE},
    **{f.id: b for b, fam in FAMIGLIE.items() for f in fam.forme},
}
FORME_LUFFY = (GEAR4, GEAR5)

# compatibilità con i nomi della prima versione (Rev. 5)
COSTO_GEAR4 = FORME[GEAR4].supplemento
COSTO_GEAR5 = FORME[GEAR5].supplemento
TURNO_GEAR4 = FORME[GEAR4].dal_turno
TURNO_GEAR5 = FORME[GEAR5].dal_turno

# mossa «Al rivelarsi» e passiva «Continuo» delle comuni cambiate (costo e potenza restano
# quelli del catalogo)
SCHEDE: dict[str, dict[str, object]] = {
    "usopp": {"mossa": "trappola"},  # confronto: tadashi-yamaguchi
    "finral-roulacase": {"mossa": "portale"},  # confronto: happy
    "nami": {"mossa": "temporale"},  # confronto: abel-walker
    "charmy-pappitson": {"mossa": "pozione"},  # confronto: lee-ju-hee
}

# Milestone 60: funzioni di ingegno, sostegno e tecnica (CENSIMENTO_PROPOSTE.md, sezione 3).
# Nami (temporale) e Usopp (trappola) le avevano già. Valori di prova, da collaudare.
SCHEDE.update(
    {
        "l-lawliet": {"costo": 3, "potenza": 4, "mossa": "deduzione", "passiva": "-"},
        "light-yagami": {"costo": 3, "potenza": 5, "mossa": "quaderno", "passiva": "-"},
        "shikamaru-nara": {"costo": 3, "potenza": 5, "mossa": "ombra", "passiva": "-"},
        "kenma-kozume": {"costo": 2, "potenza": 3, "mossa": "regia", "passiva": "-"},
        "tobio-kageyama": {"costo": 3, "potenza": 5, "mossa": "alzata", "passiva": "-"},
        "bulma": {"costo": 1, "potenza": 2, "mossa": "capsula", "passiva": "energy"},
        "orihime-inoue": {"costo": 3, "potenza": 5, "mossa": "scudo", "passiva": "-"},
        "aoi-todo": {"costo": 4, "potenza": 7, "mossa": "boogie", "passiva": "-"},
        "kento-nanami": {"costo": 4, "potenza": 6, "mossa": "-", "passiva": "straordinario"},
        "levi-ackerman": {"costo": 5, "potenza": 9, "mossa": "taglio", "passiva": "-"},
        "kisuke-urahara": {"costo": 4, "potenza": 7, "mossa": "contromossa", "passiva": "-"},
        "erwin-smith": {"costo": 3, "potenza": 5, "mossa": "-", "passiva": "comando"},
        "shoko-ieiri": {"costo": 2, "potenza": 3, "mossa": "-", "passiva": "cura"},
    }
)
FUNZIONI_INGEGNO = ("l-lawliet", "light-yagami", "shikamaru-nara", "kenma-kozume",
                    "tobio-kageyama", "bulma", "orihime-inoue", "aoi-todo", "kento-nanami",
                    "levi-ackerman", "kisuke-urahara", "erwin-smith", "shoko-ieiri", "nami",
                    "usopp")  # fmt: skip

# mosse che creano un segnale pubblico per il turno dopo (o, per i bonus d'ingresso, già per
# questo turno) e mosse che il motore risolve subito con un evento «funzione»
SEGNALI = ("trappola", "portale", "temporale", "pozione", "quaderno", "alzata")
BONUS_INGRESSO = {"pozione": 2, "alzata": 3}  # il primo alleato giocato lì dopo la carta
FUNZIONI = ("deduzione", "ombra", "capsula", "scudo", "boogie", "taglio", "contromossa")
TAGLIO = 3  # Levi
QUADERNO = 3  # Light
STRAORDINARIO, STRAORDINARIO_DAL = 3, 5  # Nanami: +3 dal turno 5

# quale carta cambiata ha bisogno di una corsia scelta dal giocatore
CON_CORSIA = {
    "trappola": "vicina",
    "portale": "vicina",
    "temporale": "qualsiasi",
    "quaderno": "qualsiasi",
}

COPPIE: list[tuple[str, str]] = [
    ("usopp", "tadashi-yamaguchi"),
    ("finral-roulacase", "happy"),
    ("nami", "abel-walker"),
    ("charmy-pappitson", "lee-ju-hee"),
]

# Due mazzi pronti per una partita fra amici. Ognuno ha Luffy, due comuni cambiate e le due
# carte di confronto delle comuni cambiate dell'altro mazzo: invertendo i lati si provano tutte.
# Il primo posto è la versione di Luffy: ogni giocatore la sceglie in lobby (`con_versione`).
MAZZI_PRONTI: dict[str, tuple[str, list[str]]] = {
    "ciurma": (
        "Ciurma mobile",
        [
            LUFFY,
            "roronoa-zoro",
            "usopp",
            "nami",
            "happy",
            "lee-ju-hee",
            "kenma-kozume",
            "shikamaru-nara",
        ],
    ),
    "presidio": (
        "Presidio",
        [
            LUFFY,
            "bulma",
            "finral-roulacase",
            "charmy-pappitson",
            "tadashi-yamaguchi",
            "abel-walker",
            "orihime-inoue",
            "aoi-todo",
        ],
    ),
}
ORDINE_MAZZI = ("ciurma", "presidio")


def versioni(famiglia: str) -> list[str]:
    """Le versioni di una famiglia che si possono mettere nel mazzo: base e forme."""
    fam = FAMIGLIE[famiglia]
    return [fam.base, *(f.id for f in fam.forme)]


def con_versione(ids: list[str], versione: str) -> list[str]:
    """Il mazzo pronto con la versione scelta (di qualsiasi famiglia) al posto della sua carta
    di famiglia: nei mazzi pronti c'è un posto per una famiglia con le forme."""
    if versione not in FAMIGLIA_DI:
        raise ValueError(f"versione sconosciuta: {versione}")
    out, messo = [], False
    for c in ids:
        if c in FAMIGLIA_DI and not messo:
            out.append(versione)
            messo = True
        elif c != versione:
            out.append(c)
    return out


def tutte_le_versioni() -> list[str]:
    """Tutte le versioni che si possono mettere nel posto di famiglia dei mazzi pronti."""
    return [v for fam in FAMIGLIE for v in versioni(fam)]


def carta_prova(c: Carta) -> Carta:
    """La carta con la sua scheda dedicata (una forma: la versione da giocare dalla mano)."""
    fam = FAMIGLIE.get(c.id)
    if fam is not None:
        return replace(c, costo=fam.costo, potenza=fam.potenza, mossa=fam.mossa, passiva="-")
    f = FORME.get(c.id)
    if f is not None:
        return replace(
            c, costo=f.costo_diretto, potenza=f.potenza_diretta, mossa="diretta", passiva=f.passiva
        )
    s = SCHEDE.get(c.id)
    if s is None:
        return c
    return replace(c, **s)  # type: ignore[arg-type]


def carta_evoluta(c: Carta) -> Carta:
    """La forma raggiunta evolvendo la base sul campo (il costo è il supplemento)."""
    f = FORME[c.id]
    return replace(
        c, costo=f.supplemento, potenza=f.potenza_evoluta, mossa=f.azione, passiva=f.passiva
    )


def conflitti(ids: list[str]) -> list[str]:
    """Le famiglie con più di una versione nel mazzo, spiegate (lista vuota = nessun conflitto)."""
    out: list[str] = []
    for fam in FAMIGLIE:
        presenti = [c for c in ids if FAMIGLIA_DI.get(c) == fam]
        if len(presenti) > 1:
            out.append(
                f"{len(presenti)} versioni della stessa famiglia ({', '.join(presenti)}): "
                "nel Duello sperimentale se ne tiene una sola, le altre forme si raggiungono "
                "evolvendo la base sul campo"
            )
    return out


def adatta(ids: list[str], tieni: dict[str, str], sostituti: list[str]) -> list[str]:
    """Una copia del mazzo valida per il formato: per ogni famiglia in conflitto resta la versione
    scelta in `tieni` (famiglia -> versione; se manca, la prima nel mazzo) e i posti liberati vanno
    ai `sostituti`, nell'ordine, così il mazzo resta di 8 carte. Il mazzo originale non cambia."""
    out: list[str] = []
    tenute: set[str] = set()
    liberi = 0
    for c in ids:
        fam = FAMIGLIA_DI.get(c)
        if fam is None:
            out.append(c)
            continue
        scelta = tieni.get(fam) or next(x for x in ids if FAMIGLIA_DI.get(x) == fam)
        if c == scelta and fam not in tenute:
            out.append(c)
            tenute.add(fam)
        else:
            liberi += 1
    nuovi = [s for s in sostituti if s not in out and s not in FAMIGLIA_DI][:liberi]
    if len(nuovi) < liberi:
        raise ValueError("servono altre carte per sostituire le versioni tolte")
    return out + nuovi


def mazzo_prova(carte: list[Carta]) -> list[Carta]:
    """Un mazzo per il Duello sperimentale: le schede dedicate, una versione per famiglia."""
    err = conflitti([c.id for c in carte])
    if err:
        raise ValueError("; ".join(err))
    return [carta_prova(c) for c in carte]


# ---------- Upgrade A: tecniche dichiarate e finte ----------
@dataclass(frozen=True)
class RegoleTecnica:
    """Una tecnica si prepara su una corsia dove hai già una carta: il rivale vede il segnale,
    non sa se è vera. Vera: il turno dopo, a fine turno, riduce il nemico più forte della
    corsia. Finta: stesso costo, nessun effetto (serve a far cambiare mossa al difensore)."""

    preparazione: int = 1  # energia, uguale per vera e finta
    danno: int = 3
    dal_turno: int = 2  # si prepara dal turno 2 al 5 (scatta dal 3 al 6)
    al_turno: int = 5
    massimo: int = 2  # tecniche (vere o finte) per partita, una alla volta


TECNICA = RegoleTecnica()


# ---------- Upgrade B: risveglio conquistato ----------
@dataclass(frozen=True)
class RegoleRisveglio:
    """Al posto dell'annuncio: un contatore pubblico che cresce di `per_corsia` per ogni corsia
    in cui sei in svantaggio a fine turno. Arrivato a `soglia`, le forme che di solito si
    annunciano (es. Gear 5, Ultra Istinto) si attivano subito, senza preavviso né turno minimo,
    pagando il loro supplemento."""

    soglia: int = 3
    per_corsia: int = 1


RISVEGLIO = RegoleRisveglio()


# ---------- Upgrade C: arene trasformabili ----------
@dataclass(frozen=True)
class RegoleArena:
    """A fine turno `turno_scelta` chi è in vantaggio nella corsia centrale sceglie, nel turno
    dopo, la forma dell'arena (ponte o porto): vale da quel turno per tutti e due."""

    turno_scelta: int = 3
    costo_ponte: int = 1
    energia_porto: int = 1


ARENA = RegoleArena()
SCELTE_ARENA: tuple[str, ...] = ("ponte", "porto")  # opzione 0 e 1 dell'azione «!arena»
CENTRO = 1


# ---------- Upgrade E: staffetta due contro due ----------
@dataclass(frozen=True)
class RegoleStaffetta:
    """Ogni lato è una squadra di due, con mani separate: ai turni dispari gioca il primo, ai
    pari il secondo, sulle stesse corsie e con la stessa energia del lato. Chi è di turno può
    passare una carta della sua mano al compagno pagando `costo_passaggio` energia."""

    costo_passaggio: int = 1
    passaggi_per_turno: int = 1


STAFFETTA = RegoleStaffetta()
