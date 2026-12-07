"""Duello sperimentale, piano del Duello punto 3: Goku, Vegeta e Naruto.

Stesse regole generiche di Luffy (scheda della famiglia, due strade), con effetti nuovi
scritti nella scheda: colpo, orgoglio, condivisione, energia, e l'attesa dell'Eremita.
"""

import random

import pytest

from app.album import errori_mazzo
from app.duello import prova as P
from app.duello.ai import mosse_euristiche
from app.duello.motore import (
    MossaNonValida,
    Stato,
    azioni_forma,
    energia,
    gioca_turno,
    nuovo,
    potenza,
)
from tests.test_duello_prova import carta, forme, in_mano, metti, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")

GRUPPO = [P.SUPER_SAIYAN, P.ULTRA_ISTINTO, P.SUPER_SAIYAN_BLUE, P.EREMITA, P.KURAMA]


def tavolo(turno: int) -> Stato:
    """Tre corsie di ghiaccio: nessun bonus di potenza, così si vede solo l'effetto."""
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=["ghiaccio"] * 3, prova=True,
              forme=forme())  # fmt: skip
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def test_schede_del_secondo_gruppo() -> None:
    assert [P.FAMIGLIA_DI[f] for f in GRUPPO] == [P.GOKU, P.GOKU, P.VEGETA, P.NARUTO, P.NARUTO]
    for f in GRUPPO:
        c = carta(f)  # gli id sono quelli della collezione
        assert c.forma and c.id == f
        assert P.carta_prova(c).mossa == "diretta"
        assert P.carta_evoluta(c).costo == P.FORME[f].supplemento
    assert P.FORME[P.ULTRA_ISTINTO].preavviso and P.FORME[P.EREMITA].attesa == 2
    assert P.carta_prova(carta(P.ULTRA_ISTINTO)).passiva == "schivata"  # con entrambe le strade
    assert P.carta_evoluta(carta(P.ULTRA_ISTINTO)).passiva == "schivata"


@pytest.mark.parametrize("mazzo", P.ORDINE_MAZZI)
@pytest.mark.parametrize("versione", [P.GOKU, P.VEGETA, P.NARUTO, *GRUPPO])
def test_ogni_versione_entra_nei_due_mazzi_pronti(mazzo: str, versione: str) -> None:
    ids = P.con_versione(P.MAZZI_PRONTI[mazzo][1], versione)
    assert versione in ids and len(ids) == 8 and not P.conflitti(ids)
    assert errori_mazzo(ids, set(ids)) == []


def test_super_saiyan_colpisce_il_piu_forte_della_corsia() -> None:
    s = tavolo(3)
    goku = metti(s, 0, P.GOKU, 1, turno=2)
    debole, forte = metti(s, 1, "f0", 1), metti(s, 1, "roronoa-zoro", 1)
    prima, prima_debole = potenza(s, forte), potenza(s, debole)
    ev = gioca_turno(s, [(f"!super_saiyan|{goku.uid}", 1)], [])
    assert goku.carta.id == P.SUPER_SAIYAN and goku.carta.potenza == 7
    assert potenza(s, forte) == prima - 2 and potenza(s, debole) == prima_debole
    assert "colpo" in tipi(ev)


def test_ultra_istinto_si_annuncia_e_schiva() -> None:
    s = tavolo(4)
    goku = metti(s, 0, P.GOKU, 0, turno=2)
    gioca_turno(s, [(f"!ultra_istinto|{goku.uid}", 0)], [])
    assert [(p.forma, p.turno) for p in s.preavvisi] == [(P.ULTRA_ISTINTO, 5)]
    assert energia(s, 0) == 5 - 3  # al turno 5 il supplemento è già riservato
    gioca_turno(s, [], [])
    assert goku.carta.id == P.ULTRA_ISTINTO and goku.carta.passiva == "schivata"
    assert goku.carta.potenza == 8
    # dalla mano: 6 energia, potenza 9, dal turno 5
    d = tavolo(5)
    d.lati[0].energia_extra = 1
    in_mano(d, 0, P.ULTRA_ISTINTO)
    gioca_turno(d, [(P.ULTRA_ISTINTO, 2)], [])
    assert (d.corsie[2][0][0].carta.potenza, d.corsie[2][0][0].carta.costo) == (9, 6)


@pytest.mark.parametrize("sfidante", [True, False])
def test_super_saiyan_blue_vale_di_piu_contro_chi_e_piu_forte(sfidante: bool) -> None:
    s = tavolo(4)
    vegeta = metti(s, 0, P.VEGETA, 2, turno=2)
    if sfidante:
        r = metti(s, 1, "f0", 2)
        r.mod = 7  # potenza 9: più forte degli 8 della forma
    gioca_turno(s, [(f"!super_saiyan_blue|{vegeta.uid}", 2)], [])
    assert vegeta.mod == (2 if sfidante else 0) and vegeta.carta.potenza == 8


def test_eremita_vuole_due_turni_fermo_e_poi_da_energia() -> None:
    s = tavolo(3)
    naruto = metti(s, 0, P.NARUTO, 0, turno=2)
    assert [a["forma"] for a in azioni_forma(s, 0)] == []  # in campo da un turno solo
    with pytest.raises(MossaNonValida, match="2 turni"):
        gioca_turno(s, [(f"!eremita|{naruto.uid}", 0)], [])
    s.turno = 4
    assert "eremita" in [a["forma"] for a in azioni_forma(s, 0)]
    base = energia(s, 0)
    ev = gioca_turno(s, [(f"!eremita|{naruto.uid}", 0)], [])
    assert naruto.carta.id == P.EREMITA and naruto.carta.potenza == 6 and "chakra" in tipi(ev)
    assert energia(s, 0) == base + 1 + 1  # il turno dopo: +1 di crescita e +1 del chakra


def test_kurama_rinforza_la_corsia() -> None:
    s = tavolo(5)
    naruto = metti(s, 0, P.NARUTO, 1, turno=2)
    a, b = metti(s, 0, "f0", 1), metti(s, 0, "f0", 1)
    fuori = metti(s, 0, "f0", 2)
    prima = [potenza(s, x) for x in (a, b, fuori)]
    gioca_turno(s, [(f"!kurama|{naruto.uid}", 1)], [])
    assert naruto.carta.potenza == 8
    assert [potenza(s, x) for x in (a, b, fuori)] == [prima[0] + 1, prima[1] + 1, prima[2]]


def test_l_azione_di_forma_dice_cosa_fa() -> None:
    s = tavolo(5)
    metti(s, 0, P.GOKU, 0, turno=2)
    azioni = {a["forma"]: a for a in azioni_forma(s, 0)}
    assert azioni["super_saiyan"]["nome"] == "Super Saiyan"
    assert azioni["super_saiyan"]["effetto"] == "colpo" and azioni["super_saiyan"]["potenza"] == 7
    assert azioni["ultra_istinto"]["preavviso"] is True


@pytest.mark.parametrize("mazzo", P.ORDINE_MAZZI)
@pytest.mark.parametrize("versione", [P.GOKU, P.VEGETA, P.NARUTO, *GRUPPO])
def test_partita_intera_con_ogni_versione(mazzo: str, versione: str) -> None:
    """Le due strade in due composizioni diverse: la partita arriva in fondo senza errori."""
    altro = next(m for m in P.ORDINE_MAZZI if m != mazzo)
    mio = [P.carta_prova(carta(c)) for c in P.con_versione(P.MAZZI_PRONTI[mazzo][1], versione)]
    suo = [P.carta_prova(carta(c)) for c in P.MAZZI_PRONTI[altro][1]]
    s = nuovo(11, mio, suo, prova=True, forme=forme())
    rng = random.Random(3)
    while not s.finita:
        gioca_turno(s, mosse_euristiche(s, 0, rng), mosse_euristiche(s, 1, rng))
    assert s.finita
