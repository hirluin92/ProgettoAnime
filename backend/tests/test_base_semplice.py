"""Milestone 91, «base semplice»: ruoli dall'anime, numeri del ruolo, passive solo ai campioni."""

import random
from collections import Counter
from dataclasses import replace

from fastapi.testclient import TestClient

from app.basi_api import _tutte, carte_di, forme_a_caso, forme_forti, forme_per
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.duello.ruoli_basi import CINQUE, RUOLI, ruolo_di
from app.duello.schede_basi2 import forme2
from app.main import app

client = TestClient(app)
N = B.NUOVE


def _mazzo(k: str) -> list[B.Carta2]:
    return carte_di(MAZZI_PRONTI_BASI[k][1])


def test_ogni_personaggio_ha_un_ruolo_fra_i_cinque() -> None:
    ids = list(_tutte())
    personaggi = [i for i in ids if "--" not in i]
    assert not [i for i in personaggi if i not in RUOLI]  # nessuno dimenticato
    assert not [i for i in RUOLI if i not in ids]  # nessun nome sbagliato
    assert set(RUOLI.values()) == set(CINQUE)
    # una forma ha il ruolo del suo personaggio; i ruoli seguono gli anime
    assert ruolo_di("son-goku--super-saiyan") == ruolo_di("son-goku") == "lottatore"
    assert ruolo_di("jinbe") == "tank" and ruolo_di("roronoa-zoro") == "attaccante"
    assert ruolo_di("rock-lee") == "veloce" and ruolo_di("tony-tony-chopper") == "supporto"
    assert ruolo_di("sconosciuto", "guaritore") == "supporto"
    assert ruolo_di("sconosciuto", "boh") == "lottatore"
    # nessun ruolo è «quasi tutti»: prima 250 carte su 339 erano lottatori
    conta = Counter(ruolo_di(i) for i in ids)
    assert max(conta.values()) < len(ids) * 0.4 and min(conta.values()) >= 30


def test_ogni_ruolo_ha_una_forma_di_numeri_che_si_riconosce() -> None:
    F = B.FORMA_RUOLO
    assert set(F) == set(CINQUE) and all(len(v) == 6 for v in F.values())
    for costo in range(3, 7):
        a, t, lo, v, s = (F[r][costo - 1] for r in CINQUE)
        # Attacco: attaccante, veloce, equilibrato; tank e supporto colpiscono poco (milestone 95)
        assert a[0] > v[0] > lo[0] > t[0] == s[0]
        assert t[1] >= lo[1] + 2 and lo[1] == s[1] > a[1] == v[1] == 0  # Difesa: il tank stacca
        assert a[2] < lo[2] and t[2] < lo[2] < s[2]  # Vita: la più alta è del supporto
    # nessun muro senza fine: contro chi combatte (attaccante, equilibrato, veloce) un tank di
    # pari costo cade in 6 colpi al più
    for costo in range(1, 7):
        _, dif, pv = F["tank"][costo - 1]
        for r in ("attaccante", "lottatore", "veloce"):
            assert -(-pv // max(1, F[r][costo - 1][0] - dif)) <= 6, (r, costo)
    # i numeri crescono col costo, e la Difesa va davvero da 0 a 4
    for r in CINQUE:
        assert [x[0] for x in F[r]] == sorted(x[0] for x in F[r])
        assert [x[2] for x in F[r]] == sorted(x[2] for x in F[r])
    assert {x[1] for v in F.values() for x in v} == {0, 1, 2, 3, 4}
    assert [x[1] for x in F["tank"]] == sorted(x[1] for x in F["tank"])


def test_la_carta_normale_prende_i_numeri_del_ruolo_e_perde_la_passiva() -> None:
    jinbe, lee = carte_di(["jinbe", "rock-lee"])
    assert jinbe.passiva.tipo != "-"  # com'è scritta ha una passiva
    j, r = B.adatta(jinbe, N), B.adatta(lee, N)
    assert (j.ruolo, j.att, j.dif, j.pv) == ("tank", *B.FORMA_RUOLO["tank"][jinbe.costo - 1])
    assert j.passiva == B.NESSUNA
    assert j.attiva.tipo == jinbe.attiva.tipo and j.attiva.costo == 0  # la mossa resta la sua
    # il veloce ha l'unica regola di ruolo: si sposta e colpisce
    assert (r.ruolo, r.passiva.tipo) == ("veloce", "fulmineo")
    # con le regole classiche la carta resta com'è
    assert B.adatta(jinbe, B.CLASSICHE) is jinbe


def test_il_campione_tiene_la_passiva_e_la_forma_la_sua_vita_in_piu() -> None:
    m = _mazzo("saiyan")
    forme = forme_forti(m)
    s = B.nuovo(3, m, m, forme=[forme, forme], regole=N)
    tutte = {c.id: c for c in [*s.lati[0].mano, *s.lati[0].mazzo]}
    scritte = {c.id: c for c in m}
    goku, scritto = tutte["son-goku"], scritte["son-goku"]
    att, dif, pv = B.FORMA_RUOLO["lottatore"][scritto.costo - 1]
    assert (goku.att, goku.dif, goku.pv) == (att, dif, pv)
    assert goku.passiva == scritto.passiva != B.NESSUNA
    f, f0 = s.forme[0]["son-goku"].carta, forme["son-goku"].carta
    # risvegliato ha i numeri del Risveglio di quella forma, non quelli classici
    assert (f.att, f.dif, f.pv) == B.RISVEGLIO_FORMA[f.id] != (f0.att, f0.dif, f0.pv)
    assert f.att > goku.att and f.pv >= goku.pv and f.ruolo == "lottatore"
    assert f.passiva == f0.passiva
    # le altre carte del mazzo non hanno passive (salvo la regola del veloce)
    normali = [c for c in tutte.values() if c.id not in forme]
    assert all(c.passiva.tipo in ("-", "fulmineo") for c in normali)
    assert all(c.ruolo in CINQUE for c in tutte.values())


def test_ogni_campione_ha_una_sola_forma_la_piu_forte_con_i_suoi_numeri() -> None:
    R = B.RISVEGLIO_FORMA
    forti: dict[str, B.Forma2] = {}
    basi: dict[str, B.Carta2] = {}
    for k in ("saiyan", "cacciatori", "ciurma", "shinobi"):
        m = _mazzo(k)
        for cid, f in forme_forti(m).items():
            c = next(x for x in m if x.id == cid)
            assert f.supplemento == max(x.supplemento for x in forme2(c))  # la più cara
            forti[f.carta.id] = B.adatta_forma(f, N, c)
            basi[f.carta.id] = B.adatta(c, N, campione=True)
    # la tabella ha solo le trasformazioni più forti, e non ce ne sono due uguali
    assert set(R) == set(forti) and len(set(R.values())) == len(R) == 8
    assert "son-goku--ultra-istinto" in R and "son-goku--super-saiyan" not in R
    for fid, f in forti.items():
        c, b = f.carta, basi[fid]
        assert (c.att, c.dif, c.pv) == R[fid]
        assert f.supplemento == 0 and f.attesa == 0
        # risvegliarsi non toglie mai niente
        assert c.att > b.att and c.dif >= b.dif and c.pv >= b.pv, fid
    # l'Attacco segue la scala degli anime: nessuno supera Goku, Tanjiro e Zenitsu sono in fondo
    att = {fid: v[0] for fid, v in R.items()}
    assert att["son-goku--ultra-istinto"] == att["vegeta--ultra-ego"] == max(att.values())
    piccoli = ("tanjiro-kamado--segno", "zenitsu-agatsuma--dio-del-tuono")
    assert max(att[k] for k in piccoli) < min(v for k, v in att.items() if k not in piccoli)
    # una forma che non è in tabella prende i numeri del suo ruolo
    goku = next(c for c in _mazzo("saiyan") if c.id == "son-goku")
    c = B.adatta_forma(forme2(goku)[0], N, goku).carta
    assert c.id == "son-goku--super-saiyan"
    assert (c.att, c.dif, c.pv) == B.RISVEGLIO_RUOLO["lottatore"]
    # con le regole classiche le forme restano quelle scritte, tutte e due
    m = _mazzo("saiyan")
    s = B.nuovo(1, m, m, forme=[forme_per(m), forme_per(m)])
    assert s.forme[0]["son-goku"] == forme_per(m)["son-goku"] == forme2(goku)[0]


def test_con_le_regole_nuove_la_partita_usa_solo_la_forma_piu_forte() -> None:
    from app.basi_api import PARTITE

    # anche se chi gioca chiede il Super Saiyan, con le regole nuove Goku ha l'Ultra Istinto
    corpo = {"mazzo": "saiyan", "seed": 4, "forme": {"son-goku": "son-goku--super-saiyan"}}
    r = client.post("/api/basi/start", json=corpo | {"regole": "nuove"}).json()
    s = PARTITE[r["id"]].stato
    for lato in (0, 1):
        for f in s.forme[lato].values():
            assert f.carta.id in B.RISVEGLIO_FORMA
    assert s.forme[0]["son-goku"].carta.id == "son-goku--ultra-istinto"
    # con le classiche la scelta resta di chi gioca
    r = client.post("/api/basi/start", json=corpo | {"regole": "classiche"}).json()
    assert PARTITE[r["id"]].stato.forme[0]["son-goku"].carta.id == "son-goku--super-saiyan"


def test_la_scelta_della_forma_mostra_i_numeri_delle_regole_nuove() -> None:
    mazzi = client.get("/api/basi/mazzi").json()
    forme = {f["id"]: f for m in mazzi for c in m["campioni"] for f in c["forme"]}
    g5 = forme["monkey-d-luffy--gear-5"]
    assert (g5["att_nuove"], g5["dif_nuove"], g5["vita_nuove"]) == B.RISVEGLIO_FORMA[g5["id"]]
    assert (g5["att"], g5["dif"], g5["vita"]) == (8, 1, 24)  # i classici restano
    assert g5["testo_attiva_nuove"] != g5["testo_attiva"]  # il danno della mossa è ridotto
    # la più forte è quella che costa di più: l'interfaccia la riconosce da qui
    assert g5["supplemento"] > forme["monkey-d-luffy--gear-4"]["supplemento"]


def test_la_cpu_schiera_prima_il_campione_solo_col_risveglio() -> None:
    m = _mazzo("cacciatori")
    for regole, attesa in ((N, "tanjiro-kamado"), (B.CLASSICHE, "kyojuro-rengoku")):
        s = B.nuovo(2, m, m, forme=[forme_per(m), forme_per(m)], regole=regole)
        L = s.lati[0]
        tutte = {c.id: c for c in [*L.mano, *L.mazzo]}
        # con le classiche costa 3; con le nuove è un asso da 5: l'energia basta per uno solo
        L.mano = [tutte["tanjiro-kamado"], tutte["kyojuro-rengoku"]]
        L.energia = 4 if regole == B.CLASSICHE else 5
        scelte = AI.schiera(s, 0, random.Random(1))
        assert [x.carta for x in scelte] == [attesa]


def test_il_colpo_porta_il_conto_attacco_meno_difesa() -> None:
    def carta(i: str, ruolo: str) -> B.Carta2:
        return B.Carta2(i, i, ruolo, 4, 1, 0, 1)

    riempi = [carta(f"r{k}", "lottatore") for k in range(B.MAZZO - 1)]
    s = B.nuovo(2, [carta("a", "attaccante"), *riempi], [carta("t", "tank"), *riempi],
                poteri=["-"] * 3, regole=N)  # fmt: skip
    for lato, cid in ((0, "a"), (1, "t")):
        L = s.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        L.mano = [next(c for c in tutte if c.id == cid)]
        L.mazzo = [c for c in tutte if c.id != cid]
        L.energia = 9
    ev = B.gioca_turno(s, B.Piano((B.Schiera("a", 0, 0),)), B.Piano((B.Schiera("t", 0, 0),)))
    colpi = {e["uid"]: e for e in ev if e["t"] == "colpo" and not e["base"]}
    a = next(i for i in B.carte_in_campo(s, 0))
    t = next(i for i in B.carte_in_campo(s, 1))
    (aa, _, _), (ta, td, _) = B.FORMA_RUOLO["attaccante"][3], B.FORMA_RUOLO["tank"][3]
    assert (colpi[a.uid]["att"], colpi[a.uid]["dif"], colpi[a.uid]["n"]) == (aa, td, aa - td)
    assert (colpi[t.uid]["att"], colpi[t.uid]["dif"], colpi[t.uid]["n"]) == (ta, 0, ta)
    # se la Difesa supera l'Attacco il conto lo dice: il danno è 1 lo stesso
    s2 = B.nuovo(2, [carta("u", "tank"), *riempi], [carta("t", "tank"), *riempi],
                 poteri=["-"] * 3, regole=N)  # fmt: skip
    for lato, cid in ((0, "u"), (1, "t")):
        L = s2.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        debole = replace(next(c for c in tutte if c.id == cid), att=1 if lato == 0 else 3)
        L.mano, L.mazzo, L.energia = [debole], [c for c in tutte if c.id != cid], 9
    ev = B.gioca_turno(s2, B.Piano((B.Schiera("u", 0, 0),)), B.Piano((B.Schiera("t", 0, 0),)))
    u = next(i for i in B.carte_in_campo(s2, 0))
    mio = next(e for e in ev if e["t"] == "colpo" and e["uid"] == u.uid)
    assert (mio["att"], mio["dif"], mio["n"]) == (1, td, 1)
    # con le regole classiche l'evento del colpo è quello di sempre
    s = B.nuovo(2, [carta("a", "x"), *riempi], [carta("t", "x"), *riempi], poteri=["-"] * 3)
    ev = B.gioca_turno(s, B.Piano(), B.Piano())
    assert all("att" not in e for e in ev)


def test_partite_intere_e_api_con_la_base_semplice() -> None:
    mazzi = [_mazzo("cacciatori"), _mazzo("ciurma")]
    r = random.Random(5)
    s = B.nuovo(5, *mazzi, forme=[forme_a_caso(m, r) for m in mazzi], regole=N)
    while not s.finita:
        B.gioca_turno(s, AI.piano_pensato(s, 0, r), AI.piano_pensato(s, 1, r))
    assert s.turno <= 9
    # l'API mostra le carte come si giocano: ruolo fra i cinque, numeri del ruolo
    st = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4, "regole": "nuove"})
    mano = st.json()["stato"]["mano"]
    assert all(c["ruolo"] in CINQUE for c in mano)
    for c in mano:
        if c["id"] not in ("monkey-d-luffy", "roronoa-zoro"):
            assert (c["att"], c["dif"], c["vita"]) == B.FORMA_RUOLO[c["ruolo"]][c["costo"] - 1]
    # con le classiche i numeri restano quelli scritti
    st = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 4, "regole": "classiche"})
    scritte = {c.id: c for c in _mazzo("ciurma")}
    assert all(c["vita"] == scritte[c["id"]].pv for c in st.json()["stato"]["mano"])
