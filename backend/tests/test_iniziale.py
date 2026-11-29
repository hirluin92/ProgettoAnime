"""Le carte iniziali: set fisso, valido per un mazzo, dato a chi ha la collezione vuota."""

import uuid

from fastapi.testclient import TestClient

from app.album import MAZZO, errori_mazzo, rarita
from app.duello_api import _tutte
from app.iniziale import NUMERO, carte_iniziali
from app.main import app

client = TestClient(app)


def test_set_fisso_e_fatto_di_carte_modeste() -> None:
    ids = carte_iniziali()
    tutte = _tutte()
    assert len(ids) == NUMERO == len(set(ids))
    assert ids == carte_iniziali()
    for i in ids:
        carta = tutte[i][0]
        assert carta.forma is None
        assert rarita(carta.rating) in ("comune", "rara")
    # una carta per anime
    assert len({tutte[i][0].anime for i in ids}) == NUMERO


def test_basta_per_un_mazzo_valido() -> None:
    ids = list(carte_iniziali())
    assert errori_mazzo(ids[:MAZZO], set(ids)) == []


def test_chi_inizia_ha_il_set_nell_album() -> None:
    pid = str(uuid.uuid4())
    r = client.post("/api/profile", json={"id": pid, "name": "Nuovo"})
    assert r.status_code == 200
    assert sorted(r.json()["collezione"]) == sorted(carte_iniziali())
    # ripetere l'accesso non cambia nulla
    r2 = client.post("/api/profile", json={"id": pid, "name": "Nuovo"})
    assert sorted(r2.json()["collezione"]) == sorted(carte_iniziali())


def test_il_profilo_con_carte_proprie_non_viene_toccato() -> None:
    pid = str(uuid.uuid4())
    client.post("/api/profile", json={"id": pid, "name": "Collezionista"})
    from app.db.models import ProfileRow
    from app.db.session import session_scope

    with session_scope() as s:
        s.get(ProfileRow, pid).collezione = ["naruto-uzumaki"]  # type: ignore[union-attr]
    r = client.post("/api/profile", json={"id": pid, "name": "Collezionista"})
    assert r.json()["collezione"] == ["naruto-uzumaki"]
