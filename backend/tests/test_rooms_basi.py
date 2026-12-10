"""Milestone 62: Duello a basi fra due amici in una stanza."""

import asyncio
import json

from app.rooms.manager import RoomManager
from app.rooms.protocol import (
    BasiAnteprima,
    BasiPiano,
    BasiProva,
    MazzoBasi,
    Rivincita,
    Start,
)


class _Sock:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_text(self, data: str) -> None:
        self.sent.append(data)

    def basi(self) -> list[dict]:  # type: ignore[type-arg]
        return [m for x in self.sent if (m := json.loads(x))["type"] == "basi"]


def test_partita_a_basi_in_stanza_con_timer_e_rivincita() -> None:
    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        socks = {host.id: _Sock(), ospite.id: _Sock()}
        for p in (host, ospite):
            await mgr.connect(room, p, socks[p.id])
        await mgr.handle(room, ospite.id, BasiProva(attivo=True))  # solo l'host
        assert room.basi is False
        await mgr.handle(room, host.id, BasiProva(attivo=True))
        await mgr.handle(room, ospite.id, MazzoBasi(mazzo="saiyan"))
        v = room.view()
        assert v.basi and v.mazzi_basi == {ospite.id: "saiyan"} and len(v.mazzi_basi_nomi) == 4
        await mgr.handle(room, host.id, Start())
        assert room.phase == "basi"
        sb = room.extras["basi"]
        assert sb.mazzi == ["ciurma", "saiyan"]
        m = socks[ospite.id].basi()[-1]
        assert m["mazzi"] == ["Saiyan", "Ciurma"] and m["vista"]["turno"] == 1
        # Anna schiera una carta, Bruno consegna vuoto: il turno si risolve. La mano è casuale:
        # se al primo turno non c'è una carta che si può pagare, Anna consegna vuoto anche lei.
        vista = socks[host.id].basi()[-1]["vista"]
        carta = min(vista["mano"], key=lambda c: c["costo"])
        schiera = carta["costo"] <= vista["energia"]
        piano = [{"carta": carta["id"], "corsia": 0, "posto": 0}] if schiera else []
        # anteprima: risposta privata, la partita non cambia e il rivale non riceve nulla
        prima = len(socks[ospite.id].sent)
        await mgr.handle(room, host.id, BasiAnteprima(schiera=piano, rid=7))
        esito = json.loads(socks[host.id].sent[-1])
        assert esito["type"] == "basi_anteprima" and esito["rid"] == 7
        assert esito["anteprima"]["turno"] == 1 and len(esito["anteprima"]["nuove"]) == len(piano)
        assert (
            len(socks[ospite.id].sent) == prima and sb.stato.turno == 1 and sb.piani == [None, None]
        )
        await mgr.handle(room, host.id, BasiAnteprima(schiera=[{"carta": "x", "corsia": 0,
                                                                "posto": 0}], rid=8))  # fmt: skip
        assert json.loads(socks[host.id].sent[-1])["anteprima"] is None
        # un piano arrivato per un turno già passato non vale per quello nuovo
        await mgr.handle(room, host.id, BasiPiano(schiera=piano, turno=0))
        assert json.loads(socks[host.id].sent[-1])["code"] == "turno_passato"
        assert sb.piani == [None, None]
        await mgr.handle(room, host.id, BasiPiano(schiera=piano, turno=1))
        assert socks[ospite.id].basi()[-1]["avversario_pronto"] is True
        await mgr.handle(room, ospite.id, BasiPiano())
        dopo = socks[ospite.id].basi()[-1]
        assert dopo["vista"]["turno"] == 2
        assert any(e["t"] == "schiera" and e["lato"] == 1 for e in dopo["eventi"]) == schiera
        # mossa non valida: errore, nessun cambiamento
        await mgr.handle(room, host.id, BasiPiano(schiera=[{"carta": "x", "corsia": 0,
                                                            "posto": 0}]))  # fmt: skip
        assert json.loads(socks[host.id].sent[-1])["type"] == "error"
        # chi non consegna: allo scadere del tempo il turno parte lo stesso
        sb.scadenza = 0
        assert sb.tick(1.0) and sb.stato.turno == 3
        # fino alla fine, poi rivincita con i mazzi scambiati
        while not sb.stato.finita:
            sb.scadenza = 0
            sb.tick(1.0)
        sb.forme = [{"monkey-d-luffy": "x"}, {"son-goku": "y"}]
        await mgr.handle(room, host.id, Rivincita())
        assert sb.partita == 1
        await mgr.handle(room, ospite.id, Rivincita())
        assert sb.partita == 2 and sb.mazzi == ["saiyan", "ciurma"] and sb.stato.turno == 1
        assert sb.forme == [{"son-goku": "y"}, {"monkey-d-luffy": "x"}]  # le forme seguono il mazzo

    asyncio.run(go())
