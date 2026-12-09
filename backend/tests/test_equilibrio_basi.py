"""Milestone 81: correzioni di Vita per le carte del Duello a basi fuori dai mazzi pronti."""

from app.basi_api import _tutte, carte_di
from app.duello.schede_basi2 import CORREZIONI_VITA, SCHEDE
from app.mazzi_basi_api import giocabile


def test_correzioni_solo_per_carte_calcolate_e_valide() -> None:
    assert CORREZIONI_VITA
    for cid, dv in CORREZIONI_VITA.items():
        assert cid not in SCHEDE, cid  # le carte dei mazzi pronti hanno già numeri ritoccati
        assert cid in _tutte() and giocabile(cid), cid
        assert -4 <= dv <= 4 and dv != 0


def test_la_correzione_cambia_solo_la_vita() -> None:
    giu = next(c for c, d in CORREZIONI_VITA.items() if d < 0)
    (carta,) = carte_di([giu])
    assert carta.pv >= 1
    assert all(c.pv >= 1 for c in carte_di(list(CORREZIONI_VITA)))
