"""Regole del Duello a basi 2 (prototipo milestone 70)."""

import random

from app.duello import basi2 as B
from app.duello.ai_basi2 import piano_pensato
from app.duello.schede_basi2 import SCHEDE, budget, carta2, forme2, valore

A = B.Abilita


def _carta(id: str, att: int, dif: int, pv: int, **kw: object) -> B.Carta2:
    return B.Carta2(id, id, "prova", 1, att, dif, pv, **kw)  # type: ignore[arg-type]


def _stato(mano0: list[B.Carta2], mano1: list[B.Carta2]) -> B.Stato:
    riempi = [_carta(f"r{k}", 1, 0, 1) for k in range(B.MAZZO)]
    s = B.nuovo(1, (mano0 + riempi)[: B.MAZZO], (mano1 + riempi)[: B.MAZZO], poteri=["-"] * 3)
    s.lati[0].mano, s.lati[1].mano = list(mano0), list(mano1)
    for L in s.lati:
        L.energia = 99
    return s


def _schiera(s: B.Stato, *posti: tuple[int, str, int, int]) -> None:
    piani: list[list[B.Schiera]] = [[], []]
    for lato, cid, corsia, posto in posti:
        piani[lato].append(B.Schiera(cid, corsia, posto))
    B.gioca_turno(s, B.Piano(tuple(piani[0])), B.Piano(tuple(piani[1])))
    for L in s.lati:
        L.energia = 99


def test_il_colpo_fa_attacco_meno_difesa_e_i_danni_restano() -> None:
    s = _stato([_carta("a", 6, 0, 20)], [_carta("b", 5, 2, 20)])
    _schiera(s, (0, "a", 0, 0), (1, "b", 0, 0))
    a, b = s.campo[0][0][0], s.campo[0][1][0]
    assert a is not None and b is not None
    assert b.vita == 20 - (6 - 2)
    assert a.vita == 20 - 5


def test_colpo_minimo_uno_e_chi_resta_in_piedi_protegge_la_base() -> None:
    s = _stato([_carta("a", 1, 0, 20), _carta("c", 3, 0, 20)], [_carta("b", 5, 9, 20)])
    _schiera(s, (0, "a", 0, 0), (0, "c", 0, 1), (1, "b", 0, 0))
    b = s.campo[0][1][0]
    assert b is not None and b.vita == 18  # due colpi da 1 (almeno 1): «c» colpisce lei
    assert s.lati[1].basi[0].vita == B.VITA_BASE  # finché è in piedi la base non si tocca


def test_se_il_difensore_cade_avanzo_e_colpi_dopo_vanno_alla_base() -> None:
    attaccanti = [_carta("a", 3, 0, 20), _carta("c", 3, 0, 20), _carta("d", 3, 0, 20)]
    s = _stato(attaccanti, [_carta("bulma", 1, 0, 2)])
    _schiera(s, (0, "a", 0, 0), (0, "c", 0, 1), (0, "d", 0, 2), (1, "bulma", 0, 0))
    assert s.campo[0][1][0] is None
    assert s.lati[1].basi[0].vita == B.VITA_BASE - (3 - 2) - 3 - 3


def test_chi_cade_prima_del_suo_colpo_non_colpisce() -> None:
    # turno 1: l'iniziativa è del lato 0, che colpisce per primo e abbatte il rivale
    s = _stato([_carta("a", 5, 0, 10)], [_carta("b", 5, 0, 4)])
    _schiera(s, (0, "a", 0, 0), (1, "b", 0, 0))
    a = s.campo[0][0][0]
    assert a is not None and a.vita == 10  # «b» è caduta prima di colpire
    assert s.campo[0][1][0] is None


def test_l_iniziativa_decide_chi_colpisce_prima_e_si_alterna() -> None:
    s = _stato([_carta("x", 1, 0, 1)], [_carta("y", 1, 0, 1)])
    _schiera(s)  # turno 1 a vuoto: al turno 2 l'iniziativa passa al lato 1
    s.lati[0].mano, s.lati[1].mano = [_carta("a", 5, 0, 4)], [_carta("b", 5, 0, 10)]
    _schiera(s, (0, "a", 0, 0), (1, "b", 0, 0))
    b = s.campo[0][1][0]
    assert b is not None and b.vita == 10
    assert s.campo[0][0][0] is None


def test_energia_3_poi_piu_2_e_quella_non_spesa_resta_tutta() -> None:
    m = [_carta(f"c{k}", 1, 0, 5) for k in range(B.MAZZO)]
    s = B.nuovo(1, m, m, poteri=["-"] * 3)
    assert s.lati[0].energia == 3
    for atteso in (5, 7, 9, 11):  # senza spendere niente l'energia cresce di 2 a turno, senza tetto
        B.gioca_turno(s, B.Piano(), B.Piano())
        assert s.lati[0].energia == atteso
    s.lati[0].mano[0] = B.Carta2("x", "x", "prova", 4, 1, 0, 5)
    B.gioca_turno(s, B.Piano((B.Schiera("x", 0, 0),)), B.Piano())
    assert s.lati[0].energia == 11 - 4 + 2


def test_le_abilita_non_guardano_la_difesa() -> None:
    zoro = _carta("z", 1, 0, 20, attiva=A("colpo", 5, 0))
    s = _stato([zoro], [_carta("t", 1, 9, 20)])
    _schiera(s, (0, "z", 0, 0), (1, "t", 0, 0))
    z, t = s.campo[0][0][0], s.campo[0][1][0]
    assert z is not None and t is not None
    B.gioca_turno(s, B.Piano((), (B.Ordine("abilita", z.uid, t.uid),)), B.Piano())
    assert t.vita == 20 - 1 - 1 - 5


def test_la_cura_non_supera_la_vita_piena() -> None:
    dottore = _carta("d", 1, 0, 10, attiva=A("cura", 9, 0))
    s = _stato([dottore], [])
    _schiera(s, (0, "d", 0, 0))
    d = s.campo[0][0][0]
    assert d is not None
    B.gioca_turno(s, B.Piano((), (B.Ordine("abilita", d.uid, d.uid),)), B.Piano())
    assert d.vita == 10


def test_trasformarsi_cambia_i_numeri_e_tiene_i_danni() -> None:
    base = _carta("g", 4, 0, 10)
    forma = B.Carta2("g--ss", "g", "prova", 3, 9, 2, 16, forma="Super Saiyan")
    s = _stato([base], [_carta("x", 3, 0, 30)])
    s.forme[0] = {"g": B.Forma2(forma, 2)}
    _schiera(s, (0, "g", 0, 0), (1, "x", 0, 0))
    g = s.campo[0][0][0]
    assert g is not None and g.vita == 7
    B.gioca_turno(s, B.Piano((), (B.Ordine("trasforma", g.uid),)), B.Piano())
    assert g.carta.att == 9 and g.vita == 7 + 6 - 1  # +6 dalla forma, poi il colpo (3 - 2)


def test_ogni_carta_sta_nel_budget_del_suo_costo() -> None:
    for id in SCHEDE:
        c = carta2(id, id)
        assert abs(valore(c) - budget(c.costo)) <= 1, id
        for f in forme2(c):
            assert abs(valore(f.carta) - budget(f.carta.costo)) <= 1, f.carta.id


def test_una_partita_tra_cpu_finisce() -> None:
    ids = list(SCHEDE)[:14]
    m = [carta2(i, i) for i in ids]
    s = B.nuovo(3, m, list(reversed(m)))
    r = random.Random(3)
    while not s.finita:
        B.gioca_turno(s, piano_pensato(s, 0, r), piano_pensato(s, 1, r))
    assert s.turno <= B.TURNI_MAX
