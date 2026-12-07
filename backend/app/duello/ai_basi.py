"""CPU del Duello a basi (milestone 62). Euristica semplice, pura e deterministica dato l'rng.

Schiera dove blocca più danni o colpisce meglio la base, risparmia energia per una carta grossa,
e dà fino a due ordini alle carte minacciate o che possono eliminare un nemico. `ordini` limita
gli ordini che può usare (serve alle misure: quanto vale ciascun ordine).
"""

import copy
import itertools
import random

from app.duello import basi as B
from app.duello.basi import (
    CORSIE,
    ORDINI,
    ORDINI_PER_TURNO,
    POSTI,
    RISERVA_MAX,
    Istanza,
    Ordine,
    Piano,
    Schiera,
    Stato,
    alleati,
    altro,
    amici,
    bersaglio_naturale,
    carte_in_campo,
    colpo,
    colpo_base,
    di_fronte,
    entrata_energia,
    forma_di,
    motivo_forma,
    nemici,
)
from app.duello.carte import Carta


def _valore_posto(s: Stato, lato: int, carta: Carta, corsia: int, posto: int) -> float:
    nem = altro(lato)
    mia_base, sua_base = s.lati[lato].basi[corsia], s.lati[nem].basi[corsia]
    fronte = s.campo[corsia][nem][posto]
    mio_colpo = colpo_base(carta.potenza)
    if fronte is not None:
        suo = colpo(s, fronte, None)
        v = 0.0 if mia_base.caduta else suo * 1.0  # blocca i colpi diretti alla mia base
        if mio_colpo >= fronte.vita:
            v += fronte.carta.costo * 1.5
        if suo >= carta.potenza:
            v -= carta.costo
        return v
    if sua_base.caduta:
        return 0.1
    if B.BASE_SOLO_CORSIA_VUOTA and any(x is not None for x in s.campo[corsia][nem]):
        vicino = min((x for x in s.campo[corsia][nem] if x is not None), key=lambda x: x.vita)
        return 1.0 + (vicino.carta.costo if mio_colpo >= vicino.vita else 0)
    v = mio_colpo * 1.2
    if sua_base.vita <= mio_colpo * 2:
        v *= 2
    return v


def _schiera(
    s: Stato, lato: int, rng: random.Random, risparmia: bool, riserva: int = 0
) -> list[Schiera]:
    """Le carte da schierare; `riserva` è l'energia tenuta per le trasformazioni."""
    L = s.lati[lato]
    budget = L.energia - riserva
    if risparmia:
        prossima = entrata_energia(s.turno + 1)
        grosse = [c for c in L.mano if budget < c.costo <= prossima + RISERVA_MAX]
        if grosse and rng.random() < 0.6:
            meta = max(c.costo for c in grosse)
            budget -= min(RISERVA_MAX, max(0, meta - prossima))
    liberi = {(c, p) for c in range(CORSIE) for p in range(POSTI) if s.campo[c][lato][p] is None}
    scelte: list[Schiera] = []
    for carta in sorted(L.mano, key=lambda c: (-c.costo, c.id)):
        if carta.costo > budget or not liberi:
            continue
        val, c, p = max(
            (_valore_posto(s, lato, carta, c, p) + rng.random() * 0.5, c, p)
            for c, p in sorted(liberi)
        )
        if val <= 0.2 and len(liberi) < 3:
            continue
        scelte.append(Schiera(carta.id, c, p))
        liberi.discard((c, p))
        budget -= carta.costo
    return scelte


def _in_arrivo(s: Stato, i: Istanza) -> int:
    """Colpi che la carta riceverà dai nemici che la prendono come bersaglio naturale."""
    return sum(colpo(s, e, i) for e in nemici(s, i) if bersaglio_naturale(s, e) is i)


def _forme(s: Stato, lato: int) -> list[Ordine]:
    """Gli ordini di trasformazione (o annuncio) possibili, se l'energia basta."""
    out = []
    for i in carte_in_campo(s, lato):
        if (f := forma_di(s, i)) is None or f.supplemento > s.lati[lato].energia:
            continue
        tipo = "annuncia" if f.annuncio else "trasforma"
        if motivo_forma(s, i, tipo) is None:
            out.append(Ordine(tipo, i.uid))
    return out


def supplemento(s: Stato, ordini: list[Ordine] | tuple[Ordine, ...]) -> int:
    return sum(
        f.supplemento
        for o in ordini
        if o.tipo in B.ORDINI_FORMA and (i := B.trova(s, o.uid)) and (f := forma_di(s, i))
    )


def _ordini(s: Stato, lato: int, rng: random.Random, consentiti: tuple[str, ...]) -> list[Ordine]:
    cand: list[tuple[float, Ordine]] = []
    mie = carte_in_campo(s, lato)
    occupati = {(i.corsia, i.posto) for i in mie}
    for o in _forme(s, lato):
        i = B.trova(s, o.uid)
        f = forma_di(s, i) if i else None
        if i is not None and f is not None and _in_arrivo(s, i) < i.vita + f.aumento:
            cand.append((f.aumento * 2.0 + 2, o))  # trasformarsi conviene se sopravvive
    for i in mie:
        arriva = _in_arrivo(s, i)
        minacciata = arriva >= i.vita
        if minacciata:
            if i.carta.costo >= 4:
                cand.append((i.carta.costo * 1.0, Ordine("ritirata", i.uid)))
            if i.schivato_al != s.turno - 1:
                cand.append((i.carta.costo * 1.2, Ordine("schiva", i.uid)))
            if al := alleati(s, i):
                dest = max(al, key=lambda a: (amici(s, i.carta, a.carta), a.vita, a.uid))
                dono = i.vita if amici(s, i.carta, dest.carta) else i.vita // 2
                cand.append((dono * 0.6, Ordine("passa", i.uid, dest.uid)))
            for d in alleati(s, i):
                if _in_arrivo(s, d) < d.vita and d.vita > arriva:
                    cand.append((i.carta.costo * 1.0, Ordine("difendi", d.uid, i.uid)))
        fronte = di_fronte(s, i)
        for e in nemici(s, i):
            if e is not fronte and colpo(s, i, e) >= e.vita:
                cand.append((e.carta.costo * 1.3, Ordine("attacca", i.uid, e.uid)))
        if s.lati[altro(lato)].basi[i.corsia].caduta and not nemici(s, i):
            for c in (i.corsia - 1, i.corsia + 1):
                if 0 <= c < CORSIE and not s.lati[altro(lato)].basi[c].caduta:
                    for p in range(POSTI):
                        if (c, p) not in occupati:
                            cand.append((3.0, Ordine("sposta", i.uid, corsia=c, posto=p)))
                            break
    scelti: list[Ordine] = []
    usate: set[int] = set()
    for _, o in sorted(cand, key=lambda x: -x[0] * rng.uniform(0.7, 1.3)):
        if o.tipo not in consentiti or o.uid in usate:
            continue
        if o.tipo in B.ORDINI_FORMA and supplemento(s, [*scelti, o]) > s.lati[lato].energia:
            continue
        if o.tipo == "difendi" and o.bersaglio in usate:
            continue
        if o.tipo == "sposta" and (o.corsia, o.posto) in occupati:
            continue
        scelti.append(o)
        usate.add(o.uid)
        if o.tipo == "sposta" and o.corsia is not None and o.posto is not None:
            occupati.add((o.corsia, o.posto))
        if len(scelti) == ORDINI_PER_TURNO:
            break
    return scelti


def piano_cpu(
    s: Stato,
    lato: int,
    rng: random.Random,
    ordini: tuple[str, ...] = ORDINI,
    risparmia: bool = True,
) -> Piano:
    o = _ordini(s, lato, rng, ordini)
    # i posti lasciati da chi si sposta, esce o si ritira non si riusano nello stesso turno:
    # la CPU schiera solo nei posti liberi all'inizio del turno, meno quelli presi da «sposta»
    sch = _schiera(s, lato, rng, risparmia, supplemento(s, o))
    presi = {(x.corsia, x.posto) for x in o if x.tipo == "sposta"}
    return Piano(tuple(x for x in sch if (x.corsia, x.posto) not in presi), tuple(o))


# ---------------------------------------------------------------- CPU che prova le alternative


def valuta(s: Stato, lato: int) -> float:
    """Quanto è messo bene `lato`: basi, carte in campo e carte in mano."""
    nem = altro(lato)
    v = 0.0
    for c in range(CORSIE):
        mia, sua = s.lati[lato].basi[c], s.lati[nem].basi[c]
        v += max(mia.vita, 0) - max(sua.vita, 0)
        v += 30 * (sua.caduta - mia.caduta)
    for i in carte_in_campo(s):
        segno = 1 if i.lato == lato else -1
        v += segno * (i.vita * 0.8 + i.carta.costo * 0.5)
        if i.annuncio is not None and i.base is None and (f := s.forme[i.lato].get(i.carta.id)):
            v += segno * (f.aumento * 0.8 + f.supplemento * 0.5)  # la forma che arriva
    v += 1.5 * (len(s.lati[lato].mano) - len(s.lati[nem].mano))
    if s.finita:
        v += 0 if s.vincitore is None else (500 if s.vincitore == lato else -500)
    return v


def _candidati(s: Stato, lato: int) -> list[Ordine]:
    out: list[Ordine] = []
    mie = carte_in_campo(s, lato)
    occupati = {(i.corsia, i.posto) for i in mie}
    out += _forme(s, lato)
    for i in mie:
        if i.schivato_al != s.turno - 1:
            out.append(Ordine("schiva", i.uid))
        out.append(Ordine("ritirata", i.uid))
        out += [Ordine("attacca", i.uid, e.uid) for e in nemici(s, i)]
        for a in alleati(s, i):
            out += [Ordine("difendi", i.uid, a.uid), Ordine("passa", i.uid, a.uid)]
        for c in (i.corsia - 1, i.corsia + 1):
            if 0 <= c < CORSIE:
                p = next((p for p in range(POSTI) if (c, p) not in occupati), None)
                if p is not None:
                    out.append(Ordine("sposta", i.uid, corsia=c, posto=p))
    return out


def _prova(s: Stato, lato: int, mio: Piano, suoi: list[Piano]) -> float:
    tot = 0.0
    for suo in suoi:
        t = copy.deepcopy(s)
        try:
            B.gioca_turno(t, *((mio, suo) if lato == 0 else (suo, mio)))
        except B.MossaNonValida:
            return -1e9
        tot += valuta(t, lato)
    return tot / len(suoi)


def piano_pensato(
    s: Stato,
    lato: int,
    rng: random.Random,
    ordini: tuple[str, ...] = ORDINI,
    risparmia: bool = True,
) -> Piano:
    """Schieramento euristico, poi gli ordini scelti simulando il turno contro due ipotesi
    sul rivale (solo schieramento; schieramento e ordini euristici)."""
    base = piano_cpu(s, lato, rng, (), risparmia)
    nem = altro(lato)
    r2 = random.Random(rng.random())
    suoi = [piano_cpu(s, nem, r2, ()), piano_cpu(s, nem, r2)]
    cand = [o for o in _candidati(s, lato) if o.tipo in ordini]
    presi = {(x.corsia, x.posto) for x in base.schiera}

    def piano(os: tuple[Ordine, ...]) -> Piano:
        sp = {(o.corsia, o.posto) for o in os if o.tipo == "sposta"}
        return Piano(tuple(x for x in base.schiera if (x.corsia, x.posto) not in sp), os)

    cand = [o for o in cand if o.tipo != "sposta" or (o.corsia, o.posto) not in presi]
    migliore, valore = piano(()), _prova(s, lato, piano(()), suoi)
    singoli = sorted(((_prova(s, lato, piano((o,)), suoi), o) for o in cand),
                     key=lambda x: -x[0])  # fmt: skip
    if singoli and singoli[0][0] > valore:
        valore, migliore = singoli[0][0], piano((singoli[0][1],))
    primi = [o for _, o in singoli[:4]]
    for a, b in itertools.combinations(primi, 2):
        if a.uid != b.uid:
            v = _prova(s, lato, piano((a, b)), suoi)
            if v > valore:
                valore, migliore = v, piano((a, b))
    # trasformarsi: si tiene l'energia del supplemento e si schiera con il resto
    for fo in (o for o in _forme(s, lato) if o.tipo in ordini):
        sch = tuple(_schiera(s, lato, random.Random(rng.random()), risparmia, supplemento(s, [fo])))
        altri = [o for _, o in singoli[:3] if o.uid != fo.uid and o.tipo not in B.ORDINI_FORMA]
        for os in [(fo,), *((fo, o) for o in altri)]:
            sp = {(o.corsia, o.posto) for o in os if o.tipo == "sposta"}
            p = Piano(tuple(x for x in sch if (x.corsia, x.posto) not in sp), os)
            v = _prova(s, lato, p, suoi)
            if v > valore:
                valore, migliore = v, p
    return migliore
