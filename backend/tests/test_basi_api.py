"""Milestone 62 (regole della 70): API del Duello a basi contro la CPU."""

from fastapi.testclient import TestClient

from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello import basi2 as B
from app.duello.mazzi_basi import CAMPIONI_BASI, MAZZI_PRONTI_BASI
from app.main import app
from tests.test_album import economiche, profilo_con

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


def test_mazzo_personale_completato_a_dodici(tmp_path) -> None:  # type: ignore[no-untyped-def]
    carte = economiche(14)
    pid = profilo_con(carte, tmp_path, "basi.db")
    with session_scope() as s:
        s.get(ProfileRow, pid).mazzi = [{"nome": "Mio", "carte": carte[:8]}]  # type: ignore[union-attr]
    body = {"mazzo": "personale", "indice": 0, "profile_id": pid, "seed": 3}
    r = client.post("/api/basi/start", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["mazzo_cpu"] in [n for n, _ in MAZZI_PRONTI_BASI.values()]
    pochi = profilo_con(carte[:9], tmp_path, "basi2.db")
    with session_scope() as s:
        s.get(ProfileRow, pochi).mazzi = [{"nome": "Mio", "carte": carte[:8]}]  # type: ignore[union-attr]
    r = client.post("/api/basi/start", json={"mazzo": "personale", "profile_id": pochi})
    assert r.status_code == 422 and "14" in r.json()["detail"]
