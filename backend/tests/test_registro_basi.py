"""Milestone 71: registro delle partite del Duello a basi, segnalazioni e partite rigiocate."""

import json
import random

from fastapi.testclient import TestClient

from app.basi_api import carte_di, forme_a_caso
from app.db.session import configure
from app.duello import basi2 as B
from app.duello import registro_basi as REG
from app.duello.ai_basi2 import piano_pensato
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.main import app

client = TestClient(app)


def test_rigiocare_il_registro_da_la_stessa_partita() -> None:
    rng = random.Random(4)
    m0, m1 = carte_di(MAZZI_PRONTI_BASI["ciurma"][1]), carte_di(MAZZI_PRONTI_BASI["saiyan"][1])
    forme = [forme_a_caso(m0, rng), forme_a_caso(m1, rng)]
    s = B.nuovo(9, m0, m1, forme=forme)
    reg = REG.nuovo_registro("cpu", 9, [m0, m1], s.poteri, forme)
    eventi = []
    while not s.finita:
        p0, p1 = piano_pensato(s, 0, rng), piano_pensato(s, 1, rng)
        eventi.append(B.gioca_turno(s, p0, p1))
        REG.aggiungi_turno(reg, p0, p1, s)
    reg = json.loads(json.dumps(reg))  # come nel database
    rigiocati = list(REG.rigioca(reg))
    assert [ev for *_, ev in rigiocati] == eventi
    assert reg["finita"] and reg["vincitore"] == s.vincitore


def test_segnalare_una_partita_contro_la_cpu_e_leggerne_il_registro(tmp_path) -> None:  # type: ignore[no-untyped-def]
    configure(f"sqlite:///{tmp_path / 'reg.db'}")
    g = client.post("/api/basi/start", json={"mazzo": "shinobi", "livello": "facile", "seed": 2})
    codice = g.json()["codice"]
    assert len(codice) == 6
    out = client.post(f"/api/basi/{g.json()['id']}/turno", json={})
    assert out.status_code == 200
    # non segnalato: non si legge; segnalato ma in corso: si aspetta
    assert client.get(f"/api/basi/registro/{codice}").status_code == 404
    assert client.post("/api/basi/segnala", json={"codice": "ZZZZZZ"}).status_code == 404
    r = client.post("/api/basi/segnala", json={"codice": codice.lower(), "nota": "Goku strano"})
    assert r.status_code == 200
    assert client.get(f"/api/basi/registro/{codice}").status_code == 409
    for _ in range(B.TURNI_MAX):
        o = client.post(f"/api/basi/{g.json()['id']}/turno", json={}).json()
        if o["finita"]:
            break
    letto = client.get(f"/api/basi/registro/{codice}").json()
    assert letto["nota"] == "Goku strano" and letto["dati"]["finita"]
    assert letto["turni"] == len(letto["dati"]["piani"])
    *_, (_, _, _, ultimi) = REG.rigioca(letto["dati"])
    assert any(e["t"] == "fine" for e in ultimi)


def test_il_registro_di_una_partita_ancora_giocabile_non_si_legge(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Milestone 88: segnalare a metà e aspettare dieci minuti non mostra più seme e mazzi."""
    from datetime import UTC, datetime, timedelta

    from app import basi_api
    from app.db.models import RegistroBasi
    from app.db.session import session_scope

    configure(f"sqlite:///{tmp_path / 'reg2.db'}")
    g = client.post("/api/basi/start", json={"mazzo": "ciurma", "seed": 5}).json()
    assert client.post("/api/basi/segnala", json={"codice": g["codice"]}).status_code == 200

    def fermo_da(minuti: int) -> int:
        with session_scope() as s:
            r = s.get(RegistroBasi, g["codice"])
            assert r is not None
            r.updated_at = datetime.now(UTC) - timedelta(minutes=minuti)
        return client.get(f"/api/basi/registro/{g['codice']}").status_code

    assert fermo_da(11) == 409  # prima bastavano dieci minuti
    assert fermo_da(basi_api.RUN_TTL // 60 + 1) == 200  # la partita non si può più giocare
    # e una partita scaduta non accetta più turni
    basi_api.PARTITE[g["id"]].creata -= basi_api.RUN_TTL + 1
    assert client.post(f"/api/basi/{g['id']}/turno", json={}).status_code == 404


def test_tetto_di_partite_in_memoria(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Milestone 88: le partite in memoria hanno un tetto; escono le più vecchie."""
    from app import basi_api

    salvate = dict(basi_api.PARTITE)
    basi_api.PARTITE.clear()
    monkeypatch.setattr(basi_api, "MAX_PARTITE", 3)
    try:
        ids = [
            client.post("/api/basi/start", json={"mazzo": "ciurma"}).json()["id"] for _ in range(6)
        ]
        assert list(basi_api.PARTITE) == ids[-3:]
    finally:
        basi_api.PARTITE.update(salvate)
