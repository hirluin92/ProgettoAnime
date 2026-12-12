"""Milestone 99, regole di prova a ranghi: quattro ranghi (scarse, medie, forti, campioni) dalla
rarità, costo e numeri vicini dentro un rango, l'indole del personaggio che li sposta di poco,
energia più lenta, mosse che passano dallo scudo, mazzi pronti con la stessa ricetta e tetti."""

from collections import Counter, defaultdict

from fastapi.testclient import TestClient

from app.album import CAMPIONI
from app.basi_api import carta_del_gioco, carte_di, forme_forti
from app.data_loader import load_characters
from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello import basi2 as B
from app.duello import ranghi_basi as R
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, MAZZI_PRONTI_RANGHI, mazzo_pronto
from app.main import app
from tests.test_album import profilo_con
from tests.test_posizioni import FERMO, carta, in_campo, partita

client = TestClient(app)
# le meccaniche della prova com'erano prima della scala larga e dei tributi (milestone 100,
# `test_scala.py`): non sono cambiate, e qui i numeri restano piccoli
P = B.POSIZIONI_99


def tutte() -> list[B.Carta2]:
    return carte_di(sorted(load_characters()))


def test_rango_costo_e_indole_sono_funzioni_pure() -> None:
    assert [R.rango_di(r, False) for r in ("comune", "rara", "epica", "leggendaria")] == [
        "scarsa", "media", "forte", "forte",
    ]  # fmt: skip
    assert R.rango_di("comune", True) == "campione"
    assert [R.costo_di("scarsa", v) for v in (60, 71, 72, 84)] == [1, 1, 2, 2]
    assert [R.costo_di(r, 90) for r in ("media", "forte", "campione", "")] == [3, 4, 6, 0]
    # l'indole: il segno che pesa di più; a parità decide quello scritto prima; MELEE non parla
    assert R.indole_di(["MELEE"]) == "" and R.indole_di([]) == ""
    assert R.indole_di(["MELEE", "ENERGY"]) == "aggressiva"
    assert R.indole_di(["ENERGY", "MELEE", "TRANSFORM"]) == "aggressiva"  # Son Gohan
    assert R.indole_di(["TRANSFORM", "ENERGY"]) == "coriacea"
    assert R.indole_di(["ENERGY", "REGEN", "TRANSFORM"]) == "coriacea"  # Piccolo
    assert R.indole_di(["BARRIER", "SPEED", "AURA"]) == "guardinga"
    # sposta i numeri senza scendere sotto il minimo: chi è già al minimo resta com'è
    assert R.con_indole((3, 3, 4), "aggressiva") == (4, 3, 2)
    assert R.con_indole((3, 3, 4), "guardinga") == (3, 5, 3)
    assert R.con_indole((3, 3, 4), "coriacea") == (2, 3, 7)
    assert R.con_indole((3, 3, 4), "") == (3, 3, 4)
    assert R.con_indole((4, 1, 2), "aggressiva") == (4, 1, 2)  # la Vita andrebbe a 0
    assert R.con_indole((1, 2, 2), "coriacea") == (1, 2, 2)  # l'Attacco andrebbe a 0


def test_ogni_carta_del_catalogo_ha_il_suo_rango() -> None:
    carte = tutte()
    quante = Counter(c.rango for c in carte)
    assert set(quante) == set(R.RANGHI) and quante["campione"] == len(CAMPIONI) == 8
    assert all(c.voto > 0 for c in carte)
    costi = defaultdict(set)
    for c in carte:
        costi[c.rango].add(B.adatta(c, P, c.rango == "campione").costo)
    assert costi == {"scarsa": {1, 2}, "media": {3}, "forte": {4}, "campione": {6}}
    # con le regole del gioco il costo resta quello scritto (Son Gohan 5), con la prova è una media
    (gohan,) = carte_di(["son-gohan"])
    assert (gohan.rango, gohan.indole) == ("media", "aggressiva")
    assert carta_del_gioco(gohan).costo == 5
    g = B.adatta(gohan, P)
    assert (g.costo, g.att, g.dif, g.pv) == (3, 4, 3, 2)


def test_dentro_un_rango_le_carte_si_somigliano_ma_non_sono_uguali() -> None:
    gruppi: dict[tuple[str, str], set[tuple[int, int, int]]] = defaultdict(set)
    for c in tutte():
        a = B.adatta(c, P, c.rango == "campione")
        gruppi[c.rango, a.ruolo].add((a.costo, a.att, a.dif, a.pv)[1:])
        if c.rango != "scarsa":  # (le scarse hanno due costi)
            base = B.FORMA_RUOLO_POS[a.ruolo][a.costo - 1]
            assert c.rango == "campione" or (a.att, a.dif, a.pv) == R.con_indole(base, c.indole)
    for (rango, _), numeri in gruppi.items():
        if rango in ("media", "forte"):  # stesso costo: Attacco entro 2 punti, Vita entro 5
            assert max(n[0] for n in numeri) - min(n[0] for n in numeri) <= 2
            assert max(n[2] for n in numeri) - min(n[2] for n in numeri) <= 5
    # e non sono tutte uguali: fra gli equilibrati medi ci sono almeno tre terne diverse
    assert len(gruppi["media", "lottatore"]) >= 3 and len(gruppi["forte", "attaccante"]) >= 2


def test_i_ranghi_sono_una_scala_e_i_campioni_stanno_in_cima() -> None:
    scudo = defaultdict(list)
    for c in tutte():
        a = B.adatta(c, P, c.rango == "campione")
        scudo[c.rango].append(max(a.att, a.dif))
    medio = {r: sum(v) / len(v) for r, v in scudo.items()}
    assert medio["scarsa"] < medio["media"] < medio["forte"] < medio["campione"]
    # i campioni hanno numeri propri, diversi uno dall'altro o dal ruolo; nessuna forte ha lo
    # scudo d'attacco di un campione risvegliato
    assert set(B.CAMPIONE_POS) == set(CAMPIONI)
    forti = [B.adatta(c, P) for c in tutte() if c.rango == "forte"]
    assert max(c.att for c in forti) < min(v[0] for v in B.RISVEGLIO_FORMA_POS.values())
    (goku,) = carte_di(["son-goku"])
    g = B.adatta(goku, P, True)
    assert (g.costo, g.att, g.dif, g.pv) == (6, *B.CAMPIONE_POS["son-goku"])
    assert g.passiva.tipo != "-"  # il campione tiene la sua passiva
    forma = B.adatta_forma(forme_forti([goku])[goku.id], P, goku).carta
    assert (forma.rango, forma.att) == ("campione", 9)


def test_energia_piu_lenta_solo_nella_prova() -> None:
    assert [B.entrata_energia(t, P) for t in range(1, 11)] == [2, 3, 4, 4, 5, 5, 6, 6, 6, 6]
    assert [B.entrata_energia(t, B.NUOVE) for t in range(1, 10)] == [2, 3, 4, 5, 6, 7, 8, 9, 9]
    assert not B.NUOVE.ranghi and not B.NUOVE.mosse_sullo_scudo and B.NUOVE.assedio_dal == 7
    assert P.ranghi and P.mosse_sullo_scudo and P.assedio_dal == 6 and P.mosse_pct == 100


def test_le_mosse_passano_dallo_scudo_e_lo_consumano() -> None:
    from dataclasses import replace

    def scontro(regole: B.Regole, n: int) -> tuple[B.Istanza, list[dict[str, object]]]:
        tira = replace(carta("tira", "lottatore", 4), attiva=B.Abilita("colpo", n, nome="Colpo"))
        s = partita([tira, carta("amico", "lottatore", 4)], [carta("b", "lottatore", 5)], regole)
        B.gioca_turno(s, B.Piano((B.Schiera("tira", 0, 0), B.Schiera("amico", 0, 1))),
                      B.Piano((B.Schiera("b", 0, 0),)))  # fmt: skip
        for i in B.carte_in_campo(s):
            i.vita = i.vita_max
        b = in_campo(s, "b")
        ordine = B.Ordine("abilita", in_campo(s, "tira").uid, b.uid)
        return b, B.gioca_turno(s, B.Piano(ordini=(ordine,)), FERMO)

    # scudo 5 (Attacco 5): la mossa da 3 non fa male ma lo porta a 2; i due colpi da 4 che
    # seguono trovano lo scudo ridotto: 4 − 2 = 2, poi 4 − 0 = 4
    b, ev = scontro(P, 3)
    assert {"t": "scudo", "uid": b.uid, "n": 3, "passa": 0} in ev
    assert not any(e["t"] == "danno" and e.get("fonte") == "abilita" for e in ev)
    colpi = [e for e in ev if e["t"] == "colpo" and e["bersaglio"] == b.uid]
    assert [(e["dif"], e["n"]) for e in colpi] == [(2, 2), (0, 4)]
    assert b.vita == b.vita_max - 6
    # una mossa più grossa dello scudo fa male con ciò che avanza
    b, ev = scontro(P, 7)
    assert {"t": "scudo", "uid": b.uid, "n": 5, "passa": 2} in ev
    assert next(e for e in ev if e.get("fonte") == "abilita")["n"] == 2
    # senza la regola la mossa salta lo scudo, come nelle regole del gioco
    b, ev = scontro(replace(P, mosse_sullo_scudo=False), 3)
    assert not any(e["t"] == "scudo" for e in ev)
    assert next(e for e in ev if e.get("fonte") == "abilita")["n"] == 3
    # al turno dopo lo scudo torna intero
    assert b.scudo_perso == 0


def test_i_mazzi_pronti_a_ranghi_hanno_la_stessa_ricetta() -> None:
    personaggi = load_characters()
    for k in MAZZI_PRONTI_BASI:
        ids = mazzo_pronto(k, True)
        carte = carte_di(ids)
        ranghi = Counter(c.rango for c in carte)
        assert len(set(ids)) == B.MAZZO and R.errori_ranghi([c.rango for c in carte]) == []
        assert (ranghi["campione"], ranghi["forte"]) == (2, 2), k
        assert ranghi["media"] in (4, 5) and ranghi["scarsa"] in (5, 6), k
        assert len({personaggi[i].anime for i in ids}) == 1  # tutti della stessa serie
        assert 40 <= sum(B.adatta(c, P, c.rango == "campione").costo for c in carte) <= 46
    assert mazzo_pronto("shinobi", True) == MAZZI_PRONTI_BASI["shinobi"][1]  # già a ricetta
    assert mazzo_pronto("ciurma") == MAZZI_PRONTI_BASI["ciurma"][1]  # il gioco non cambia
    assert set(MAZZI_PRONTI_RANGHI) < set(MAZZI_PRONTI_BASI)
    assert R.errori_ranghi(["campione"] * 3 + ["forte"] * 4) == [
        "al massimo 2 campioni (ora 3)",
        "al massimo 3 carte forti (ora 4)",
    ]


def test_api_mazzi_e_partite_a_ranghi(tmp_path) -> None:  # type: ignore[no-untyped-def]
    # i mazzi pronti come si vedono con le regole di prova: carte e numeri a ranghi
    pronti = {m["id"]: m for m in client.get("/api/basi/mazzi?regole=posizioni").json()}
    ciurma = pronti["ciurma"]["carte"]
    assert [c["id"] for c in ciurma] == mazzo_pronto("ciurma", True)
    assert Counter(c["rango"] for c in ciurma)["forte"] == 2
    assert {c["costo"] for c in ciurma} <= {1, 2, 3, 4, 6}
    normali = {m["id"]: m for m in client.get("/api/basi/mazzi").json()}
    assert [c["id"] for c in normali["ciurma"]["carte"]] == MAZZI_PRONTI_BASI["ciurma"][1]
    assert client.get("/api/basi/mazzi?regole=boh").status_code == 422

    # chi ha il mazzo in regalo ancora com'era lo gioca nella versione a ranghi
    pid = profilo_con([], tmp_path, "ranghi.db")
    assert client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": "ciurma"}).status_code == 200
    miei = client.get(f"/api/basi/miei/{pid}").json()
    assert miei["mazzi"][0]["carte"] == MAZZI_PRONTI_BASI["ciurma"][1]
    assert miei["mazzi"][0]["a_ranghi"] is False
    prova = client.get(f"/api/basi/miei/{pid}?regole=posizioni").json()
    assert prova["mazzi"][0]["carte"] == mazzo_pronto("ciurma", True)
    assert prova["mazzi"][0]["a_ranghi"] is True and prova["mazzi"][0]["errori"] == []
    assert {c["id"]: c["costo"] for c in prova["carte"]}["sanji"] == 3
    corpo = {"mazzo": "personale", "indice": 0, "profile_id": pid, "seed": 5}
    st = client.post("/api/basi/start", json={**corpo, "regole": "posizioni"})
    assert st.status_code == 200, st.text
    assert {c["id"] for c in st.json()["stato"]["mano"]} <= set(mazzo_pronto("ciurma", True))

    # un mazzo fatto a mano con quattro forti: nel gioco va bene, nella prova supera il tetto
    forti = [c.id for c in tutte() if c.rango == "forte"][:4]
    scarse = [c.id for c in tutte() if c.rango == "scarsa"][:10]
    with session_scope() as s:
        row = s.get(ProfileRow, pid)
        assert row is not None
        row.collezione = [*row.collezione, *forti, *scarse]
        row.mazzi_basi = [*row.mazzi_basi, {"nome": "Troppi", "carte": [*forti, *scarse]}]
    prova = client.get(f"/api/basi/miei/{pid}?regole=posizioni").json()
    assert prova["mazzi"][1]["errori"] == [
        "con le regole di prova: al massimo 3 carte forti (ora 4)"
    ]
    assert client.get(f"/api/basi/miei/{pid}").json()["mazzi"][1]["errori"] == []
    corpo["indice"] = 1
    assert client.post("/api/basi/start", json=corpo).status_code == 200
    r = client.post("/api/basi/start", json={**corpo, "regole": "posizioni"})
    assert r.status_code == 422 and "al massimo 3 carte forti" in r.json()["detail"]


def test_variante_tributi_una_carta_a_turno_e_sacrifici() -> None:
    # niente energia, una carta per turno, una forte e un campione chiedono un tributo (accesa
    # nella prova con la milestone 100: qui sulle regole di prima, coi numeri piccoli)
    import random
    from dataclasses import replace

    import pytest

    from app.duello import ai_basi2 as AI

    T = replace(P, tributi=True)
    assert not P.tributi and not B.NUOVE.tributi
    piccola, altra = carta("piccola", "lottatore", 2), carta("altra", "lottatore", 3)
    forte, asso = carta("forte", "lottatore", 4), carta("asso", "lottatore", 6)
    assert [B.tributi_di(c) for c in (piccola, altra, forte, asso)] == [0, 0, 1, 1]
    assert B.tributi_di(replace(piccola, rango="campione")) == 1
    assert B.tributi_di(replace(asso, rango="media")) == 0  # conta il rango, se c'è
    s = partita([piccola, altra, forte, asso], [], T)
    for lato in (0, 1):
        s.lati[lato].energia = 0  # l'energia non serve
    with pytest.raises(B.MossaNonValida, match="una sola carta per turno"):
        B.valida(s, 0, B.Piano((B.Schiera("piccola", 0, 0), B.Schiera("altra", 0, 1))))
    with pytest.raises(B.MossaNonValida, match="servono 1 tributi"):
        B.valida(s, 0, B.Piano((B.Schiera("forte", 0, 0),)))
    B.gioca_turno(s, B.Piano((B.Schiera("piccola", 0, 0),)), FERMO)
    B.gioca_turno(s, B.Piano((B.Schiera("altra", 0, 1),)), FERMO)
    p, a = in_campo(s, "piccola"), in_campo(s, "altra")
    with pytest.raises(B.MossaNonValida, match="servono 1 tributi"):
        B.valida(s, 0, B.Piano((B.Schiera("asso", 1, 0, tributi=(p.uid, a.uid)),)))
    with pytest.raises(B.MossaNonValida, match="proprie carte in campo"):
        B.valida(s, 0, B.Piano((B.Schiera("asso", 1, 0, tributi=(999,)),)))
    with pytest.raises(B.MossaNonValida, match="non riceve ordini"):
        B.valida(s, 0, B.Piano((B.Schiera("forte", 1, 0, tributi=(p.uid,)),),
                               (B.Ordine("difendi", p.uid),)))  # fmt: skip
    # la forte entra nel posto lasciato dal tributo
    ev = B.gioca_turno(s, B.Piano((B.Schiera("forte", 0, 0, tributi=(p.uid,)),)), FERMO)
    assert {"t": "tributo", "uid": p.uid, "lato": 0, "per": "forte"} in ev
    assert B.trova(s, p.uid) is None and in_campo(s, "forte").posto == 0
    # anche il campione ne chiede uno
    ev = B.gioca_turno(s, B.Piano((B.Schiera("asso", 1, 0, tributi=(a.uid,)),)), FERMO)
    assert [e["uid"] for e in ev if e["t"] == "tributo"] == [a.uid]
    assert sorted(i.carta.id for i in B.carte_in_campo(s, 0)) == ["asso", "forte"]
    # senza la regola i tributi non esistono
    s = partita([piccola], [])
    with pytest.raises(B.MossaNonValida, match="non ci sono tributi"):
        B.valida(s, 0, B.Piano((B.Schiera("piccola", 0, 0, tributi=(1,)),)))
    # la CPU ci gioca una partita intera, una carta per turno
    mazzi = [carte_di(mazzo_pronto(k, True)) for k in ("saiyan", "shinobi")]
    s = B.nuovo(7, *mazzi, forme=[forme_forti(m) for m in mazzi], regole=T)
    r = random.Random(7)
    tributi = 0
    while not s.finita:
        piani = [AI.piano_pensato(s, lato, r) for lato in (0, 1)]
        assert all(len(x.schiera) <= 1 for x in piani)
        tributi += sum(e["t"] == "tributo" for e in B.gioca_turno(s, *piani))
    assert tributi > 0
