"""Milestone 92: con le regole nuove le piste tornano come nel primo Duello: una regola per
pista, uguale per i due lati, più un ruolo favorito tirato a sorte."""

import random
from dataclasses import replace

from fastapi.testclient import TestClient

from app.basi_api import carte_di, forme_forti
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.duello.ruoli_basi import CINQUE
from app.main import app

client = TestClient(app)
N = B.NUOVE
FERMO = B.Piano()


def carta(i: str, ruolo: str = "lottatore", costo: int = 4) -> B.Carta2:
    return B.Carta2(i, i, ruolo, costo, 1, 0, 1)


def partita(poteri: list[str], favoriti: list[str] | None = None) -> B.Stato:
    """Due mazzi finti: sei carte con un nome in cima alla mano di ogni lato, energia piena."""
    nomi = [("a", "attaccante"), ("b", "lottatore"), ("c", "tank"), ("d", "veloce")]
    mazzi = []
    for lato in (0, 1):
        note = [carta(f"{n}{lato}", r) for n, r in nomi]
        mazzi.append([*note, *[carta(f"r{lato}{k}") for k in range(B.MAZZO - len(note))]])
    s = B.nuovo(3, *mazzi, poteri=poteri, regole=N, favoriti=favoriti)
    for lato in (0, 1):
        L = s.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        L.mano = [c for c in tutte if len(c.id) == 2]
        L.mazzo = [c for c in tutte if len(c.id) != 2]
        L.energia = 30
    return s


def in_campo(s: B.Stato, cid: str) -> B.Istanza:
    return next(i for i in B.carte_in_campo(s) if i.carta.id == cid)


def test_le_piste_e_i_ruoli_favoriti_escono_dal_seme() -> None:
    m = carte_di(MAZZI_PRONTI_BASI["ciurma"][1])
    s = B.nuovo(5, m, m, regole=N)
    assert set(s.poteri) <= set(B.PISTE) and len(set(s.poteri)) == 3
    assert set(s.favoriti) <= set(CINQUE) and len(set(s.favoriti)) == 3
    assert all(b.vita == B.VITA_BASE for L in s.lati for b in L.basi)
    # stesso seme, stesse piste; il disegno dell'arena resta giusto: lava a sinistra, fonte a destra
    t = B.nuovo(5, m, m, regole=N)
    assert (t.poteri, t.favoriti) == (s.poteri, s.favoriti)
    for seme in range(40):
        p = B.nuovo(seme, m, m, regole=N).poteri
        assert "lava" not in p or p[0] == "lava"
        assert "fonte" not in p or p[2] == "fonte"
    # le regole nuove di prima delle piste restano giocabili (servono ai registri già salvati)
    prima = B.nuovo(5, m, m, regole=replace(N, piste=False))
    assert set(prima.poteri) <= set(B.POTERI) and prima.favoriti == []
    # con le regole classiche niente cambia
    c = B.nuovo(5, m, m)
    assert set(c.poteri) <= set(B.POTERI) and c.favoriti == []


def test_il_ruolo_favorito_ha_un_attacco_in_piu_solo_in_quella_pista() -> None:
    s = partita(["-"] * 3, ["attaccante", "tank", "veloce"])
    B.gioca_turno(s, B.Piano((B.Schiera("a0", 0, 0), B.Schiera("b0", 1, 0))), FERMO)
    a, b = in_campo(s, "a0"), in_campo(s, "b0")
    att = B.FORMA_RUOLO["attaccante"][3][0]
    assert B.attacco(s, a) == att + B.FAVORITO  # attaccante nella pista degli attaccanti
    assert B.attacco(s, b) == B.FORMA_RUOLO["lottatore"][3][0]  # lottatore nella pista dei tank
    # il colpo alla base e il conto usano l'Attacco con il bonus
    vita = s.lati[1].basi[0].vita
    ev = B.gioca_turno(s, FERMO, FERMO)
    assert s.lati[1].basi[0].vita == vita - (att + B.FAVORITO)
    assert any(e["t"] == "colpo" and e["uid"] == a.uid and e["n"] == att + 1 for e in ev)


def test_il_torneo_da_energia_alla_prima_carta_di_ogni_lato() -> None:
    s = partita(["torneo", "-", "-"])
    ev = B.gioca_turno(s, B.Piano((B.Schiera("a0", 0, 0),)), FERMO)
    assert {"t": "potere", "lato": 0, "potere": "torneo", "corsia": 0} in ev
    attesa = B.entrata_energia(2, N) + N.riserva + 1  # il turno, la riserva piena, il Torneo
    assert s.lati[0].energia == attesa and s.lati[1].energia == attesa - 1
    # la seconda carta lì non dà niente; il rivale ha ancora il suo premio
    s.lati[0].energia = s.lati[1].energia = 30
    ev = B.gioca_turno(s, B.Piano((B.Schiera("b0", 0, 1),)), B.Piano((B.Schiera("a1", 0, 0),)))
    premi = [e["lato"] for e in ev if e["t"] == "potere"]
    assert premi == [1]
    assert s.torneo == [{0}, {0}]


def test_la_luna_rossa_premia_la_carta_con_piu_attacco_di_ogni_lato() -> None:
    s = partita(["luna", "-", "-"])
    piano = B.Piano((B.Schiera("c0", 0, 0), B.Schiera("a0", 0, 1), B.Schiera("b0", 1, 0)))
    B.gioca_turno(s, piano, B.Piano((B.Schiera("c1", 2, 2),)))
    F = B.FORMA_RUOLO
    assert B.attacco(s, in_campo(s, "a0")) == F["attaccante"][3][0] + B.LUNA  # la più forte
    assert B.attacco(s, in_campo(s, "c0")) == F["tank"][3][0]
    assert B.attacco(s, in_campo(s, "c1")) == F["tank"][3][0]  # altra pista
    assert B.attacco(s, in_campo(s, "b0")) == F["lottatore"][3][0]  # altra pista
    # vale per i due lati: il rivale da solo nella pista della Luna è il più forte dei suoi
    u = partita(["luna", "-", "-"])
    B.gioca_turno(u, FERMO, B.Piano((B.Schiera("c1", 0, 2),)))
    assert B.attacco(u, in_campo(u, "c1")) == F["tank"][3][0] + B.LUNA
    # a parità vale quella più a sinistra
    t = partita(["luna", "-", "-"])
    pari = t.lati[0].mazzo.pop()  # un altro equilibrato da 4: stesso Attacco di b0
    t.lati[0].mano.append(pari)
    B.gioca_turno(t, B.Piano((B.Schiera("b0", 0, 1), B.Schiera(pari.id, 0, 0))), FERMO)
    assert B.attacco(t, in_campo(t, pari.id)) == F["lottatore"][3][0] + B.LUNA
    assert B.attacco(t, in_campo(t, "b0")) == F["lottatore"][3][0]


def test_lava_fonte_e_palestra() -> None:
    s = partita(["lava", "palestra", "fonte"])
    piano = [
        B.Piano((B.Schiera(f"b{k}", 0, 0), B.Schiera(f"a{k}", 1, 0), B.Schiera(f"d{k}", 2, 0)))
        for k in (0, 1)
    ]
    ev = B.gioca_turno(s, *piano)
    F = B.FORMA_RUOLO
    # palestra: chi entra ha +2 Vita, per tutti e due i lati
    assert all(e["vita"] == F["attaccante"][3][2] + 2 for e in ev
               if e["t"] == "schiera" and e["corsia"] == 1)  # fmt: skip
    # lava: a fine turno ogni carta lì perde 1 Vita
    lava = [e for e in ev if e["t"] == "danno" and e.get("fonte") == "lava"]
    assert {e["uid"] for e in lava} == {in_campo(s, "b0").uid, in_campo(s, "b1").uid}
    assert all(e["n"] == 1 for e in lava)
    # ...ma non scende mai sotto 1: la lava da sola non abbatte nessuno
    v = partita(["lava", "-", "-"])
    B.gioca_turno(v, B.Piano((B.Schiera("b0", 0, 0),)), FERMO)
    b0 = in_campo(v, "b0")
    b0.vita = 2
    B.gioca_turno(v, FERMO, FERMO)
    assert b0.vita == 1
    ev = B.gioca_turno(v, FERMO, FERMO)
    assert b0.vita == 1 and not any(e.get("fonte") == "lava" for e in ev)
    # fonte: una carta ferita lì recupera 1 Vita a fine turno
    t = partita(["-", "-", "fonte"])
    B.gioca_turno(t, B.Piano((B.Schiera("b0", 2, 0),)), FERMO)
    b0 = in_campo(t, "b0")
    b0.vita -= 3
    ev = B.gioca_turno(t, FERMO, FERMO)
    assert {"t": "cura", "uid": b0.uid, "n": 1, "vita": b0.vita} in ev
    assert b0.vita == b0.vita_max - 2


def test_la_cpu_gioca_partite_intere_e_sa_del_torneo() -> None:
    mazzi = [carte_di(MAZZI_PRONTI_BASI[k][1]) for k in ("cacciatori", "saiyan")]
    r = random.Random(3)
    s = B.nuovo(8, *mazzi, forme=[forme_forti(m) for m in mazzi], regole=N)
    while not s.finita:
        B.gioca_turno(s, AI.piano_pensato(s, 0, r), AI.piano_pensato(s, 1, r))
    assert s.turno <= 9
    # a parità di tutto il resto la CPU preferisce la pista del Torneo, finché non ha il premio
    t = partita(["-", "torneo", "-"])
    c = t.lati[0].mano[0]
    assert AI._valore_posto(t, 0, c, 1, 0) > AI._valore_posto(t, 0, c, 0, 0)
    t.torneo[0].add(1)
    assert AI._valore_posto(t, 0, c, 1, 0) == AI._valore_posto(t, 0, c, 0, 0)
    # e la copia della partita porta con sé favoriti e Torneo, senza condividerli
    k = B.clona(t)
    k.torneo[0].add(2)
    assert k.favoriti == t.favoriti and t.torneo[0] == {1}


def test_l_api_dice_regola_e_ruolo_favorito_di_ogni_pista() -> None:
    st = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4, "regole": "nuove"})
    corsie = st.json()["stato"]["corsie"]
    assert all(c["potere"] in B.PISTE and c["testo_potere"] == B.PISTE[c["potere"]] for c in corsie)
    assert all(c["favorito"] in CINQUE for c in corsie)
    st = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4, "regole": "classiche"})
    corsie = st.json()["stato"]["corsie"]
    assert all(c["potere"] in B.POTERI and c["favorito"] is None for c in corsie)


def test_un_campione_e_un_asso_costa_almeno_cinque_e_ne_ha_i_numeri() -> None:
    m = carte_di(MAZZI_PRONTI_BASI["cacciatori"][1])
    scritto = next(c for c in m if c.id == "tanjiro-kamado")
    assert scritto.costo == 3
    s = B.nuovo(2, m, m, forme=[forme_forti(m), forme_forti(m)], regole=N)
    tutte = [*s.lati[0].mano, *s.lati[0].mazzo]
    for cid in ("tanjiro-kamado", "zenitsu-agatsuma"):
        c = next(x for x in tutte if x.id == cid)
        assert c.costo == N.asso == 5
        assert (c.att, c.dif, c.pv) == B.FORMA_RUOLO[c.ruolo][4]
        # la forma non è mai più debole del campione
        f = s.forme[0][cid].carta
        assert f.att >= c.att and f.dif >= c.dif and f.pv >= c.pv
    # chi non è campione in questa partita resta al suo costo, e così le regole classiche
    senza = B.nuovo(2, m, m, regole=N)
    assert next(x for x in [*senza.lati[0].mano, *senza.lati[0].mazzo]
                if x.id == "tanjiro-kamado").costo == 3  # fmt: skip
    classica = B.nuovo(2, m, m, forme=[forme_forti(m), forme_forti(m)])
    assert next(x for x in [*classica.lati[0].mano, *classica.lati[0].mazzo]
                if x.id == "tanjiro-kamado").costo == 3  # fmt: skip
