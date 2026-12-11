"""Milestone 62 (regole della 70): API del Duello a basi contro la CPU."""

from fastapi.testclient import TestClient

from app.duello import basi2 as B
from app.duello.mazzi_basi import CAMPIONI_BASI
from app.main import app

client = TestClient(app)


def test_mazzi_pronti_da_quattordici() -> None:
    mazzi = client.get("/api/basi/mazzi").json()
    assert [m["id"] for m in mazzi] == ["ciurma", "shinobi", "saiyan", "cacciatori"]
    assert all(len(m["carte"]) == B.MAZZO == 14 for m in mazzi)
    assert all(len({c["id"] for c in m["carte"]}) == B.MAZZO for m in mazzi)
    c0 = mazzi[0]["carte"][0]
    assert c0["testo_attiva"] and c0["testo_passiva"] and c0["attiva"] and c0["passiva"]
    # i campioni ci sono tutti, con le forme fra cui scegliere
    carte = {c["id"]: c for m in mazzi for c in m["carte"]}
    assert all(i in carte for cs in CAMPIONI_BASI.values() for i in cs)
    assert all(len(m["campioni"]) == 2 for m in mazzi)
    # i ruoli seguono gli anime: Jinbe è un tank, Zoro un attaccante
    assert carte["jinbe"]["ruolo"] == "tank" and carte["roronoa-zoro"]["ruolo"] == "attaccante"
    assert carte["son-goku"]["costo"] > carte["portgas-d-ace"]["costo"]


def _primo_posto_libero(stato: dict, corsia: int) -> int | None:  # type: ignore[type-arg]
    posti = stato["corsie"][corsia]["posti"][0]
    return next((k for k, x in enumerate(posti) if x is None), None)


def test_partita_intera_contro_la_cpu() -> None:
    for livello in ("facile", "normale"):
        r = client.post("/api/basi/start", json={"mazzo": "shinobi", "livello": livello, "seed": 5})
        assert r.status_code == 200, r.text
        g = r.json()
        st = g["stato"]
        cadute: list[dict] = []  # type: ignore[type-arg]
        assert st["turno"] == 1 and len(st["mano"]) == B.MANO_INIZIALE and st["energia"] >= 2
        assert len(st["corsie"]) == 3 and all(c["testo_potere"] for c in st["corsie"])
        for _ in range(B.TURNI_MAX):
            schiera = []
            budget = st["energia"]
            for carta in st["mano"]:
                for corsia in range(3):
                    posto = _primo_posto_libero(st, corsia)
                    occupato = any(x["corsia"] == corsia and x["posto"] == posto for x in schiera)
                    if posto is not None and not occupato and carta["costo"] <= budget:
                        schiera.append({"carta": carta["id"], "corsia": corsia, "posto": posto})
                        budget -= carta["costo"]
                        break
            out = client.post(f"/api/basi/{g['id']}/turno", json={"schiera": schiera})
            assert out.status_code == 200, out.text
            o = out.json()
            st = o["stato"]
            assert o["eventi"][0]["t"] == "turno"
            # chi cade dice dove stava e com'era: la plancia ci lascia il segno «KO»
            cadute += [e for e in o["eventi"] if e["t"] == "cade"]
            if o["finita"]:
                break
        assert st["finita"] and o["vinto"] in (True, False, None)
        assert cadute and all(
            e["posto"] in (0, 1, 2) and e["lato"] in (0, 1) and e["carta_view"]["nome"]
            for e in cadute
        )
        assert client.post(f"/api/basi/{g['id']}/turno", json={}).status_code == 409


def test_mosse_non_valide_e_partita_sconosciuta() -> None:
    g = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 1}).json()
    r = client.post(f"/api/basi/{g['id']}/turno",
                    json={"schiera": [{"carta": "nessuna", "corsia": 0, "posto": 0}]})  # fmt: skip
    assert r.status_code == 422 and "mano" in r.json()["detail"]
    assert client.post("/api/basi/start", json={"mazzo": "boh"}).status_code == 422
    assert client.get("/api/basi/inesistente").status_code == 404


def test_eventi_dal_punto_di_vista_di_chi_guarda() -> None:
    g = client.post("/api/basi/start", json={"mazzo": "saiyan", "seed": 2}).json()
    st = g["stato"]
    carta = min(st["mano"], key=lambda c: c["costo"])
    piano = {"schiera": [{"carta": carta["id"], "corsia": 1, "posto": 1}]}
    o = client.post(f"/api/basi/{g['id']}/turno", json=piano).json()
    mie = [e for e in o["eventi"] if e["t"] == "schiera" and e["lato"] == 0]
    assert mie and mie[0]["carta"] == carta["id"] and mie[0]["carta_view"]["nome"]


def test_anteprima_del_turno_non_cambia_la_partita() -> None:
    corpo = {"mazzo": "saiyan", "seed": 11, "regole": "classiche"}
    g = client.post("/api/basi/start", json=corpo).json()
    st = g["stato"]
    carta = min(st["mano"], key=lambda c: c["costo"])
    assert carta["costo"] <= st["energia"]
    piano = {"schiera": [{"carta": carta["id"], "corsia": 1, "posto": 0}]}
    r = client.post(f"/api/basi/{g['id']}/anteprima", json=piano)
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["turno"] == 1 and len(a["basi"]) == 3 and len(a["nuove"]) == 1
    ((uid, dove),) = a["nuove"].items()
    assert dove == [1, 0]
    # nessun rivale in campo: la carta colpisce la base della pista 2 con tutto l'Attacco
    (colpo,) = a["colpi"]
    assert colpo == {"uid": int(uid), "bersaglio": None, "corsia": 1, "n": a["basi"][1][1]}
    assert a["basi"][1][1] >= carta["att"]
    # la partita è rimasta al turno 1, con la carta ancora in mano
    dopo = client.get(f"/api/basi/{g['id']}").json()["stato"]
    assert dopo["turno"] == 1 and len(dopo["mano"]) == len(st["mano"])
    # piano non valido: 422, come per il turno
    brutto = {"schiera": [{"carta": "non-esiste", "corsia": 0, "posto": 0}]}
    assert client.post(f"/api/basi/{g['id']}/anteprima", json=brutto).status_code == 422
    assert client.post("/api/basi/inesistente/anteprima", json={}).status_code == 404


def test_la_forma_non_promette_vita_che_non_da() -> None:
    from app.basi_api import carte_di
    from app.duello.mazzi_basi import MAZZI_PRONTI_BASI

    for m in client.get("/api/basi/mazzi").json():
        # i mazzi pronti mostrano le carte come si giocano con le regole del gioco (milestone 94)
        carte = {c["id"]: c for c in m["carte"]}
        scritte = {c.id: c for c in carte_di(MAZZI_PRONTI_BASI[m["id"]][1])}
        for camp in m["campioni"]:
            assert carte[camp["id"]]["costo"] >= 5  # un campione è un asso
            for f in camp["forme"]:
                # regole del gioco: il Risveglio non ha meno Vita del campione
                assert f["vita_nuove"] >= carte[camp["id"]]["vita"]
                # regole classiche: la Vita promessa è quella scritta più l'aumento
                assert f["vita"] == scritte[camp["id"]].pv + f["aumento"]
