"""Milestone 93, regole nuove: le trappole coperte."""

import pytest

from app.duello import basi2 as B

N = B.NUOVE
FERMO = B.Piano()
VERI = ("goten", "trunks", "son-goku", "vegeta", "crilin", "yamcha")


def partita(poteri: list[str] | None = None, regole: B.Regole = N) -> B.Stato:
    """Due mazzi uguali con sei carte vere dei Saiyan in mano, energia piena, piste senza regole."""
    mazzi = []
    for _ in (0, 1):
        note = [B.Carta2(i, i, "lottatore", 4, 4, 1, 9) for i in VERI]
        resto = [B.Carta2(f"r{k}", f"r{k}", "lottatore", 4, 4, 1, 9)
                 for k in range(B.MAZZO - len(note))]  # fmt: skip
        mazzi.append([*note, *resto])
    s = B.nuovo(3, *mazzi, poteri=poteri or ["-"] * 3, regole=regole)
    for lato in (0, 1):
        L = s.lati[lato]
        tutte = [*L.mano, *L.mazzo]
        L.mano = [c for c in tutte if c.id in VERI]
        L.mazzo = [c for c in tutte if c.id not in VERI]
    ricarica(s)
    return s


def ricarica(s: B.Stato) -> None:
    for L in s.lati:
        L.energia = 30


def turno(s: B.Stato, p0: B.Piano = FERMO, p1: B.Piano = FERMO) -> list[dict]:
    ev = B.gioca_turno(s, p0, p1)
    ricarica(s)
    return ev


def schiera(*x: tuple[str, int, int]) -> B.Piano:
    return B.Piano(tuple(B.Schiera(*y) for y in x))


def in_campo(s: B.Stato, cid: str, lato: int = 0) -> B.Istanza:
    return next(i for i in B.carte_in_campo(s, lato) if i.carta.id == cid)


def tutte_le_carte(s: B.Stato, lato: int) -> list[str]:
    L = s.lati[lato]
    campo = [B.originale(i).id for i in B.carte_in_campo(s, lato)]
    return sorted([*(c.id for c in L.mano), *(c.id for c in L.mazzo), *campo])


# ---------------------------------------------------------------- trappole


def test_con_le_regole_classiche_niente_trappole_e_la_fusione_non_esiste() -> None:
    s = partita(regole=B.CLASSICHE)
    turno(s, schiera(("goten", 0, 0), ("trunks", 0, 1)))
    goten, trunks = in_campo(s, "goten"), in_campo(s, "trunks")
    # la fusione è stata tolta (l'utente l'11 dicembre): l'ordine non esiste più, in nessuna regola
    for t in (s, partita()):
        with pytest.raises(B.MossaNonValida, match="ordine sconosciuto"):
            B.valida(t, 0, B.Piano(ordini=(B.Ordine("fondi", goten.uid, trunks.uid),)))
    with pytest.raises(B.MossaNonValida, match="non ci sono trappole"):
        B.valida(s, 0, B.Piano(trappole=(B.Trappola("finta", 0),)))


def test_una_trappola_si_paga_si_mette_una_volta_e_una_per_pista() -> None:
    s = partita()
    s.lati[0].energia = 2
    with pytest.raises(B.MossaNonValida, match="energia"):
        B.valida(s, 0, B.Piano(trappole=(B.Trappola("imboscata", 0), B.Trappola("muro", 1))))
    due = (B.Trappola("imboscata", 0), B.Trappola("finta", 0))
    with pytest.raises(B.MossaNonValida, match="già una trappola"):
        B.valida(s, 0, B.Piano(trappole=due))
    ev = B.gioca_turno(s, B.Piano(trappole=(B.Trappola("imboscata", 0),)), FERMO)
    assert {"t": "trappola", "lato": 0, "corsia": 0, "tipo": "imboscata"} in ev
    assert s.trappole[0][0] == ("imboscata", 1) and s.trappole_usate[0] == {"imboscata"}
    assert s.lati[0].energia == B.entrata_energia(2, N)  # spese le 2 del primo turno
    ricarica(s)
    with pytest.raises(B.MossaNonValida, match="una volta a partita"):
        B.valida(s, 0, B.Piano(trappole=(B.Trappola("imboscata", 1),)))
    with pytest.raises(B.MossaNonValida, match="già una trappola"):
        B.valida(s, 0, B.Piano(trappole=(B.Trappola("muro", 0),)))
    with pytest.raises(B.MossaNonValida, match="non valida"):
        B.valida(s, 0, B.Piano(trappole=(B.Trappola("bomba", 1),)))


def test_l_imboscata_colpisce_il_primo_nemico_che_entra_dal_turno_dopo() -> None:
    s = partita()
    # messa e pestata nello stesso turno: non scatta
    ev = turno(s, B.Piano(trappole=(B.Trappola("imboscata", 0),)), schiera(("crilin", 0, 0)))
    assert not any(e["t"] == "scatta" for e in ev)
    crilin = in_campo(s, "crilin", 1)
    assert crilin.vita == crilin.vita_max
    # dal turno dopo: chi entra (schierato o spostato) perde 3 Vita, e la trappola è consumata
    ev = turno(s, FERMO, schiera(("yamcha", 0, 1), ("goten", 0, 2)))
    yamcha, goten = in_campo(s, "yamcha", 1), in_campo(s, "goten", 1)
    assert {"t": "scatta", "lato": 0, "corsia": 0, "tipo": "imboscata", "uid": yamcha.uid} in ev
    assert yamcha.vita == yamcha.vita_max - 3 and goten.vita == goten.vita_max
    assert s.trappole[0][0] is None
    # vale anche per chi si sposta nella pista
    t = partita()
    turno(t, B.Piano(trappole=(B.Trappola("imboscata", 1),)), schiera(("trunks", 0, 0)))
    trunks = in_campo(t, "trunks", 1)
    ev = turno(t, FERMO, B.Piano(ordini=(B.Ordine("sposta", trunks.uid, corsia=1, posto=0),)))
    assert any(e["t"] == "scatta" and e["uid"] == trunks.uid for e in ev)
    assert trunks.vita == trunks.vita_max - 3


def test_la_sostituzione_salva_la_prima_carta_che_cadrebbe() -> None:
    s = partita()
    turno(s, B.Piano(schiera(("crilin", 0, 0)).schiera, (), (B.Trappola("sostituzione", 0),)),
          schiera(("vegeta", 0, 0)))  # fmt: skip
    crilin = in_campo(s, "crilin")
    crilin.vita = 2
    ev = turno(s)
    assert {"t": "scatta", "lato": 0, "corsia": 0, "tipo": "sostituzione", "uid": crilin.uid} in ev
    assert crilin.vita == 1 and B.in_campo(s, crilin)
    assert not any(e["t"] == "sfonda" for e in ev)  # non è caduta: niente avanzo alla base
    turno(s)
    assert not B.in_campo(s, crilin)  # la seconda volta cade


def test_il_muro_annulla_il_primo_colpo_alla_base() -> None:
    s = partita()
    turno(s, B.Piano(trappole=(B.Trappola("muro", 2),)), schiera(("vegeta", 2, 0)))
    assert s.lati[0].basi[2].vita < B.VITA_BASE  # nel turno in cui è messo non protegge
    vita = s.lati[0].basi[2].vita
    ev = turno(s)
    assert {"t": "scatta", "lato": 0, "corsia": 2, "tipo": "muro", "uid": None} in ev
    assert s.lati[0].basi[2].vita == vita and not any(e["t"] == "base" for e in ev)
    turno(s)
    assert s.lati[0].basi[2].vita < vita  # una volta sola


def test_la_finta_non_scatta_mai_e_la_cpu_non_vede_le_trappole_del_rivale() -> None:
    s = partita()
    turno(s, B.Piano(trappole=(B.Trappola("finta", 0), B.Trappola("muro", 1))))
    assert s.lati[0].energia == 30
    ev = turno(s, FERMO, schiera(("crilin", 0, 0), ("goten", 1, 0)))
    assert [e["tipo"] for e in ev if e["t"] == "scatta"] == ["muro"]
    assert s.trappole[0][0] == ("finta", 1)
    # la copia per il rivale non contiene le mie trappole; la mia sì; l'originale non cambia
    visto = B.senza_trappole_rivali(s, 1)
    assert visto.trappole[0] == [None] * 3 and s.trappole[0][0] is not None
    assert B.senza_trappole_rivali(s, 0).trappole[0] == s.trappole[0]


# ---------------------------------------------------------------- CPU e server


def _saiyan() -> B.Stato:
    from app.basi_api import carte_di, forme_forti
    from app.duello.mazzi_basi import MAZZI_PRONTI_BASI

    m = carte_di(MAZZI_PRONTI_BASI["saiyan"][1])
    return B.nuovo(8, m, m, forme=[forme_forti(m), forme_forti(m)], regole=N)


def test_la_cpu_piazza_trappole_non_sbircia_e_finisce_le_partite() -> None:
    import random

    from app.duello import ai_basi2 as AI

    trappole = 0
    for seme in range(6):
        s = _saiyan()
        r = random.Random(seme)
        while not s.finita:
            piani = [AI.piano_pensato(s, 0, r), AI.piano_cpu(s, 1, r)]
            trappole += sum(len(p.trappole) for p in piani)
            B.gioca_turno(s, *piani)
        assert s.turno <= 9
        for lato in (0, 1):  # nessuna carta persa o doppia
            assert len(tutte_le_carte(s, lato)) == B.MAZZO
    assert trappole > 0
    s = partita()
    turno(s, schiera(("goten", 0, 0), ("trunks", 0, 1)))
    assert all(o.tipo != "fondi" for o in AI.candidati(s, 0))
    # non sbircia: con o senza trappole del rivale in campo sceglie lo stesso piano
    t = B.clona(s)
    t.trappole[1] = [("imboscata", 1), ("muro", 1), ("sostituzione", 1)]
    assert AI.piano_pensato(s, 0, random.Random(5)) == AI.piano_pensato(t, 0, random.Random(5))


def test_il_server_nasconde_al_rivale_quale_trappola_e() -> None:
    from app.basi_api import PianoIn, TrappolaIn, eventi_basi, piano_da, vista_basi
    from app.duello import registro_basi as REG

    s = partita()
    piano = piano_da(PianoIn(trappole=[TrappolaIn(tipo="imboscata", corsia=1)]))
    assert REG.piano_da_dict(REG.piano_a_dict(piano)) == piano
    entrano = schiera(("goten", 0, 0), ("trunks", 0, 1)).schiera
    ev = B.gioca_turno(s, B.Piano(entrano, (), piano.trappole), FERMO)
    ricarica(s)
    mio, suo = vista_basi(s, 0), vista_basi(s, 1)
    assert mio.corsie[1].trappola_mia == "imboscata" and not mio.corsie[1].trappola_sua
    assert suo.corsie[1].trappola_mia is None and suo.corsie[1].trappola_sua
    assert "imboscata" not in "".join(c.model_dump_json() for c in suo.corsie)
    assert [t.tipo for t in mio.trappole if t.usata] == ["imboscata"] and len(mio.trappole) == 4
    visti = [e for e in eventi_basi(ev, 1) if e["t"] == "trappola"]
    assert visti == [{"t": "trappola", "lato": 1, "corsia": 1}]
    assert eventi_basi(ev, 0)[1]["tipo"] == "imboscata"
    # nessuna traccia di fusione nella vista: Goten e Trunks restano due carte
    assert "fusione" not in mio.model_dump_json() and "fusa" not in mio.model_dump_json()
