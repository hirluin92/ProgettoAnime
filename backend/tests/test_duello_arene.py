"""Duello sperimentale, upgrade C: arene trasformabili (ponte o porto al centro)."""

import asyncio
import random

import pytest

from app.duello import prova as P
from app.duello.ai import mosse_euristiche
from app.duello.luoghi import LUOGHI, ORDINE
from app.duello.motore import (
    MossaNonValida,
    Stato,
    arena_da_scegliere,
    energia,
    gioca_turno,
    nuovo,
    ponte_possibile,
)
from app.duello_api import eventi_per_lato, vista_stato
from app.rooms.manager import RoomManager
from app.rooms.protocol import AreneProva, Start
from tests.test_duello_prova import carta, forme, metti, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")

LUOGHI_NEUTRI = ["luna", "nebbia", "torneo"]


def tavolo(turno: int = 3) -> Stato:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=list(LUOGHI_NEUTRI), prova=True,
              forme=forme(), arene=True)  # fmt: skip
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def test_scheda_e_luoghi() -> None:
    assert (P.ARENA.turno_scelta, P.ARENA.costo_ponte, P.ARENA.energia_porto) == (3, 1, 1)
    assert {"ponte", "porto"} <= set(LUOGHI) and not {"ponte", "porto"} & set(ORDINE)


def test_chi_tiene_il_centro_a_fine_turno_3_sceglie() -> None:
    s = tavolo()
    metti(s, 1, "roronoa-zoro", 1)
    metti(s, 0, "f0", 1)
    ev = gioca_turno(s, [], [])
    assert s.arena_di == 1 and {"t": "arena_pronta", "lato": 1} in ev
    assert arena_da_scegliere(s, 1) and not arena_da_scegliere(s, 0)
    assert vista_stato(s, 1).arena.da_scegliere and vista_stato(s, 0).arena.sceglie == 1
    with pytest.raises(MossaNonValida, match="chi tiene il centro"):
        gioca_turno(s, [("!arena|0", 1)], [])
    ev = gioca_turno(s, [], [("!arena|1", 1)])
    assert s.luoghi[1] == "porto" and s.arena_di is None and "arena" in tipi(ev)
    assert vista_stato(s, 0).luoghi[1].nome == "Porto"


def test_se_non_sceglie_l_arena_resta() -> None:
    s = tavolo()
    metti(s, 0, "roronoa-zoro", 1)
    gioca_turno(s, [], [])
    gioca_turno(s, [], [])  # turno 4: niente scelta
    assert s.luoghi[1] == "nebbia" and not arena_da_scegliere(s, 0)
    assert vista_stato(s, 0).arena.sceglie is None


def test_centro_pari_nessuno_sceglie() -> None:
    s = tavolo()
    ev = gioca_turno(s, [], [])
    assert s.arena_di is None and {"t": "arena_pronta", "lato": None} in ev
    assert eventi_per_lato(ev, 1)  # il lato None non si capovolge


def test_porto_da_energia_a_chi_e_in_vantaggio() -> None:
    s = tavolo(turno=4)
    s.luoghi[1] = "porto"
    metti(s, 0, "roronoa-zoro", 1)
    ev = gioca_turno(s, [], [])
    assert {"t": "porto", "lato": 0, "energia": 1} in ev
    assert energia(s, 0) == 6 and energia(s, 1) == 5


def test_ponte_sposta_una_carta_tra_centro_e_laterale() -> None:
    s = tavolo(turno=5)
    s.luoghi[1] = "ponte"
    z = metti(s, 0, "roronoa-zoro", 0, turno=3)
    nuova = metti(s, 0, "f0", 2, turno=5)
    assert ponte_possibile(s, 0) == [z.uid]  # la carta appena entrata no
    with pytest.raises(MossaNonValida, match="collega il centro"):
        gioca_turno(s, [(f"!ponte|{z.uid}", 2)], [])
    with pytest.raises(MossaNonValida, match="già in campo"):
        gioca_turno(s, [(f"!ponte|{nuova.uid}", 1)], [])
    with pytest.raises(MossaNonValida, match="una volta per turno"):
        gioca_turno(s, [(f"!ponte|{z.uid}", 1), (f"!ponte|{z.uid}", 1)], [])
    ev = gioca_turno(s, [(f"!ponte|{z.uid}", 1)], [])
    assert z.corsia == 1 and any(e["t"] == "sposta" and e["motivo"] == "ponte" for e in ev)


def test_ponte_costa_energia() -> None:
    s = tavolo(turno=5)
    s.luoghi[1] = "ponte"
    z = metti(s, 0, "roronoa-zoro", 1, turno=2)
    s.lati[0].mano = [P.carta_prova(carta("roronoa-zoro"))]
    costo = s.lati[0].mano[0].costo
    s.turno = costo  # energia giusta per la carta, non per il ponte
    with pytest.raises(MossaNonValida, match="energia"):
        gioca_turno(s, [(f"!ponte|{z.uid}", 0), ("roronoa-zoro", 2)], [])


def test_senza_arene_niente_scelta() -> None:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, prova=True, forme=forme())
    s.turno = 3
    metti(s, 0, "roronoa-zoro", 1)
    gioca_turno(s, [], [])
    assert s.arena_di is None and not arena_da_scegliere(s, 0)


def test_la_cpu_sceglie_e_la_partita_finisce() -> None:
    mazzi = [[P.carta_prova(carta(c)) for c in P.MAZZI_PRONTI[m][1]] for m in P.ORDINE_MAZZI]
    scelte = set()
    for seed in range(8):
        s = nuovo(seed, mazzi[0], mazzi[1], prova=True, forme=forme(), arene=True)
        rng = random.Random(seed)
        while not s.finita:
            gioca_turno(s, mosse_euristiche(s, 0, rng), mosse_euristiche(s, 1, rng))
        scelte.add(s.luoghi[1])
    assert scelte & {"ponte", "porto"}


def test_la_stanza_attiva_le_arene(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 'a.db'}")

    class Sock:
        async def send_text(self, data: str) -> None:
            pass

    async def go() -> None:
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, Sock())
        await mgr.handle(room, host.id, AreneProva(attive=True))
        assert room.view().arene
        await mgr.handle(room, host.id, Start())
        assert room.extras["duelli"].corrente[0].stato.arene

    asyncio.run(go())
