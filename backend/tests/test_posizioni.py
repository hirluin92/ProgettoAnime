"""Milestone 98, regole di prova «posizioni»: ogni carta è in attacco o in difesa; a ogni turno
ha uno scudo (l'Attacco in attacco, la Difesa in difesa), i colpi del turno si sommano e passa
solo ciò che supera lo scudo; chi cade in difesa ferma il colpo; ordini senza tetto."""

import random

import pytest
from fastapi.testclient import TestClient

from app.basi_api import carte_di, forme_forti
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello import registro_basi as REG
from app.duello.mazzi_basi import mazzo_pronto
from app.duello.ranghi_basi import con_indole
from app.main import app

client = TestClient(app)
# le meccaniche della prova com'erano prima della scala larga e dei tributi (milestone 100,
# `test_scala.py`): non sono cambiate, e qui i numeri restano piccoli
P = B.POSIZIONI_99
FERMO = B.Piano()


def carta(i: str, ruolo: str, costo: int) -> B.Carta2:
    return B.Carta2(i, i, ruolo, costo, 1, 0, 1)


def partita(mie: list[B.Carta2], sue: list[B.Carta2], regole: B.Regole = P) -> B.Stato:
    """Le carte date in mano (il resto del mazzo sono equilibrati da 4), piste senza regole né
    ruoli favoriti, energia piena."""
    mazzi = []
    for lato, note in enumerate((mie, sue)):
        resto = [carta(f"r{lato}{k}", "lottatore", 4) for k in range(B.MAZZO - len(note))]
        mazzi.append([*note, *resto])
    s = B.nuovo(3, *mazzi, poteri=["-", "-", "-"], regole=regole, favoriti=["-", "-", "-"])
    for lato, note in enumerate((mie, sue)):
        L = s.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        ids = {c.id for c in note}
        L.mano = [c for c in tutte if c.id in ids]
        L.mazzo = [c for c in tutte if c.id not in ids]
        L.energia = 30
    return s


def in_campo(s: B.Stato, cid: str) -> B.Istanza:
    return next(i for i in B.carte_in_campo(s) if i.carta.id == cid)


def pronti(s: B.Stato) -> None:
    for i in B.carte_in_campo(s):
        i.vita = i.vita_max
    for lato in (0, 1):
        s.lati[lato].energia = 30


def test_le_regole_del_gioco_non_cambiano() -> None:
    assert not B.NUOVE.posizioni and not B.NUOVE.ordini_liberi and not B.CLASSICHE.posizioni
    assert B.REGOLE["posizioni"] is B.POSIZIONI and P.posizioni and P.ordini_liberi and P.rimbalzo
    assert not B.NUOVE.rimbalzo
    assert B.ordini_max(B.NUOVE) == 2 and B.ordini_max(P) == B.CORSIE * B.POSTI
    (gaara,) = carte_di(["gaara"])
    assert B.adatta(gaara, B.NUOVE).dif == 3  # i numeri delle regole del gioco restano quelli


def test_i_colpi_del_turno_si_sommano_contro_lo_scudo() -> None:
    # l'esempio dell'utente: Attacco 7 in attacco, prende 5 (niente) e poi altri 5: 5 + 5 − 7 = 3
    s = partita(
        [carta("forte", "attaccante", 6)],
        [carta("a", "lottatore", 5), carta("b", "lottatore", 5)],
    )
    mio = B.Piano((B.Schiera("forte", 0, 0),))
    suo = B.Piano((B.Schiera("a", 0, 0), B.Schiera("b", 0, 1)))
    ev = B.gioca_turno(s, mio, suo)
    forte, a = in_campo(s, "forte"), in_campo(s, "a")
    assert B.attacco(s, forte) == 7 and B.attacco(s, a) == 5
    colpi = [e for e in ev if e["t"] == "colpo" and e["bersaglio"] == forte.uid]
    assert [(e["att"], e["dif"], e["n"], e["scudo"]) for e in colpi] == [(5, 7, 0, 7), (5, 2, 3, 7)]
    assert forte.vita == forte.vita_max - 3
    # lei colpisce chi ha davanti: 7 contro scudo 5 = 2. Al turno dopo lo scudo torna intero
    assert a.vita == a.vita_max - 2
    pronti(s)
    ev = B.gioca_turno(s, FERMO, FERMO)
    colpi = [e for e in ev if e["t"] == "colpo" and e["bersaglio"] == forte.uid]
    assert [(e["dif"], e["n"]) for e in colpi] == [(7, 0), (2, 3)]


def test_pari_forza_nessun_danno_e_niente_almeno_uno() -> None:
    s = partita([carta("x", "lottatore", 4)], [carta("y", "lottatore", 4)])
    ev = B.gioca_turno(s, B.Piano((B.Schiera("x", 0, 0),)), B.Piano((B.Schiera("y", 0, 0),)))
    assert all(e["n"] == 0 for e in ev if e["t"] == "colpo")
    assert in_campo(s, "x").vita == in_campo(s, "x").vita_max
    # con le regole del gioco lo stesso scontro fa danni
    s = partita([carta("x", "lottatore", 4)], [carta("y", "lottatore", 4)], B.NUOVE)
    ev = B.gioca_turno(s, B.Piano((B.Schiera("x", 0, 0),)), B.Piano((B.Schiera("y", 0, 0),)))
    assert all(e["n"] > 0 for e in ev if e["t"] == "colpo")


def test_in_difesa_lo_scudo_e_la_difesa_e_non_si_colpisce() -> None:
    s = partita([carta("muro", "tank", 4)], [carta("a", "attaccante", 5)])
    mio = B.Piano((B.Schiera("muro", 0, 0, difesa=True),))
    ev = B.gioca_turno(s, mio, B.Piano((B.Schiera("a", 0, 0),)))
    muro, a = in_campo(s, "muro"), in_campo(s, "a")
    assert muro.guardia and not a.guardia
    assert (B.attacco(s, muro), B.difesa(s, muro), B.scudo(s, muro)) == (4, 7, 7)
    assert next(e for e in ev if e["t"] == "schiera" and e["uid"] == muro.uid)["guardia"] is True
    colpi = [e for e in ev if e["t"] == "colpo"]
    # colpisce solo l'attaccante: 6 contro scudo 7, nessun danno (e il colpo le rimbalza
    # addosso: 7 − 6 = 1); il muro non colpisce
    assert [(e["uid"], e["att"], e["dif"], e["n"], e["guardia"]) for e in colpi] == [
        (a.uid, 6, 7, 0, True)
    ]
    assert muro.vita == muro.vita_max and a.vita == a.vita_max - 1
    # la posizione resta al turno dopo, senza ordini
    pronti(s)
    ev = B.gioca_turno(s, FERMO, FERMO)
    assert muro.guardia and [e["uid"] for e in ev if e["t"] == "colpo"] == [a.uid]
    # con l'ordine torna in attacco e colpisce: il suo scudo è di nuovo l'Attacco
    pronti(s)
    ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("attacca", muro.uid),)), FERMO)
    assert not muro.guardia
    assert {"t": "posizione", "uid": muro.uid, "guardia": False} in ev
    assert {e["uid"] for e in ev if e["t"] == "colpo"} == {a.uid, muro.uid}
    assert muro.vita == muro.vita_max - (6 - 4)
    # e di nuovo in difesa, da sola
    pronti(s)
    ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("difendi", muro.uid),)), FERMO)
    assert muro.guardia and {"t": "posizione", "uid": muro.uid, "guardia": True} in ev


def test_chi_cade_in_difesa_ferma_il_colpo() -> None:
    def scontro(difesa: bool) -> tuple[B.Stato, list[dict[str, object]]]:
        s = partita([carta("piccola", "veloce", 2)], [carta("a", "attaccante", 6)])
        mio = B.Piano((B.Schiera("piccola", 0, 0, difesa=difesa),))
        return s, B.gioca_turno(s, mio, B.Piano((B.Schiera("a", 0, 0),)))

    # in difesa: scudo 1, Vita 3, colpo da 7: cade, e i 3 di avanzo non arrivano alla base
    s, ev = scontro(True)
    assert any(e["t"] == "cade" for e in ev) and not any(e["t"] == "sfonda" for e in ev)
    assert next(e for e in ev if e["t"] == "argine")["n"] == 7 - 1 - 3
    assert s.lati[0].basi[0].vita == B.VITA_BASE
    # in attacco: scudo 2, cade lo stesso e l'avanzo sfonda sulla base
    s, ev = scontro(False)
    assert next(e for e in ev if e["t"] == "sfonda")["n"] == 7 - 2 - 3
    assert s.lati[0].basi[0].vita == B.VITA_BASE - 2


def test_chi_e_in_difesa_copre_un_alleato() -> None:
    s = partita(
        [carta("muro", "tank", 4), carta("amico", "veloce", 4)],
        [carta("a", "attaccante", 6)],
    )
    mio = B.Piano((B.Schiera("muro", 0, 0), B.Schiera("amico", 0, 1)))
    B.gioca_turno(s, mio, B.Piano((B.Schiera("a", 0, 1),)))
    pronti(s)
    muro, amico, a = in_campo(s, "muro"), in_campo(s, "amico"), in_campo(s, "a")
    ev = B.gioca_turno(s, B.Piano(ordini=(B.Ordine("difendi", muro.uid, amico.uid),)), FERMO)
    assert muro.guardia and {"t": "difende", "uid": muro.uid, "per": amico.uid} in ev
    colpo = next(e for e in ev if e["t"] == "colpo" and e["uid"] == a.uid)
    assert (colpo["bersaglio"], colpo["dif"], colpo["n"]) == (muro.uid, 7, 0)
    assert amico.vita == amico.vita_max


def test_ordini_senza_tetto_ma_uno_per_carta() -> None:
    nomi = ["k0", "k1", "k2"]
    s = partita([carta(n, "lottatore", 4) for n in nomi], [])
    B.gioca_turno(s, B.Piano(tuple(B.Schiera(n, 0, k) for k, n in enumerate(nomi))), FERMO)
    tre = tuple(B.Ordine("difendi", in_campo(s, n).uid) for n in nomi)
    B.valida(s, 0, B.Piano(ordini=tre))  # tre ordini: con le posizioni si può
    with pytest.raises(B.MossaNonValida, match="un solo ordine per carta"):
        B.valida(s, 0, B.Piano(ordini=(*tre, B.Ordine("ritirata", tre[0].uid))))
    # con le regole del gioco restano due, e non ci si mette in difesa da soli né si entra in difesa
    s = partita([carta(n, "lottatore", 4) for n in nomi], [], B.NUOVE)
    B.gioca_turno(s, B.Piano(tuple(B.Schiera(n, 0, k) for k, n in enumerate(nomi))), FERMO)
    tre = tuple(B.Ordine("ritirata", in_campo(s, n).uid) for n in nomi)
    with pytest.raises(B.MossaNonValida, match="al massimo 2 ordini"):
        B.valida(s, 0, B.Piano(ordini=tre))
    with pytest.raises(B.MossaNonValida, match="si difende un alleato"):
        B.valida(s, 0, B.Piano(ordini=(B.Ordine("difendi", tre[0].uid),)))
    s = partita([carta("x", "tank", 4)], [], B.NUOVE)
    with pytest.raises(B.MossaNonValida, match="non si entra in difesa"):
        B.valida(s, 0, B.Piano((B.Schiera("x", 0, 0, difesa=True),)))


def test_i_numeri_danno_valore_ai_difensori() -> None:
    F = B.FORMA_RUOLO_POS
    for k in range(6):
        att = {r: F[r][k][0] for r in F}
        dif = {r: F[r][k][1] for r in F}
        # il difensore regge più di tutti, anche del colpo dell'attaccante dello stesso costo
        assert dif["tank"] == max(dif.values()) > att["attaccante"]
        assert dif["tank"] > att["tank"] and dif["lottatore"] == att["lottatore"]
        # attaccante e veloce in difesa sono fragili; l'attaccante colpisce più di tutti
        assert dif["attaccante"] < att["attaccante"] and dif["veloce"] < att["veloce"]
        assert att["attaccante"] == max(att.values())
    # i campioni risvegliati restano diversi uno dall'altro, e colpiscono più di prima
    R = B.RISVEGLIO_FORMA_POS
    assert set(R) == set(B.RISVEGLIO_FORMA) and len(set(R.values())) == len(R)
    assert all(R[k][0] > B.CAMPIONE_POS[k.split("--")[0]][0] for k in R)
    (gaara, luffy) = carte_di(["gaara", "monkey-d-luffy"])
    g = B.adatta(gaara, P)  # una media (costo 3) guardinga: più Difesa, un po' meno Vita
    assert (g.ruolo, g.costo, g.indole) == ("tank", 3, "guardinga")
    assert (g.att, g.dif, g.pv) == con_indole(F["tank"][2], "guardinga") == (3, 8, 2)
    forma = B.adatta_forma(forme_forti([luffy])[luffy.id], P, luffy).carta
    assert (forma.att, forma.dif, forma.pv) == R["monkey-d-luffy--gear-5"]


def _mazzo(k: str) -> list[B.Carta2]:
    return carte_di(mazzo_pronto(k, True))


def test_partite_intere_cpu_usa_la_difesa_e_il_registro_le_rigioca() -> None:
    in_difesa = ordini_max = 0
    # quattro partite; la 7 è fra quelle in cui la CPU dà più di due ordini (con una carta per
    # turno in campo ce ne sono poche, e capita di rado)
    for seed in (0, 1, 2, 7):
        mazzi = [_mazzo("ciurma"), _mazzo("shinobi")]
        forme = [forme_forti(m) for m in mazzi]
        s = B.nuovo(seed, *mazzi, forme=forme, regole=B.POSIZIONI)  # le regole di prova di adesso
        reg = REG.nuovo_registro("cpu", seed, mazzi, s.poteri, forme,
                                 {"regole": "posizioni", "piste": True})  # fmt: skip
        r = random.Random(seed)
        eventi = []
        while not s.finita:
            piani = [AI.piano_pensato(s, lato, r) for lato in (0, 1)]
            ordini_max = max(ordini_max, *(len(p.ordini) for p in piani))
            eventi.append(B.gioca_turno(s, *piani))
            REG.aggiungi_turno(reg, *piani, s)
            in_difesa += sum(i.guardia for i in B.carte_in_campo(s))
        assert s.turno <= P.turni_max
        assert [ev for *_, ev in REG.rigioca(reg)] == eventi
    assert in_difesa > 0  # la CPU mette carte in difesa
    assert ordini_max > 2  # e dà più di due ordini quando serve


def test_api_partita_di_prova_con_le_posizioni() -> None:
    # un seme con una carta in mano che si può schierare al primo turno (senza tributi)
    for seed in range(20):
        st = client.post(
            "/api/basi/start", json={"mazzo": "ciurma", "seed": seed, "regole": "posizioni"}
        )
        assert st.status_code == 200
        d = st.json()
        v = d["stato"]
        if any(c["tributi"] == 0 for c in v["mano"]):
            break
    # per lo schermo sono le regole del gioco, con le posizioni in più
    assert (v["regole"], v["posizioni"], v["ordini_max"]) == ("nuove", True, 9)
    carta_mia = min(v["mano"], key=lambda c: c["costo"])
    assert carta_mia["rango"] in ("scarsa", "media") and carta_mia["costo"] <= 3
    (scritta,) = carte_di([carta_mia["id"]])
    giocata = B.adatta(scritta, B.POSIZIONI)
    assert (carta_mia["att"], carta_mia["dif"], carta_mia["vita"]) == (
        giocata.att, giocata.dif, giocata.pv
    )  # fmt: skip
    piano = {"schiera": [{"carta": carta_mia["id"], "corsia": 1, "posto": 1, "difesa": True}]}
    t = client.post(f"/api/basi/{d['id']}/turno", json=piano)
    assert t.status_code == 200, t.text
    mia = t.json()["stato"]["corsie"][1]["posti"][0][1]
    assert mia is None or mia["guardia"] is True
    assert any(e["t"] == "schiera" and e.get("guardia") for e in t.json()["eventi"])
    # le regole del gioco restano quelle di prima
    v = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4}).json()["stato"]
    assert (v["regole"], v["posizioni"], v["ordini_max"]) == ("nuove", False, 2)
    piano = {"schiera": [{"carta": v["mano"][0]["id"], "corsia": 1, "posto": 1, "difesa": True}]}
    d = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4}).json()
    assert client.post(f"/api/basi/{d['id']}/turno", json=piano).status_code in (400, 422)


def test_il_colpo_che_non_supera_un_muro_rimbalza() -> None:
    # approvato dall'utente («il rimbalzo di Yu-Gi-Oh va bene»): chi colpisce una carta in difesa
    # senza superarne lo scudo prende lui la differenza
    from dataclasses import replace

    def scontro(regole: B.Regole) -> tuple[B.Istanza, list[dict[str, object]]]:
        s = partita([carta("muro", "tank", 4)], [carta("a", "attaccante", 5)], regole)
        mio = B.Piano((B.Schiera("muro", 0, 0, difesa=True),))
        ev = B.gioca_turno(s, mio, B.Piano((B.Schiera("a", 0, 0),)))
        return in_campo(s, "a"), ev

    a, ev = scontro(P)
    assert a.vita == a.vita_max - (7 - 6)  # Difesa 7 contro Attacco 6
    danno = next(e for e in ev if e["t"] == "danno")
    assert (danno["uid"], danno["n"], danno["fonte"]) == (a.uid, 1, "rimbalzo")
    colpo = next(e for e in ev if e["t"] == "colpo")
    assert (colpo["n"], colpo["att"], colpo["dif"], colpo["guardia"]) == (0, 6, 7, True)
    # senza la regola il colpo si ferma e basta
    a, ev = scontro(replace(P, rimbalzo=False))
    assert a.vita == a.vita_max and not any(e.get("fonte") == "rimbalzo" for e in ev)
    # contro una carta in attacco non rimbalza niente: 4 contro scudo 7
    s = partita([carta("x", "lottatore", 4)], [carta("a", "attaccante", 6)])
    ev = B.gioca_turno(s, B.Piano((B.Schiera("x", 0, 0),)), B.Piano((B.Schiera("a", 0, 0),)))
    assert not any(e.get("fonte") == "rimbalzo" for e in ev)
    assert in_campo(s, "x").vita == in_campo(s, "x").vita_max - (7 - 4)
