import random

from fastapi.testclient import TestClient

from app import ranked
from app.db.models import ProfileRow, RankedGhost
from app.db.session import configure, session_scope
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.main import app
from app.ranked import SOGLIE_SETTIMANA, gradino, lega_di, nuovo_mmr

client = TestClient(app)


def giocatore(nome: str, utente: str | None = "auto") -> str:
    pid = client.post("/api/profile", json={"name": nome}).json()["id"]
    if utente:
        u = nome.lower() if utente == "auto" else utente
        r = client.post(
            "/api/account/registra",
            json={"profile_id": pid, "username": u, "password": "password1"},
        )
        assert r.status_code == 200, r.text
    return pid


def con_mazzo(pid: str, mazzo: str = "ciurma") -> str:
    r = client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": mazzo})
    assert r.status_code == 200, r.text
    return pid


def partita_ranked(pid: str, rnd: random.Random | None = None, passa: bool = True) -> dict:  # type: ignore[type-arg]
    """Una partita classificata a basi giocata fino in fondo (passando: la CPU vince)."""
    st = client.post(f"/api/ranked/{pid}/start", json={"indice": 0})
    assert st.status_code == 200, st.text
    st = st.json()
    g = st["partita"]
    out: dict = {"finita": False}  # type: ignore[type-arg]
    while not out["finita"]:
        out = client.post(f"/api/basi/{g['id']}/turno", json={}).json()
    out["avversario"] = st["avversario"]
    return out


def test_leagues_and_steps() -> None:
    assert lega_di(1000) == ("Argento", "II")
    assert lega_di(700) == ("Bronzo", "IV") and lega_di(100) == ("Bronzo", "IV")
    assert lega_di(899) == ("Bronzo", "I") and lega_di(900) == ("Argento", "IV")
    assert lega_di(1699) == ("Diamante", "I") and lega_di(1700) == ("Campione", None)
    assert lega_di(5000) == ("Campione", None)
    assert [gradino(m) for m in (0, 700, 750, 1700, 3000)] == [0, 0, 1, 20, 20]


def test_mmr_update_is_zero_sum_symmetric_and_larger_in_placement() -> None:
    assert nuovo_mmr(1000, 1000, 1.0, 10) == 1012 and nuovo_mmr(1000, 1000, 0.0, 10) == 988
    assert nuovo_mmr(1000, 1000, 1.0, 0) == 1024  # piazzamento: K doppio
    assert nuovo_mmr(1000, 1400, 1.0, 10) > nuovo_mmr(1000, 1000, 1.0, 10)  # batti uno più forte
    assert nuovo_mmr(1000, 1000, 0.5, 10) == 1000


def test_account_required_and_full_ranked_game(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'r1.db'}")
    anonimo = con_mazzo(giocatore("Anon", utente=None))
    assert client.post(f"/api/ranked/{anonimo}/start", json={}).status_code == 403
    pid = giocatore("Anna")
    # senza mazzo a basi non si gioca
    assert client.post(f"/api/ranked/{pid}/start", json={}).status_code == 404
    con_mazzo(pid)
    s0 = client.get(f"/api/ranked/{pid}").json()
    assert s0["mmr"] == 1000 and s0["in_piazzamento"] and s0["piazzamento_rimaste"] == 5
    out = partita_ranked(pid)
    assert out["finita"] and out["ranked"]["mmr_prima"] == 1000 and out["ranked"]["in_piazzamento"]
    assert out["vinto"] is not True and out["ranked"]["mmr_dopo"] <= 1000
    s1 = client.get(f"/api/ranked/{pid}").json()
    assert s1["partite"] == 1 and s1["partite_settimana"] == 1 and s1["piazzamento_rimaste"] == 4
    assert s1["mmr"] == out["ranked"]["mmr_dopo"]
    # le carte in campo sono del mazzo scelto
    st = client.post(f"/api/ranked/{pid}/start", json={"indice": 0}).json()
    nome, ids = MAZZI_PRONTI_BASI["ciurma"]
    assert {c["id"] for c in st["partita"]["stato"]["mano"]} <= set(ids)


def test_ghosts_become_opponents_of_other_players(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'r2.db'}")
    anna, bruno = con_mazzo(giocatore("Anna")), con_mazzo(giocatore("Bruno"), "saiyan")
    primo = client.post(f"/api/ranked/{anna}/start", json={}).json()
    assert primo["avversario"]["fantasma"] is False
    assert primo["avversario"]["nome"].startswith("Sfidante")
    partita_ranked(anna)  # il mazzo di Anna diventa un fantasma
    with session_scope() as s:
        g = s.query(RankedGhost).filter_by(profile_id=anna).all()
        assert len(g) == 1 and g[0].mazzo == MAZZI_PRONTI_BASI["ciurma"][1]
    # Bruno (stesso livello) incontra il fantasma di Anna; Anna non incontra il proprio
    visto = {
        client.post(f"/api/ranked/{bruno}/start", json={}).json()["avversario"]["nome"]
        for _ in range(4)
    }
    assert visto == {"Anna"}
    assert (
        client.post(f"/api/ranked/{anna}/start", json={}).json()["avversario"]["fantasma"] is False
    )


def test_ghosts_are_capped_per_player(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'r3.db'}")
    pid = con_mazzo(giocatore("Carla"))
    for _ in range(ranked.MAX_FANTASMI + 2):
        partita_ranked(pid)
    with session_scope() as s:
        assert s.query(RankedGhost).filter_by(profile_id=pid).count() == ranked.MAX_FANTASMI
    assert client.get(f"/api/ranked/{pid}").json()["piazzamento_rimaste"] == 0


def test_weekly_goals_unlock_and_pay_once(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'r4.db'}")
    pid = con_mazzo(giocatore("Dario"))
    assert client.post(f"/api/ranked/{pid}/ritira", json={"partite": 5}).status_code == 409
    for _ in range(5):
        partita_ranked(pid)
    stato = client.get(f"/api/ranked/{pid}").json()
    assert stato["partite_settimana"] == 5 and stato["soglie"][0]["raggiunta"]
    assert not stato["soglie"][1]["raggiunta"]
    prima = client.get(f"/api/profile/{pid}").json()["crediti"]
    r = client.post(f"/api/ranked/{pid}/ritira", json={"partite": 5})
    assert r.status_code == 200 and r.json()["crediti"] == SOGLIE_SETTIMANA[5]
    assert client.get(f"/api/profile/{pid}").json()["crediti"] == prima + SOGLIE_SETTIMANA[5]
    assert client.post(f"/api/ranked/{pid}/ritira", json={"partite": 5}).status_code == 409
    assert client.post(f"/api/ranked/{pid}/ritira", json={"partite": 10}).status_code == 409
    assert client.post(f"/api/ranked/{pid}/ritira", json={"partite": 7}).status_code == 422


def test_leaderboard_only_lists_accounts_after_placement(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'r5.db'}")
    pid = giocatore("Elena")
    assert client.get(f"/api/ranked/{pid}").json()["classifica"] == []
    with session_scope() as s:
        row = s.get(ProfileRow, pid)
        row.ranked_partite, row.mmr = 5, 1650  # type: ignore[union-attr]
    c = client.get(f"/api/ranked/{pid}").json()["classifica"]
    assert [r["nome"] for r in c] == ["Elena"] and c[0]["lega"] == "Diamante"


def test_abbandonare_una_partita_costa_la_sconfitta(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'ra.db'}")
    pid = con_mazzo(giocatore("Abbandono"))
    prima = client.get(f"/api/ranked/{pid}").json()
    assert client.post(f"/api/ranked/{pid}/start", json={}).status_code == 200
    # si chiude il sito senza finire: l'MMR è già sceso e la partita conta
    dopo = client.get(f"/api/ranked/{pid}").json()
    assert dopo["mmr"] < prima["mmr"]
    assert dopo["partite"] == prima["partite"] + 1


def test_una_classificata_alla_volta(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Milestone 88: aprire partite a raffica non fa scendere: si ritrova quella in corso."""
    configure(f"sqlite:///{tmp_path / 'rb.db'}")
    pid = con_mazzo(giocatore("Raffica"))
    prima = client.post(f"/api/ranked/{pid}/start", json={}).json()
    punti = client.get(f"/api/ranked/{pid}").json()
    for _ in range(5):
        ancora = client.post(f"/api/ranked/{pid}/start", json={}).json()
        assert ancora["partita"]["id"] == prima["partita"]["id"]
        assert ancora["avversario"] == prima["avversario"]
    dopo = client.get(f"/api/ranked/{pid}").json()
    assert dopo["mmr"] == punti["mmr"] and dopo["partite"] == punti["partite"]
    # finita quella, se ne può aprire un'altra
    out: dict = {"finita": False}  # type: ignore[type-arg]
    while not out["finita"]:
        out = client.post(f"/api/basi/{prima['partita']['id']}/turno", json={}).json()
    nuova = client.post(f"/api/ranked/{pid}/start", json={}).json()
    assert nuova["partita"]["id"] != prima["partita"]["id"]
