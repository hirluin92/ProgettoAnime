"""Duello sperimentale: un mazzo salvato nell'album entra nella stanza di prova.

Se ha più versioni della stessa famiglia (es. Luffy e Luffy Gear 5) se ne tiene una, i posti
liberati vanno a comuni possedute e il mazzo salvato resta com'era.
"""

import asyncio
import json

from fastapi.testclient import TestClient

from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello import prova as P
from app.main import app
from app.rooms.manager import RoomManager
from app.rooms.protocol import DuelloMosse, MazzoProprio, Start, VersioneProva
from tests.test_album import economiche, profilo_con

client = TestClient(app)


def _profilo(tmp_path, mazzo: list[str], extra: list[str]) -> str:  # type: ignore[no-untyped-def]
    pid = profilo_con([*mazzo, *extra], tmp_path, "salvati.db")
    with session_scope() as s:
        s.get(ProfileRow, pid).mazzi = [{"nome": "Il mio", "carte": mazzo}]  # type: ignore[union-attr]
    return pid


def _vecchio() -> tuple[list[str], list[str]]:
    comuni = economiche(12)
    return [P.LUFFY, P.GEAR5, *comuni[:6]], comuni[6:]


def test_anteprima_spiega_il_conflitto_e_non_tocca_l_originale(tmp_path) -> None:  # type: ignore[no-untyped-def]
    mazzo, extra = _vecchio()
    pid = _profilo(tmp_path, mazzo, extra)
    a = client.get(f"/api/album/{pid}/mazzi/0/prova").json()
    assert a["nome"] == "Il mio" and a["originale"] == mazzo
    assert len(a["conflitti"]) == 1 and "stessa famiglia" in a["conflitti"][0]
    assert a["versioni"] == [P.LUFFY, P.GEAR5] and a["tenuta"] == P.LUFFY
    assert a["tolte"] == [P.GEAR5] and len(a["aggiunte"]) == 1 and a["aggiunte"][0] in extra
    assert len(a["carte"]) == 8
    # si può tenere l'altra versione
    b = client.get(f"/api/album/{pid}/mazzi/0/prova", params={"tieni": P.GEAR5}).json()
    assert b["tenuta"] == P.GEAR5 and b["tolte"] == [P.LUFFY]
    assert next(c for c in b["carte"] if c["id"] == P.GEAR5)["potenza"] == 10
    # il mazzo salvato è ancora quello di prima
    assert client.get(f"/api/album/{pid}").json()["mazzi"][0]["carte"] == mazzo


def test_senza_carte_per_sostituire_si_spiega(tmp_path) -> None:  # type: ignore[no-untyped-def]
    mazzo, _ = _vecchio()
    pid = _profilo(tmp_path, mazzo, [])
    r = client.get(f"/api/album/{pid}/mazzi/0/prova")
    assert r.status_code == 422 and "sostituire" in r.json()["detail"]


def test_mazzo_senza_conflitti_entra_cosi_com_e(tmp_path) -> None:  # type: ignore[no-untyped-def]
    mazzo = economiche(8)
    pid = _profilo(tmp_path, mazzo, [])
    a = client.get(f"/api/album/{pid}/mazzi/0/prova").json()
    assert a["conflitti"] == [] and a["tolte"] == [] and [c["id"] for c in a["carte"]] == mazzo


class _Sock:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_text(self, data: str) -> None:
        self.sent.append(data)


def test_stanza_con_mazzo_salvato_e_riconnessione(tmp_path) -> None:  # type: ignore[no-untyped-def]
    mazzo, extra = _vecchio()
    pid = _profilo(tmp_path, mazzo, extra)

    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, _Sock())
        # Bruno sceglie Gear 4 per il mazzo pronto, poi passa al suo mazzo salvato
        await mgr.handle(room, ospite.id, VersioneProva(carta=P.GEAR4))
        await mgr.handle(room, ospite.id, MazzoProprio(profile_id=pid, indice=0, tieni=P.GEAR5))
        m = next(x for x in room.view().mazzi_prova if x.giocatore == ospite.id)
        assert m.proprio == "Il mio" and m.versioni == [] and m.versione == P.GEAR5
        assert m.tolte == ["Monkey D. Luffy"] and len(m.aggiunte) == 1
        # profilo sbagliato: errore, nessun cambiamento
        await mgr.handle(room, host.id, MazzoProprio(profile_id="non-un-uuid", indice=0))
        assert next(x for x in room.view().mazzi_prova if x.giocatore == host.id).proprio is None
        # torna al mazzo pronto e poi di nuovo al salvato
        await mgr.handle(room, ospite.id, MazzoProprio(indice=None))
        m = next(x for x in room.view().mazzi_prova if x.giocatore == ospite.id)
        assert m.proprio is None and m.versione == P.GEAR4  # la versione scelta prima resta
        await mgr.handle(room, ospite.id, MazzoProprio(profile_id=pid, indice=0))

        await mgr.handle(room, host.id, Start())
        t = room.extras["duelli"]
        bruno = next(g for g in t.giocatori if g.id == ospite.id)
        ids = [c.id for c in bruno.mazzo]
        assert P.LUFFY in ids and P.GEAR5 not in ids and len(ids) == 8
        d = t.corrente[0]

        # Bruno si disconnette e rientra: ritrova il duello allo stesso turno, con la stessa mano
        mano_prima = [c.id for c in d.stato.lati[d.lato_di(ospite.id)].mano]
        await mgr.handle(room, host.id, DuelloMosse(mosse=[]))
        sock = room.sockets[ospite.id]
        await mgr.disconnect(room, ospite, sock)  # type: ignore[arg-type]
        nuovo = _Sock()
        await mgr.connect(room, ospite, nuovo)
        duelli = [json.loads(x) for x in nuovo.sent if json.loads(x)["type"] == "duello"]
        assert duelli, "al rientro arriva lo stato del duello"
        vista = duelli[-1]["vista"]
        assert vista["turno"] == d.stato.turno == 1 and vista["prova"] is True
        assert [c["id"] for c in vista["mano"]] == mano_prima
        # l'host aveva già consegnato: Bruno conferma e il turno si risolve
        await mgr.handle(room, ospite.id, DuelloMosse(mosse=[]))
        assert d.stato.turno == 2

    asyncio.run(go())
