"""Milestone 78: mazzi personali del Duello a basi, mazzo in regalo e partita col proprio mazzo."""

from fastapi.testclient import TestClient

from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.main import app
from app.mazzi_basi_api import errori_mazzo_basi
from tests.test_album import economiche, profilo_con

client = TestClient(app)


def test_regole_del_mazzo() -> None:
    carte = economiche(15)
    assert errori_mazzo_basi(carte[:14], set(carte)) == []
    assert "14" in errori_mazzo_basi(carte[:13], set(carte))[0]
    assert errori_mazzo_basi([*carte[:13], carte[0]], set(carte)) == ["ci sono carte ripetute"]
    assert errori_mazzo_basi(carte[:14], set(carte[:13])) == ["puoi usare solo carte che possiedi"]
    forma = [*carte[:13], "monkey-d-luffy--gear-4"]
    assert errori_mazzo_basi(forma, {*carte, forma[-1]}) == [
        "ci sono carte che non si possono usare"
    ]


def test_regalo_una_volta_sola_poi_si_gioca(tmp_path) -> None:  # type: ignore[no-untyped-def]
    pid = profilo_con(economiche(3), tmp_path, "regalo.db")
    vuoto = client.get(f"/api/basi/miei/{pid}").json()
    assert vuoto["mazzi"] == [] and vuoto["regalo"] is None and vuoto["mazzo"] == 14
    r = client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": "shinobi"})
    assert r.status_code == 200, r.text
    out = r.json()
    nome, ids = MAZZI_PRONTI_BASI["shinobi"]
    assert out["regalo"] == "shinobi"
    assert out["mazzi"][0]["nome"] == nome and out["mazzi"][0]["carte"] == ids
    assert out["mazzi"][0]["errori"] == [] and len(out["mazzi"][0]["campioni"]) == 2
    assert {c["id"] for c in out["carte"]} >= set(ids)
    # le carte entrano nell'album
    with session_scope() as s:
        assert set(ids) <= set(s.get(ProfileRow, pid).collezione)  # type: ignore[union-attr]
    # una volta sola
    r = client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": "saiyan"})
    assert r.status_code == 409
    # si gioca col proprio mazzo, con la forma scelta del campione
    camp = out["mazzi"][0]["campioni"][0]
    forme = {camp["id"]: camp["forme"][-1]["id"]}
    body = {"mazzo": "personale", "indice": 0, "profile_id": pid, "seed": 4, "forme": forme}
    r = client.post("/api/basi/start", json=body)
    assert r.status_code == 200, r.text
    mano = {c["id"] for c in r.json()["stato"]["mano"]}
    assert mano <= set(ids)


def test_salvare_e_modificare_i_mazzi(tmp_path) -> None:  # type: ignore[no-untyped-def]
    carte = economiche(16)
    pid = profilo_con(carte, tmp_path, "salva.db")
    mazzi = [{"nome": "Primo", "carte": carte[:14]}, {"nome": "Secondo", "carte": carte[2:16]}]
    r = client.put(f"/api/basi/miei/{pid}", json={"mazzi": mazzi})
    assert r.status_code == 200, r.text
    assert [m["nome"] for m in r.json()["mazzi"]] == ["Primo", "Secondo"]
    r = client.put(f"/api/basi/miei/{pid}", json={"mazzi": [{"nome": "Corto", "carte": carte[:9]}]})
    assert r.status_code == 422 and "Corto" in r.json()["detail"]
    altro = profilo_con(carte[:5], tmp_path, "altro.db")
    r = client.put(f"/api/basi/miei/{altro}", json={"mazzi": mazzi[:1]})
    assert r.status_code == 422 and "possiedi" in r.json()["detail"]


def test_partita_senza_mazzo_valido(tmp_path) -> None:  # type: ignore[no-untyped-def]
    pid = profilo_con(economiche(5), tmp_path, "senza.db")
    body = {"mazzo": "personale", "indice": 0, "profile_id": pid}
    assert client.post("/api/basi/start", json=body).status_code == 404
    with session_scope() as s:
        s.get(ProfileRow, pid).mazzi_basi = [{"nome": "Rotto", "carte": economiche(5)}]  # type: ignore[union-attr]
    r = client.post("/api/basi/start", json=body)
    assert r.status_code == 422 and "Rotto" in r.json()["detail"]
    assert client.post("/api/basi/start", json={"mazzo": "personale"}).status_code == 422
