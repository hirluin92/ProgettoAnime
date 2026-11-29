from fastapi.testclient import TestClient

from app.db.session import configure
from app.main import app
from app.rooms.manager import manager

client = TestClient(app)


def utente(nome: str, username: str | None) -> str:
    pid = client.post("/api/profile", json={"name": nome}).json()["id"]
    if username:
        r = client.post(
            "/api/account/registra",
            json={"profile_id": pid, "username": username, "password": "password1"},
        )
        assert r.status_code == 200, r.text
    return pid


def test_richiesta_accettazione_e_rimozione(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'am1.db'}")
    anna, bruno = utente("Anna", "anna_01"), utente("Bruno", "bruno_01")
    r = client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "Bruno_01"})
    assert r.status_code == 200
    assert [a["username"] for a in r.json()["inviate"]] == ["bruno_01"] and not r.json()["amici"]
    assert [a["username"] for a in client.get(f"/api/amici/{bruno}").json()["ricevute"]] == [
        "anna_01"
    ]
    # doppia richiesta e richiesta a sé stessi
    dup = client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "bruno_01"})
    assert dup.status_code == 409
    me = client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "anna_01"})
    assert me.status_code == 422
    # solo il destinatario può rispondere
    ok = client.post(
        "/api/amici/rispondi", json={"profile_id": bruno, "username": "anna_01", "accetta": True}
    )
    assert ok.status_code == 200 and [a["username"] for a in ok.json()["amici"]] == ["anna_01"]
    assert [a["username"] for a in client.get(f"/api/amici/{anna}").json()["amici"]] == ["bruno_01"]
    gia = client.post("/api/amici/richiesta", json={"profile_id": bruno, "username": "anna_01"})
    assert gia.status_code == 409
    fuori = client.post("/api/amici/rimuovi", json={"profile_id": anna, "username": "bruno_01"})
    assert fuori.status_code == 200 and not fuori.json()["amici"]
    assert not client.get(f"/api/amici/{bruno}").json()["amici"]


def test_richieste_incrociate_diventano_amicizia_e_rifiuto(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'am2.db'}")
    anna, bruno, carla = utente("A", "anna_01"), utente("B", "bruno_01"), utente("C", "carla_01")
    client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "bruno_01"})
    r = client.post("/api/amici/richiesta", json={"profile_id": bruno, "username": "anna_01"})
    assert [a["username"] for a in r.json()["amici"]] == ["anna_01"]
    client.post("/api/amici/richiesta", json={"profile_id": carla, "username": "anna_01"})
    no = client.post(
        "/api/amici/rispondi", json={"profile_id": anna, "username": "carla_01", "accetta": False}
    )
    assert no.status_code == 200 and not no.json()["ricevute"]
    assert [a["username"] for a in no.json()["amici"]] == ["bruno_01"]
    nessuna = client.post(
        "/api/amici/rispondi", json={"profile_id": anna, "username": "carla_01", "accetta": True}
    )
    assert nessuna.status_code == 404


def test_serve_un_account_e_il_nome_deve_esistere(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'am3.db'}")
    anonimo, anna = utente("Anon", None), utente("Anna", "anna_01")
    assert client.get(f"/api/amici/{anonimo}").status_code == 403
    r = client.post("/api/amici/richiesta", json={"profile_id": anonimo, "username": "anna_01"})
    assert r.status_code == 403
    r = client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "nessuno"})
    assert r.status_code == 404
    assert client.get("/api/amici/non-un-uuid").status_code == 422


def test_sfida_solo_agli_amici_con_stanza_vera_e_invito_che_scade(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'am4.db'}")
    anna, bruno = utente("Anna", "anna_01"), utente("Bruno", "bruno_01")
    stanza = client.post("/api/rooms", json={"name": "Anna"}).json()["code"]
    non_amici = client.post(
        "/api/amici/sfida", json={"profile_id": anna, "username": "bruno_01", "codice": stanza}
    )
    assert non_amici.status_code == 403
    client.post("/api/amici/richiesta", json={"profile_id": anna, "username": "bruno_01"})
    client.post(
        "/api/amici/rispondi", json={"profile_id": bruno, "username": "anna_01", "accetta": True}
    )
    finta = client.post(
        "/api/amici/sfida", json={"profile_id": anna, "username": "bruno_01", "codice": "ZZZZZ"}
    )
    assert finta.status_code == 404
    ok = client.post(
        "/api/amici/sfida", json={"profile_id": anna, "username": "bruno_01", "codice": stanza}
    )
    assert ok.status_code == 200
    visti = client.get(f"/api/amici/{bruno}/inviti").json()
    assert len(visti) == 1 and visti[0]["codice"] == stanza and visti[0]["da_username"] == "anna_01"
    assert client.get(f"/api/amici/{anna}/inviti").json() == []  # chi sfida non riceve l'invito
    # un secondo invito sostituisce il primo
    client.post(
        "/api/amici/sfida", json={"profile_id": anna, "username": "bruno_01", "codice": stanza}
    )
    assert len(client.get(f"/api/amici/{bruno}/inviti").json()) == 1
    # lo chiude il destinatario, non un altro
    inv = client.get(f"/api/amici/{bruno}/inviti").json()[0]["id"]
    assert (
        client.post(f"/api/amici/inviti/{inv}/chiudi", json={"profile_id": anna}).status_code == 404
    )
    assert (
        client.post(f"/api/amici/inviti/{inv}/chiudi", json={"profile_id": bruno}).status_code
        == 200
    )
    assert client.get(f"/api/amici/{bruno}/inviti").json() == []
    # la stanza sparisce: nessun invito pendente
    client.post(
        "/api/amici/sfida", json={"profile_id": anna, "username": "bruno_01", "codice": stanza}
    )
    manager.store.remove(stanza)
    assert client.get(f"/api/amici/{bruno}/inviti").json() == []
