"""Milestone 62: il Duello a basi (motore puro e CPU)."""

import random

import pytest

from app.duello import basi as B
from app.duello.ai_basi import piano_cpu, piano_pensato
from app.duello.basi import Istanza, MossaNonValida, Ordine, Piano, Schiera, Stato
from app.duello.carte import Carta

VUOTO = Piano()


def c(id: str, p: int, costo: int = 1, mossa: str = "-", passiva: str = "-", m: int = 1,
      base: str | None = None) -> Carta:  # fmt: skip
    return Carta(id=id, nome=id, anime=id, arch="BRU", potenza=p, costo=costo, mossa=mossa,
                 passiva=passiva, magnitudo=m, base_id=base or id)  # fmt: skip


def mazzo(pref: str) -> list[Carta]:
    return [c(f"{pref}{k}", 2) for k in range(B.MAZZO)]


def tavolo(poteri: list[str] | None = None, **kw) -> Stato:  # type: ignore[no-untyped-def]
    s = B.nuovo(3, mazzo("a"), mazzo("b"), poteri=poteri or [B.NESSUN_POTERE] * 3, **kw)
    for L in s.lati:
        L.mano = []
    return s


def metti(s: Stato, lato: int, carta: Carta, corsia: int, posto: int) -> Istanza:
    i = Istanza(s.prossimo_uid, carta, lato, corsia, posto, carta.potenza, s.turno)
    s.prossimo_uid += 1
    s.campo[corsia][lato][posto] = i
    return i


def test_inizio_partita() -> None:
    s = B.nuovo(1, mazzo("a"), mazzo("b"))
    assert [len(L.mano) for L in s.lati] == [B.MANO_INIZIALE] * 2
    assert [L.energia for L in s.lati] == [2 + ("tempio" in s.poteri)] * 2
    assert len(set(s.poteri)) == 3 and all(p in B.POTERI for p in s.poteri)
    with pytest.raises(MossaNonValida, match="12"):
        B.nuovo(1, mazzo("a")[:8], mazzo("b"))


def test_energia_cresce_e_la_riserva_arriva_a_tre() -> None:
    s = tavolo()
    assert s.lati[0].energia == 2
    B.gioca_turno(s, VUOTO, VUOTO)  # non spende 2: le conserva
    assert s.turno == 2 and s.lati[0].energia == 3 + 2
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.lati[0].energia == 4 + B.RISERVA_MAX  # la riserva si ferma a 3
    s.turno = 8
    assert B.entrata_energia(s.turno) == B.ENERGIA_MAX


def test_tempio_da_energia_finche_la_base_regge() -> None:
    s = tavolo(["tempio", "-", "-"])
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.lati[0].energia == 3 + 3 + 1  # 2+1 non spesi al turno 1, poi 3 e il tempio


def test_si_schiera_pagando_energia() -> None:
    s = tavolo()
    s.lati[0].mano = [c("x", 3, costo=2), c("y", 3, costo=1)]
    with pytest.raises(MossaNonValida, match="energia"):
        B.valida(s, 0, Piano((Schiera("x", 0, 0), Schiera("y", 0, 1))))
    B.gioca_turno(s, Piano((Schiera("x", 0, 0),)), VUOTO)
    assert s.campo[0][0][0] is not None and s.campo[0][0][0].carta.id == "x"
    assert s.lati[0].energia == 3  # nulla avanzato


def test_colpo_di_fronte_e_caduta_in_fondo_al_mazzo() -> None:
    s = tavolo()
    a = metti(s, 0, c("forte", 8), 0, 0)
    b = metti(s, 1, c("debole", 3), 0, 0)
    ev = B.gioca_turno(s, VUOTO, VUOTO)
    assert a.vita == 8 - B.colpo_base(3)
    assert s.campo[0][1][0] is None and s.lati[1].mazzo[-1].id == "debole"
    assert any(e["t"] == "cade" and e["uid"] == b.uid for e in ev)


def test_la_base_si_colpisce_solo_a_corsia_vuota() -> None:
    s = tavolo()
    metti(s, 0, c("a", 4), 0, 0)
    n = metti(s, 1, c("n", 9), 0, 2)  # non è di fronte: viene colpito lui, non la base
    B.gioca_turno(s, VUOTO, VUOTO)
    assert n.vita == 9 - B.colpo_base(4) and s.lati[1].basi[0].vita == B.VITA_BASE
    s2 = tavolo()
    metti(s2, 0, c("a", 4), 1, 0)
    B.gioca_turno(s2, VUOTO, VUOTO)
    assert s2.lati[1].basi[1].vita == B.VITA_BASE - B.colpo_base(4)


def test_il_colpo_che_sfonda_va_alla_base() -> None:
    s = tavolo()
    metti(s, 0, c("a", 12), 2, 1)
    metti(s, 1, c("b", 2), 2, 1)
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.lati[1].basi[2].vita == B.VITA_BASE - (B.colpo_base(12) - 2)


def test_schiva_salva_la_carta_ma_il_colpo_va_alla_base() -> None:
    s = tavolo()
    metti(s, 0, c("a", 6), 0, 0)
    b = metti(s, 1, c("b", 4), 0, 0)
    B.gioca_turno(s, VUOTO, Piano(ordini=(Ordine("schiva", b.uid),)))
    assert b.vita == 4 and s.lati[1].basi[0].vita == B.VITA_BASE - B.colpo_base(6)
    with pytest.raises(MossaNonValida, match="due turni"):
        B.valida(s, 1, Piano(ordini=(Ordine("schiva", b.uid),)))


def test_difendi_prende_i_colpi_e_non_attacca() -> None:
    s = tavolo()
    metti(s, 0, c("a", 8), 0, 0)
    fragile = metti(s, 1, c("fragile", 2), 0, 0)
    scudo = metti(s, 1, c("scudo", 10), 0, 1)
    B.gioca_turno(s, VUOTO, Piano(ordini=(Ordine("difendi", scudo.uid, fragile.uid),)))
    assert fragile.vita == 2 and scudo.vita == 10 - B.colpo_base(8)


def test_attacca_sceglie_il_bersaglio() -> None:
    s = tavolo()
    a = metti(s, 0, c("a", 8), 0, 0)
    metti(s, 1, c("davanti", 9), 0, 0)
    dietro = metti(s, 1, c("dietro", 3), 0, 2)
    with pytest.raises(MossaNonValida, match="stessa corsia"):
        B.valida(s, 0, Piano(ordini=(Ordine("attacca", a.uid, a.uid),)))
    B.gioca_turno(s, Piano(ordini=(Ordine("attacca", a.uid, dietro.uid),)), VUOTO)
    assert s.campo[0][1][2] is None


def test_sposta_in_una_corsia_vicina() -> None:
    s = tavolo()
    a = metti(s, 0, c("a", 5), 0, 0)
    with pytest.raises(MossaNonValida, match="vicina"):
        B.valida(s, 0, Piano(ordini=(Ordine("sposta", a.uid, corsia=2, posto=0),)))
    B.gioca_turno(s, Piano(ordini=(Ordine("sposta", a.uid, corsia=1, posto=2),)), VUOTO)
    assert (a.corsia, a.posto) == (1, 2) and s.campo[1][0][2] is a and s.campo[0][0][0] is None


def test_passa_il_potere_tutto_a_un_amico_meta_agli_altri() -> None:
    s = tavolo(legami=frozenset({frozenset({"lee", "gai"})}))
    lee = metti(s, 0, c("lee", 6), 1, 0)
    gai = metti(s, 0, c("gai", 5), 1, 1)
    neji = metti(s, 0, c("neji", 5), 1, 2)
    B.gioca_turno(s, Piano(ordini=(Ordine("passa", lee.uid, gai.uid),)), VUOTO)
    assert gai.vita == 5 + 6 and s.campo[1][0][0] is None
    tenten = metti(s, 0, c("tenten", 4), 1, 0)
    B.gioca_turno(s, Piano(ordini=(Ordine("passa", tenten.uid, neji.uid),)), VUOTO)
    assert neji.vita == 5 + 2


def test_ritirata_torna_in_mano_e_da_energia() -> None:
    s = tavolo()
    a = metti(s, 0, c("a", 7, costo=4), 0, 0)
    B.gioca_turno(s, Piano(ordini=(Ordine("ritirata", a.uid),)), VUOTO)
    assert any(x.id == "a" for x in s.lati[0].mano) and s.campo[0][0][0] is None
    assert s.lati[0].energia == 3 + 2 + 1


def test_al_massimo_due_ordini_e_posti_liberi() -> None:
    s = tavolo()
    xs = [metti(s, 0, c(f"x{k}", 3), 0, k) for k in range(3)]
    with pytest.raises(MossaNonValida, match="2 ordini"):
        B.valida(s, 0, Piano(ordini=tuple(Ordine("ritirata", x.uid) for x in xs)))
    s.lati[0].mano = [c("y", 2)]
    with pytest.raises(MossaNonValida, match="occupato"):
        B.valida(s, 0, Piano((Schiera("y", 0, 1),)))
    B.valida(s, 0, Piano((Schiera("y", 0, 1),), (Ordine("ritirata", xs[1].uid),)))


def test_base_caduta_rimonta_e_vittoria_con_due_basi() -> None:
    s = tavolo()
    s.lati[1].basi[0].vita = 1
    s.lati[1].basi[1].vita = 1
    metti(s, 0, c("a", 4), 0, 0)
    ev = B.gioca_turno(s, VUOTO, VUOTO)
    assert any(e["t"] == "caduta_base" for e in ev) and not s.finita
    assert s.lati[1].energia == 3 + 2 + B.RIMONTA_ENERGIA and len(s.lati[1].mano) == 2
    metti(s, 0, c("b", 4), 1, 0)
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.finita and s.vincitore == 0


def test_assedio_raddoppia_e_al_limite_vince_chi_ha_piu_vita() -> None:
    s = tavolo()
    s.turno = B.ASSEDIO_DAL
    metti(s, 0, c("a", 4), 2, 0)
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.lati[1].basi[2].vita == B.VITA_BASE - 2 * B.colpo_base(4)
    s.turno = B.TURNI_MAX
    B.gioca_turno(s, VUOTO, VUOTO)
    assert s.finita and s.vincitore == 0


def test_poteri_torre_dojo_fortezza() -> None:
    s = tavolo(["torre", "dojo", "fortezza"])
    n = metti(s, 1, c("n", 9), 0, 0)
    s.lati[0].mano = [c("d", 3)]
    B.gioca_turno(s, Piano((Schiera("d", 1, 0),)), VUOTO)
    assert n.vita == 9 - B.TORRE
    assert s.campo[1][0][0] is not None and s.campo[1][0][0].vita == 3 + 1
    assert s.lati[0].basi[2].vita == B.VITA_BASE + 6


def test_effetti_all_ingresso_ora_possono_eliminare() -> None:
    s = tavolo()
    metti(s, 1, c("n", 2), 0, 0)
    s.lati[0].mano = [c("cecchino", 3, mossa="snipe", m=1)]
    ev = B.gioca_turno(s, Piano((Schiera("cecchino", 2, 0),)), VUOTO)
    assert s.campo[0][1][0] is None and any(e["t"] == "cade" for e in ev)


@pytest.mark.parametrize("pensa", [False, True])
def test_partite_intere_della_cpu(pensa: bool) -> None:
    from app.data_loader import load_carte_duello

    carte = sorted((x for x in load_carte_duello().values() if x.forma is None),
                   key=lambda x: x.id)  # fmt: skip
    gioca = piano_pensato if pensa else piano_cpu
    for seed in range(4):
        esiti = []
        for _ in range(2):  # stessa partita due volte: deterministica
            r = random.Random(seed)
            m0, m1 = r.sample(carte, B.MAZZO), r.sample(carte, B.MAZZO)
            s = B.nuovo(seed, m0, m1)
            while not s.finita:
                B.gioca_turno(s, gioca(s, 0, r), gioca(s, 1, r))
            esiti.append((s.turno, s.vincitore, [b.vita for b in s.lati[0].basi]))
        assert esiti[0] == esiti[1] and esiti[0][0] <= B.TURNI_MAX
