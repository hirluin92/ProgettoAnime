"""Milestone 67: le trasformazioni dei campioni nel Duello a basi."""

import pytest

from app.data_loader import load_carte_duello
from app.duello import basi as B
from app.duello.basi import Forma, MossaNonValida, Ordine, Piano
from app.duello.forme_basi import FORME_BASI, forma_basi, scheda
from app.duello.mazzi_basi import CAMPIONI_BASI, in_basi
from tests.test_duello_basi import VUOTO, c, metti, tavolo

GOKU = c("goku", 11, costo=6)
SSJ = c("goku--ssj", 14, costo=8, passiva="rage", m=2, base="goku")


def forma(carta=SSJ, suppl=2, aumento=3, annuncio=False, effetto="-", n=0, attesa=1) -> Forma:  # type: ignore[no-untyped-def]  # noqa: E501
    return Forma(carta, suppl, aumento, annuncio, effetto, n, attesa)


def con_forma(f: Forma, energia: int = 6):  # type: ignore[no-untyped-def]
    s = tavolo(forme=[{"goku": f}, {}])
    s.turno = 5
    for L in s.lati:
        L.energia = energia
    return s


def test_trasformarsi_costa_energia_e_un_ordine_e_alza_la_vita_tenendo_i_danni() -> None:
    s = con_forma(forma())
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    g.vita = 5  # ferito
    piano = Piano(ordini=(Ordine("trasforma", g.uid),))
    assert B.costo_piano(s, 0, piano) == 2
    ev = B.gioca_turno(s, piano, VUOTO)
    assert g.carta.id == "goku--ssj" and g.base is GOKU
    assert g.vita == 8  # 5 + 3, i danni restano
    assert any(e["t"] == "trasforma" and e["nome"] is None for e in ev)  # carta di prova
    assert s.lati[0].energia == B.entrata_energia(6) + 3  # riserva: 6 - 2 = 4, al massimo 3


def test_requisiti_della_trasformazione() -> None:
    s = con_forma(forma())
    g = metti(s, 0, GOKU, 1, 1)  # entrata in questo turno
    with pytest.raises(MossaNonValida, match="turno prima"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid),)))
    g.entrata = 4
    with pytest.raises(MossaNonValida, match="non si annuncia"):
        B.valida(s, 0, Piano(ordini=(Ordine("annuncia", g.uid),)))
    altro = metti(s, 0, c("x", 5), 0, 0)
    with pytest.raises(MossaNonValida, match="forma"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", altro.uid),)))
    s.lati[0].energia = 1
    with pytest.raises(MossaNonValida, match="energia"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid),)))


def test_attesa_di_due_turni() -> None:
    s = con_forma(forma(suppl=0, attesa=2))
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    with pytest.raises(MossaNonValida, match="2 turni"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid),)))
    g.entrata = 3
    B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid),)))


def test_una_volta_sola_anche_dopo_la_ritirata() -> None:
    s = con_forma(forma())
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    B.gioca_turno(s, Piano(ordini=(Ordine("trasforma", g.uid),)), VUOTO)
    with pytest.raises(MossaNonValida):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid),)))
    B.gioca_turno(s, Piano(ordini=(Ordine("ritirata", g.uid),)), VUOTO)
    assert GOKU in s.lati[0].mano  # torna la carta di partenza, non la forma
    g2 = metti(s, 0, GOKU, 1, 1)
    g2.entrata = 1
    with pytest.raises(MossaNonValida, match="forma"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g2.uid),)))


def test_la_forma_che_cade_torna_nel_mazzo_come_base() -> None:
    s = con_forma(forma())
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    g.vita = 1
    metti(s, 1, c("grosso", 30), 1, 1)
    B.gioca_turno(s, Piano(ordini=(Ordine("trasforma", g.uid),)), VUOTO)
    assert s.campo[1][0][1] is None
    assert s.lati[0].mazzo[-1] is GOKU and s.lati[0].cadute[-1] == "goku"


def test_annuncio_visto_poi_trasformazione_da_sola_al_turno_dopo() -> None:
    s = con_forma(forma(suppl=3, annuncio=True))
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    ev = B.gioca_turno(s, Piano(ordini=(Ordine("annuncia", g.uid),)), VUOTO)
    assert any(e["t"] == "annuncia" for e in ev)
    assert g.base is None and g.annuncio == 5
    assert s.lati[0].energia == B.entrata_energia(6) + 3  # pagato subito: 6 - 3 = 3 in riserva
    ev = B.gioca_turno(s, VUOTO, VUOTO)  # nessun ordine: si trasforma da sola
    assert ev[1]["t"] == "trasforma" and g.carta is SSJ and g.vita == 14


def test_annuncio_perso_se_la_carta_cade_prima() -> None:
    s = con_forma(forma(suppl=3, annuncio=True))
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    metti(s, 1, c("grosso", 30), 1, 1)
    B.gioca_turno(s, Piano(ordini=(Ordine("annuncia", g.uid),)), VUOTO)
    assert s.campo[1][0][1] is None  # caduta nel turno dell'annuncio
    assert "goku" in s.usate[0]


def test_effetti_al_trasformarsi() -> None:
    def prova(effetto: str, n: int):  # type: ignore[no-untyped-def]
        s = con_forma(forma(effetto=effetto, n=n))
        g = metti(s, 0, GOKU, 1, 1)
        g.entrata = 4
        a = metti(s, 0, c("amico", 4), 1, 0)
        f = metti(s, 1, c("fronte", 9), 1, 1)
        d = metti(s, 1, c("debole", 3), 1, 2)
        lontano = metti(s, 1, c("lontano", 20), 0, 0)
        s.lati[1].energia = 0
        ev = B.gioca_turno(s, Piano(ordini=(Ordine("trasforma", g.uid),)), VUOTO)
        danni = {e["uid"]: e["n"] for e in ev if e["t"] == "danno" and ev.index(e) < 6}
        return s, g, a, f, d, lontano, danni

    _, _, _, f, d, _, danni = prova("aoe", 2)
    assert danni.get(f.uid) == 2 and danni.get(d.uid) == 2
    _, _, _, f, d, lontano, danni = prova("multi", 1)
    assert set(danni) == {lontano.uid, f.uid, d.uid}
    _, _, _, f, _, _, danni = prova("colpo", 4)
    assert danni == {f.uid: 4}
    _, _, _, _, d, _, danni = prova("debole", 3)
    assert danni == {d.uid: 3}
    _, _, _, f, _, _, danni = prova("fronte", 3)
    assert danni == {f.uid: 3}
    s, _, a, _, _, _, _ = prova("buff", 2)
    assert a.vita >= 4 + 2 - B.colpo_base(9)  # +2, poi i colpi del turno
    s, *_ = prova("energia", 0)
    assert s.lati[0].energia == B.entrata_energia(6) + 3 + 1


def test_salto_di_gear_4() -> None:
    s = con_forma(forma(effetto="salto"))
    g = metti(s, 0, GOKU, 1, 1)
    g.entrata = 4
    with pytest.raises(MossaNonValida, match="vicina"):
        B.valida(s, 0, Piano(ordini=(Ordine("trasforma", g.uid, corsia=1, posto=0),)))
    B.gioca_turno(s, Piano(ordini=(Ordine("trasforma", g.uid, corsia=2, posto=0),)), VUOTO)
    assert s.campo[2][0][0] is g and g.corsia == 2


def test_passive_nuove() -> None:
    s = tavolo()
    s.turno = 2
    nem = metti(s, 1, c("n", 10), 0, 0)
    m = metti(s, 0, c("m", 8, passiva="maledetto", m=2), 0, 0)
    assert B.colpo(s, m, nem) == B.colpo_base(8) + 2
    o = metti(s, 0, c("o", 8, passiva="orgoglio", m=2), 0, 1)
    assert B.colpo(s, o, nem) == B.colpo_base(8) + 2  # c'è un nemico più forte
    e = metti(s, 0, c("e", 12, passiva="ego"), 0, 2)
    e.vita = 6
    assert B.colpo(s, e, nem) == B.colpo_base(6) + 2  # 6 vita persa
    m2 = metti(s, 0, c("m2", 8, passiva="maledetto", m=2), 2, 0)  # da solo: colpisce la base
    u = metti(s, 0, c("u", 9, passiva="ultra"), 1, 0)
    metti(s, 1, c("a1", 20), 1, 0)
    ev = B.gioca_turno(s, VUOTO, VUOTO)
    assert any(x["t"] == "danno" and x["uid"] == u.uid and x.get("schivata") for x in ev)
    assert m2.vita == 7  # maledetto: perde 1 a fine turno
    assert any(x["t"] == "danno" and x["uid"] == m2.uid and x.get("maledetto") for x in ev)
    ev = B.gioca_turno(s, VUOTO, VUOTO)  # Ultra Istinto schiva di nuovo al turno dopo
    assert any(x["t"] == "danno" and x["uid"] == u.uid and x.get("schivata") for x in ev)


def test_schede_valide_per_i_campioni_dei_mazzi_pronti() -> None:
    cat = load_carte_duello()
    campioni = {i for cs in CAMPIONI_BASI.values() for i in cs}
    assert set(FORME_BASI) == campioni
    for base_id, opz in FORME_BASI.items():
        base = in_basi(cat[base_id])
        assert scheda(base_id, None) == opz[0]
        for sc in opz:
            f = forma_basi(base, cat[sc.id], sc)
            assert f.carta.base_id == base_id and f.carta.forma
            assert f.carta.potenza == base.potenza + sc.aumento
            assert B.descr_passiva(sc.passiva, sc.magnitudo), sc.id
            assert sc.effetto == "-" or B.descr_effetto_forma(f), sc.id
    # Goku resta il più forte anche trasformato
    goku = max(in_basi(cat["son-goku"]).potenza + sc.aumento for sc in FORME_BASI["son-goku"])
    for b in campioni - {"son-goku"}:
        assert max(in_basi(cat[b]).potenza + sc.aumento for sc in FORME_BASI[b]) <= goku


def test_ritratti_delle_forme_sul_sito() -> None:
    """Milestone 68: ogni forma ha il suo ritratto in frontend/public/forme, e la vista lo usa."""
    from pathlib import Path

    from app.basi_api import RITRATTI_FORME, campioni_di, carte_di
    from app.duello.mazzi_basi import MAZZI_PRONTI_BASI

    cartella = Path(__file__).resolve().parents[2] / "frontend" / "public" / "forme"
    assert len(RITRATTI_FORME) == 14
    for fid in RITRATTI_FORME:
        assert (cartella / f"{fid}.webp").is_file(), fid
    for _, ids in MAZZI_PRONTI_BASI.values():
        for camp in campioni_di(carte_di(ids)):
            for f in camp.forme:
                assert f.immagine_url == f"/forme/{f.id}.webp"
