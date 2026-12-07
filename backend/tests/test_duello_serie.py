"""Duello sperimentale, upgrade D «Rivincita e mercato»: serie al meglio delle tre."""

import asyncio
import random

import pytest

from app.duello import prova as P
from app.duello import serie as S
from app.duello.ai import mosse_euristiche
from app.rooms import manager as M
from app.rooms.manager import RoomManager
from app.rooms.protocol import CambioMercato, DuelloMosse, Rivincita, SerieProva, Start

CANDIDATI = ["a", "b", "c", "d", "e"]


def _serie(tipo: str = "mercato") -> S.Serie:
    return S.nuova(tipo, {"anna": ["x1", "x2", "a"], "bruno": ["y1", "y2"]})


# ---------- regole pure ----------
def test_al_meglio_delle_tre() -> None:
    s = _serie("fissi")
    S.registra(s, "anna", 1, CANDIDATI)
    assert not S.finita(s) and S.vittorie(s) == {"anna": 1, "bruno": 0}
    S.registra(s, "anna", 2, CANDIDATI)
    assert S.finita(s) and S.vincitore(s) == "anna"  # 2-0: la terza non si gioca
    p = _serie("fissi")
    for v in ("anna", None, "bruno"):
        S.registra(p, v, 1, CANDIDATI)
    assert S.finita(p) and S.vincitore(p) is None  # 1-1 con un pareggio: serie pari


def test_a_mazzi_fissi_non_c_e_mercato() -> None:
    s = _serie("fissi")
    S.registra(s, "anna", 1, CANDIDATI)
    assert s.rinforzi == [] and not S.in_pausa_mercato(s)
    with pytest.raises(S.CambioNonValido):
        S.scegli(s, "anna", "x1", "b")


def test_tre_rinforzi_visibili_fuori_dai_mazzi() -> None:
    s = _serie()
    S.registra(s, "bruno", 7, CANDIDATI)
    assert len(s.rinforzi) == 3 and "a" not in s.rinforzi  # «a» è già nel mazzo di Anna
    assert s.rinforzi == S.proponi_rinforzi(s, 7, CANDIDATI)  # deterministici


def test_un_cambio_segreto_a_testa_scoperto_alla_partita_dopo() -> None:
    s = _serie()
    S.registra(s, "bruno", 7, CANDIDATI)
    presa = s.rinforzi[0]
    with pytest.raises(S.CambioNonValido, match="non è nel tuo mazzo"):
        S.scegli(s, "anna", "y1", presa)
    with pytest.raises(S.CambioNonValido, match="rinforzi mostrati"):
        S.scegli(s, "anna", "x1", "zzz")
    S.scegli(s, "anna", "x1", s.rinforzi[1])
    S.scegli(s, "anna", "x1", presa)  # si può cambiare idea: vale l'ultima, un cambio solo
    S.scegli(s, "bruno", None, None)
    assert s.mazzi["anna"] == ["x1", "x2", "a"]  # finché la partita non parte, niente cambia
    assert S.applica(s) == {"anna": ("x1", presa)}
    assert s.mazzi["anna"] == [presa, "x2", "a"] and s.mazzi["bruno"] == ["y1", "y2"]
    S.registra(s, "anna", 8, CANDIDATI)
    assert s.partite[1].cambi == {"anna": ("x1", presa)}  # lo storico lega cambio e risultato


# ---------- nella stanza ----------
def _fine_partita(mgr: RoomManager, room, vince: str) -> None:  # type: ignore[no-untyped-def]
    """Chi deve vincere gioca con la CPU euristica, l'altro passa sempre."""

    async def go() -> None:
        t = room.extras["duelli"]
        d = t.corrente[0]
        rng = random.Random(1)
        while not d.stato.finita:
            for g in (d.a, d.b):
                lato = d.lato_di(g.id)
                mosse = mosse_euristiche(d.stato, lato, rng) if g.id == vince else []
                payload = [
                    {"carta": k.split("|")[0], "corsia": c,
                     "opzione": [int(x) for x in k.split("|")[1:]]}
                    for k, c in mosse
                ]  # fmt: skip
                await mgr.handle(room, g.id, DuelloMosse.model_validate({"mosse": payload}))
        await mgr._duelli_tick(room)

    asyncio.run(go())


class _Sock:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_text(self, data: str) -> None:
        self.sent.append(data)


def test_serie_con_mercato_nella_stanza(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app.db.session import configure

    configure(f"sqlite:///{tmp_path / 'serie.db'}")
    monkeypatch.setattr(M, "PAUSA_FINE_PROVA", 0.0)
    mgr = RoomManager()
    room, host = mgr.create_room("Anna", modo="prova")
    ospite = mgr.join(room, "Bruno", None)

    async def entra() -> None:
        for p in (host, ospite):
            await mgr.connect(room, p, _Sock())
        await mgr.handle(room, host.id, SerieProva(tipo="mercato"))
        assert room.view().serie_tipo == "mercato"
        await mgr.handle(room, host.id, Start())

    asyncio.run(entra())
    mazzo_bruno = list(room.serie.mazzi[ospite.id])
    _fine_partita(mgr, room, host.id)
    v = room.view().serie
    assert v is not None and v.mercato and len(v.rinforzi) == 3
    assert v.vittorie == {host.id: 1, ospite.id: 0} and not v.finita

    async def mercato() -> None:
        presa = v.rinforzi[0].id
        await mgr.handle(room, ospite.id, CambioMercato(tolta=mazzo_bruno[-1], presa=presa))
        assert room.phase == "tournament" and room.view().serie.pronti == [ospite.id]
        await mgr.handle(room, host.id, Rivincita())  # pronto senza cambio
        assert room.phase == "duelli"
        bruno = next(g for g in room.extras["duelli"].giocatori if g.id == ospite.id)
        assert presa in [c.id for c in bruno.mazzo] and mazzo_bruno[-1] not in [
            c.id for c in bruno.mazzo
        ]
        # stessi lati: Bruno gioca ancora il secondo mazzo pronto
        assert room.mazzi_prova()[ospite.id] == "presidio"

    asyncio.run(mercato())
    _fine_partita(mgr, room, host.id)
    v = room.view().serie
    assert v.finita and v.vincitore == host.id and not v.mercato
    assert [p.numero for p in v.partite] == [1, 2]
    assert v.partite[1].cambi[0].giocatore == ospite.id  # il cambio resta nello storico

    async def nuova() -> None:  # a serie finita la rivincita ne comincia un'altra, lati invertiti
        await mgr.handle(room, host.id, Rivincita())
        await mgr.handle(room, ospite.id, Rivincita())
        assert room.serie is not None and room.serie.partite == []
        assert room.mazzi_prova()[ospite.id] == "ciurma"

    asyncio.run(nuova())


def test_i_rinforzi_sono_comuni_e_il_mazzo_resta_valido() -> None:
    from app.album import errori_mazzo, rarita
    from app.duello_api import _tutte

    cand = M._rinforzi_possibili()
    assert cand and all(rarita(_tutte()[c][0].rating) == "comune" for c in cand)
    mazzo = P.MAZZI_PRONTI["presidio"][1]
    s = S.nuova("mercato", {"anna": list(mazzo)})
    S.registra(s, None, 3, cand)
    S.scegli(s, "anna", mazzo[-1], s.rinforzi[0])
    S.applica(s)
    assert errori_mazzo(s.mazzi["anna"], set(s.mazzi["anna"])) == []
