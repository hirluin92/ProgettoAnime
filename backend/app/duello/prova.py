"""Duello sperimentale (Revisione 5 di «Inkiri. Abilità e trasformazioni»). Dati puri.

Solo qui valgono le schede dedicate: Luffy con le due forme a turni e una carta cambiata per
ciascuna delle quattro coppie di comuni (l'altra resta uguale, come termine di confronto).
Gli id delle carte non cambiano: collezioni e mazzi salvati restano validi. Fuori dal Duello
sperimentale tutte le carte usano la formula di sempre (`carte.carta_da`).
"""

from dataclasses import replace

from .carte import Carta

LUFFY = "monkey-d-luffy"
GEAR4 = "monkey-d-luffy--gear-4"
GEAR5 = "monkey-d-luffy--gear-5"
FORME_LUFFY = (GEAR4, GEAR5)

COSTO_GEAR4 = 2  # energia aggiuntiva, pagata nel turno in cui si trasforma
COSTO_GEAR5 = 3  # energia aggiuntiva, riservata nel turno dopo il preavviso
TURNO_GEAR4 = 4  # da questo turno
TURNO_GEAR5 = 5  # la trasformazione avviene da questo turno (preavviso dal turno prima)

# mossa «Al rivelarsi» e passiva «Continuo» che sostituiscono quelle del catalogo
# (costo e potenza restano quelli del catalogo, tranne Luffy e le sue forme)
SCHEDE: dict[str, dict[str, object]] = {
    LUFFY: {"costo": 3, "potenza": 4, "mossa": "capitano", "passiva": "-"},
    GEAR4: {"costo": COSTO_GEAR4, "potenza": 8, "mossa": "gear4", "passiva": "-"},
    GEAR5: {"costo": COSTO_GEAR5, "potenza": 7, "mossa": "gear5", "passiva": "-"},
    "usopp": {"mossa": "trappola"},  # confronto: tadashi-yamaguchi
    "finral-roulacase": {"mossa": "portale"},  # confronto: happy
    "nami": {"mossa": "temporale"},  # confronto: abel-walker
    "charmy-pappitson": {"mossa": "pozione"},  # confronto: lee-ju-hee
}

# quale carta cambiata ha bisogno di una corsia scelta dal giocatore
CON_CORSIA = {"trappola": "vicina", "portale": "vicina", "temporale": "qualsiasi"}

COPPIE: list[tuple[str, str]] = [
    ("usopp", "tadashi-yamaguchi"),
    ("finral-roulacase", "happy"),
    ("nami", "abel-walker"),
    ("charmy-pappitson", "lee-ju-hee"),
]

# Due mazzi pronti per una partita fra amici. Ognuno ha Luffy, due comuni cambiate e le due
# carte di confronto delle comuni cambiate dell'altro mazzo: invertendo i lati si provano tutte.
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
            "winry-rockbell",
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
            "broly",
            "piccolo",
        ],
    ),
}
ORDINE_MAZZI = ("ciurma", "presidio")


def carta_prova(c: Carta) -> Carta:
    """La carta con la sua scheda dedicata, se ne ha una; altrimenti invariata."""
    s = SCHEDE.get(c.id)
    if s is None:
        return c
    return replace(c, **s)  # type: ignore[arg-type]


def mazzo_prova(carte: list[Carta]) -> list[Carta]:
    """Un mazzo per il Duello sperimentale: le forme di Luffy non si giocano dalla mano."""
    return [carta_prova(c) for c in carte if c.id not in FORME_LUFFY]
