"""Milestone 60: le funzioni di ingegno, sostegno e tecnica nel Duello sperimentale."""

import random

import pytest

from app.duello import prova as P
from app.duello.ai import mosse_euristiche
from app.duello.carte import descr_mossa, descr_passiva
from app.duello.motore import (
    Dichiarazione,
    MossaNonValida,
    Stato,
    energia,
    gioca_turno,
    nuovo,
    potenza,
    totali,
)
from app.duello_api import vista_stato
from tests.test_duello_prova import carta, forme, in_mano, metti

pytestmark = pytest.mark.usefixtures("energia_vecchia")


def tavolo(turno: int = 2, tecniche: bool = False) -> Stato:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=["ghiaccio"] * 3, prova=True,
              forme=forme(), tecniche=tecniche)  # fmt: skip
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def funzioni(ev: list[dict]) -> list[str]:  # type: ignore[type-arg]
    return [e["cosa"] for e in ev if e["t"] == "funzione"]


def test_ogni_funzione_ha_scheda_e_testo() -> None:
    for cid in P.FUNZIONI_INGEGNO:
        c = P.carta_prova(carta(cid))
        assert descr_mossa(c.mossa, c.magnitudo) or descr_passiva(c.passiva, c.magnitudo), cid
    assert P.carta_prova(carta("l-lawliet")).potenza < carta("l-lawliet").potenza + 1


def test_deduzione_di_l_vede_le_tecniche_e_indebolisce() -> None:
    s = tavolo(turno=3, tecniche=True)
    n = metti(s, 1, "f0", 0)
    prima = potenza(s, n)
    s.dichiarazioni.append(Dichiarazione(lato=1, corsia=1, turno=4, vera=False))
    assert vista_stato(s, 0).tecniche[0].vera is None  # prima non si sa
    in_mano(s, 0, "l-lawliet")
    ev = gioca_turno(s, [("l-lawliet", 0)], [])
    assert "deduzione" in funzioni(ev) and potenza(s, n) == prima - 1
    assert vista_stato(s, 0).tecniche[0].vera is False  # ora L vede che è una finta


def test_quaderno_di_light_colpisce_la_carta_piu_forte_giocata_dopo() -> None:
    s = tavolo(turno=4)
    in_mano(s, 0, "light-yagami")
    gioca_turno(s, [("light-yagami|2", 0)], [])
    in_mano(s, 1, "roronoa-zoro")
    ev = gioca_turno(s, [], [("roronoa-zoro", 2)])
    zoro = next(i for i in s.corsie[2][1] if i.carta.id == "roronoa-zoro")
    q = next(e for e in ev if e["t"] == "funzione" and e["cosa"] == "quaderno")
    assert q["bers"] == [{"uid": zoro.uid, "delta": -P.QUADERNO}]


def test_ombra_di_shikamaru_blocca_le_forme() -> None:
    s = tavolo(turno=3)
    luffy = metti(s, 1, P.LUFFY, 0, turno=1)
    in_mano(s, 0, "shikamaru-nara")
    gioca_turno(s, [("shikamaru-nara", 0)], [])
    assert luffy.ombra_fino == 4
    with pytest.raises(MossaNonValida, match="ombra"):
        gioca_turno(s, [], [(f"!gear4|{luffy.uid}", 0)])
    gioca_turno(s, [], [])  # turno 4 passato: dal 5 si muove di nuovo
    gioca_turno(s, [], [(f"!gear4|{luffy.uid}", 0)])
    assert luffy.carta.id == P.GEAR4


def test_regia_di_kenma_da_energia_se_la_corsia_perde() -> None:
    s = tavolo(turno=2)
    metti(s, 1, "roronoa-zoro", 0)
    in_mano(s, 0, "kenma-kozume")
    ev = gioca_turno(s, [("kenma-kozume", 0)], [])
    assert "regia" in funzioni(ev) and energia(s, 0) == 3 + 1


def test_alzata_di_kageyama_e_capsula_di_bulma() -> None:
    s = tavolo(turno=5)
    s.lati[0].mazzo = [carta("f5")]
    in_mano(s, 0, "tobio-kageyama", "bulma", "f1")
    ev = gioca_turno(s, [("tobio-kageyama", 1), ("bulma", 0), ("f1", 1)], [])
    f1 = next(i for i in s.corsie[1][0] if i.carta.id == "f1")
    assert f1.mod == 3 and "alzata" in [e["t"] for e in ev]
    assert "capsula" in funzioni(ev) and any(c.id == "f5" for c in s.lati[0].mano)


def test_scudo_di_orihime_annulla_il_primo_effetto() -> None:
    s = tavolo(turno=4)
    a = metti(s, 0, "f0", 0)
    in_mano(s, 0, "orihime-inoue")
    gioca_turno(s, [("orihime-inoue", 0)], [])
    assert (0, 0) in s.scudi
    in_mano(s, 1, "levi-ackerman")  # il taglio di Levi ignora gli scudi
    gioca_turno(s, [], [("levi-ackerman", 0)])
    assert (0, 0) in s.scudi and a.mod + sum(i.mod for i in s.corsie[0][0]) < 0


def test_boogie_woogie_di_todo_scambia_con_la_carta_piu_forte() -> None:
    s = tavolo(turno=4)
    zoro = metti(s, 0, "roronoa-zoro", 2)
    in_mano(s, 0, "aoi-todo")
    ev = gioca_turno(s, [("aoi-todo", 0)], [])
    todo = next(i for c in range(3) for i in s.corsie[c][0] if i.carta.id == "aoi-todo")
    assert "boogie" in funzioni(ev) and (todo.corsia, zoro.corsia) == (2, 0)


def test_straordinario_comando_e_cura() -> None:
    s = tavolo(turno=3)
    nanami = metti(s, 0, "kento-nanami", 0)
    assert potenza(s, nanami) == 6
    s.turno = 5
    assert potenza(s, nanami) == 6 + 3
    metti(s, 0, "erwin-smith", 1)
    assert potenza(s, nanami) == 6 + 3 + 1  # Erwin nella corsia vicina
    a = metti(s, 0, "f0", 2)
    metti(s, 0, "shoko-ieiri", 2)
    ev = gioca_turno(s, [], [])
    assert "cura" in funzioni(ev) and a.mod == 1


def test_contromossa_di_urahara_annulla_il_gear5_annunciato() -> None:
    s = tavolo(turno=4)
    luffy = metti(s, 1, P.LUFFY, 0, turno=2)
    gioca_turno(s, [], [(f"!gear5|{luffy.uid}", 0)])
    assert s.preavvisi
    in_mano(s, 0, "kisuke-urahara")
    ev = gioca_turno(s, [("kisuke-urahara", 0)], [])
    e = next(x for x in ev if x["t"] == "funzione" and x["cosa"] == "contromossa")
    assert e["annullati"] == 1 and luffy.carta.id == P.LUFFY


def test_partita_intera_con_le_funzioni() -> None:
    mazzo = [P.carta_prova(carta(c)) for c in P.FUNZIONI_INGEGNO[:8]]
    altro = [P.carta_prova(carta(c)) for c in P.FUNZIONI_INGEGNO[7:]]
    for seed in range(5):
        s = nuovo(seed, mazzo, altro, prova=True, forme=forme(), tecniche=True)
        rng = random.Random(seed)
        while not s.finita:
            gioca_turno(s, mosse_euristiche(s, 0, rng), mosse_euristiche(s, 1, rng))
        assert sum(totali(s)[0]) >= 0
