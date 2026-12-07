"""Duello sperimentale: schede dedicate, forme di Luffy a turni, segnali delle comuni cambiate."""

from dataclasses import replace

import pytest

from app.duello import prova as P
from app.duello.motore import (
    Istanza,
    MossaNonValida,
    Stato,
    energia,
    gioca_turno,
    nuovo,
    potenza,
    riserva,
)
from app.duello_api import _tutte, eventi_per_lato, vista_stato
from app.rooms.duelli import Giocatore, TorneoDuelli

pytestmark = pytest.mark.usefixtures("energia_vecchia")

LUOGHI = ["luna", "ghiaccio", "luna"]  # il ghiaccio ha 3 posti: utile per le corsie piene


def carta(cid: str):  # type: ignore[no-untyped-def]
    """Carta del catalogo; «f1», «f2»…: fanti da 1 energia senza effetti (per isolare le regole)."""
    if cid.startswith("f") and cid[1:].isdigit():
        return replace(_tutte()["hawk"][0], id=cid, nome=cid, mossa="-", passiva="-", potenza=2)
    return _tutte()[cid][0]


def forme() -> dict:  # type: ignore[type-arg]
    return {f: carta(f) for f in P.FORME}


def partita(turno: int = 1) -> Stato:
    riempi = [carta("f0")]
    s = nuovo(7, riempi * 8, riempi * 8, luoghi=list(LUOGHI), prova=True, forme=forme())
    s.turno = turno
    for L in s.lati:
        L.mano, L.mazzo = [], []
    return s


def metti(s: Stato, lato: int, cid: str, corsia: int, turno: int = 1) -> Istanza:
    i = Istanza(s.prossimo_uid, P.carta_prova(carta(cid)), lato, corsia, turno=turno)
    s.prossimo_uid += 1
    s.corsie[corsia][lato].append(i)
    return i


def in_mano(s: Stato, lato: int, *ids: str) -> None:
    s.lati[lato].mano += [P.carta_prova(carta(c)) for c in ids]


def tipi(ev: list[dict]) -> list[str]:  # type: ignore[type-arg]
    return [e["t"] for e in ev]


# ---------- schede ----------
def test_schede_dedicate_solo_dove_servono() -> None:
    luffy = P.carta_prova(carta(P.LUFFY))
    assert (luffy.id, luffy.costo, luffy.potenza) == (P.LUFFY, 3, 4)
    # dalla mano: ingresso diretto; sul campo: evoluzione (il costo è il supplemento)
    g4, g5 = P.carta_prova(carta(P.GEAR4)), P.carta_prova(carta(P.GEAR5))
    assert (g4.costo, g4.potenza, g5.costo, g5.potenza) == (5, 8, 6, 10)
    e4, e5 = P.carta_evoluta(carta(P.GEAR4)), P.carta_evoluta(carta(P.GEAR5))
    assert (e4.costo, e4.potenza, e5.costo, e5.potenza) == (2, 8, 3, 7)
    # una carta cambiata per coppia, l'altra identica al catalogo
    for cambiata, confronto in P.COPPIE:
        nuova, vecchia = P.carta_prova(carta(cambiata)), carta(cambiata)
        assert nuova.mossa != vecchia.mossa
        assert (nuova.id, nuova.costo, nuova.potenza, nuova.passiva) == (
            vecchia.id, vecchia.costo, vecchia.potenza, vecchia.passiva,
        )  # fmt: skip
        assert P.carta_prova(carta(confronto)) == carta(confronto)
    # fuori dal Duello sperimentale nulla cambia
    assert carta(P.LUFFY).costo == 5 and carta("usopp").mossa == "snipe"


def test_mazzi_pronti_validi_e_con_le_coppie_incrociate() -> None:
    from app.album import errori_mazzo

    a, b = (set(P.MAZZI_PRONTI[m][1]) for m in P.ORDINE_MAZZI)
    for ids in (a, b):
        assert errori_mazzo(list(ids), set(ids)) == []
        assert P.LUFFY in ids
    for cambiata, confronto in P.COPPIE:  # chi ha la carta cambiata non ha il confronto
        assert (cambiata in a) == (confronto in b) != (cambiata in b)


def test_una_sola_versione_per_famiglia() -> None:
    assert [c.id for c in P.mazzo_prova([carta(P.GEAR5), carta("bulma")])] == [P.GEAR5, "bulma"]
    with pytest.raises(ValueError, match="stessa famiglia"):
        P.mazzo_prova([carta(P.GEAR4), carta(P.LUFFY), carta("bulma")])
    riempi = [carta("bulma")] * 3
    with pytest.raises(MossaNonValida, match="stessa famiglia"):
        nuovo(1, [carta(P.LUFFY), carta(P.GEAR5), *riempi], riempi, prova=True, forme=forme())


def test_senza_prova_opzioni_e_forme_rifiutate() -> None:
    s = nuovo(1, [carta("usopp")] * 3, [carta("bulma")] * 3, luoghi=list(LUOGHI))
    s.lati[0].mano = [carta("usopp")]
    s.turno = 4
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [("usopp|1", 0)], [])
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [("!gear4|1", 0)], [])


# ---------- Gear 4 ----------
def test_gear4_paga_2_una_volta_e_salta() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=3)
    luffy.mod = 1  # le modifiche restano con la forma
    in_mano(s, 0, "usopp", "nami")
    assert energia(s, 0) == 4
    with pytest.raises(MossaNonValida, match="energia"):  # 2 + 2 + 2 > 4
        gioca_turno(s.copia(), [(f"!gear4|{luffy.uid}", 1), ("usopp", 2), ("nami", 2)], [])
    ev = gioca_turno(s, [(f"!gear4|{luffy.uid}", 1), ("usopp", 2)], [])
    assert luffy.carta.id == P.GEAR4 and luffy.corsia == 1 and luffy.mod == 1
    assert luffy in s.corsie[1][0] and luffy not in s.corsie[0][0]
    assert {"forma", "sposta"} <= set(tipi(ev))
    turno = next(e for e in ev if e["t"] == "turno")
    assert turno["energia"] == [4, 4]
    # nel turno dopo l'energia è piena: niente seconde trattenute
    assert s.turno == 5 and energia(s, 0) == 5 and riserva(s, 0) == 0
    # Gear 4 chiude Gear 5: Luffy non è più la forma base
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [(f"!gear5|{luffy.uid}", 1)], [])


def test_gear4_non_nel_turno_di_ingresso_ne_prima_del_4() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=4)
    with pytest.raises(MossaNonValida, match="entra"):
        gioca_turno(s, [(f"!gear4|{luffy.uid}", 0)], [])
    s = partita(turno=3)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    with pytest.raises(MossaNonValida, match="turno 4"):
        gioca_turno(s, [(f"!gear4|{luffy.uid}", 0)], [])
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    with pytest.raises(MossaNonValida, match="adiacente"):
        gioca_turno(s, [(f"!gear4|{luffy.uid}", 2)], [])


def test_gear4_su_corsia_piena_resta_ma_si_trasforma() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    for _ in range(2):
        metti(s, 0, "f2", 1)
    in_mano(s, 0, "f1")
    # l'ultimo posto del ghiaccio lo prende una carta giocata in questo turno: il salto fallisce
    ev = gioca_turno(s, [(f"!gear4|{luffy.uid}", 1), ("f1", 1)], [])
    assert luffy.carta.id == P.GEAR4 and luffy.corsia == 0
    bloccato = next(e for e in ev if e["t"] == "bloccato")
    assert bloccato["corsia"] == 1 and bloccato["motivo"] == "salto"
    assert len(s.corsie[1][0]) == 3


# ---------- Gear 5 ----------
def test_gear5_preavviso_poi_riserva_3_una_sola_volta() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=3)
    a = metti(s, 0, "f2", 1)
    in_mano(s, 0, "usopp", "nami", "f1", "f3", "f4")
    # turno 4: il preavviso non costa nulla, si spendono tutte e 4 le energie
    ev = gioca_turno(
        s, [(f"!gear5|{luffy.uid}|{luffy.uid}|{a.uid}", 0), ("usopp", 2), ("nami", 2)], []
    )
    pv = next(e for e in ev if e["t"] == "preavviso")
    assert pv["turno"] == 5 and pv["scambio"] == [luffy.uid, a.uid]
    # il rivale vede il preavviso e i bersagli prima di scegliere
    vista_rivale = vista_stato(s, 1)
    assert [(p.lato, p.scambio) for p in vista_rivale.preavvisi] == [(1, [luffy.uid, a.uid])]
    assert vista_rivale.riserva == 0
    # turno 5: 3 energie riservate, ne restano 2
    assert s.turno == 5 and riserva(s, 0) == 3 and energia(s, 0) == 2
    assert vista_stato(s, 0).riserva == 3 and vista_stato(s, 0).energia == 2
    with pytest.raises(MossaNonValida, match="energia"):
        gioca_turno(s.copia(), [("f1", 0), ("f3", 0), ("f4", 0)], [])
    ev = gioca_turno(s, [("f3", 2)], [])
    assert next(e for e in ev if e["t"] == "turno")["riserva"] == [3, 0]
    assert luffy.carta.id == P.GEAR5 and potenza(s, luffy) >= 7
    assert (luffy.corsia, a.corsia) == (1, 0)
    assert "scambio" in tipi(ev)
    # turno 6: niente più riserva
    assert s.turno == 6 and riserva(s, 0) == 0 and energia(s, 0) == 6


def test_gear5_scambio_anche_con_corsie_piene() -> None:
    s = partita(turno=5)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    for _ in range(3):
        metti(s, 0, "f2", 0)
    altri = [metti(s, 0, "f1", 1) for _ in range(3)]
    gioca_turno(s, [(f"!gear5|{luffy.uid}|{luffy.uid}|{altri[0].uid}", 0)], [])
    ev = gioca_turno(s, [], [])
    assert luffy.corsia == 1 and altri[0].corsia == 0
    assert len(s.corsie[0][0]) == 4 and len(s.corsie[1][0]) == 3
    assert "scambio" in tipi(ev)


def test_gear5_decade_senza_luffy_e_salta_lo_scambio_senza_bersagli() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    gioca_turno(s, [(f"!gear5|{luffy.uid}", 0)], [])
    s.corsie[0][0].remove(luffy)  # distrutto prima del turno 5
    assert riserva(s, 0) == 0 and energia(s, 0) == 5
    ev = gioca_turno(s, [], [])
    assert "decaduto" in tipi(ev) and not s.preavvisi

    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    a = metti(s, 0, "f2", 1)
    gioca_turno(s, [(f"!gear5|{luffy.uid}|{luffy.uid}|{a.uid}", 0)], [])
    s.corsie[1][0].remove(a)
    ev = gioca_turno(s, [], [])
    assert luffy.carta.id == P.GEAR5 and "scambio_saltato" in tipi(ev)


def test_gear5_non_si_annuncia_all_ultimo_turno() -> None:
    s = partita(turno=6)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [(f"!gear5|{luffy.uid}", 0)], [])


def test_una_sola_azione_di_forma_per_turno() -> None:
    s = partita(turno=4)
    luffy = metti(s, 0, P.LUFFY, 0, turno=2)
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [(f"!gear4|{luffy.uid}", 0), (f"!gear5|{luffy.uid}", 0)], [])


# ---------- comuni cambiate ----------
def test_trappola_di_usopp_vista_dal_rivale_e_scatta_una_volta() -> None:
    s = partita(turno=2)
    in_mano(s, 0, "usopp")
    ev = gioca_turno(s, [("usopp|1", 0)], [])
    seg = next(e for e in ev if e["t"] == "segnale")
    assert (seg["tipo"], seg["corsia"], seg["da"]) == ("trappola", 1, 3)
    v = vista_stato(s, 1)
    assert [(x.tipo, x.lato, x.corsia) for x in v.segnali] == [("trappola", 1, 1)]
    # gli eventi visti dal rivale hanno il lato girato
    assert eventi_per_lato(ev, 1, True)[1]["lato"] == 1
    in_mano(s, 1, "f1", "f2")
    ev = gioca_turno(s, [], [("f1", 1), ("f2", 1)])
    scattata = [e for e in ev if e["t"] == "trappola"]
    assert len(scattata) == 1
    vittima = next(i for i in s.corsie[1][1] if i.uid == scattata[0]["uid"])
    assert vittima.mod == -2
    assert not s.segnali  # scaduta


def test_trappola_scade_se_nessuno_entra() -> None:
    s = partita(turno=2)
    in_mano(s, 0, "usopp")
    gioca_turno(s, [("usopp|1", 0)], [])
    gioca_turno(s, [], [])
    in_mano(s, 1, "f1")
    gioca_turno(s, [], [("f1", 1)])
    assert s.corsie[1][1][0].mod == 0


def test_trappola_solo_in_corsia_vicina() -> None:
    s = partita(turno=2)
    in_mano(s, 0, "usopp")
    with pytest.raises(MossaNonValida):
        gioca_turno(s, [("usopp|2", 0)], [])


def test_portale_di_finral_e_corsia_piena() -> None:
    s = partita(turno=2)
    metti(s, 0, "f2", 1)
    in_mano(s, 0, "finral-roulacase")
    ev = gioca_turno(s, [("finral-roulacase|1", 0)], [])
    seg = next(e for e in ev if e["t"] == "segnale")
    assert (seg["tipo"], seg["corsia"], seg["verso"]) == ("portale", 0, 1)
    in_mano(s, 0, "f1")
    ev = gioca_turno(s, [("f1", 0)], [])
    sposta = next(e for e in ev if e["t"] == "sposta")
    assert (sposta["da"], sposta["a"], sposta["motivo"]) == (0, 1, "portale")
    assert [i.carta.id for i in s.corsie[1][0]] == ["f2", "f1"]

    # destinazione piena: il transito non avviene
    s = partita(turno=2)
    for _ in range(3):
        metti(s, 0, "f2", 1)
    in_mano(s, 0, "finral-roulacase")
    gioca_turno(s, [("finral-roulacase|1", 0)], [])
    in_mano(s, 0, "f1")
    ev = gioca_turno(s, [("f1", 0)], [])
    assert "bloccato" in tipi(ev) and "sposta" not in tipi(ev)
    assert [i.carta.id for i in s.corsie[0][0]] == ["finral-roulacase", "f1"]


def test_portale_non_si_apre_senza_alleato_vicino() -> None:
    s = partita(turno=2)
    in_mano(s, 0, "finral-roulacase")
    ev = gioca_turno(s, [("finral-roulacase", 0)], [])
    assert next(e for e in ev if e["t"] == "segnale").get("nullo")
    assert not s.segnali


def test_temporale_di_nami() -> None:
    s = partita(turno=2)
    in_mano(s, 0, "nami")
    gioca_turno(s, [("nami|2", 0)], [])
    in_mano(s, 1, "f1", "f2")
    ev = gioca_turno(s, [], [("f1", 2), ("f2", 2)])
    t = next(e for e in ev if e["t"] == "temporale")
    assert len(t["bers"]) == 2 and all(i.mod == -1 for i in s.corsie[2][1])

    s = partita(turno=2)
    in_mano(s, 0, "nami")
    gioca_turno(s, [("nami|2", 0)], [])
    in_mano(s, 1, "f1")
    ev = gioca_turno(s, [], [("f1", 2)])
    assert next(e for e in ev if e["t"] == "temporale")["bers"] == []


def test_porzione_di_charmy() -> None:
    s = partita(turno=3)
    in_mano(s, 0, "charmy-pappitson", "f1")
    ev = gioca_turno(s, [("charmy-pappitson", 0)], [])
    assert next(e for e in ev if e["t"] == "segnale")["tipo"] == "pozione"
    in_mano(s, 0, "f2")
    gioca_turno(s, [("f1", 0), ("f2", 0)], [])
    mod = {i.carta.id: i.mod for i in s.corsie[0][0]}
    assert mod["f1"] == 2 and mod["f2"] == 0  # solo il primo


def test_segnali_non_si_preparano_all_ultimo_turno() -> None:
    s = partita(turno=6)
    in_mano(s, 0, "usopp")
    ev = gioca_turno(s, [("usopp|1", 0)], [])
    assert next(e for e in ev if e["t"] == "segnale").get("nullo") and not s.segnali


def test_porzione_vale_anche_all_ultimo_turno() -> None:
    # Charmy prima di un alleato nella stessa corsia al turno 6: la porzione si risolve subito
    s = partita(turno=6)
    in_mano(s, 0, "charmy-pappitson", "f1")
    ev = gioca_turno(s, [("charmy-pappitson", 0), ("f1", 0)], [])
    assert not next(e for e in ev if e["t"] == "segnale").get("nullo")
    assert any(e["t"] == "pozione" for e in ev)
    assert {i.carta.id: i.mod for i in s.corsie[0][0]}["f1"] == 2


def test_il_racconto_non_consuma_il_turno_dopo() -> None:
    # con 10 secondi per turno: la scadenza del turno dopo parte a racconto finito
    from app.rooms.duelli import RACCONTO_EVENTO, RACCONTO_RIVELA, durata_racconto

    a = Giocatore("a", "A", [carta(c) for c in P.MAZZI_PRONTI["ciurma"][1]])
    b = Giocatore("b", "B", [carta(c) for c in P.MAZZI_PRONTI["presidio"][1]])
    t = TorneoDuelli(3, [a, b], "girone", 10, forme=forme())
    t.avvia(0.0)
    d = t.corrente[0]
    assert d.stato is not None
    d.stato.turno = 4
    d.stato.luoghi = LUOGHI
    in_mano(d.stato, 0, "usopp", "nami")
    in_mano(d.stato, 1, "finral-roulacase", "charmy-pappitson")
    t.invia("a", [("usopp|1", 0), ("nami|1", 2)], 100.0)
    t.invia("b", [("charmy-pappitson", 0), ("finral-roulacase", 2)], 100.0)
    eventi = [{"t": "rivela"}] * 4 + [{"t": "segnale"}] * 4
    assert durata_racconto(eventi) == 4 * RACCONTO_RIVELA + 4 * RACCONTO_EVENTO
    assert d.scadenza >= 100.0 + 10 + 4 * RACCONTO_RIVELA + 4 * RACCONTO_EVENTO - 1e-9
    # allo scadere dei 10 secondi «nominali» il turno 5 è ancora aperto
    t.tick(100.0 + 10.5)
    assert d.stato.turno == 5 and d.mosse == {0: None, 1: None}


# ---------- stanza a due ----------
def test_torneo_a_duelli_con_mazzi_pronti() -> None:
    a = Giocatore("a", "A", [carta(c) for c in P.MAZZI_PRONTI["ciurma"][1]])
    b = Giocatore("b", "B", [carta(c) for c in P.MAZZI_PRONTI["presidio"][1]])
    t = TorneoDuelli(3, [a, b], "girone", 30, forme=forme())
    t.avvia(0.0)
    d = t.corrente[0]
    assert d.stato is not None and d.stato.prova
    tutte = d.stato.lati[0].mano + d.stato.lati[0].mazzo
    assert next(c for c in tutte if c.id == P.LUFFY).costo == 3
    for n in range(6):  # una partita intera, le mosse mancanti le gioca la CPU
        t.tick(1000.0 * (n + 1))
    assert d.finito


def test_stanza_prova_mazzi_pronti_mosse_e_rivincita(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Stanza «prova»: mazzi pronti al posto del draft, mosse con opzione, rivincita invertita."""
    import asyncio
    import json

    from app.db.session import configure
    from app.duello_api import MossaIn
    from app.rooms.manager import RoomManager
    from app.rooms.protocol import DuelloMosse, Rivincita, Start

    configure(f"sqlite:///{tmp_path / 'prova.db'}")

    class Sock:
        def __init__(self) -> None:
            self.sent: list[str] = []

        async def send_text(self, data: str) -> None:
            self.sent.append(data)

    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        assert room.settings.prova and room.settings.regole == "duello"
        ospite = mgr.join(room, "Bruno", None)
        socks = {host.id: Sock(), ospite.id: Sock()}
        for p in (host, ospite):
            await mgr.connect(room, p, socks[p.id])
        mazzi = room.view().mazzi_prova
        assert [(m.id, m.giocatore) for m in mazzi] == [
            ("ciurma", host.id),
            ("presidio", ospite.id),
        ]
        assert mazzi[0].carte[0].costo == 3  # Luffy con la scheda dedicata
        await mgr.handle(room, host.id, Start())
        assert room.phase == "duelli"
        t = room.extras["duelli"]
        d = t.corrente[0]
        assert d.stato.prova and d.a.id == host.id
        ultimo = json.loads(socks[host.id].sent[-1])
        assert ultimo["type"] == "duello" and ultimo["vista"]["prova"] is True
        # una mossa con opzione arriva al motore come «carta|corsia»
        lato = d.lato_di(host.id)
        usopp = P.carta_prova(carta("usopp"))
        d.stato.lati[lato].mano.append(usopp)
        d.stato.turno = 2
        d.stato.luoghi = list(LUOGHI)  # niente Gravità: costi prevedibili
        await mgr.handle(
            room, host.id, DuelloMosse(mosse=[MossaIn(carta="usopp", corsia=0, opzione=[1])])
        )
        await mgr.handle(room, ospite.id, DuelloMosse(mosse=[]))
        assert [(s.tipo, s.corsia) for s in d.stato.segnali] == [("trappola", 1)]
        # opzione non valida: errore, nessun cambiamento
        await mgr.handle(
            room, host.id, DuelloMosse(mosse=[MossaIn(carta="!gear4", corsia=0, opzione=[999])])
        )
        assert "bad_moves" in socks[host.id].sent[-1]
        # rivincita: stessi mazzi, lati invertiti
        room.phase = "tournament"
        room.extras.pop("duelli", None)
        await mgr.handle(room, host.id, Rivincita())
        await mgr.handle(room, ospite.id, Rivincita())
        assert room.phase == "duelli"
        d = room.extras["duelli"].corrente[0]
        assert d.a.id == ospite.id  # il mazzo «ciurma» ora è dell'ospite
        assert {m.id: m.giocatore for m in room.view().mazzi_prova}["ciurma"] == ospite.id

    asyncio.run(go())


def test_api_crea_stanza_prova() -> None:
    from fastapi.testclient import TestClient

    from app.main import app, manager

    r = TestClient(app).post("/api/rooms", json={"name": "Anna", "modo": "prova"})
    assert r.status_code == 200
    room = manager.get(r.json()["code"])
    assert room is not None and room.settings.prova


def test_stanza_prova_pausa_prima_della_classifica(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """L'ultimo turno si racconta: la classifica arriva solo dopo la pausa."""
    import asyncio

    from app.db.session import configure
    from app.rooms.manager import RoomManager
    from app.rooms.protocol import Start

    configure(f"sqlite:///{tmp_path / 'pausa.db'}")

    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        mgr.join(room, "Bruno", None)
        await mgr.handle(room, host.id, Start())
        t = room.extras["duelli"]
        d = t.corrente[0]
        while not d.finito:  # le mosse mancanti le gioca la CPU allo scadere
            d.scadenza = 0
            t.tick(1e12)
        await mgr._duelli_tick(room)
        assert room.phase == "duelli" and "duelli_fine" in room.extras
        room.extras["duelli_fine"] = 0  # pausa trascorsa
        await mgr._duelli_tick(room)
        assert room.phase == "tournament"

    asyncio.run(go())
