"""Milestone 80: la Scala del Duello a basi col proprio mazzo e i potenziamenti della corsa."""

from fastapi.testclient import TestClient

from app import scala_basi as S
from app.db.session import configure
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.main import app

client = TestClient(app)


def giocatore(tmp_path, nome: str = "Scalatore") -> str:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'sb.db'}")
    pid = client.post("/api/profile", json={"name": nome}).json()["id"]
    assert client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": "shinobi"}).status_code == 200
    return pid


def test_avversari_sempre_piu_forti() -> None:
    assert [S.vita_rivale(g) for g in (1, 2, 3, 12)] == [0, 0, 1, 5]
    assert [S.e_boss(g) for g in (3, 4, 8, 12)] == [False, True, True, True]
    assert S.attacco_rivale(4) == 1 and S.attacco_rivale(5) == 0
    assert S.livello_cpu(1) == "facile" and S.livello_cpu(3) == "normale"
    # i quattro mazzi pronti a rotazione, sempre uguali a pari seme
    giri = [S.rivale_di(7, g) for g in range(1, 5)]
    assert sorted(giri) == sorted(MAZZI_PRONTI_BASI) and giri == [
        S.rivale_di(7, g) for g in range(1, 5)
    ]
    base = {c.id: c for c in S.carte_di(MAZZI_PRONTI_BASI[S.rivale_di(7, 4)][1])}
    for c in S.mazzo_rivale(7, 4):
        assert c.pv == base[c.id].pv + 1 and c.att == base[c.id].att + 1


def test_corsa_vinta_potenziamento_poi_sconfitta(tmp_path) -> None:  # type: ignore[no-untyped-def]
    pid = giocatore(tmp_path)
    r = client.post("/api/scala-basi/start", json={"profile_id": pid, "indice": 0})
    assert r.status_code == 200, r.text
    run = r.json()
    assert run["gradino"] == 1 and run["max_gradini"] == 12 and len(run["mazzo"]) == 14
    assert {c["id"] for c in run["mazzo"]} == set(MAZZI_PRONTI_BASI["shinobi"][1])
    g = client.post(f"/api/scala-basi/{run['run_id']}/gioca").json()
    assert client.post(f"/api/scala-basi/{run['run_id']}/gioca").status_code == 409  # già in corso
    # vittoria al primo gradino: tre potenziamenti su tre carte diverse
    es = S.chiudi(run["run_id"], True)
    assert es.vinto and not es.finita and es.vinti == 1 and len(es.offerte) == 3
    assert {o.tipo for o in es.offerte} == {"vita", "attacco", "difesa"}
    assert len({o.carta_id for o in es.offerte}) == 3
    assert client.post(f"/api/scala-basi/{run['run_id']}/gioca").status_code == 409  # prima scegli
    vita = next(i for i, o in enumerate(es.offerte) if o.tipo == "vita")
    cid = es.offerte[vita].carta_id
    prima = next(c for c in run["mazzo"] if c["id"] == cid)
    v = client.post(f"/api/scala-basi/{run['run_id']}/scegli", json={"indice": vita}).json()
    dopo = next(c for c in v["mazzo"] if c["id"] == cid)
    assert v["gradino"] == 2 and v["offerte"] == [] and dopo["vita"] == prima["vita"] + 3
    assert v["potenziate"] == {cid: "+3 Vita"}
    # al gradino 2 la carta potenziata entra in partita con la Vita in più
    g = client.post(f"/api/scala-basi/{run['run_id']}/gioca").json()
    out: dict = {"finita": False}  # type: ignore[type-arg]
    while not out["finita"]:  # passando sempre si perde: la corsa finisce col premio
        out = client.post(f"/api/basi/{g['id']}/turno", json={}).json()
    assert out["scala"]["finita"] and out["scala"]["vinti"] == 1 and out["scala"]["gradino"] == 2
    assert out["scala"]["premio"]["xp"] == 20 + 15 * 1
    fine = client.get(f"/api/scala-basi/{run['run_id']}").json()
    assert (
        fine["finita"] and client.post(f"/api/scala-basi/{run['run_id']}/gioca").status_code == 409
    )


def test_senza_mazzo_valido_non_si_parte(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'sb2.db'}")
    pid = client.post("/api/profile", json={"name": "Vuoto"}).json()["id"]
    assert client.post("/api/scala-basi/start", json={"profile_id": pid}).status_code == 404
    assert client.post("/api/scala-basi/start", json={"profile_id": "x"}).status_code == 422


def test_dodici_richieste_insieme_non_valgono_dodici_vittorie(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Milestone 88: un gradino si apre una volta sola e conta solo la partita in corso."""
    from concurrent.futures import ThreadPoolExecutor

    from fastapi import HTTPException

    from app.basi_api import PARTITE

    pid = giocatore(tmp_path, "Furbo")
    run = client.post("/api/scala-basi/start", json={"profile_id": pid, "indice": 0}).json()
    url = f"/api/scala-basi/{run['run_id']}/gioca"
    with ThreadPoolExecutor(12) as pool:
        codici = sorted(r.status_code for r in pool.map(lambda _: client.post(url), range(12)))
    assert codici == [200] + [409] * 11
    mie = [p for p in PARTITE.values() if p.scala == run["run_id"]]
    assert len(mie) == 1
    # una partita che non è il gradino in corso non fa salire
    try:
        S.chiudi(run["run_id"], True, "un-altra-partita")
        raise AssertionError("doveva rifiutare")
    except HTTPException as e:
        assert e.status_code == 409
    assert S.chiudi(run["run_id"], True, mie[0].id).vinti == 1
    try:  # la stessa partita una seconda volta: niente
        S.chiudi(run["run_id"], True, mie[0].id)
        raise AssertionError("doveva rifiutare")
    except HTTPException as e:
        assert e.status_code == 409
    assert client.get(f"/api/scala-basi/{run['run_id']}").json()["vinti"] == 1
