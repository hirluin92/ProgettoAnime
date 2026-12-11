"""Milestone 90: regole di prova del Duello a basi («nuove») accanto alle classiche."""

import asyncio
import json
import random
from dataclasses import replace

from fastapi.testclient import TestClient

from app.basi_api import carte_di, forme_a_caso
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello import registro_basi as REG
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI
from app.main import app
from app.rooms.manager import RoomManager
from app.rooms.protocol import BasiProva, BasiRegole, Start

client = TestClient(app)
A = B.Abilita
# le regole della milestone 90 da sole: la «base semplice» (milestone 91) cambia i numeri delle
# carte e ha i suoi test in test_base_semplice.py
N = replace(B.NUOVE, base_semplice=False)


def _carta(id: str, att: int, dif: int, pv: int, **kw: object) -> B.Carta2:
    return B.Carta2(id, id, "prova", 1, att, dif, pv, **kw)  # type: ignore[arg-type]


def _stato(mano0: list[B.Carta2], mano1: list[B.Carta2], **kw: object) -> B.Stato:
    """Una partita con le regole nuove e queste carte in mano (già adattate dal motore)."""
    riempi = [_carta(f"r{k}", 1, 0, 10) for k in range(B.MAZZO)]
    m0, m1 = (mano0 + riempi)[: B.MAZZO], (mano1 + riempi)[: B.MAZZO]
    s = B.nuovo(2, m0, m1, poteri=["-"] * 3, regole=N, **kw)  # type: ignore[arg-type]
    for lato, mano in enumerate((mano0, mano1)):
        ids = [c.id for c in mano]
        tutte = [*s.lati[lato].mano, *s.lati[lato].mazzo]
        s.lati[lato].mano = [next(c for c in tutte if c.id == i) for i in ids]
        s.lati[lato].mazzo = [c for c in tutte if c.id not in ids]
        s.lati[lato].energia = 99
    return s


FERMO = B.Piano()


def _turno(s: B.Stato, p0: B.Piano = FERMO, p1: B.Piano = FERMO) -> list[dict]:  # type: ignore[type-arg]
    ev = B.gioca_turno(s, p0, p1)
    for L in s.lati:
        L.energia = 99
    return ev


def _mia(s: B.Stato, lato: int, cid: str) -> B.Istanza:
    return next(i for i in B.carte_in_campo(s, lato) if B.originale(i).id == cid)


def test_le_regole_classiche_restano_il_predefinito() -> None:
    m = carte_di(MAZZI_PRONTI_BASI["ciurma"][1])
    s = B.nuovo(1, m, m)
    assert s.regole == B.CLASSICHE == B.Regole() and B.REGOLE["classiche"] is B.CLASSICHE
    assert [c.pv for c in sorted(s.lati[0].mano + s.lati[0].mazzo, key=lambda c: c.id)] == [
        c.pv for c in sorted(m, key=lambda c: c.id)
    ]
    assert s.lati[0].energia == 3 and B.entrata_energia(2) == 2
    assert B.iniziativa(s) == 0


def test_energia_a_crescendo_con_riserva_di_due() -> None:
    assert [B.entrata_energia(t, N) for t in range(1, 11)] == [2, 3, 4, 5, 6, 7, 8, 9, 9, 9]
    m = [_carta(f"c{k}", 1, 0, 10) for k in range(B.MAZZO)]
    s = B.nuovo(3, m, m, poteri=["-"] * 3, regole=N)
    assert s.lati[0].energia == 2
    B.gioca_turno(s, B.Piano(), B.Piano())  # non spende: ne restano 2, più 3 del turno 2
    assert s.lati[0].energia == 5
    B.gioca_turno(s, B.Piano(), B.Piano())  # ne aveva 5: ne tiene solo 2, più 4 del turno 3
    assert s.lati[0].energia == 6


def test_carte_piu_fragili_e_mosse_ridotte_e_gratis() -> None:
    c = _carta("x", 5, 1, 15, attiva=A("colpo", 5, 2, nome="Colpo"))
    n = B.adatta(c, N)
    assert (n.pv, n.att, n.dif) == (9, 5, 1)  # solo la Vita cambia: 15 × 60%
    assert (n.attiva.n, n.attiva.costo) == (3, 0)  # 5 × 60%, e non costa energia
    cura = B.adatta(_carta("y", 1, 0, 5, attiva=A("cura", 4, 1)), N)
    assert (cura.attiva.n, cura.attiva.costo) == (4, 0)  # le cure non si riducono
    assert B.adatta(c, B.CLASSICHE) is c
    f = B.adatta_forma(B.Forma2(_carta("x2", 8, 2, 20), 3, 2), N)
    assert (f.supplemento, f.attesa, f.carta.pv) == (0, 0, 12)


def test_la_mossa_si_usa_una_volta_sola() -> None:
    io = _carta("io", 2, 0, 10, attiva=A("colpo", 5, 2, nome="Colpo"))
    lui = _carta("lui", 1, 0, 50)
    s = _stato([io], [lui])
    _turno(s, B.Piano((B.Schiera("io", 0, 0),)), B.Piano((B.Schiera("lui", 0, 0),)))
    mia, sua = _mia(s, 0, "io"), _mia(s, 1, "lui")
    s.lati[0].energia = 0  # è gratis
    piano = B.Piano(ordini=(B.Ordine("abilita", mia.uid, sua.uid),))
    ev = B.gioca_turno(s, piano, B.Piano())
    assert any(e["t"] == "abilita" for e in ev) and mia.mossa_usata
    try:
        B.valida(s, 0, piano)
    except B.MossaNonValida as e:
        assert "già usato" in str(e)
    else:
        raise AssertionError("la seconda mossa doveva essere rifiutata")
    # la CPU non la propone più
    assert not [o for o in AI.candidati(s, 0) if o.tipo == "abilita"]


def test_pista_conquistata_ci_si_sposta_e_si_colpisce() -> None:
    io = _carta("io", 4, 0, 10)
    s = _stato([io], [])
    _turno(s, B.Piano((B.Schiera("io", 0, 0),)))
    mia = _mia(s, 0, "io")
    sposta = B.Piano(ordini=(B.Ordine("sposta", mia.uid, corsia=1, posto=0),))
    # base nemica in piedi: chi si sposta non colpisce
    prima = s.lati[1].basi[1].vita
    _turno(s, sposta)
    assert s.lati[1].basi[1].vita == prima and mia.corsia == 1
    # dalla pista conquistata (base nemica caduta) si sposta e colpisce
    s.lati[1].basi[1].vita = 0
    s.lati[1].basi[1].contata = True
    prima = s.lati[1].basi[0].vita
    ev = _turno(s, B.Piano(ordini=(B.Ordine("sposta", mia.uid, corsia=0, posto=0),)))
    assert mia.corsia == 0 and s.lati[1].basi[0].vita == prima - 4
    assert any(e["t"] == "colpo" and e["base"] for e in ev)


def test_il_risveglio_non_si_compra_si_prende_a_meta_vita() -> None:
    io = _carta("io", 2, 0, 20)  # con le regole nuove: 12 di Vita
    forma = B.Forma2(_carta("io2", 6, 1, 30, forma="Forma"), 3, 2)  # 18 di Vita: +6
    lui = _carta("lui", 3, 0, 50)
    s = _stato([io], [lui], forme=[{"io": forma}, {}])
    _turno(s, B.Piano((B.Schiera("io", 0, 0),)), B.Piano((B.Schiera("lui", 0, 0),)))
    mia = _mia(s, 0, "io")
    assert (mia.vita, mia.vita_max) == (9, 12)
    ordine = B.Piano(ordini=(B.Ordine("trasforma", mia.uid),))
    assert "metà" in (B.motivo_forma(s, mia) or "")
    try:
        B.valida(s, 0, ordine)
    except B.MossaNonValida:
        pass
    else:
        raise AssertionError("sopra metà Vita non ci si risveglia")
    _turno(s)  # un altro colpo: 6 su 12, metà esatta
    assert mia.vita == 6 and B.motivo_forma(s, mia) is None
    s.lati[0].energia = 0  # non costa energia
    assert B.costo_piano(s, 0, ordine) == 0
    ev = B.gioca_turno(s, ordine, B.Piano())
    assert any(e["t"] == "trasforma" for e in ev)
    # prende i numeri della forma e la Vita in più (6), poi incassa il colpo del turno: il rivale
    # ha Attacco 3 e la forma Difesa 1
    assert (mia.carta.id, mia.vita_max, mia.vita) == ("io2", 18, 6 + 6 - 2)


def test_nove_turni_e_assedio_dal_settimo() -> None:
    m = [_carta(f"c{k}", 1, 0, 10) for k in range(B.MAZZO)]
    s = B.nuovo(5, m, m, poteri=["-"] * 3, regole=N)
    while not s.finita:
        assert B._assedio(s) == (2 if s.turno >= 7 else 1)
        B.gioca_turno(s, B.Piano(), B.Piano())
    assert s.turno == 9


def test_iniziativa_dal_seme() -> None:
    m = [_carta(f"c{k}", 1, 0, 10) for k in range(B.MAZZO)]
    pari, dispari = B.nuovo(4, m, m, regole=N), B.nuovo(5, m, m, regole=N)
    assert B.iniziativa(pari) == 0 and B.iniziativa(dispari) == 1
    B.gioca_turno(pari, B.Piano(), B.Piano())
    assert B.iniziativa(pari) == 1  # poi si alterna come sempre


def test_la_cpu_gioca_partite_intere_con_le_regole_nuove() -> None:
    mazzi = [carte_di(MAZZI_PRONTI_BASI[k][1]) for k in ("saiyan", "ciurma")]
    for seed, gioca in ((1, AI.piano_pensato), (2, AI.piano_cpu), (3, AI.piano_pensato)):
        r = random.Random(seed)
        s = B.nuovo(seed, *mazzi, forme=[forme_a_caso(m, r) for m in mazzi], regole=N)
        schierate = 0
        while not s.finita:
            p0, p1 = gioca(s, 0, r), gioca(s, 1, r)
            schierate += len(p0.schiera)
            B.gioca_turno(s, p0, p1)
        assert s.turno <= 9
        assert schierate >= s.turno  # col crescendo si schiera almeno una carta a turno, in media


def test_il_registro_rigioca_la_partita_con_le_regole_nuove() -> None:
    rng = random.Random(7)
    m0, m1 = carte_di(MAZZI_PRONTI_BASI["shinobi"][1]), carte_di(MAZZI_PRONTI_BASI["saiyan"][1])
    forme = [forme_a_caso(m0, rng), forme_a_caso(m1, rng)]
    s = B.nuovo(11, m0, m1, forme=forme, regole=B.NUOVE)
    extra = {"regole": "nuove", "piste": True}
    reg = REG.nuovo_registro("cpu", 11, [m0, m1], s.poteri, forme, extra)
    eventi = []
    while not s.finita:
        p0, p1 = AI.piano_pensato(s, 0, rng), AI.piano_pensato(s, 1, rng)
        eventi.append(B.gioca_turno(s, p0, p1))
        REG.aggiungi_turno(reg, p0, p1, s)
    reg = json.loads(json.dumps(reg))
    assert [ev for *_, ev in REG.rigioca(reg)] == eventi
    # un registro di prima (senza la voce) resta con le regole classiche
    vecchio = REG.nuovo_registro("cpu", 11, [m0, m1], B.nuovo(11, m0, m1).poteri, forme, {})
    assert REG.stato_iniziale(vecchio).regole == B.CLASSICHE
    # e una partita con le regole nuove di prima delle piste si rigioca con i poteri delle basi
    prima = replace(B.NUOVE, piste=False, asso=0)
    s = B.nuovo(11, m0, m1, forme=forme, regole=prima)
    reg = REG.nuovo_registro("cpu", 11, [m0, m1], s.poteri, forme, {"regole": "nuove"})
    assert REG.stato_iniziale(reg).regole == prima and set(s.poteri) <= set(B.POTERI)


def test_api_partita_libera_con_le_regole_nuove() -> None:
    g = client.post("/api/basi/start", json={"mazzo": "saiyan", "seed": 4, "regole": "nuove"})
    assert g.status_code == 200, g.text
    st = g.json()["stato"]
    assert st["regole"] == "nuove" and st["turni_max"] == 9 and st["assedio_dal"] == 7
    assert st["energia"] == 2 and st["energia_prossima"] == 3 and st["riserva"] == 2
    assert st["mossa_una"] and st["risveglio"]
    assert all(c["costo_attiva"] == 0 for c in st["mano"])
    pid = g.json()["id"]
    while not st["finita"]:
        out = client.post(f"/api/basi/{pid}/turno", json={})
        assert out.status_code == 200, out.text
        st = out.json()["stato"]
    assert st["turno"] <= 9
    # senza dirlo, le regole sono quelle del gioco (milestone 94: le nuove)
    st = client.post("/api/basi/start", json={"mazzo": "saiyan", "seed": 4}).json()["stato"]
    assert st["regole"] == "nuove" and st["turni_max"] == 9 and st["energia"] == 2
    # le classiche restano, se si chiedono; un nome inventato è rifiutato
    corpo = {"mazzo": "saiyan", "seed": 4, "regole": "classiche"}
    st = client.post("/api/basi/start", json=corpo).json()["stato"]
    assert st["regole"] == "classiche" and st["turni_max"] == 12 and st["energia"] == 3
    assert not st["mossa_una"] and st["riserva"] is None
    assert (
        client.post("/api/basi/start", json={"mazzo": "saiyan", "regole": "x"}).status_code == 422
    )


class _Sock:
    async def send_text(self, data: str) -> None:
        pass


def test_stanza_fra_amici_con_le_regole_nuove_le_sceglie_chi_ospita() -> None:
    async def go():  # type: ignore[no-untyped-def]
        mgr = RoomManager()
        room, host = mgr.create_room("Anna", modo="prova")
        ospite = mgr.join(room, "Bruno", None)
        for p in (host, ospite):
            await mgr.connect(room, p, _Sock())
        await mgr.handle(room, host.id, BasiProva(attivo=True))
        assert room.regole_basi == "nuove"  # milestone 94: le regole del gioco, già scelte
        await mgr.handle(room, ospite.id, BasiRegole(regole="classiche"))  # solo chi ospita
        assert room.regole_basi == "nuove"
        await mgr.handle(room, host.id, BasiRegole(regole="classiche"))
        assert room.view().regole_basi == "classiche"
        await mgr.handle(room, host.id, BasiRegole(regole="nuove"))
        assert room.view().regole_basi == "nuove"
        await mgr.handle(room, host.id, Start())
        sb = room.extras["basi"]
        assert sb.stato.regole == B.NUOVE and sb.registro["regole"] == "nuove"
        assert sb.messaggio(host.id, {}, 0.0)["vista"].turni_max == 9

    asyncio.run(go())


def test_classificata_e_schermate_dei_mazzi_con_le_regole_del_gioco(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Milestone 94: la Classificata parte con le regole del gioco e, fuori dalla partita, le
    carte si vedono come si giocano (Tanjiro è un asso da 5, non una carta da 3)."""
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 'm94.db'}")
    pid = client.post("/api/profile", json={"name": "Novantaquattro"}).json()["id"]
    r = client.post(
        "/api/account/registra",
        json={"profile_id": pid, "username": "novantaquattro", "password": "password1"},
    )
    assert r.status_code == 200, r.text
    miei = client.post(f"/api/basi/miei/{pid}/regalo", json={"mazzo": "cacciatori"}).json()
    carte = {c["id"]: c for c in miei["carte"]}
    tanjiro, nezuko = carte["tanjiro-kamado"], carte["nezuko-kamado"]
    assert (tanjiro["costo"], tanjiro["att"], tanjiro["vita"]) == (5, 5, 11)
    assert tanjiro["passiva"]  # il campione tiene la sua passiva
    assert (nezuko["costo"], nezuko["vita"]) == (3, 6) and tanjiro["vita"] > nezuko["vita"]
    # le stesse carte nei mazzi pronti
    pronti = {m["id"]: m for m in client.get("/api/basi/mazzi").json()}
    assert {c["id"]: c for c in pronti["cacciatori"]["carte"]}["tanjiro-kamado"] == tanjiro
    st = client.post(f"/api/ranked/{pid}/start", json={"indice": 0}).json()["partita"]["stato"]
    assert st["regole"] == "nuove" and st["turni_max"] == 9 and len(st["trappole"]) == 4
    assert all(c["favorito"] for c in st["corsie"])
