"""CPU del Duello a basi 2 (prototipo milestone 70). Pura e deterministica dato l'rng.

`piano_cpu`: schieramento euristico e ordini semplici. `piano_pensato`: prova gli ordini possibili
simulando il turno contro due ipotesi sul rivale e tiene il piano che lascia la partita migliore.

Milestone 89: la CPU è onesta (per indovinare le mosse del rivale guarda solo ciò che vedrebbe un
giocatore: non la sua mano né le forme che non ha ancora usato), dà valore all'energia che le
resta e, fra carte dello stesso costo, schiera quella che rende di più invece della prima in
ordine alfabetico.
"""

import itertools
import random
from dataclasses import replace

from app.duello import basi2 as B
from app.duello.basi2 import (
    CORSIE,
    POSTI,
    SU_ALLEATO,
    SU_NEMICO,
    SU_NEMICO_OVUNQUE,
    Carta2,
    Istanza,
    Ordine,
    Piano,
    Schiera,
    Stato,
    Trappola,
    alleati,
    altro,
    attacco,
    bersaglio_naturale,
    carte_in_campo,
    danno_colpo,
    entrata_energia,
    forma_di,
    motivo_forma,
    nemici,
)
from app.duello.ranghi_basi import EFFETTI_DALLA_MANO

PESO_ENERGIA = 3.0  # quanto vale, nella valutazione, un punto di energia rimasto
PESO_RISERVA = 0.5  # lo stesso quando l'energia non spesa resta solo in piccola parte
PESO_TORNEO = 1.5  # piste nuove: quanto vale, schierando, l'energia in più del Torneo
PESO_CAMPIONE = 3  # col Risveglio: di quanti costi il campione passa avanti quando si schiera
GIRI_ORDINI = 3  # ordini liberi: quanti ne aggiunge, uno alla volta, oltre ai primi due


def _danno_stima(att: int, dif: int, perfora: bool) -> int:
    return att if perfora else max(1, att - dif)


def _valore_difesa(s: Stato, lato: int, c: Carta2, corsia: int, posto: int) -> float:
    """Posizioni: quanto vale far entrare `c` in difesa in quel posto. Non colpisce: vale ciò che
    ferma (i colpi che andrebbero alla base o a un compagno), meno il rischio di cadere."""
    nem = altro(lato)
    sue = [e for e in s.campo[corsia][nem] if e is not None and not e.guardia]
    if not sue:
        return 0.0
    fronte = s.campo[corsia][nem][posto]
    mie = [x for x in s.campo[corsia][lato] if x is not None]
    # chi la colpirebbe: chi le sta di fronte, o tutti se la pista è vuota dal mio lato
    su_di_lei = [e for e in sue if e is fronte or not mie]
    if not su_di_lei:
        return 0.2
    arrivo = sum(attacco(s, e) for e in su_di_lei)
    passa = max(0, arrivo - c.dif)
    v = 0.0 if s.lati[lato].basi[corsia].caduta else min(arrivo, c.dif) * 1.0
    return v + 0.5 - (c.costo if passa >= c.pv else passa * 0.3)


def _valore_posto(s: Stato, lato: int, c: Carta2, corsia: int, posto: int) -> float:
    """Quanto vale schierare `c` in quel posto. Con le piste nuove conta la carta com'è lì: col
    ruolo favorito, la Luna rossa e la Vita della Palestra; e l'energia del Torneo. Con le
    posizioni: nella posizione migliore fra attacco e difesa."""
    if s.regole.posizioni:
        return max(_valore_attacco(s, lato, c, corsia, posto),
                   _valore_difesa(s, lato, c, corsia, posto))  # fmt: skip
    return _valore_attacco(s, lato, c, corsia, posto)


def _valore_attacco(s: Stato, lato: int, c: Carta2, corsia: int, posto: int) -> float:
    if not s.regole.piste:
        return _valore_base(s, lato, c, corsia, posto)
    p = s.poteri[corsia]
    li = replace(
        c,
        att=c.att + B.bonus_pista(s, c, lato, corsia),
        pv=c.pv + (B.PALESTRA if p == "palestra" else 0),
    )
    torneo = PESO_TORNEO if p == "torneo" and corsia not in s.torneo[lato] else 0.0
    return _valore_base(s, lato, li, corsia, posto) + torneo


def _valore_base(s: Stato, lato: int, c: Carta2, corsia: int, posto: int) -> float:
    nem = altro(lato)
    mia_base, sua_base = s.lati[lato].basi[corsia], s.lati[nem].basi[corsia]
    fronte = s.campo[corsia][nem][posto]
    perf = c.passiva.tipo == "perfora"
    if fronte is not None and s.regole.posizioni:
        # con le posizioni conta lo scudo: il suo, e il mio Attacco se entro in attacco
        mio = c.att if perf else max(0, c.att - B.scudo(s, fronte))
        suo = 0 if fronte.guardia else max(0, attacco(s, fronte) - c.att)
        v = 0.0 if mia_base.caduta or fronte.guardia else attacco(s, fronte) * 1.0
        v += fronte.carta.costo * 1.5 if mio >= fronte.vita else mio * 0.4
        if s.regole.rimbalzo and fronte.guardia and not perf:
            suo = max(0, B.scudo(s, fronte) - c.att)  # contro un muro il colpo le torna addosso
            v -= suo * 0.6
        return v - (c.costo if suo >= c.pv else 0)
    if fronte is not None:
        mio = _danno_stima(c.att, B.difesa(s, fronte), perf)
        suo = _danno_stima(attacco(s, fronte), c.dif, fronte.carta.passiva.tipo == "perfora")
        v = 0.0 if mia_base.caduta else attacco(s, fronte) * 1.0
        if mio >= fronte.vita:
            v += fronte.carta.costo * 1.5
        else:
            v += mio * 0.4
        if suo >= c.pv:
            v -= c.costo
        return v
    nemi = [x for x in s.campo[corsia][nem] if x is not None]
    if nemi:
        vicino = min(nemi, key=lambda x: abs(x.posto - posto))
        if s.regole.posizioni:  # chi è già colpito da un altro ha lo scudo consumato
            mio = c.att if perf else max(1, c.att - B.scudo(s, vicino) // 2)
        else:
            mio = _danno_stima(c.att, B.difesa(s, vicino), perf)
        return 1.0 + (vicino.carta.costo if mio >= vicino.vita else mio * 0.3)
    if sua_base.caduta:
        return 0.1
    v = c.att * 1.2
    if sua_base.vita <= c.att * 2:
        v *= 2
    return v


def _div(x: int, k: int) -> int:
    return x / k  # type: ignore[return-value]


def in_punti(s: Stato) -> Stato:
    """Scala larga: una copia della partita coi numeri riportati ai punti delle regole del gioco
    (anche con la virgola). Le stime a occhio della CPU sono tarate su quei punti; le prove vere
    dei piani restano sulla partita vera."""
    k = s.regole.scala
    if k == 1:
        return s
    fatte: dict[int, Carta2] = {}

    def carta(c: Carta2) -> Carta2:
        n = fatte.get(id(c))
        if n is None:
            a, p = c.attiva, c.passiva
            mossa = replace(
                a, n=_div(a.n, k) if a.tipo in B.MOSSE_A_NUMERO else a.n, k=_div(a.k, k)
            )
            passiva = replace(p, n=_div(p.n, k)) if p.tipo in B.PASSIVE_A_NUMERO else p
            n = replace(c, att=_div(c.att, k), dif=_div(c.dif, k), pv=_div(c.pv, k),
                        attiva=mossa, passiva=passiva,
                        dono=replace(c.dono, n=_div(c.dono.n, k)))  # fmt: skip
            fatte[id(c)] = n
        return n

    t = B.clona(s)
    t.regole = replace(s.regole, scala=1)
    for i in carte_in_campo(t):
        i.carta = carta(i.carta)
        i.base = carta(i.base) if i.base is not None else None
        i.vita, i.vita_max = _div(i.vita, k), _div(i.vita_max, k)
        i.att_extra, i.dif_extra = _div(i.att_extra, k), _div(i.dif_extra, k)
        i.scudo_perso = _div(i.scudo_perso, k)
        i.att_bonus = _div(i.att_bonus, k)
    for L in t.lati:
        L.mano = [carta(c) for c in L.mano]
        L.mazzo = [carta(c) for c in L.mazzo]
        for b in L.basi:
            b.vita, b.massimo = _div(b.vita, k), _div(b.massimo, k)
    t.forme = [{x: replace(f, carta=carta(f.carta)) for x, f in fs.items()} for fs in s.forme]
    return t


def _peso_campo(i: Istanza) -> float:
    """Quanto vale tenere in campo questa carta (per scegliere chi sacrificare)."""
    return i.carta.costo * 2 + i.vita * 0.7 + i.carta.att * 0.4


def schiere_a_tributi(s: Stato, lato: int, fermi: frozenset[int] = frozenset()) -> list[Schiera]:
    """Regola «tributi»: per ogni carta in mano che si può schierare, la mossa migliore a occhio
    (i tributi sono le proprie carte che valgono meno, il posto è il migliore fra quelli liberi
    e quelli lasciati dai tributi). `fermi`: carte che hanno già un ordine, non si sacrificano."""
    L = s.lati[lato]
    mie = sorted(
        (i for i in carte_in_campo(s, lato) if i.uid not in fermi), key=lambda i: _peso_campo(i)
    )
    liberi = {(c, p) for c in range(CORSIE) for p in range(POSTI) if s.campo[c][lato][p] is None}
    out = []
    for carta in sorted({c.id: c for c in L.mano}.values(), key=lambda c: c.id):
        n = B.tributi_di(carta)
        if n > len(mie):
            continue
        tributi = mie[:n]
        if tributi and tributi[-1].carta.costo >= carta.costo:
            continue  # non si sacrifica una carta che vale quanto quella che entra
        posti = liberi | {(t.corsia, t.posto) for t in tributi}
        if not posti:
            continue
        _, c, p = max((_valore_posto(s, lato, carta, c, p), c, p) for c, p in sorted(posti))
        out.append(Schiera(carta.id, c, p, tributi=tuple(t.uid for t in tributi)))
    return out


def schiera(s: Stato, lato: int, rng: random.Random, riserva: int = 0) -> list[Schiera]:
    L = s.lati[lato]
    if s.regole.tributi:  # una carta sola: la più cara che si può, campione davanti
        mosse = schiere_a_tributi(s, lato)
        costo = {c.id: c.costo + (PESO_CAMPIONE if c.id in s.forme[lato] else 0) for c in L.mano}
        return sorted(mosse, key=lambda x: (-costo[x.carta], x.carta))[:1]
    budget = L.energia - riserva
    prossima = entrata_energia(s.turno + 1, s.regole)
    grosse = [c for c in L.mano if budget < c.costo <= budget + prossima]
    # risparmia quanto basta per la grossa al prossimo turno; con la riserva piccola (energia a
    # crescendo) non conviene: i big arrivano da soli
    if s.regole.riserva is None and grosse and rng.random() < 0.5:
        budget -= max(0, max(c.costo for c in grosse) - prossima)
    liberi = {(c, p) for c in range(CORSIE) for p in range(POSTI) if s.campo[c][lato][p] is None}
    out: list[Schiera] = []

    # prima le carte care; a pari costo quella che ha il posto migliore (con un po' di caso, così
    # non escono sempre le stesse), non la prima in ordine alfabetico
    def resa(carta: Carta2) -> float:
        if not liberi:
            return 0.0
        return max(_valore_posto(s, lato, carta, c, p) for c, p in liberi) + rng.random() * 2

    # col Risveglio il campione vale più del suo costo: prima entra, prima si risveglia. Senza
    # questo i campioni che costano poco restavano in mano, scavalcati dalle carte care
    def peso(carta: Carta2) -> int:
        return carta.costo + (
            PESO_CAMPIONE if s.regole.risveglio and carta.id in s.forme[lato] else 0
        )

    rese = {c.id: resa(c) for c in sorted(L.mano, key=lambda c: c.id)}
    for carta in sorted(L.mano, key=lambda c: (-peso(c), -rese[c.id], c.id)):
        if carta.costo > budget or not liberi:
            continue
        val, c, p = max(
            (_valore_posto(s, lato, carta, c, p) + rng.random() * 0.5, c, p)
            for c, p in sorted(liberi)
        )
        if val <= 0.2 and len(liberi) < 3:
            continue
        out.append(Schiera(carta.id, c, p))
        liberi.discard((c, p))
        budget -= carta.costo
    return out


def _in_arrivo(s: Stato, i: Istanza) -> int:
    su_di_me = [e for e in nemici(s, i) if bersaglio_naturale(s, e) is i]
    if s.regole.posizioni:  # i colpi si sommano, lo scudo si toglie una volta sola
        return max(0, sum(attacco(s, e) for e in su_di_me if not e.guardia) - B.scudo(s, i))
    return sum(danno_colpo(s, e, i) for e in su_di_me)


def candidati(s: Stato, lato: int) -> list[Ordine]:
    out: list[Ordine] = []
    mie = carte_in_campo(s, lato)
    occupati = {(i.corsia, i.posto) for i in mie}
    tutti_nem = carte_in_campo(s, altro(lato))
    en = s.lati[lato].energia
    for i in mie:
        if forma_di(s, i) and motivo_forma(s, i) is None and forma_di(s, i).supplemento <= en:  # type: ignore[union-attr]
            out.append(Ordine("trasforma", i.uid))
        a = i.carta.attiva
        if a.tipo != "-" and a.costo <= en and not (s.regole.mossa_una and i.mossa_usata):
            if a.tipo in SU_NEMICO:
                out += [Ordine("abilita", i.uid, e.uid) for e in nemici(s, i)]
            elif a.tipo in SU_NEMICO_OVUNQUE:
                scelti = sorted(tutti_nem, key=lambda e: (e.vita > a.n, -e.carta.costo))[:3]
                out += [Ordine("abilita", i.uid, e.uid) for e in scelti]
            elif a.tipo in SU_ALLEATO:
                out += [Ordine("abilita", i.uid, x.uid) for x in [i, *alleati(s, i)]]
            elif a.tipo == "balzo":
                for c in range(CORSIE):
                    if c == i.corsia:
                        continue
                    p = next((p for p in range(POSTI) if (c, p) not in occupati), None)
                    if p is not None:
                        out.append(Ordine("abilita", i.uid, corsia=c, posto=p))
            else:
                out.append(Ordine("abilita", i.uid))
        fronte = B.di_fronte(s, i)
        if s.regole.posizioni:  # il cambio di posizione: in difesa, o di nuovo in attacco
            out.append(Ordine("attacca" if i.guardia else "difendi", i.uid))
        out += [
            Ordine("attacca", i.uid, e.uid)
            for e in nemici(s, i)
            if e is not fronte or (i.guardia and len(nemici(s, i)) > 1)
        ]
        out += [Ordine("difendi", i.uid, x.uid) for x in alleati(s, i)]
        out.append(Ordine("ritirata", i.uid))
        for c in (i.corsia - 1, i.corsia + 1):
            if 0 <= c < CORSIE:
                p = next((p for p in range(POSTI) if (c, p) not in occupati), None)
                if p is not None:
                    out.append(Ordine("sposta", i.uid, corsia=c, posto=p))
    return out


def _semplici(s: Stato, lato: int, rng: random.Random) -> list[Ordine]:
    """Ordini euristici: abilità che eliminano o colpiscono più nemici, trasformazioni, cure."""
    cand: list[tuple[float, Ordine]] = []
    for o in candidati(s, lato):
        i = B.trova(s, o.uid)
        assert i is not None
        b = B.trova(s, o.bersaglio)
        a = i.carta.attiva
        v = 0.0
        if o.tipo == "trasforma":
            v = 6.0
        elif o.tipo == "abilita":
            if a.tipo in ("colpo", "cecchino", "stordisci", "assorbi", "sacrificio") and b:
                v = (b.carta.costo * 2 if a.n >= b.vita else a.n * 0.6) - a.costo
                if a.tipo == "sacrificio":
                    v -= i.carta.costo * 1.5
            elif a.tipo == "esegui" and b:
                v = b.carta.costo * 2 - a.costo if b.vita <= a.n else -9
            elif a.tipo == "raffica":
                v = sum(min(a.n, e.vita) for e in nemici(s, i)) * 0.8 - a.costo
            elif a.tipo in ("cura", "ripristina") and b:
                v = min(a.n or b.vita_max, b.vita_max - b.vita) * 0.6 - a.costo
            elif a.tipo == "cura_tutti":
                v = sum(min(a.n, x.vita_max - x.vita) for x in carte_in_campo(s, lato)) * 0.6
                v -= a.costo
            elif a.tipo in ("calma", "contrattacco", "provoca", "scudo", "schiva"):
                v = (3.0 if _in_arrivo(s, i) >= i.vita * 0.5 else -1) - a.costo * 0.5
            elif a.tipo in ("carica",):
                v = a.n * 0.5 - a.costo
            elif a.tipo in ("pesca", "energia"):
                v = 1.5 - a.costo * 0.5
        elif o.tipo == "ritirata" and _in_arrivo(s, i) >= i.vita and i.carta.costo >= 4:
            v = i.carta.costo * 0.8
        elif s.regole.posizioni and o.bersaglio is None and o.tipo in ("attacca", "difendi"):
            # in difesa se lì regge di più e sta per prendere danni; di nuovo in attacco se
            # nessuno la minaccia
            arrivo = _in_arrivo(s, i)
            muro = bersaglio_naturale(s, i)
            if (
                o.tipo == "difendi"
                and s.regole.rimbalzo
                and muro is not None
                and muro.guardia
                and B.scudo(s, muro) > attacco(s, i)
            ):
                v = 1.5 + (B.scudo(s, muro) - attacco(s, i)) * 0.5  # smette di farsi male
            elif o.tipo == "difendi" and arrivo > 0 and B.difesa(s, i) > attacco(s, i):
                v = 1.0 + min(arrivo, i.vita) * 0.5
            elif o.tipo == "attacca" and arrivo == 0:
                v = 1.0 + attacco(s, i) * 0.3
        if v > 0.5:
            cand.append((v * rng.uniform(0.8, 1.2), o))
    scelti: list[Ordine] = []
    spesa = 0
    for _, o in sorted(cand, key=lambda x: -x[0]):
        if any(x.uid == o.uid for x in scelti):
            continue
        c = B.costo_ordine(s, o)
        if spesa + c > s.lati[lato].energia:
            continue
        scelti.append(o)
        spesa += c
        if len(scelti) == B.ordini_max(s.regole):
            break
    return scelti


def trappole_cpu(s: Stato, lato: int, piano: Piano, rng: random.Random) -> tuple[Trappola, ...]:
    """Al più una trappola a turno, con l'energia che avanza dal piano. Guarda solo il campo:
    Muro dove il rivale preme sulla base, Sostituzione dove sta la carta più preziosa sotto
    tiro, Imboscata dove il rivale ha posti liberi davanti alle mie carte, Finta ogni tanto."""
    if not s.regole.trappole or s.finita:
        return ()
    avanzo = s.lati[lato].energia - B.costo_piano(s, lato, piano)
    libera = max(0, avanzo - (s.regole.riserva or 0))  # questa andrebbe persa comunque
    nem = altro(lato)
    entrano = {x.corsia for x in piano.schiera}
    scelte: list[tuple[float, str, int]] = []
    for c in range(CORSIE):
        if s.trappole[lato][c] is not None or s.lati[lato].basi[c].caduta:
            continue
        mie = [x for x in s.campo[c][lato] if x is not None]
        sue = [x for x in s.campo[c][nem] if x is not None]
        ho = len(mie) + (c in entrano)
        valori = {
            "muro": 2.0 + len(sue) if len(sue) > ho else 0.0,
            "sostituzione": max((x.carta.costo for x in mie), default=0) * 0.6 if sue else 0.0,
            "imboscata": 2.5 if ho and len(sue) < POSTI and not s.lati[nem].basi[c].caduta else 0.0,
            "finta": 1.6 if ho else 0.6,
        }
        for tipo, v in valori.items():
            costo = B.TRAPPOLE[tipo].costo
            if tipo in s.trappole_usate[lato] or costo > avanzo or v <= 0:
                continue
            if costo > libera:  # intacca la riserva: deve valerne la pena
                v -= 1.5 * (costo - libera)
            scelte.append((v * rng.uniform(0.8, 1.2), tipo, c))
    if not scelte:
        return ()
    v, tipo, c = max(scelte)
    return (Trappola(tipo, c),) if v > 1.2 else ()


def _entra_in_difesa(s: Stato, lato: int, x: Schiera) -> bool:
    """Posizioni: la carta entra in difesa se in quel posto vale più che in attacco."""
    c = next((m for m in s.lati[lato].mano if m.id == x.carta), None)
    if c is None:
        return False
    return _valore_difesa(s, lato, c, x.corsia, x.posto) > _valore_attacco(
        s, lato, c, x.corsia, x.posto
    )


def _piano(s: Stato, lato: int, rng: random.Random, ordini: tuple[Ordine, ...]) -> Piano:
    riserva = sum(B.costo_ordine(s, o) for o in ordini)
    presi = {(o.corsia, o.posto) for o in ordini if o.corsia is not None}
    sch = [x for x in schiera(s, lato, rng, riserva) if (x.corsia, x.posto) not in presi]
    if s.regole.tributi:  # chi ha un ordine non si sacrifica
        con_ordini = {o.uid for o in ordini}
        sch = [x for x in sch if not con_ordini & set(x.tributi)]
    if s.regole.posizioni:
        sch = [replace(x, difesa=True) if _entra_in_difesa(s, lato, x) else x for x in sch]
    return Piano(tuple(sch), ordini)


def piano_cpu(s: Stato, lato: int, rng: random.Random) -> Piano:
    s = in_punti(B.senza_trappole_rivali(s, lato))
    p = _piano(s, lato, rng, tuple(_semplici(s, lato, rng)))
    return replace(p, trappole=trappole_cpu(s, lato, p, rng))


def valuta(s: Stato, lato: int) -> float:
    nem = altro(lato)
    v = 0.0
    k = s.regole.scala  # i pesi sono in punti: con la scala larga i numeri si riportano lì
    for c in range(CORSIE):
        mia, sua = s.lati[lato].basi[c], s.lati[nem].basi[c]
        v += (max(mia.vita, 0) - max(sua.vita, 0)) / k
        v += 30 * (sua.caduta - mia.caduta)
    for i in carte_in_campo(s):
        segno = 1 if i.lato == lato else -1
        v += segno * (i.vita / k * 0.7 + i.carta.costo * 0.8 + i.carta.att / k * 0.4)
        v += segno * i.att_bonus / k * 0.4
    v += 1.5 * (len(s.lati[lato].mano) - len(s.lati[nem].mano))
    v += 0.6 * (s.lati[lato].bonus - s.lati[nem].bonus)
    if not s.finita:
        # l'energia non spesa resta: vale, e un'abilità deve rendere più di quanto costa
        ris = s.regole.riserva
        if ris is None:
            v += PESO_ENERGIA * (s.lati[lato].energia - s.lati[nem].energia)
        else:  # ne resta poca: vale poco, e solo quella che si può tenere
            v += PESO_RISERVA * (min(s.lati[lato].energia, ris) - min(s.lati[nem].energia, ris))
    if s.finita:
        v += 0 if s.vincitore is None else (500 if s.vincitore == lato else -500)
    return v


def _prova(s: Stato, lato: int, mio: Piano, suoi: list[Piano]) -> float:
    tot = 0.0
    for suo in suoi:
        t = B.clona(s)
        try:
            B.gioca_turno(t, *((mio, suo) if lato == 0 else (suo, mio)))
        except B.MossaNonValida:
            return -1e9
        tot += valuta(t, lato)
    return tot / len(suoi)


def cio_che_vede(s: Stato, lato: int) -> Stato:
    """La partita come la vede `lato`: del rivale non conosce le carte in mano né le forme che non
    ha ancora mostrato. Serve solo a immaginare le sue mosse."""
    v = B.clona(s)
    nem = altro(lato)
    v.lati[nem].mano = []
    # una lista nuova: `clona` condivide quella delle forme con la partita vera
    v.forme = [{} if k == nem else f for k, f in enumerate(s.forme)]
    return v


def piano_pensato(s: Stato, lato: int, rng: random.Random) -> Piano:
    nem = altro(lato)
    s = B.senza_trappole_rivali(s, lato)  # le trappole del rivale sono coperte: non le conosce
    r2 = random.Random(rng.random())
    vista = cio_che_vede(s, lato)
    # le stime a occhio lavorano in punti (`in_punti`); le prove dei piani sulla partita vera
    sp = in_punti(s)
    # due ipotesi sul rivale, fatte solo con ciò che è in campo: sta fermo, o dà ordini semplici
    suoi = [_piano(in_punti(vista), nem, r2, ()), piano_cpu(vista, nem, r2)]
    seme = rng.random()

    def piano(os: tuple[Ordine, ...]) -> Piano:
        return _piano(sp, lato, random.Random(seme), os)

    migliore = piano(())
    valore = _prova(s, lato, migliore, suoi)
    singoli = []
    for o in candidati(sp, lato):
        p = piano((o,))
        singoli.append((_prova(s, lato, p, suoi), o, p))
    singoli.sort(key=lambda x: -x[0])
    if singoli and singoli[0][0] > valore:
        valore, migliore = singoli[0][0], singoli[0][2]
    primi = [o for _, o, _ in singoli[:5]]
    for a, b in itertools.combinations(primi, 2):
        if a.uid == b.uid:
            continue
        p = piano((a, b))
        v = _prova(s, lato, p, suoi)
        if v > valore:
            valore, migliore = v, p
    if s.regole.ordini_liberi:
        # senza tetto agli ordini: ne aggiunge uno alla volta finché la partita migliora
        tutti = [o for _, o, _ in singoli]
        for _ in range(GIRI_ORDINI):
            presi = {o.uid for o in migliore.ordini}
            prove = [
                (_prova(s, lato, p, suoi), k, p)
                for k, o in enumerate(tutti)
                if o.uid not in presi
                for p in [piano((*migliore.ordini, o))]
            ]
            if not prove or max(prove)[0] <= valore:
                break
            valore, _, migliore = max(prove)
    if s.regole.tributi:
        # una carta sola per turno: prova tutte quelle che può schierare, e anche nessuna
        fermi = frozenset(o.uid for o in migliore.ordini)
        posti_presi = {(o.corsia, o.posto) for o in migliore.ordini if o.corsia is not None}
        scelte: list[tuple[Schiera, ...]] = [()]
        for x in schiere_a_tributi(sp, lato, fermi):
            if (x.corsia, x.posto) not in posti_presi:
                scelte.append((replace(x, difesa=_entra_in_difesa(sp, lato, x)),))
        for sch in scelte:
            if sch == migliore.schiera:
                continue
            p = replace(migliore, schiera=sch)
            v = _prova(s, lato, p, suoi)
            if v > valore:
                valore, migliore = v, p
    if s.regole.effetti:
        # effetti dalla mano: prova ogni carta che ne ha uno su ogni bersaglio, e tiene il meglio
        # (una sola per turno). Se è la carta che stava per schierare, prova a scartarla invece
        base = migliore
        for carta in sorted({c.id: c for c in s.lati[lato].mano}.values(), key=lambda c: c.id):
            verso = EFFETTI_DALLA_MANO.get(carta.dono.tipo)
            if verso is None:
                continue
            sch = tuple(x for x in base.schiera if x.carta != carta.id)
            via = {u for x in sch for u in x.tributi}  # chi sarà sacrificato non c'entra
            for su in carte_in_campo(s, lato if verso == "alleato" else nem):
                if su.uid in via:
                    continue
                p = replace(base, schiera=sch, scarti=(B.Scarto(carta.id, su.uid),))
                v = _prova(s, lato, p, suoi)
                if v > valore:
                    valore, migliore = v, p
    if s.regole.posizioni:
        # chi entra: prova anche la posizione contraria a quella scelta a occhio
        for k, x in enumerate(migliore.schiera):
            sch = (
                *migliore.schiera[:k],
                replace(x, difesa=not x.difesa),
                *migliore.schiera[k + 1 :],
            )
            p = replace(migliore, schiera=sch)
            v = _prova(s, lato, p, suoi)
            if v > valore:
                valore, migliore = v, p
    return replace(migliore, trappole=trappole_cpu(sp, lato, migliore, rng))
