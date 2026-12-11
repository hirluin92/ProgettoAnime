"""Carte iniziali: la collezione di chi inizia.

Le partite danno Kiri e non carte (la collezione si riempie coi pacchetti), quindi senza un set di
partenza un giocatore nuovo avrebbe l'album vuoto e non potrebbe costruire un mazzo personale.
Il set è fisso (uguale per tutti), con carte comuni o rare e di costo basso, una per anime, e basta
per un mazzo valido (8 carte entro i limiti di `album.py`).
"""

from functools import lru_cache

from app.album import MAX_COSTO, MAZZO, VOTO_EPICA_DI_PRIMA
from app.duello_api import _tutte

NUMERO = 12
COSTO_MAX = 3


@lru_cache(maxsize=1)
def carte_iniziali() -> tuple[str, ...]:
    """Dodici carte comuni o rare, una per anime, senza caso: le più forti di costo 3 o meno."""
    per_anime: dict[str, tuple[int, int, str]] = {}  # (-rating, costo, id)
    for id_, (carta, _img) in _tutte().items():
        if carta.forma is not None or carta.costo > COSTO_MAX:
            continue
        if carta.rating >= VOTO_EPICA_DI_PRIMA:  # le comuni e le rare di prima della milestone 96
            continue
        chiave = (-carta.rating, carta.costo, id_)
        if carta.anime not in per_anime or chiave < per_anime[carta.anime]:
            per_anime[carta.anime] = chiave
    scelte = sorted(per_anime.values())[:NUMERO]
    ids = tuple(sorted(c[2] for c in scelte))
    costi = sorted(_tutte()[i][0].costo for i in ids)
    assert len(ids) == NUMERO and sum(costi[:MAZZO]) <= MAX_COSTO
    return ids
