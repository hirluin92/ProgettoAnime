"""Duello sperimentale, upgrade E: staffetta due contro due."""

import asyncio
import json
import random

import pytest

from app.duello import prova as P
from app.duello.ai import mosse_euristiche
from app.duello.motore import (
    MANO_INIZIALE,
    MossaNonValida,
    Stato,
    energia,
    gioca_turno,
    membro_attivo,
    nuovo,
)
from app.duello_api import eventi_per_lato, vista_stato
from app.rooms import manager as M
from app.rooms.manager import RoomManager
from app.rooms.protocol import DuelloMosse, StaffettaProva, Start
from tests.test_duello_prova import carta, forme, metti, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")


def mazzo(n: int = 12) -> list:  # type: ignore[type-arg]
    nomi = ["f0", "roronoa-zoro"]
    return [P.carta_prova(carta(nomi[i % 2])) for i in range(n)]


def partita() -> Stato:
    mazzi = [[P.carta_prova(carta(c)) for c in P.MAZZI_PRONTI[m][1]] for m in P.ORDINE_MAZZI]
    return nuovo(4, mazzi[0], mazzi[1], prova=True, forme=forme(), staffetta=True)


def test_mani_separate_e_turni_alternati() -> None:
    s = partita()
    L = s.lati[0]
    assert L.compagno is not None
    assert len(L.mano) == len(L.compagno) == MANO_INIZIALE
    assert membro_attivo(s) == 0
    primo, secondo = list(L.mano), list(L.compagno)
    gioca_turno(s, [], [])
    # turno 2: entra il compagno con la sua mano, e pesca lui
    assert membro_attivo(s) == 1
    assert L.mano[:MANO_INIZIALE] == secondo and len(L.mano) == MANO_INIZIALE + 1
    assert L.compagno == primo
    gioca_turno(s, [], [])
    assert membro_attivo(s) == 0 and L.mano[:MANO_INIZIALE] == primo


def test_ognuno_vede_la_sua_mano() -> None:
    s = partita()
    L = s.lati[0]
    io, compagno = vista_stato(s, 0, 0), vista_stato(s, 0, 1)
    assert [c.id for c in io.mano] == [c.id for c in L.mano]
    assert [c.id for c in compagno.mano] == [c.id for c in L.compagno or []]
    assert io.staffetta.tocca_a_te and not compagno.staffetta.tocca_a_te
    assert compagno.azioni == [] and compagno.staffetta.carte_compagno == len(L.mano)


def test_passaggio_al_compagno_costa_una_energia() -> None:
    s = partita()
    s.turno = 2
    L = s.lati[0]
    data = L.mano[0]
    with pytest.raises(MossaNonValida, match="non si gioca"):
        gioca_turno(s, [("!passa|0", 0), (data.id, 0)], [])
    assert energia(s, 0) == 2
    ev = gioca_turno(s, [("!passa|0", 0)], [])
    assert {"t": "passaggio", "lato": 0} in ev
    # turno 3: tocca al compagno, che ora ha la carta
    assert data in L.mano
    mia = [e for e in eventi_per_lato(ev, 1) if e["t"] == "passaggio"]
    assert mia == [{"t": "passaggio", "lato": 1}]  # il rivale non vede quale carta


def test_limiti_del_passaggio() -> None:
    s = partita()
    with pytest.raises(MossaNonValida, match="carta da passare"):
        gioca_turno(s, [("!passa|9", 0)], [])
    s.turno = 2
    with pytest.raises(MossaNonValida, match="una carta per turno"):
        gioca_turno(s, [("!passa|0", 0), ("!passa|1", 0)], [])
    s.turno = 6
    with pytest.raises(MossaNonValida, match="ultimo turno"):
        gioca_turno(s, [("!passa|0", 0)], [])
    normale = nuovo(1, mazzo(), mazzo(), prova=True, forme=forme())
    normale.turno = 2
    with pytest.raises(MossaNonValida, match="solo nella staffetta"):
        gioca_turno(normale, [("!passa|0", 0)], [])


def test_le_corsie_girate_contano_per_chi_giocava() -> None:
    s = partita()
    for L in s.lati:
        L.mano, L.mazzo = [], []
    s.turno = 4  # turno del secondo membro
    metti(s, 1, "f0", 0)
    z = P.carta_prova(carta("roronoa-zoro"))
    s.lati[0].mano = [z]
    s.lati[0].energia_extra = 10
    ev = gioca_turno(s, [(z.id, 2)], [])  # la corsia 2 passa alla squadra 0
    assert s.svolte == [[0, 1], [0, 0]]
    assert "svolta" in tipi(ev)
    assert vista_stato(s, 1, 0).staffetta.svolte == [[0, 0], [0, 1]]


def test_partita_intera_in_staffetta() -> None:
    s = partita()
    rng = random.Random(3)
    while not s.finita:
        gioca_turno(s, mosse_euristiche(s, 0, rng), mosse_euristiche(s, 1, rng))
    assert sum(map(sum, s.svolte)) > 0


class _Sock:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_text(self, data: str) -> None:
        self.sent.append(data)


def test_stanza_a_quattro(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 's.db'}")
    monkeypatch.setattr(M, "PAUSA_FINE_PROVA", 0.0)
    mgr = RoomManager()
    room, anna = mgr.create_room("Anna", modo="prova")
    bruno = mgr.join(room, "Bruno", None)
    carlo = mgr.join(room, "Carlo", None)
    socks = {}

    async def go() -> None:
        for p in (anna, bruno, carlo):
            socks[p.id] = _Sock()
            await mgr.connect(room, p, socks[p.id])
        await mgr.handle(room, anna.id, StaffettaProva(attiva=True))
        await mgr.handle(room, anna.id, Start())
        assert room.phase == "lobby" and "4 giocatori" in socks[anna.id].sent[-1]
        dario = mgr.join(room, "Dario", None)
        socks[dario.id] = _Sock()
        await mgr.connect(room, dario, socks[dario.id])
        v = room.view()
        assert v.staffetta and v.squadre == [[anna.id, carlo.id], [bruno.id, dario.id]]
        await mgr.handle(room, anna.id, Start())
        await mgr._flush(room)
        t = room.extras["duelli"]
        d = t.corrente[0]
        assert d.a.nome == "Anna e Carlo" and d.stato.staffetta
        # turno 1: gioca Anna, Carlo aspetta
        await mgr.handle(room, carlo.id, DuelloMosse(mosse=[]))
        assert "tocca al tuo compagno" in socks[carlo.id].sent[-1]
        assert d.mosse == {0: None, 1: None}
        ultimo = json.loads([m for m in socks[carlo.id].sent if '"vista"' in m][-1])
        assert ultimo["vista"]["staffetta"]["tocca_a_te"] is False
        assert ultimo["vista"]["staffetta"]["nomi"] == [["Anna", "Carlo"], ["Bruno", "Dario"]]
        # la partita intera: gioca sempre chi è di turno
        while not d.stato.finita:
            k = membro_attivo(d.stato)
            for g in (d.a, d.b):
                await mgr.handle(room, g.membri[k], DuelloMosse(mosse=[]))
        await mgr._duelli_tick(room)
        assert room.phase == "tournament"
        assert set(room.view().staffetta_svolte) == {anna.id, bruno.id, carlo.id, dario.id}

    asyncio.run(go())
