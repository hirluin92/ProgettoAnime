"""Milestone 100, regole di prova sul modello dei giochi di carte coi mostri: Attacco, Difesa e
Vita a centinaia (dentro un rango la carta sale col voto del personaggio), basi da 8000, stelle,
e niente energia: una carta per turno, forti e campioni chiedono un tributo."""

import random
from dataclasses import replace

from fastapi.testclient import TestClient

from app.basi_api import carte_di, forme_forti
from app.data_loader import load_characters
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello import ranghi_basi as R
from app.duello.mazzi_basi import mazzo_pronto
from app.main import app
from tests.test_posizioni import carta, in_campo, partita

client = TestClient(app)
P = B.POSIZIONI
P99 = B.POSIZIONI_99


def giocate(regole: B.Regole = P) -> dict[str, B.Carta2]:
    carte = carte_di(sorted(load_characters()))
    return {c.id: B.adatta(c, regole, c.rango == "campione") for c in carte}


def test_la_prova_ha_i_numeri_a_centinaia() -> None:
    assert (P.scala, P.tributi, P.vita_base) == (500, True, 16)
    assert (B.NUOVE.scala, B.NUOVE.tributi, P99.scala, P99.tributi) == (1, False, 1, False)
    carte = giocate()
    for c in carte.values():
        assert c.att % 100 == c.dif % 100 == c.pv % 100 == 0, c.id
        assert c.att >= 200 and c.dif >= 0 and c.pv >= 300, c.id
    # molti più gradini di prima: è quello che distingue i personaggi
    assert len({c.att for c in carte.values()}) >= 25
    assert len({c.att for c in giocate(P99).values()}) <= 9
    # «Gohan è vicino a Bulma quasi»: adesso no
    bulma, gohan, goku = carte["bulma"], carte["son-gohan"], carte["son-goku"]
    assert (bulma.att, gohan.att, goku.att) == (200, 2000, 3100)
    # i ranghi restano una scala: in media ogni rango colpisce più forte di quello sotto, e
    # nessuna scarsa o media arriva all'Attacco del campione più debole
    per_rango = {r: [c.att for c in carte.values() if c.rango == r] for r in R.RANGHI}
    medie = [sum(v) / len(v) for v in (per_rango[r] for r in R.RANGHI)]
    assert medie == sorted(medie) and medie[3] - medie[0] > 1500
    assert max(per_rango["scarsa"] + per_rango["media"]) <= min(per_rango["campione"])
    # il Risveglio alza ogni campione, fino a 4500
    for cid in B.CAMPIONE_LARGO:
        (scritta,) = carte_di([cid])
        forma = B.adatta_forma(forme_forti([scritta])[cid], P, scritta).carta
        assert forma.att > carte[cid].att and forma.att % 100 == 0
    assert max(B.RISVEGLIO_LARGO.values())[0] == 4500


def test_dentro_un_rango_la_carta_sale_col_voto_e_l_indole_pesa_quanto_e_marcata() -> None:
    righe = B.FORMA_RUOLO_POS["lottatore"]
    # scarse: dal voto 60 al voto 80 si sale di un gradino intero (500)
    scarse = [R.numeri_larghi("scarsa", v, "", 0, righe) for v in (60, 70, 80)]
    assert scarse == [(500, 500, 1000), (800, 800, 1200), (1000, 1000, 1500)]
    # medie e forti si muovono di meno: restano vicine fra loro
    assert R.numeri_larghi("media", 85, "", 0, righe) == (1500, 1500, 2000)
    assert R.numeri_larghi("media", 90, "", 0, righe) == (1700, 1700, 2200)
    assert R.numeri_larghi("forte", 97, "", 0, righe)[0] == 2200
    # l'indole: più segni del personaggio la dicono, più sposta
    base = R.numeri_larghi("media", 90, "", 0, righe)
    una = R.numeri_larghi("media", 90, "aggressiva", 1, righe)
    tre = R.numeri_larghi("media", 90, "aggressiva", 3, righe)
    assert (una[0] - base[0], tre[0] - base[0]) == (300, 500)
    assert (base[2] - una[2], base[2] - tre[2]) == (600, 1000)
    assert R.numeri_larghi("media", 90, "guardinga", 2, righe)[1] - base[1] == 800
    assert R.numeri_larghi("media", 90, "coriacea", 2, righe)[2] - base[2] == 1200
    # se non c'è spazio (poca Vita da togliere) l'indole pesa di meno, mai sotto il minimo
    fragile = R.numeri_larghi("media", 85, "aggressiva", 3, B.FORMA_RUOLO_POS["attaccante"])
    assert fragile == (2300, 500, 400)
    assert (R.grado_di(["ENERGY", "ELEMENT", "MELEE"]), R.grado_di(["MELEE"])) == (2, 0)


def test_le_stelle_vengono_dal_rango_e_dal_voto() -> None:
    assert [R.livello_di("scarsa", v) for v in (60, 70, 80)] == [1, 2, 3]
    assert R.livello_di("media", 88) == 4
    assert [R.livello_di("forte", v) for v in (91, 96)] == [5, 6]
    assert [R.livello_di("campione", v) for v in (84, 98)] == [7, 8]
    assert R.livello_di("campione", 98, risvegliato=True) == 10


def test_mosse_passive_piste_e_trappole_sono_nella_stessa_scala() -> None:
    colpo = B.Abilita("colpo", 4, nome="Colpo")
    c = B.Carta2("x", "x", "lottatore", 3, 1, 0, 1, passiva=B.Abilita("furia", 2), attiva=colpo)
    a = B.in_scala(c, 500)
    assert (a.attiva.n, a.passiva.n, a.att) == (2000, 1000, 1)  # i suoi numeri non si toccano
    assert B.in_scala(c, 1) is c
    # ciò che non è una quantità resta com'è
    pesca = replace(c, attiva=B.Abilita("pesca", 1), passiva=B.Abilita("perfora"))
    assert B.in_scala(pesca, 500).attiva.n == 1
    # senza energia, chi la dava fa pescare una carta
    dona = replace(c, attiva=B.Abilita("energia", 1), passiva=B.Abilita("energia"))
    d = B.adatta(dona, replace(P, base_semplice=False))
    assert (d.attiva.tipo, d.passiva.tipo) == ("pesca", "pesca")
    # i testi dicono i numeri veri
    assert "2000 danni" in B.testo_attiva(a.attiva, 500)
    assert B.testo_passiva(B.Abilita("ego"), 500) == "+500 Attacco ogni 1500 Vita persa."
    assert "resta a 100 Vita" in B.testo_passiva(B.Abilita("resiste"), 500)
    assert B.testo_passiva(B.Abilita("ego")) == "+1 Attacco ogni 3 Vita persa."
    assert B.testo_pista("lava", P) == "Fine turno: ogni carta qui perde 500 Vita (mai sotto 100)."
    assert B.testo_pista("palestra", P) == "Chi entra qui ha +1000 Vita."
    assert "pescare una carta" in B.testo_pista("torneo", P)
    assert B.testo_pista("lava", B.NUOVE) == B.PISTE["lava"]
    assert "1500 Vita" in B.testo_trappola("imboscata", P)
    assert B.testo_trappola("imboscata", B.NUOVE) == B.TRAPPOLE["imboscata"].testo
    # le basi: 8000
    s = partita([carta("a", "lottatore", 2)], [], P)
    assert {b.vita for lato in s.lati for b in lato.basi} == {8000}
    # «resta a 1 Vita» diventa 100
    B.gioca_turno(s, B.Piano((B.Schiera("a", 0, 0),)), B.Piano())
    i = in_campo(s, "a")
    i.carta = replace(i.carta, passiva=B.Abilita("resiste"))
    B._ferisci(s, i, 99_999, [], "prova")
    assert i.vita == 100


def test_la_stessa_partita_in_scala_e_la_stessa_partita() -> None:
    # carte senza rango (i numeri vengono dal ruolo, moltiplicati): le regole di prima e le stesse
    # a centinaia danno la stessa partita, turno per turno, con ogni numero cento volte più grande.
    # E la CPU, che ragiona in punti, sceglie gli stessi piani
    K = 100
    grande = replace(P99, scala=K)
    for seed in (1, 2, 3):
        mazzi = [
            [replace(c, rango="") for c in carte_di(mazzo_pronto(k, True))]
            for k in ("saiyan", "shinobi")
        ]
        a = B.nuovo(seed, *mazzi, regole=P99)
        b = B.nuovo(seed, *mazzi, regole=grande)
        ra, rb = random.Random(seed), random.Random(seed)
        while not a.finita:
            piani = [AI.piano_pensato(a, lato, ra) for lato in (0, 1)]
            assert [AI.piano_pensato(b, lato, rb) for lato in (0, 1)] == piani
            B.gioca_turno(a, *piani)
            B.gioca_turno(b, *piani)
            assert [x.vita * K for la in a.lati for x in la.basi] == [
                x.vita for la in b.lati for x in la.basi
            ]
            assert [(i.uid, i.vita * K, i.vita_max * K) for i in B.carte_in_campo(a)] == [
                (i.uid, i.vita, i.vita_max) for i in B.carte_in_campo(b)
            ]
            assert [B.attacco(a, i) * K for i in B.carte_in_campo(a)] == [
                B.attacco(b, i) for i in B.carte_in_campo(b)
            ]
        assert b.finita and (a.vincitore, a.turno) == (b.vincitore, b.turno)


def test_api_la_prova_a_centinaia_e_a_tributi() -> None:
    d = client.post(
        "/api/basi/start", json={"mazzo": "saiyan", "seed": 3, "regole": "posizioni"}
    ).json()
    v = d["stato"]
    assert (v["scala"], v["tributi"], v["posizioni"], v["regole"]) == (500, True, True, "nuove")
    assert {b["vita"] for c in v["corsie"] for b in c["basi"]} == {8000}
    assert all(t["costo"] == 0 for t in v["trappole"])
    assert any("1500 Vita" in t["testo"] for t in v["trappole"])
    prezzo = {"scarsa": 0, "media": 0, "forte": 1, "campione": 1}
    for c in v["mano"]:
        assert c["tributi"] == prezzo[c["rango"]] and 1 <= c["livello"] <= 8
        assert c["att"] % 100 == 0
    libere = [c for c in v["mano"] if c["tributi"] == 0]
    assert len(libere) >= 2
    # due carte nello stesso turno: no
    due = [{"carta": c["id"], "corsia": 0, "posto": k} for k, c in enumerate(libere[:2])]
    r = client.post(f"/api/basi/{d['id']}/turno", json={"schiera": due})
    assert r.status_code == 422 and "una sola carta per turno" in r.json()["detail"]
    # una sì, anche a energia zero
    r = client.post(f"/api/basi/{d['id']}/turno", json={"schiera": due[:1]})
    assert r.status_code == 200, r.text
    mia = r.json()["stato"]["corsie"][0]["posti"][0][0]
    assert mia["carta"]["id"] == libere[0]["id"] and mia["vita"] % 100 == 0
    # le regole del gioco non cambiano
    g = client.post("/api/basi/start", json={"mazzo": "saiyan", "seed": 3}).json()["stato"]
    assert (g["scala"], g["tributi"]) == (1, False)
    assert {b["vita"] for c in g["corsie"] for b in c["basi"]} == {B.VITA_BASE}
    assert all(c["tributi"] == 0 and c["att"] < 20 for c in g["mano"])
    # i mazzi pronti della prova mostrano stelle e tributi
    pronti = {m["id"]: m for m in client.get("/api/basi/mazzi?regole=posizioni").json()}
    goku = next(c for c in pronti["saiyan"]["carte"] if c["id"] == "son-goku")
    assert (goku["att"], goku["livello"], goku["tributi"]) == (3100, 8, 1)
