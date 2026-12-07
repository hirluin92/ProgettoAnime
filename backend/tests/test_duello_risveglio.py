"""Duello sperimentale, upgrade B: risveglio conquistato al posto del preavviso."""

import asyncio
import random

import pytest

from app.duello import prova as P
from app.duello.ai import mosse_euristiche
from app.duello.motore import MossaNonValida, Stato, azioni_forma, energia, gioca_turno, nuovo
from app.duello_api import vista_stato
from app.rooms.manager import RoomManager
from app.rooms.protocol import RisveglioProva, Start
from tests.test_duello_prova import carta, forme, metti, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")


def tavolo(turno: int = 2) -> Stato:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=["ghiaccio"] * 3, prova=True,
              forme=forme(), risveglio=True)  # fmt: skip
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def test_scheda() -> None:
    assert (P.RISVEGLIO.soglia, P.RISVEGLIO.per_corsia) == (3, 1)


def test_un_punto_pubblico_per_ogni_corsia_in_svantaggio() -> None:
    s = tavolo()
    metti(s, 1, "roronoa-zoro", 0)
    metti(s, 1, "roronoa-zoro", 1)
    metti(s, 0, "roronoa-zoro", 2)
    ev = gioca_turno(s, [], [])
    assert s.risveglio_punti == [2, 1]
    r = next(e for e in ev if e["t"] == "risveglio" and e["lato"] == 0)
    assert (r["punti"], r["perse"], r["pronto"]) == (2, 2, False)
    # entrambi lo vedono, ognuno dal suo lato
    assert vista_stato(s, 0).risveglio.punti == [2, 1]
    assert vista_stato(s, 1).risveglio.punti == [1, 2]


def test_gear5_si_conquista_e_si_attiva_subito() -> None:
    s = tavolo(turno=2)
    luffy = metti(s, 0, P.LUFFY, 0, turno=1)
    a, b = metti(s, 0, "f0", 0), metti(s, 0, "f0", 1)
    assert "gear5" not in [x["forma"] for x in azioni_forma(s, 0)]
    with pytest.raises(MossaNonValida, match="risveglia a 3 punti"):
        gioca_turno(s, [(f"!gear5|{luffy.uid}", 0)], [])
    s.risveglio_punti[0] = 3  # tre corsie perse in passato
    g5 = next(x for x in azioni_forma(s, 0) if x["forma"] == "gear5")
    assert g5["preavviso"] is False and g5["costo"] == 3
    assert energia(s, 0) == 2
    with pytest.raises(MossaNonValida, match="energia"):  # al turno 2 non bastano 3 energie
        gioca_turno(s, [(f"!gear5|{luffy.uid}|{a.uid}|{b.uid}", 0)], [])
    s.turno = 3
    ev = gioca_turno(s, [(f"!gear5|{luffy.uid}|{a.uid}|{b.uid}", 0)], [])
    assert luffy.carta.id == P.GEAR5 and not s.preavvisi
    assert "preavviso" not in tipi(ev) and "scambio" in tipi(ev)
    assert (a.corsia, b.corsia) == (1, 0)


def test_senza_risveglio_il_gear5_resta_annunciato() -> None:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, prova=True, forme=forme())
    s.turno = 4
    for L in s.lati:
        L.mano, L.mazzo = [], []
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    gioca_turno(s, [(f"!gear5|{luffy.uid}", 0)], [])
    assert [p.forma for p in s.preavvisi] == [P.GEAR5] and s.risveglio_punti == [0, 0]


def test_gear4_non_cambia() -> None:
    s = tavolo(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    gioca_turno(s, [(f"!gear4|{luffy.uid}", 1)], [])
    assert luffy.carta.id == P.GEAR4 and luffy.corsia == 1


def test_partita_intera_col_risveglio() -> None:
    mazzi = [[P.carta_prova(carta(c)) for c in P.MAZZI_PRONTI[m][1]] for m in P.ORDINE_MAZZI]
    s = nuovo(3, mazzi[0], mazzi[1], prova=True, forme=forme(), risveglio=True)
    rng = random.Random(2)
    while not s.finita:
        gioca_turno(s, mosse_euristiche(s, 0, rng), mosse_euristiche(s, 1, rng))
    assert sum(s.risveglio_punti) > 0


def test_la_stanza_attiva_il_risveglio(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 'r.db'}")

    class Sock:
        async def send_text(self, data: str) -> None:
            pass

    async def go() -> None:
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, Sock())
        await mgr.handle(room, host.id, RisveglioProva(attivo=True))
        assert room.view().risveglio
        await mgr.handle(room, host.id, Start())
        assert room.extras["duelli"].corrente[0].stato.risveglio

    asyncio.run(go())
