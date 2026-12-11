"""Milestone 97: Gotenks è stato tolto da tutto il gioco. Chi lo possedeva riceve Goten e Trunks
(quelli che non ha già), oppure un rimborso; nei mazzi salvati il suo posto resta vuoto."""

import json
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.data_loader import load_characters, load_schede_duello
from app.db.models import ProfileRow
from app.db.session import configure, session_scope
from app.duello.ruoli_basi import RUOLI
from app.duello_api import _tutte
from app.main import app
from app.ritirate import (
    RIMBORSO_SCIOLTA,
    SCIOLTE,
    da_pulire,
    pulisci_collezione,
    pulisci_mazzo,
    rimborso_sciolte,
    ripulisci,
)

client = TestClient(app)
DATI = Path(__file__).parents[1] / "data"


def test_gotenks_non_e_piu_nel_gioco() -> None:
    assert "gotenks" not in load_characters()
    assert "gotenks" not in load_schede_duello()
    assert "gotenks" not in _tutte() and "gotenks" not in RUOLI
    assert len(load_characters()) == 284
    # i pezzi in cui si scioglie ci sono
    assert SCIOLTE == {"gotenks": ("goten", "trunks")}
    assert all(p in load_characters() for pezzi in SCIOLTE.values() for p in pezzi)
    # nessun boss lo schiera più: al suo posto c'è Piccolo
    boss = json.loads((DATI / "bosses.json").read_text("utf-8"))
    squadre = [b["squadra"] for b in boss]
    assert all(c in load_characters() for s in squadre for c in s)
    assert any("piccolo" in s and "freezer" in s for s in squadre)


def test_chi_aveva_gotenks_riceve_goten_e_trunks() -> None:
    assert pulisci_collezione(["gotenks", "nami"]) == ["goten", "nami", "trunks"]
    assert pulisci_collezione(["gotenks", "goten"]) == ["goten", "trunks"]
    assert rimborso_sciolte(["gotenks", "goten"]) == 0  # gliene mancava uno: lo riceve
    assert rimborso_sciolte(["gotenks", "goten", "trunks"]) == RIMBORSO_SCIOLTA
    assert rimborso_sciolte(["goten", "trunks"]) == 0
    # nei mazzi il posto resta vuoto
    assert pulisci_mazzo(["a", "gotenks", "b"]) == ["a", "b"]
    assert da_pulire([], [{"carte": ["gotenks"]}]) and not da_pulire(["goten"], [])


def test_la_pulizia_del_profilo_si_fa_una_volta_sola() -> None:
    row = SimpleNamespace(
        collezione=["gotenks", "goten", "trunks"],
        mazzi=[{"nome": "x", "carte": ["gotenks", "nami"]}],
        mazzi_basi=[{"nome": "y", "carte": ["gotenks", "trunks"]}],
        crediti=100,
    )
    ripulisci(row)
    assert row.collezione == ["goten", "trunks"] and row.crediti == 100 + RIMBORSO_SCIOLTA
    assert row.mazzi == [{"nome": "x", "carte": ["nami"]}]
    assert row.mazzi_basi == [{"nome": "y", "carte": ["trunks"]}]
    ripulisci(row)  # la seconda volta non c'è più niente da fare
    assert row.crediti == 100 + RIMBORSO_SCIOLTA
    # chi non aveva i pezzi li riceve e non prende Kiri; senza mazzi a basi resta None
    altro = SimpleNamespace(collezione=["gotenks"], mazzi=[], mazzi_basi=None, crediti=0)
    ripulisci(altro)
    assert altro.collezione == ["goten", "trunks"] and altro.crediti == 0
    assert altro.mazzi_basi is None


def test_album_e_mazzi_di_un_profilo_che_aveva_gotenks(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'g.db'}")
    pid = client.post("/api/profile", json={"name": "Anna"}).json()["id"]
    with session_scope() as s:
        row = s.get(ProfileRow, pid)
        assert row is not None
        row.collezione = ["gotenks", "nami"]
        row.mazzi_basi = [{"nome": "Mio", "carte": ["gotenks", "nami"]}]
        prima = row.crediti
    a = client.get(f"/api/album/{pid}").json()
    possedute = {x["carta"]["id"] for x in a["carte"] if x["posseduta"]}
    assert possedute == {"goten", "nami", "trunks"}
    m = client.get(f"/api/basi/miei/{pid}")
    assert m.status_code == 200
    # il mazzo salvato resta, senza Gotenks e da completare
    assert "gotenks" not in m.text and m.json()["mazzi"][0]["errori"]
    with session_scope() as s:
        row = s.get(ProfileRow, pid)
        assert row is not None and row.crediti == prima and "gotenks" not in row.collezione
