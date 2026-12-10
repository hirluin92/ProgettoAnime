"""Milestone 89: la CPU del Duello a basi è onesta, dà valore all'energia e varia le carte."""

import random
from collections import Counter

from app.basi_api import carte_di, forme_a_caso
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI


def _partita(seed: int, turni: int) -> B.Stato:
    """Una partita vera Saiyan contro Ciurma portata avanti di qualche turno."""
    mazzi = [carte_di(MAZZI_PRONTI_BASI[k][1]) for k in ("saiyan", "ciurma")]
    r = random.Random(seed)
    s = B.nuovo(seed, *mazzi, forme=[forme_a_caso(m, r) for m in mazzi])
    for _ in range(turni):
        if s.finita:
            break
        B.gioca_turno(s, AI.piano_pensato(s, 0, r), AI.piano_pensato(s, 1, r))
    return s


def test_la_cpu_non_guarda_la_mano_ne_le_forme_del_rivale() -> None:
    """Cambiando ciò che il rivale tiene nascosto, il piano della CPU resta identico."""
    provati = 0
    for seed in range(12):
        s = _partita(seed, 2 + seed % 5)
        if s.finita:
            continue
        altro = B.clona(s)
        # il rivale (lato 0) con un'altra mano e senza forme da prendere: la CPU (lato 1) non lo sa
        altro.lati[0].mano = list(reversed(altro.lati[0].mazzo))[: len(s.lati[0].mano)]
        altro.forme = [{}, s.forme[1]]
        assert [c.id for c in altro.lati[0].mano] != [c.id for c in s.lati[0].mano]
        assert AI.piano_pensato(s, 1, random.Random(seed)) == AI.piano_pensato(
            altro, 1, random.Random(seed)
        )
        provati += 1
    assert provati >= 8


def test_cio_che_vede_non_tocca_la_partita_vera() -> None:
    s = _partita(3, 3)
    mano, forme = list(s.lati[0].mano), dict(s.forme[0])
    v = AI.cio_che_vede(s, 1)
    assert v.lati[0].mano == [] and v.forme[0] == {} and v.forme[1] == s.forme[1]
    assert s.lati[0].mano == mano and s.forme[0] == forme  # la partita vera resta com'era
    assert len(v.lati[1].mano) == len(s.lati[1].mano)  # le proprie carte le conosce


def test_l_energia_rimasta_vale() -> None:
    s = _partita(1, 2)
    base = AI.valuta(s, 0)
    s.lati[0].energia += 2
    assert AI.valuta(s, 0) == base + 2 * AI.PESO_ENERGIA
    assert AI.valuta(s, 1) == -(base + 2 * AI.PESO_ENERGIA)


def test_a_pari_costo_non_sceglie_in_ordine_alfabetico() -> None:
    """Con due carte dello stesso costo in mano e un posto solo pagabile, escono tutte e due."""

    def carta(cid: str) -> B.Carta2:
        return B.Carta2(cid, cid, "attaccante", 3, 3, 1, 8)

    riempi = [B.Carta2(f"r{k}", f"r{k}", "attaccante", 9, 1, 0, 1) for k in range(B.MAZZO)]
    uscite: Counter[str] = Counter()
    for seed in range(60):
        s = B.nuovo(seed, riempi, riempi, poteri=["-"] * 3)
        s.lati[0].mano = [carta("aaa"), carta("zzz")]
        s.lati[0].energia = 3
        (x,) = AI.schiera(s, 0, random.Random(seed))
        uscite[x.carta] += 1
    assert uscite["aaa"] >= 15 and uscite["zzz"] >= 15, uscite
