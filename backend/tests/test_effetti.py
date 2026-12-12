"""Milestone 101, regole di prova: le carte scarse hanno un effetto, sul modello delle carte deboli
che nei giochi di carte coi mostri si giocano lo stesso perché portano un vantaggio: pescare,
fare muro, colpire chi le tocca, tornare in mano se sacrificate, dare forza a un compagno cadendo,
oppure essere scartate dalla mano per aiutare una carta in campo."""

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.basi_api import carte_di
from app.data_loader import load_characters
from app.duello import ai_basi2 as AI
from app.duello import basi2 as B
from app.duello import ranghi_basi as R
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, mazzo_pronto
from app.main import app
from tests.test_posizioni import partita

client = TestClient(app)
P = B.POSIZIONI


def dono(tipo: str, n: int = 0) -> B.Abilita:
    return B.Abilita(tipo, n, nome=R.NOME_EFFETTO[tipo])


def carta(i: str, att: int, dif: int, pv: int, d: B.Abilita = B.NESSUNA) -> B.Carta2:
    return B.Carta2(i, i, "lottatore", 1, att, dif, pv, dono=d)


def metti(
    s: B.Stato, lato: int, corsia: int, posto: int, c: B.Carta2, guardia: bool = False
) -> B.Istanza:
    i = B.Istanza(s.prossimo_uid, c, lato, corsia, posto, c.pv, c.pv, 0)
    s.prossimo_uid += 1
    i.guardia = guardia
    s.campo[corsia][lato][posto] = i
    return i


def campo() -> B.Stato:
    """Una partita della prova col campo vuoto e le mani vuote."""
    s = partita([], [], P)
    for L in s.lati:
        L.mazzo = [*L.mano, *L.mazzo]
        L.mano = []
    return s


def tipi(ev: list[dict], t: str) -> list[dict]:  # type: ignore[type-arg]
    return [e for e in ev if e["t"] == t]


def test_solo_le_scarse_hanno_un_effetto_e_viene_dal_personaggio() -> None:
    assert P.effetti and not B.POSIZIONI_100.effetti and not B.NUOVE.effetti
    personaggi = load_characters()
    carte = carte_di(sorted(personaggi))
    for c in carte:
        assert bool(c.effetto) == (c.rango == "scarsa"), c.id
        assert not c.effetto or c.effetto in R.NOME_EFFETTO
    per_id = {c.id: c for c in carte}
    # scritti a mano per i personaggi più noti
    assert per_id["bulma"].effetto == "pesca" and per_id["crilin"].effetto == "sprone"
    assert per_id["nezuko-kamado"].effetto == "baluardo"
    assert per_id["shikamaru-nara"].effetto == "mano_blocca"
    # dai segni, nell'ordine scritto: chi cura soccorre, chi ha solo pugni lascia una carta
    assert R.effetto_di("x", "scarsa", ["MELEE", "HEAL", "STEALTH"]) == "mano_cura"
    assert R.effetto_di("x", "scarsa", ["STEALTH", "SPEED"]) == "agguato"
    assert R.effetto_di("x", "scarsa", ["MELEE"]) == "lascito"
    assert R.effetto_di("x", "media", ["HEAL"]) == ""
    # i mazzi pronti hanno la stessa dote: un Intralcio, un aiuto dalla mano, il resto in campo
    for nome in MAZZI_PRONTI_BASI:
        doti = [c.effetto for c in carte_di(mazzo_pronto(nome, True)) if c.effetto]
        dalla_mano = [e for e in doti if e in R.EFFETTI_DALLA_MANO]
        assert doti.count("mano_blocca") == 1 and len(dalla_mano) == 2, (nome, doti)
        assert len(doti) - len(dalla_mano) >= 3, (nome, doti)
    # tanti effetti diversi, nessuno che copre più di un terzo delle scarse
    scarse = [c for c in carte if c.rango == "scarsa"]
    conta = {e: sum(c.effetto == e for c in scarse) for e in R.NOME_EFFETTO}
    assert all(conta.values()) and max(conta.values()) <= len(scarse) / 3
    # in gioco: l'effetto sta accanto alla passiva (un veloce scarso resta veloce), coi numeri
    # della prova; con le altre regole non c'è
    veloce = next(c for c in scarse if B.ruolo_di(c.id, c.ruolo) == "veloce")
    g = B.adatta(veloce, P)
    assert g.passiva.tipo == "fulmineo" and g.dono.tipo == veloce.effetto
    assert B.adatta(per_id["crilin"], P).dono == dono("sprone", 300)
    assert B.adatta(per_id["crilin"], B.POSIZIONI_100).dono == B.NESSUNA
    assert B.adatta(per_id["crilin"], B.NUOVE).dono == B.NESSUNA
    assert B.adatta(per_id["son-goku"], P, True).dono == B.NESSUNA
    for e in R.NOME_EFFETTO:
        n = R.EFFETTO_NUMERO.get(e, 0) * 100
        testo = B.testo_passiva(B.Abilita(e, n), P.scala)
        assert testo and (not n or str(n) in testo), e


def test_ricerca_fa_pescare_quando_entra() -> None:
    s = campo()
    s.lati[0].mano = [carta("genio", 200, 1000, 1900, dono("pesca"))]
    in_cima = s.lati[0].mazzo[0].id
    ev = B.gioca_turno(s, B.Piano((B.Schiera("genio", 0, 0),)), B.Piano())
    assert tipi(ev, "effetto")[0]["tipo"] == "pesca"
    assert in_cima in [c.id for c in s.lati[0].mano]


def test_lascito_fa_pescare_quando_cade() -> None:
    s = campo()
    x = metti(s, 0, 0, 0, carta("x", 0, 0, 500, dono("lascito")))
    metti(s, 1, 0, 0, carta("y", 2000, 0, 2000))
    in_mano = len(s.lati[0].mano)
    in_cima = s.lati[0].mazzo[0].id
    ev = B.gioca_turno(s, B.Piano(), B.Piano())
    assert B.trova(s, x.uid) is None
    assert [e["tipo"] for e in tipi(ev, "effetto")] == ["lascito"]
    assert in_cima in [c.id for c in s.lati[0].mano]
    assert len(s.lati[0].mano) >= in_mano + 1 and s.lati[0].mazzo[-1].id == "x"


def test_sprone_da_un_attacco_piccolo_che_resta_finche_la_carta_e_in_campo() -> None:
    s = campo()
    metti(s, 0, 0, 0, carta("amico", 0, 0, 500, dono("sprone", 300)))
    forte = metti(s, 0, 0, 1, carta("forte", 1500, 0, 9000))
    debole = metti(s, 0, 0, 2, carta("debole", 1000, 0, 9000))
    metti(s, 1, 0, 0, carta("y", 2000, 0, 9000))
    ev = B.gioca_turno(s, B.Piano(), B.Piano())
    (e,) = tipi(ev, "effetto")
    assert (e["tipo"], e["per"], e["n"]) == ("sprone", forte.uid, 300)
    assert (forte.att_bonus, debole.att_bonus) == (300, 0)
    assert B.attacco(s, forte) == 1800
    B.gioca_turno(s, B.Piano(), B.Piano())  # non è un rinforzo del turno: resta
    assert B.attacco(s, forte) == 1800
    # da sola in pista non lascia niente a nessuno
    s = campo()
    metti(s, 0, 1, 0, carta("amico", 0, 0, 500, dono("sprone", 300)))
    metti(s, 1, 1, 0, carta("y", 2000, 0, 9000))
    assert not tipi(B.gioca_turno(s, B.Piano(), B.Piano()), "effetto")


def test_ritorno_torna_in_mano_se_e_il_tributo() -> None:
    s = campo()
    x = metti(s, 0, 0, 0, carta("evocato", 500, 500, 500, dono("ritorno")))
    grossa = replace(carta("grossa", 2500, 2000, 2500), rango="forte")
    s.lati[0].mano = [grossa]
    ev = B.gioca_turno(s, B.Piano((B.Schiera("grossa", 0, 0, tributi=(x.uid,)),)), B.Piano())
    assert tipi(ev, "tributo")[0].get("torna") is True
    assert [c.id for c in s.lati[0].mano][0] == "evocato"
    assert "evocato" not in [c.id for c in s.lati[0].mazzo]
    # una carta qualunque sacrificata va in fondo al mazzo
    s = campo()
    x = metti(s, 0, 0, 0, carta("comune", 500, 500, 500))
    s.lati[0].mano = [grossa]
    ev = B.gioca_turno(s, B.Piano((B.Schiera("grossa", 0, 0, tributi=(x.uid,)),)), B.Piano())
    assert "torna" not in tipi(ev, "tributo")[0] and s.lati[0].mazzo[-1].id == "comune"


def test_baluardo_in_difesa_regge_il_primo_colpo_di_ogni_turno() -> None:
    s = campo()
    muro = metti(s, 0, 0, 0, carta("muro", 300, 500, 1000, dono("baluardo")), guardia=True)
    metti(s, 1, 0, 0, carta("y", 3000, 0, 9000))
    ev = B.gioca_turno(s, B.Piano(), B.Piano())
    assert muro.vita == 100 and "baluardo" in tipi(ev, "colpo")[0]["motivi"]
    assert not tipi(ev, "sfonda") and not tipi(ev, "argine")
    B.gioca_turno(s, B.Piano(), B.Piano())  # ogni turno, anche a 100 Vita
    assert muro.vita == 100
    # il secondo colpo dello stesso turno la abbatte
    z = metti(s, 1, 0, 1, carta("z", 3000, 0, 9000))
    B.gioca_turno(s, B.Piano(), B.Piano((), (B.Ordine("attacca", z.uid, muro.uid),)))
    assert B.trova(s, muro.uid) is None
    # in attacco è una carta come le altre
    s = campo()
    muro = metti(s, 0, 0, 0, carta("muro", 300, 500, 1000, dono("baluardo")))
    metti(s, 1, 0, 0, carta("y", 3000, 0, 9000))
    B.gioca_turno(s, B.Piano(), B.Piano())
    assert B.trova(s, muro.uid) is None


def test_agguato_ferisce_la_prima_carta_che_la_colpisce_in_difesa() -> None:
    s = campo()
    ninja = metti(s, 0, 0, 0, carta("ninja", 500, 2000, 9000, dono("agguato", 1000)), guardia=True)
    y = metti(s, 1, 0, 0, carta("y", 2000, 0, 5000))
    ev = B.gioca_turno(s, B.Piano(), B.Piano())
    (e,) = tipi(ev, "effetto")
    assert (e["tipo"], e["uid"], e["per"], e["n"]) == ("agguato", ninja.uid, y.uid, 1000)
    assert y.vita == 4000
    ev = B.gioca_turno(s, B.Piano(), B.Piano())  # una volta sola
    assert not tipi(ev, "effetto") and y.vita == 4000
    # in attacco non scatta
    s = campo()
    metti(s, 0, 0, 0, carta("ninja", 500, 2000, 9000, dono("agguato", 1000)))
    y = metti(s, 1, 0, 0, carta("y", 2000, 0, 5000))
    assert not tipi(B.gioca_turno(s, B.Piano(), B.Piano()), "effetto")


def test_dalla_mano_la_carta_si_scarta_e_non_conta_come_la_carta_del_turno() -> None:
    s = campo()
    mio = metti(s, 0, 0, 0, carta("mio", 1000, 1000, 5000))
    suo = metti(s, 1, 0, 0, carta("suo", 3000, 0, 5000))
    mio.vita = 2000
    s.lati[0].mano = [
        carta("medico", 200, 500, 500, dono("mano_cura", 1000)),
        carta("altra", 500, 500, 500),
    ]
    piano = B.Piano((B.Schiera("altra", 1, 0),), scarti=(B.Scarto("medico", mio.uid),))
    ev = B.gioca_turno(s, piano, B.Piano())
    (e,) = tipi(ev, "scarto")
    assert (e["carta"], e["tipo"], e["bersaglio"], e["n"]) == ("medico", "mano_cura", mio.uid, 1000)
    # curata di 1000 prima dei colpi (poi ne prende 3000 − 1000 di scudo), e l'altra è entrata
    assert mio.vita == 2000 + 1000 - 2000
    assert any(i.carta.id == "altra" for i in B.carte_in_campo(s, 0))
    assert s.lati[0].mazzo[-1].id == "medico"
    assert "medico" not in [c.id for c in s.lati[0].mano]
    # riparo: più scudo per un turno solo
    s.lati[0].mano = [carta("svelta", 200, 500, 500, dono("mano_riparo", 1000))]
    prima = mio.vita
    B.gioca_turno(s, B.Piano(scarti=(B.Scarto("svelta", mio.uid),)), B.Piano())
    assert mio.vita == prima - (3000 - 1000 - 1000)
    prima = mio.vita
    B.gioca_turno(s, B.Piano(), B.Piano())
    assert B.trova(s, mio.uid) is None or mio.vita == prima - 2000
    # intralcio: il nemico in questo turno ha meno Attacco (colpisce meno e para meno)
    s = campo()
    mio = metti(s, 0, 0, 0, carta("mio", 1000, 1000, 5000))
    suo = metti(s, 1, 0, 0, carta("suo", 3000, 0, 5000))
    s.lati[0].mano = [carta("ombra", 200, 500, 500, dono("mano_blocca", 1500))]
    B.gioca_turno(s, B.Piano(scarti=(B.Scarto("ombra", suo.uid),)), B.Piano())
    assert mio.vita == 5000 - (1500 - 1000)  # senza ne avrebbe persi 2000
    B.gioca_turno(s, B.Piano(), B.Piano())  # dal turno dopo torna a colpire pieno
    assert mio.vita == 4500 - 2000


def test_i_piani_con_uno_scarto_sbagliato_sono_rifiutati() -> None:
    s = campo()
    mio = metti(s, 0, 0, 0, carta("mio", 1000, 1000, 5000))
    suo = metti(s, 1, 0, 0, carta("suo", 3000, 0, 5000))
    medico = carta("medico", 200, 500, 500, dono("mano_cura", 1000))
    medico2 = carta("medico2", 200, 500, 500, dono("mano_cura", 1000))
    ombra = carta("ombra", 200, 500, 500, dono("mano_blocca"))
    grossa = replace(carta("grossa", 2500, 2000, 2500), rango="forte")
    s.lati[0].mano = [medico, medico2, ombra, carta("comune", 500, 500, 500), grossa]

    def no(piano: B.Piano, motivo: str) -> None:
        with pytest.raises(B.MossaNonValida, match=motivo):
            B.valida(s, 0, piano)

    no(B.Piano(scarti=(B.Scarto("medico", suo.uid),)), "serve una tua carta in campo")
    no(B.Piano(scarti=(B.Scarto("ombra", mio.uid),)), "serve un nemico")
    no(B.Piano(scarti=(B.Scarto("comune", mio.uid),)), "non ha un effetto dalla mano")
    no(B.Piano(scarti=(B.Scarto("assente", mio.uid),)), "carta non in mano")
    no(B.Piano(scarti=(B.Scarto("medico", 999),)), "serve una tua carta in campo")
    due = (B.Scarto("medico", mio.uid), B.Scarto("medico2", mio.uid))
    no(B.Piano(scarti=due), "un solo effetto dalla mano per turno")
    # la stessa carta non si schiera e si scarta insieme, e non si cura chi sarà sacrificato
    no(
        B.Piano((B.Schiera("medico", 1, 0),), scarti=(B.Scarto("medico", mio.uid),)),
        "carta non in mano",
    )
    no(
        B.Piano(
            (B.Schiera("grossa", 0, 0, tributi=(mio.uid,)),),
            scarti=(B.Scarto("medico", mio.uid),),
        ),
        "sarà sacrificata",
    )
    B.valida(s, 0, B.Piano(scarti=(B.Scarto("medico", mio.uid),)))
    # con le regole senza effetti non si scarta
    t = partita([], [], B.POSIZIONI_100)
    with pytest.raises(B.MossaNonValida, match="non si scarta dalla mano"):
        B.valida(t, 0, B.Piano(scarti=(B.Scarto("medico", 1),)))


def test_la_cpu_usa_un_effetto_dalla_mano_quando_salva_una_carta() -> None:
    import random

    s = campo()
    # una carta che vale, quasi senza Vita, davanti a un colpo che da sola non regge in nessuna
    # posizione: la salva solo il riparo dalla mano
    mio = metti(s, 0, 0, 0, carta("mio", 500, 0, 2500), guardia=True)
    mio.carta = replace(mio.carta, costo=6)
    metti(s, 1, 0, 0, carta("suo", 2800, 0, 9000))
    mio.vita = 300
    s.lati[0].mano = [carta("svelta", 200, 500, 500, dono("mano_riparo", 3000))]
    s.lati[1].mano = []
    p = AI.piano_pensato(s, 0, random.Random(1))
    assert p.scarti == (B.Scarto("svelta", mio.uid),)
    # del rivale non vede la mano: i piani che gli immagina non hanno scarti
    assert AI.piano_cpu(AI.cio_che_vede(s, 0), 1, random.Random(1)).scarti == ()


def test_api_gli_effetti_si_vedono_e_si_usano() -> None:
    pronti = {m["id"]: m for m in client.get("/api/basi/mazzi?regole=posizioni").json()}
    carte = {c["id"]: c for m in pronti.values() for c in m["carte"]}
    bulma, shika, goku = carte["bulma"], carte["shikamaru-nara"], carte["son-goku"]
    assert (bulma["effetto"], bulma["effetto_mano"]) == ("Ricerca", None)
    assert "peschi una carta" in bulma["testo_effetto"]
    assert (shika["effetto"], shika["effetto_mano"]) == ("Intralcio", "nemico")
    assert "−1000 Attacco in questo turno" in shika["testo_effetto"]
    assert (goku["effetto"], goku["testo_effetto"], goku["effetto_mano"]) == ("", "", None)
    for c in carte.values():
        assert bool(c["effetto"]) == (c["rango"] == "scarsa"), c["id"]
    # con le regole del gioco nessuna carta ha un effetto
    gioco = client.get("/api/basi/mazzi").json()
    assert all(not c["effetto"] for m in gioco for c in m["carte"])
    d = client.post(
        "/api/basi/start", json={"mazzo": "shinobi", "seed": 3, "regole": "posizioni"}
    ).json()
    assert d["stato"]["effetti"] is True
    # uno scarto senza bersaglio valido è rifiutato dal server
    r = client.post(
        f"/api/basi/{d['id']}/turno",
        json={"scarti": [{"carta": d["stato"]["mano"][0]["id"], "bersaglio": 999}]},
    )
    assert r.status_code == 422
    g = client.post("/api/basi/start", json={"mazzo": "shinobi", "seed": 3}).json()
    assert g["stato"]["effetti"] is False
