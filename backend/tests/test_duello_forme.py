"""Duello sperimentale, piano del Duello punto 2: le due strade per la forma.

Luffy base (evoluzione sul campo), Gear 4 diretto (5 energia, potenza 8, dal turno 4) e
Gear 5 diretto (6 energia, potenza 10, dal turno 5, senza preavviso né scambio).
"""

import itertools
from dataclasses import replace
from typing import Any

import pytest

from app.album import errori_mazzo
from app.duello import prova as P
from app.duello.motore import (
    MossaNonValida,
    Preavviso,
    Stato,
    azioni_forma,
    energia,
    gioca_turno,
    nuovo,
    potenza,
    totali,
)
from app.rooms.manager import RoomManager
from app.rooms.protocol import Start, VersioneProva
from tests.test_duello_prova import carta, forme, in_mano, metti, partita, tipi

pytestmark = pytest.mark.usefixtures("energia_vecchia")


# ---------- schede e formato ----------
def test_le_regole_stanno_nella_scheda_della_famiglia() -> None:
    fam = P.FAMIGLIE[P.LUFFY]
    g4, g5 = (P.FORME[f] for f in (P.GEAR4, P.GEAR5))
    assert (fam.costo, fam.potenza) == (3, 4)
    assert (g4.supplemento, g4.potenza_evoluta, g4.effetto_evoluzione) == (2, 8, "salto")
    assert (g4.costo_diretto, g4.potenza_diretta, g4.dal_turno, g4.preavviso) == (5, 8, 4, False)
    assert (g5.supplemento, g5.potenza_evoluta, g5.effetto_evoluzione) == (3, 7, "scambio")
    assert (g5.costo_diretto, g5.potenza_diretta, g5.dal_turno, g5.preavviso) == (6, 10, 5, True)
    assert g4.effetto_diretto == g5.effetto_diretto == "-"
    # gli id sono quelli della collezione, la famiglia è la base del catalogo
    for f in (P.GEAR4, P.GEAR5):
        assert carta(f).base_id == P.LUFFY == P.FAMIGLIA_DI[f]
    assert P.versioni(P.LUFFY) == [P.LUFFY, P.GEAR4, P.GEAR5]


@pytest.mark.parametrize("versione", P.tutte_le_versioni())
def test_mazzi_pronti_validi_con_ogni_versione(versione: str) -> None:
    for m in P.ORDINE_MAZZI:
        ids = P.con_versione(P.MAZZI_PRONTI[m][1], versione)
        assert ids[0] == versione and len(ids) == 8 and P.conflitti(ids) == []
        assert errori_mazzo(ids, set(ids)) == []  # possesso, rarità, costo totale
        nuovo(1, [carta(c) for c in ids], [carta("f0")] * 8, prova=True, forme=forme())


def test_vecchio_mazzo_con_piu_versioni_si_adatta_senza_toccare_l_originale() -> None:
    vecchio = [P.LUFFY, P.GEAR5, P.GEAR4, "bulma", "nami", "usopp", "happy", "broly"]
    copia = list(vecchio)
    err = P.conflitti(vecchio)
    assert len(err) == 1 and "3 versioni della stessa famiglia" in err[0]
    nuovo_mazzo = P.adatta(vecchio, {P.LUFFY: P.GEAR5}, ["piccolo", "lee-ju-hee", "happy"])
    assert vecchio == copia  # l'originale resta com'era
    assert len(nuovo_mazzo) == 8 and P.conflitti(nuovo_mazzo) == []
    assert P.GEAR5 in nuovo_mazzo and P.LUFFY not in nuovo_mazzo
    assert nuovo_mazzo[-2:] == ["piccolo", "lee-ju-hee"]  # «happy» c'era già: si salta
    # senza scelta resta la prima versione del mazzo
    assert P.adatta(vecchio, {}, ["piccolo", "lee-ju-hee"])[0] == P.LUFFY
    with pytest.raises(ValueError):
        P.adatta(vecchio, {}, ["piccolo"])  # non basta per tornare a 8


# ---------- ingresso diretto ----------
def test_gear4_diretto_dalla_mano() -> None:
    s = partita(turno=3)
    s.lati[0].energia_extra = 3  # anche con energia in più non si gioca prima del turno 4
    in_mano(s, 0, P.GEAR4)
    with pytest.raises(MossaNonValida, match="dal turno 4"):
        gioca_turno(s, [(P.GEAR4, 0)], [])
    s.turno, s.lati[0].energia_extra = 4, 0
    with pytest.raises(MossaNonValida, match="energia"):  # al turno 4 servono 5 energie
        gioca_turno(s, [(P.GEAR4, 0)], [])
    s.turno = 5
    ev = gioca_turno(s, [(P.GEAR4, 2)], [])
    g4 = s.corsie[2][0][0]
    assert (g4.carta.id, g4.carta.potenza, g4.carta.costo) == (P.GEAR4, 8, 5)
    rivela = [e for e in ev if e["t"] == "rivela"]
    assert len(rivela) == 1 and "forma" not in tipi(ev)  # entra già trasformato, una volta
    assert azioni_forma(s, 0) == []  # niente salto né altre forme: è già la forma


def test_gear5_diretto_senza_preavviso_ne_scambio() -> None:
    s = partita(turno=4)
    s.lati[0].energia_extra = 3
    in_mano(s, 0, P.GEAR5)
    with pytest.raises(MossaNonValida, match="dal turno 5"):
        gioca_turno(s, [(P.GEAR5, 0)], [])
    s.lati[0].energia_extra = 0
    s.turno = 6
    assert energia(s, 0) == 6  # nessuna riserva: non c'è annuncio
    with pytest.raises(MossaNonValida):  # niente opzioni di scambio dalla mano
        gioca_turno(s, [(f"{P.GEAR5}|1|2", 0)], [])
    ev = gioca_turno(s, [(P.GEAR5, 1)], [])
    g5 = s.corsie[1][0][0]
    assert (g5.carta.potenza, g5.carta.costo) == (10, 6)
    assert not s.preavvisi and "preavviso" not in tipi(ev) and "scambio" not in tipi(ev)


def test_il_rivale_non_vede_il_gear5_diretto_ma_vede_quello_annunciato() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    gioca_turno(s, [(f"!gear5|{luffy.uid}", 0)], [])
    assert [(p.forma, p.turno) for p in s.preavvisi] == [(P.GEAR5, 5)]
    d = partita(turno=5)
    in_mano(d, 0, P.GEAR5)
    assert d.preavvisi == []  # in mano non lascia traccia


def test_evoluzione_conserva_legami_e_non_ripete_l_ingresso() -> None:
    legami = frozenset({frozenset({P.LUFFY, "roronoa-zoro"})})
    s = nuovo(3, [carta("f0")] * 8, [carta("f0")] * 8, legami=legami, luoghi=["nebbia"] * 3,
              prova=True, forme=forme())  # fmt: skip
    s.turno = 4
    for L in s.lati:
        L.mano, L.mazzo = [], []
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    zoro = metti(s, 0, "roronoa-zoro", 0, turno=2)
    zoro.carta = replace(zoro.carta, passiva="-")  # senza «ultima difesa», che cresce dal turno 5
    con_legame = potenza(s, zoro)
    ev = gioca_turno(s, [(f"!gear4|{luffy.uid}", 0)], [])
    assert luffy.carta.id == P.GEAR4 and luffy.carta.potenza == 8  # scheda evoluta, non diretta
    assert potenza(s, zoro) == con_legame  # il legame vale anche con la forma
    assert not [e for e in ev if e["t"] == "rivela" and e["uid"] == luffy.uid]


def test_la_cpu_non_gioca_una_forma_prima_del_suo_turno() -> None:
    # tempo scaduto con energia in più (es. Torneo del potere): la CPU non sceglie Gear 4 al
    # turno 3 e il turno si risolve senza errori
    from app.duello import ai
    from app.rooms.duelli import Giocatore, TorneoDuelli

    s = partita(turno=3)
    s.lati[0].energia_extra = 3
    in_mano(s, 0, P.GEAR4)
    for mosse in (
        ai.mosse_euristiche(s, 0),
        ai.mosse_casuali(s, 0, __import__("random").Random(1)),
    ):
        assert P.GEAR4 not in [c for c, _ in mosse]

    a = Giocatore(
        "a", "A", [carta(c) for c in P.con_versione(P.MAZZI_PRONTI["ciurma"][1], P.GEAR4)]
    )
    b = Giocatore("b", "B", [carta(c) for c in P.MAZZI_PRONTI["presidio"][1]])
    t = TorneoDuelli(3, [a, b], "girone", 10, forme=forme())
    t.avvia(0.0)
    d = t.corrente[0]
    assert d.stato is not None
    d.stato.turno = 3
    d.stato.lati[0].energia_extra = 3
    d.stato.lati[0].mano = [P.carta_prova(carta(P.GEAR4))]
    t.tick(1000.0)  # scadenza: le mosse mancanti le sceglie la CPU
    assert d.stato.turno == 4 and [c.id for c in d.stato.lati[0].mano][:1] == [P.GEAR4]


# ---------- accettazione: tre posizioni, una per strada, anche a lati invertiti ----------
# Turno 6 (6 energie), corsie: Nebbia, Arena di ghiaccio (3 posti), Nebbia. Ogni carta in campo
# è un fante con la potenza indicata. Strade a confronto:
#  - «evolve»: Luffy base in campo dal turno 3, Gear 5 annunciato al turno 5 con lo scambio;
#  - «g4»: Gear 4 diretto + una comune da 1 energia;
#  - «g5»: Gear 5 diretto.
LUOGHI_PROVA = ["nebbia", "ghiaccio", "nebbia"]
Posizione = tuple[list[tuple[int, int]], list[tuple[int, int]]]
POSIZIONI: dict[str, Posizione] = {
    # lo scambio ribalta due corsie: il rivale l'ha visto arrivare, ma non basta
    "evolve": ([(0, 1), (1, 1), (2, 6)], [(0, 5), (1, 6), (2, 8)]),
    # otto punti qui e la comune decide un'altra corsia
    "g4": ([(0, 3), (1, 7), (2, 8)], [(0, 8), (1, 5), (2, 8)]),
    # dieci punti concentrati nell'unico posto libero del ghiaccio
    "g5": ([(0, 8), (1, 1), (2, 3), (1, 1)], [(0, 7), (1, 12), (2, 1)]),
}


def _tavolo(mie: list[tuple[int, int]], sue: list[tuple[int, int]], io: int) -> tuple[Stato, list]:  # type: ignore[type-arg]
    s = nuovo(7, [carta("f0")] * 8, [carta("f0")] * 8, luoghi=list(LUOGHI_PROVA),
              prova=True, forme=forme())  # fmt: skip
    s.turno = 6
    for L in s.lati:
        L.mano, L.mazzo = [], []
    miei = []
    for lato, lista in ((io, mie), (1 - io, sue)):
        for k, pw in lista:
            i = metti(s, lato, "f9", k, turno=2)
            i.mod = pw - 2
            if lato == io:
                miei.append(i)
    return s, miei


def _corsie(pos: Posizione, scelta: tuple[Any, ...], io: int) -> int:
    mie, sue = pos
    s, miei = _tavolo(mie, sue, io)
    mosse: list[tuple[str, int]] = []
    if scelta[0] == "evolve":
        _, k, a, b = scelta
        luffy = metti(s, io, P.LUFFY, k, turno=3)
        s.preavvisi.append(Preavviso(io, luffy.uid, 6, (miei[a].uid, miei[b].uid), P.GEAR5))
    elif scelta[0] == "g5":
        in_mano(s, io, P.GEAR5)
        mosse = [(P.GEAR5, scelta[1])]
    else:
        in_mano(s, io, P.GEAR4, "f1")
        mosse = [(P.GEAR4, scelta[1]), ("f1", scelta[2])]
    gioca_turno(s, *((mosse, []) if io == 0 else ([], mosse)))
    return sum(1 for t in totali(s) if t[io] > t[1 - io])


def _migliore(pos: Posizione, io: int) -> dict[str, int]:
    mie = pos[0]
    scelte: list[tuple[Any, ...]] = [("g5", k) for k in range(3)]
    scelte += [("g4", k, j) for k, j in itertools.product(range(3), range(3))]
    scelte += [
        ("evolve", k, a, b)
        for k in range(3)
        for a, b in itertools.combinations(range(len(mie)), 2)
        if mie[a][0] != mie[b][0]
    ]
    best: dict[str, int] = {}
    for c in scelte:
        try:
            w = _corsie(pos, c, io)
        except MossaNonValida:  # es. corsia piena
            continue
        best[c[0]] = max(best.get(c[0], 0), w)
    return best


@pytest.mark.parametrize("io", [0, 1])
@pytest.mark.parametrize("strada", ["evolve", "g4", "g5"])
def test_ogni_strada_ha_una_posizione_in_cui_e_la_migliore(strada: str, io: int) -> None:
    best = _migliore(POSIZIONI[strada], io)
    assert set(best) == {"evolve", "g4", "g5"}
    altre = [w for k, w in best.items() if k != strada]
    assert best[strada] >= 2 and all(best[strada] > w for w in altre), best


# ---------- stanza: scelta individuale in lobby ----------
def test_ogni_giocatore_sceglie_la_sua_versione_in_lobby(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    from app.db.session import configure
    from app.rooms.protocol import Rivincita

    configure(f"sqlite:///{tmp_path / 'forme.db'}")

    class Sock:
        def __init__(self) -> None:
            self.sent: list[str] = []

        async def send_text(self, data: str) -> None:
            self.sent.append(data)

    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, Sock())
        vista = room.view()
        assert [m.versione for m in vista.mazzi_prova] == [P.LUFFY, P.LUFFY]
        assert [c.id for c in vista.mazzi_prova[0].versioni] == P.tutte_le_versioni()
        assert [c.costo for c in vista.mazzi_prova[0].versioni][:3] == [3, 5, 6]

        await mgr.handle(room, ospite.id, VersioneProva(carta=P.GEAR5))
        vista = room.view()
        presidio = next(m for m in vista.mazzi_prova if m.giocatore == ospite.id)
        assert presidio.versione == P.GEAR5 and presidio.carte[0].potenza == 10
        assert next(m for m in vista.mazzi_prova if m.giocatore == host.id).versione == P.LUFFY

        await mgr.handle(room, host.id, Start())
        t = room.extras["duelli"]
        ids = {g.id: [c.id for c in g.mazzo] for g in t.giocatori}
        assert P.GEAR5 in ids[ospite.id] and P.LUFFY not in ids[ospite.id]
        assert P.LUFFY in ids[host.id] and P.GEAR5 not in ids[host.id]
        d = t.corrente[0]
        assert d.stato is not None and d.stato.prova

        # la rivincita inverte i mazzi, ma ognuno tiene la versione che ha scelto
        room.phase = "tournament"
        room.extras.pop("duelli", None)
        await mgr.handle(room, host.id, Rivincita())
        await mgr.handle(room, ospite.id, Rivincita())
        assert room.phase == "duelli"
        t2 = room.extras["duelli"]
        mazzo_ospite = next(g for g in t2.giocatori if g.id == ospite.id).mazzo
        assert P.GEAR5 in [c.id for c in mazzo_ospite]
        assert "bulma" not in [c.id for c in mazzo_ospite]  # ora gioca la Ciurma

    asyncio.run(go())
