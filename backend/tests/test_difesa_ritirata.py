"""Milestone 95: chi difende un alleato può parare tutto il colpo, la ritirata rende metà del
costo della carta, e i difensori hanno più Difesa e meno Attacco."""

from dataclasses import replace

from app.basi_api import carte_di
from app.duello import basi2 as B

N = B.NUOVE
FERMO = B.Piano()
RUOLI = {"a": "attaccante", "b": "lottatore", "c": "tank", "d": "veloce", "e": "supporto"}


def carta(i: str, ruolo: str = "lottatore", costo: int = 4) -> B.Carta2:
    return B.Carta2(i, i, ruolo, costo, 1, 0, 1)


def partita(regole: B.Regole = N) -> B.Stato:
    """Due mazzi finti da costo 4, una carta nota per ruolo in mano, piste senza regole né ruoli
    favoriti, energia piena."""
    mazzi = []
    for lato in (0, 1):
        note = [carta(f"{n}{lato}", r) for n, r in RUOLI.items()]
        mazzi.append([*note, *[carta(f"r{lato}{k}") for k in range(B.MAZZO - len(note))]])
    s = B.nuovo(3, *mazzi, poteri=["-", "-", "-"], regole=regole, favoriti=["-", "-", "-"])
    for lato in (0, 1):
        L = s.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        L.mano = [c for c in tutte if len(c.id) == 2]
        L.mazzo = [c for c in tutte if len(c.id) != 2]
        L.energia = 30
    return s


def in_campo(s: B.Stato, cid: str) -> B.Istanza:
    return next(i for i in B.carte_in_campo(s) if i.carta.id == cid)


def schierate(regole: B.Regole = N) -> B.Stato:
    """Pista 1: il mio difensore e il mio equilibrato; di là un sostegno e un attaccante che
    colpiscono l'equilibrato. Tutti di nuovo a Vita piena."""
    s = partita(regole)
    mio = B.Piano((B.Schiera("c0", 0, 0), B.Schiera("b0", 0, 1)))
    suo = B.Piano((B.Schiera("e1", 0, 1), B.Schiera("a1", 0, 2)))
    B.gioca_turno(s, mio, suo)
    for i in B.carte_in_campo(s):
        i.vita = i.vita_max
    for lato in (0, 1):
        s.lati[lato].energia = 30
    return s


def test_i_difensori_hanno_piu_difesa_e_meno_attacco() -> None:
    F = B.FORMA_RUOLO
    assert F["tank"] == ((1, 2, 1), (1, 2, 3), (2, 3, 4), (3, 3, 6), (4, 3, 8), (5, 4, 9))
    assert B.RISVEGLIO_RUOLO["tank"] == (6, 4, 11)
    # sulle carte vere: Gaara, difensore da 4
    (gaara,) = carte_di(["gaara"])
    g = B.adatta(gaara, N)
    assert (g.ruolo, g.att, g.dif, g.pv) == ("tank", 3, 3, 6)
    # le regole classiche non cambiano
    assert B.adatta(gaara, B.CLASSICHE) is gaara


def test_chi_difende_puo_parare_tutto_il_colpo() -> None:
    s = schierate()
    tank, amico = in_campo(s, "c0"), in_campo(s, "b0")
    sostegno, attaccante = in_campo(s, "e1"), in_campo(s, "a1")
    assert B.attacco(s, sostegno) == B.difesa(s, tank) == 3 and B.attacco(s, attaccante) == 6
    ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("difendi", tank.uid, amico.uid),)), FERMO)
    colpi = {e["uid"]: e for e in ev if e["t"] == "colpo"}
    # 3 − 3: parato, nessun danno; 6 − 3 = 3; l'alleato non prende niente
    assert (colpi[sostegno.uid]["n"], colpi[sostegno.uid]["att"], colpi[sostegno.uid]["dif"]) == (
        0,
        3,
        3,
    )
    assert colpi[sostegno.uid]["bersaglio"] == tank.uid
    assert colpi[attaccante.uid]["n"] == 3
    assert tank.vita == tank.vita_max - 3 and amico.vita == amico.vita_max
    assert tank.uid not in colpi  # chi difende non colpisce


def test_senza_difendere_un_colpo_fa_sempre_almeno_1() -> None:
    s = partita()
    B.gioca_turno(s, B.Piano((B.Schiera("c0", 1, 0),)), B.Piano((B.Schiera("e1", 1, 0),)))
    tank = in_campo(s, "c0")
    assert tank.vita == tank.vita_max - 1  # 3 − 3, ma non stava difendendo nessuno


def test_senza_la_parata_piena_chi_difende_prende_almeno_1() -> None:
    assert not B.CLASSICHE.parata_piena and not B.CLASSICHE.ritirata_meta
    s = schierate()
    s.regole = replace(N, parata_piena=False)
    tank, amico = in_campo(s, "c0"), in_campo(s, "b0")
    tank.carta = B.potenziata(tank.carta, (0, 9, 0))  # una Difesa che fermerebbe tutto
    B.gioca_turno(s, B.Piano(ordini=(B.Ordine("difendi", tank.uid, amico.uid),)), FERMO)
    assert tank.vita == tank.vita_max - 2  # due colpi, 1 danno l'uno


def test_la_ritirata_rende_meta_del_costo() -> None:
    for costo, resa in ((1, 1), (2, 1), (3, 2), (4, 2), (5, 3), (6, 3)):
        s = partita()
        s.lati[0].mano = [carta("x0", "lottatore", costo)]
        B.gioca_turno(s, B.Piano((B.Schiera("x0", 2, 0),)), FERMO)
        i = in_campo(s, "x0")
        assert B.resa_ritirata(s, i) == resa
        ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("ritirata", i.uid),)), FERMO)
        assert [e["n"] for e in ev if e["t"] == "ritirata"] == [resa]
        # arriva col turno dopo, insieme all'energia del turno e alla riserva
        assert s.lati[0].energia == B.entrata_energia(s.turno, N) + N.riserva + resa
        assert [c.id for c in s.lati[0].mano].count("x0") == 1


def test_con_le_classiche_la_ritirata_rende_1() -> None:
    s = partita(B.CLASSICHE)
    B.gioca_turno(s, B.Piano((B.Schiera("b0", 2, 0),)), FERMO)
    i = in_campo(s, "b0")
    assert B.resa_ritirata(s, i) == 1
    ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("ritirata", i.uid),)), FERMO)
    assert [e["n"] for e in ev if e["t"] == "ritirata"] == [1]


def test_un_campione_risvegliato_che_si_ritira_rende_la_meta_del_suo_costo() -> None:
    s = partita()
    i_base = carta("z0", "lottatore", 5)
    forma = B.Forma2(carta("z0--f", "lottatore", 5), 0, 0)
    s.lati[0].mano = [i_base]
    B.gioca_turno(s, B.Piano((B.Schiera("z0", 2, 0),)), FERMO)
    i = in_campo(s, "z0")
    i.base, i.carta = i.carta, forma.carta  # come dopo il Risveglio
    assert B.resa_ritirata(s, i) == 3
