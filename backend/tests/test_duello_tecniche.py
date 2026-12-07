"""Duello sperimentale, upgrade A: tecniche dichiarate e finte."""

import asyncio
from dataclasses import replace

import pytest

from app.duello import prova as P
from app.duello.motore import MossaNonValida, Stato, energia, gioca_turno, nuovo, potenza
from app.duello_api import vista_stato
from app.rooms.manager import RoomManager
from app.rooms.protocol import Start, TecnicheProva
from tests.test_duello_prova import carta, forme, metti, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")

VERA, FINTA = "!tecnica|1", "!tecnica|0"


def tavolo(turno: int = 2, luoghi: list[str] | None = None) -> Stato:
    s = nuovo(5, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=luoghi or ["ghiaccio"] * 3,
              prova=True, forme=forme(), tecniche=True)  # fmt: skip
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def test_le_regole_stanno_nella_scheda() -> None:
    T = P.TECNICA
    assert (T.preparazione, T.danno, T.dal_turno, T.al_turno, T.massimo) == (1, 3, 2, 5, 2)


def test_vera_scatta_il_turno_dopo_sul_piu_forte() -> None:
    s = tavolo()
    metti(s, 0, "f0", 1)
    debole, forte = metti(s, 1, "f0", 1), metti(s, 1, "roronoa-zoro", 1)
    prima, prima_d = potenza(s, forte), potenza(s, debole)
    ev = gioca_turno(s, [(VERA, 1)], [])
    d = [e for e in ev if e["t"] == "dichiara"]
    assert d == [{"t": "dichiara", "lato": 0, "corsia": 1, "turno": 3}]  # niente «vera»
    assert potenza(s, forte) == prima  # non ancora
    ev = gioca_turno(s, [], [])
    assert "tecnica" in tipi(ev)
    assert potenza(s, forte) == prima - 3 and potenza(s, debole) == prima_d


def test_finta_costa_uguale_e_non_fa_nulla() -> None:
    s = tavolo(turno=3)
    metti(s, 0, "f0", 0)
    r = metti(s, 1, "roronoa-zoro", 0)
    r.carta = replace(r.carta, passiva="-")  # senza «ultima difesa», che cresce dal turno 5
    prima = potenza(s, r)
    with pytest.raises(MossaNonValida, match="energia"):  # 3 energia: una tecnica + 2 non basta
        s.lati[0].mano = [P.carta_prova(carta("roronoa-zoro"))]
        gioca_turno(s, [(FINTA, 0), ("roronoa-zoro", 1)], [])
    s.lati[0].mano = []
    gioca_turno(s, [(FINTA, 0)], [])
    ev = gioca_turno(s, [], [])
    assert "finta" in tipi(ev) and "tecnica" not in tipi(ev) and potenza(s, r) == prima


def test_il_rivale_vede_il_segnale_ma_non_se_e_vera() -> None:
    s = tavolo()
    metti(s, 0, "f0", 2)
    gioca_turno(s, [(VERA, 2)], [])
    mia, sua = vista_stato(s, 0), vista_stato(s, 1)
    assert [(t.lato, t.corsia, t.turno, t.vera) for t in mia.tecniche] == [(0, 2, 3, True)]
    assert [(t.lato, t.corsia, t.turno, t.vera) for t in sua.tecniche] == [(1, 2, 3, None)]


@pytest.mark.parametrize("difesa", ["nebbia", "schivata", "corsia_vuota"])
def test_il_difensore_ha_una_risposta(difesa: str) -> None:
    luoghi = ["nebbia"] * 3 if difesa == "nebbia" else None
    s = tavolo(luoghi=luoghi)
    mia = metti(s, 0, "f0", 1)
    if difesa == "schivata":
        r = metti(s, 1, P.ULTRA_ISTINTO, 1)  # schiva la prima riduzione
    else:
        r = metti(s, 1, "roronoa-zoro", 1)
    prima = potenza(s, r)
    gioca_turno(s, [(VERA, 1)], [])
    if difesa == "corsia_vuota":  # chi attacca perde la sua carta: la tecnica svanisce
        s.corsie[1][0].remove(mia)
    ev = gioca_turno(s, [], [])
    assert potenza(s, r) == prima
    if difesa == "corsia_vuota":
        assert "tecnica_svanita" in tipi(ev)


def test_limiti() -> None:
    s = tavolo(turno=1)
    metti(s, 0, "f0", 0)
    with pytest.raises(MossaNonValida, match="dal turno 2"):
        gioca_turno(s, [(VERA, 0)], [])
    s.turno = 2
    with pytest.raises(MossaNonValida, match="già in quella corsia"):
        gioca_turno(s, [(VERA, 1)], [])  # nessuna mia carta in corsia 1
    with pytest.raises(MossaNonValida, match="vera"):
        gioca_turno(s, [("!tecnica|7", 0)], [])
    gioca_turno(s, [(FINTA, 0)], [])
    with pytest.raises(MossaNonValida):  # una alla volta
        gioca_turno(s, [(VERA, 0)], [])
    gioca_turno(s, [], [])  # turno 3: scatta (finta)
    s.tecniche_usate[0] = 2  # tetto per partita (nella finestra 2-5 lo dà già «una alla volta»)
    with pytest.raises(MossaNonValida, match="al massimo 2"):
        gioca_turno(s, [(VERA, 0)], [])
    spenta = nuovo(1, [carta("f0")] * 8, [carta("f0")] * 8, prova=True, forme=forme())
    spenta.turno = 2
    metti(spenta, 0, "f0", 0)
    with pytest.raises(MossaNonValida, match="non sono attive"):
        gioca_turno(spenta, [(VERA, 0)], [])


def test_costa_una_energia() -> None:
    s = tavolo(turno=2)
    metti(s, 0, "f0", 0)
    assert energia(s, 0) == 2
    s.lati[0].mano = [P.carta_prova(carta("f0"))]
    gioca_turno(s, [(VERA, 0), ("f0", 1)], [])  # 1 + 1


def test_la_stanza_attiva_le_tecniche(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 't.db'}")

    class Sock:
        async def send_text(self, data: str) -> None:
            pass

    async def go() -> None:
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, Sock())
        await mgr.handle(room, host.id, TecnicheProva(attive=True))
        assert room.view().tecniche
        await mgr.handle(room, host.id, Start())
        assert room.extras["duelli"].corrente[0].stato.tecniche

    asyncio.run(go())
