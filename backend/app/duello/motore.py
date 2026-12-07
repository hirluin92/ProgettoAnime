"""Motore del Duello a corsie: stato e risoluzione dei turni. Puro e deterministico (nessun I/O).

Regole in PROPOSTA_V4.md. In breve: 3 corsie, 6 turni, energia = numero del turno; a ogni turno
si gioca in segreto, poi le carte si girano (prima chi è in vantaggio) e scattano gli effetti.
Dopo il turno 6 vince chi ha vinto più corsie.
"""

import math
import random
from dataclasses import dataclass, field, replace
from typing import Any

from . import prova as P
from .carte import Carta
from .luoghi import LUOGHI, ORDINE

CORSIE = 3
POSTI = 4
TURNI = 6
ENERGIA_IN_PIU = 1  # milestone 61: al turno N si hanno N+1 energia (il turno 1 non è più vuoto)
# Amicizie (milestone 58): chi entra quando il suo amico è già in campo prende +1 anche da
# un'altra corsia; nella stessa corsia +2 a testa, e il secondo costa 1 energia in meno.
# Misura (scripts/misura_legami.py): la coppia vale 57 su 100 in media, 61 al massimo (prima 51).
LEGAME_CORSIA = 2
LEGAME_ALTROVE = 1
SCONTO_LEGAME = 1
LEGAME_ALTROVE_SOLO_SECONDO = True  # il bonus a distanza va solo a chi arriva dopo
# Rivalità (milestone 58): solo chi arriva dopo nella corsia del rivale (lo sfidante) prende il
# bonus, così cercare o evitare lo scontro diventa una scelta.
RIVALITA_SFIDANTE = 3
MANO_INIZIALE = 3
MANO_MAX = 7
MAX_MAZZO = 12

Mossa = tuple[str, int]  # (id carta, corsia)


class MossaNonValida(ValueError):
    pass


@dataclass
class Istanza:
    uid: int
    carta: Carta
    lato: int
    corsia: int
    mod: int = 0  # modifiche permanenti alla potenza (anche negative)
    ignora_luogo: bool = False
    dodge_usato: bool = False
    laststand_usato: bool = False
    regen_dato: int = 0
    turno: int = 0
    ombra_fino: int = 0  # milestone 60 (Shikamaru): non si muove né si trasforma fino a qui


@dataclass
class Lato:
    mazzo: list[Carta]  # carte ancora da pescare, in ordine
    mano: list[Carta] = field(default_factory=list)
    distrutte: list[Carta] = field(default_factory=list)
    energia_extra: int = 0  # bonus per il turno in corso (deciso al turno prima)
    energia_prossima: int = 0  # bonus per il turno dopo
    torneo: set[int] = field(default_factory=set)  # corsie dove il bonus del torneo è già dato
    compagno: list[Carta] | None = None  # upgrade E: la mano del compagno che aspetta il turno


@dataclass
class Segnale:
    """Duello sperimentale: un effetto pubblico che agisce in un turno futuro."""

    tipo: str  # trappola | portale | temporale | pozione
    lato: int  # chi l'ha messo
    corsia: int  # dove agisce (portale: la corsia di partenza, quella di Finral)
    fonte: int  # uid della carta che l'ha creato
    da: int  # primo turno in cui è attivo
    scade: int  # ultimo turno in cui è attivo
    verso: int | None = None  # portale: corsia di arrivo
    usato: bool = False


@dataclass
class Preavviso:
    """Duello sperimentale: una forma annunciata (es. Gear 5); si trasforma nel turno `turno`."""

    lato: int
    uid: int  # la base che si trasforma
    turno: int
    scambio: tuple[int, int] | None = None  # due alleati da scambiare di corsia
    forma: str = P.GEAR5  # id della forma annunciata


@dataclass
class Dichiarazione:
    """Upgrade A: una tecnica preparata (vera o finta) che scatta a fine del turno `turno`."""

    lato: int
    corsia: int
    turno: int
    vera: bool


@dataclass
class Stato:
    seed: int
    luoghi: list[str]
    legami: frozenset[frozenset[str]]
    rivalita: frozenset[frozenset[str]]
    turno: int
    lati: list[Lato]
    corsie: list[list[list[Istanza]]]  # [corsia][lato] -> istanze in ordine di gioco
    barriere: set[tuple[int, int]] = field(default_factory=set)
    prossimo_uid: int = 1
    finita: bool = False
    vincitore: int | None = None  # 0, 1 oppure None (pareggio) se finita
    prova: bool = False  # Duello sperimentale (schede dedicate, forme, segnali)
    segnali: list[Segnale] = field(default_factory=list)
    preavvisi: list[Preavviso] = field(default_factory=list)
    forme: dict[str, Carta] = field(default_factory=dict)  # forme evolute (sperimentale)
    tecniche: bool = False  # upgrade A: si possono preparare tecniche (vere o finte)
    dichiarazioni: list[Dichiarazione] = field(default_factory=list)
    tecniche_usate: list[int] = field(default_factory=lambda: [0, 0])
    risveglio: bool = False  # upgrade B: le forme annunciate si conquistano perdendo corsie
    arene: bool = False  # upgrade C: chi tiene il centro a fine turno 3 sceglie ponte o porto
    arena_di: int | None = None  # chi deve scegliere (None = nessuno o già scelto)
    staffetta: bool = False  # upgrade E: due giocatori per lato, a turni alternati
    # upgrade E: corsie girate a favore della squadra, per lato e per membro ([lato][membro])
    svolte: list[list[int]] = field(default_factory=lambda: [[0, 0], [0, 0]])
    risveglio_punti: list[int] = field(default_factory=lambda: [0, 0])
    # milestone 60, funzioni di ingegno e sostegno (Duello sperimentale)
    scudi: set[tuple[int, int]] = field(default_factory=set)  # (corsia, lato): Orihime
    svela: set[int] = field(default_factory=set)  # lati che vedono le tecniche nemiche: L

    def copia(self) -> "Stato":
        return Stato(
            seed=self.seed,
            luoghi=list(self.luoghi),
            legami=self.legami,
            rivalita=self.rivalita,
            turno=self.turno,
            lati=[
                Lato(
                    mazzo=list(L.mazzo),
                    mano=list(L.mano),
                    distrutte=list(L.distrutte),
                    energia_extra=L.energia_extra,
                    energia_prossima=L.energia_prossima,
                    torneo=set(L.torneo),
                    compagno=None if L.compagno is None else list(L.compagno),
                )
                for L in self.lati
            ],
            corsie=[[[replace(i) for i in lato] for lato in c] for c in self.corsie],
            barriere=set(self.barriere),
            prossimo_uid=self.prossimo_uid,
            finita=self.finita,
            vincitore=self.vincitore,
            prova=self.prova,
            segnali=[replace(x) for x in self.segnali],
            preavvisi=[replace(x) for x in self.preavvisi],
            forme=self.forme,
            tecniche=self.tecniche,
            dichiarazioni=[replace(x) for x in self.dichiarazioni],
            tecniche_usate=list(self.tecniche_usate),
            risveglio=self.risveglio,
            risveglio_punti=list(self.risveglio_punti),
            arene=self.arene,
            arena_di=self.arena_di,
            staffetta=self.staffetta,
            svolte=[list(x) for x in self.svolte],
            scudi=set(self.scudi),
            svela=set(self.svela),
        )


def altro(lato: int) -> int:
    return 1 - lato


# ---------- creazione ----------
def nuovo(
    seed: int,
    mazzo0: list[Carta],
    mazzo1: list[Carta],
    legami: frozenset[frozenset[str]] = frozenset(),
    rivalita: frozenset[frozenset[str]] = frozenset(),
    luoghi: list[str] | None = None,
    prova: bool = False,
    forme: dict[str, Carta] | None = None,
    tecniche: bool = False,
    risveglio: bool = False,
    arene: bool = False,
    staffetta: bool = False,
) -> Stato:
    if prova:
        try:
            mazzo0, mazzo1 = P.mazzo_prova(mazzo0), P.mazzo_prova(mazzo1)
        except ValueError as e:
            raise MossaNonValida(str(e)) from None
        if forme is None or any(f not in forme for f in P.FORME):
            raise MossaNonValida("servono le carte delle forme")
        forme = {k: P.carta_evoluta(v) for k, v in forme.items() if k in P.FORME}
    if not (1 <= len(mazzo0) <= MAX_MAZZO and 1 <= len(mazzo1) <= MAX_MAZZO):
        raise MossaNonValida("mazzo non valido")
    lg = luoghi or random.Random(f"luoghi:{seed}").sample(list(ORDINE), CORSIE)
    lati = []
    for i, m in enumerate((mazzo0, mazzo1)):
        pila = list(m)
        random.Random(f"mazzo:{seed}:{i}").shuffle(pila)
        # mano iniziale giocabile: almeno una carta da 1-2 energia (se il mazzo ne ha)
        if all(c.costo > 2 for c in pila[:MANO_INIZIALE]):
            k = next((j for j in range(MANO_INIZIALE, len(pila)) if pila[j].costo <= 2), None)
            if k is not None:
                pila[0], pila[k] = pila[k], pila[0]
        if prova and staffetta:  # due mani separate, ognuna da MANO_INIZIALE carte
            n = MANO_INIZIALE
            lati.append(Lato(mazzo=pila[2 * n :], mano=pila[:n], compagno=pila[n : 2 * n]))
        else:
            lati.append(Lato(mazzo=pila[MANO_INIZIALE:], mano=pila[:MANO_INIZIALE]))
    return Stato(
        seed=seed,
        luoghi=lg,
        legami=legami,
        rivalita=rivalita,
        turno=1,
        lati=lati,
        corsie=[[[], []] for _ in range(CORSIE)],
        prova=prova,
        forme=forme or {},
        tecniche=prova and tecniche,
        risveglio=prova and risveglio,
        arene=prova and arene,
        staffetta=prova and staffetta,
    )


# ---------- potenza ----------
def _luogo(stato: Stato, corsia: int) -> Any:
    return LUOGHI[stato.luoghi[corsia]]


def _base(stato: Stato, i: Istanza, alleati: list[Istanza], nemici: list[Istanza]) -> int:
    """Potenza senza gli effetti che dipendono dal confronto tra le corsie (rabbia, luna)."""
    c = i.carta
    p = c.potenza + i.mod
    lg = _luogo(stato, i.corsia)
    if not i.ignora_luogo and c.arch in lg.favorisce:
        p += 1
    if c.passiva == "firststrike":
        p += 1
    p += sum(1 for a in alleati if a is not i and a.carta.passiva == "aura_atk")
    if c.passiva == "crit":
        p += 2 * c.magnitudo if len(alleati) == 1 else c.magnitudo
    if c.passiva == "dodge" and not i.dodge_usato:
        p += c.magnitudo  # agile finché la schivata è pronta
    if c.passiva == "laststand" and stato.turno >= TURNI - 1:
        p += c.magnitudo
    if c.passiva == "straordinario" and stato.turno >= P.STRAORDINARIO_DAL:
        p += P.STRAORDINARIO
    p += sum(
        1
        for k in (i.corsia - 1, i.corsia + 1)
        if 0 <= k < CORSIE
        for a in stato.corsie[k][i.lato]
        if a.carta.passiva == "comando"
    )
    for a in _tutte(stato, i.lato):
        if a is not i and frozenset({a.carta.base_id, c.base_id}) in stato.legami:
            if a.corsia == i.corsia:
                p += LEGAME_CORSIA
            elif not LEGAME_ALTROVE_SOLO_SECONDO or a.uid < i.uid:
                p += LEGAME_ALTROVE
    stesso_universo = sum(1 for a in alleati if a.carta.anime == c.anime)
    if stesso_universo >= 3:
        p += 1
    for n in nemici:
        if n.uid < i.uid and frozenset({n.carta.base_id, c.base_id}) in stato.rivalita:
            p += RIVALITA_SFIDANTE  # il rivale era già qui: questa carta lo sfida
    return p


def potenze_corsia(stato: Stato, corsia: int) -> tuple[dict[int, int], list[int]]:
    """Potenza effettiva di ogni carta della corsia (per uid) e i due totali."""
    per_lato = stato.corsie[corsia]
    base: dict[int, int] = {}
    for s in (0, 1):
        for i in per_lato[s]:
            base[i.uid] = _base(stato, i, per_lato[s], per_lato[altro(s)])
    totali_base = [sum(base[i.uid] for i in per_lato[s]) for s in (0, 1)]
    lg = _luogo(stato, corsia)
    eff: dict[int, int] = {}
    for s in (0, 1):
        piu_forte = max(per_lato[s], key=lambda i: (base[i.uid], -i.uid)) if per_lato[s] else None
        for i in per_lato[s]:
            p = base[i.uid]
            if i.carta.passiva == "rage" and totali_base[s] < totali_base[altro(s)]:
                p += i.carta.magnitudo
            if lg.id == "luna" and i is piu_forte and not i.ignora_luogo:
                p += 3
            if lg.id == "gravita" and not i.ignora_luogo:
                p = math.floor(p * 1.25)
            eff[i.uid] = max(0, p)
    return eff, [sum(eff[i.uid] for i in per_lato[s]) for s in (0, 1)]


def potenza(stato: Stato, i: Istanza) -> int:
    return potenze_corsia(stato, i.corsia)[0][i.uid]


def totali(stato: Stato) -> list[list[int]]:
    """Potenza totale di ogni corsia: [[lato0, lato1], ...]."""
    return [potenze_corsia(stato, c)[1] for c in range(CORSIE)]


def corsie_vinte(stato: Stato) -> list[int]:
    v = [0, 0]
    for a, b in totali(stato):
        if a > b:
            v[0] += 1
        elif b > a:
            v[1] += 1
    return v


# ---------- bersagli ed effetti ----------
def _protetta(stato: Stato, i: Istanza) -> bool:
    return i.carta.passiva == "armor" or (i.corsia, i.lato) in stato.barriere


def _bersagliabile(stato: Stato, bers: Istanza, fonte: Istanza) -> bool:
    if bers.lato != fonte.lato and stato.luoghi[bers.corsia] == "nebbia":
        return False
    return True


def _tutte(stato: Stato, lato: int) -> list[Istanza]:
    return [i for c in range(CORSIE) for i in stato.corsie[c][lato]]


def _nemici(stato: Stato, fonte: Istanza, solo_corsia: bool) -> list[Istanza]:
    lista = (
        stato.corsie[fonte.corsia][altro(fonte.lato)]
        if solo_corsia
        else _tutte(stato, altro(fonte.lato))
    )
    return [i for i in lista if _bersagliabile(stato, i, fonte)]


def _forti(stato: Stato, lista: list[Istanza]) -> list[Istanza]:
    pot = {c: potenze_corsia(stato, c)[0] for c in range(CORSIE)}
    return sorted(lista, key=lambda i: (-pot[i.corsia][i.uid], i.uid))


def _deboli(stato: Stato, lista: list[Istanza]) -> list[Istanza]:
    return list(reversed(_forti(stato, lista)))


def _riduci(
    stato: Stato, bers: Istanza, n: int, fonte: Istanza | None, ev: list[dict[str, Any]]
) -> None:
    if _protetta(stato, bers) or _scudo(stato, bers, ev):
        return
    if bers.carta.passiva in SCHIVANO and not bers.dodge_usato:
        bers.dodge_usato = True
        ev.append({"uid": bers.uid, "delta": 0, "schivata": True})
        return
    bers.mod -= n
    ev.append({"uid": bers.uid, "delta": -n})
    if bers.carta.passiva == "thorns" and fonte is not None and not _protetta(stato, fonte):
        fonte.mod -= 1
        ev.append({"uid": fonte.uid, "delta": -1})


def _scudo(stato: Stato, bers: Istanza, ev: list[dict[str, Any]]) -> bool:
    """Scudo di Orihime: annulla il primo effetto nemico su un alleato della sua corsia."""
    chiave = (bers.corsia, bers.lato)
    if chiave not in stato.scudi:
        return False
    stato.scudi.discard(chiave)
    ev.append({"uid": bers.uid, "delta": 0, "schivata": True, "scudo": True})
    return True


def _distruggi(stato: Stato, bers: Istanza, ev: list[dict[str, Any]]) -> None:
    if _protetta(stato, bers) or _scudo(stato, bers, ev):
        return
    if bers.carta.passiva in SCHIVANO and not bers.dodge_usato:
        bers.dodge_usato = True
        ev.append({"uid": bers.uid, "delta": 0, "schivata": True})
        return
    if bers.carta.passiva == "laststand" and not bers.laststand_usato:
        bers.laststand_usato = True
        bers.mod = 1 - bers.carta.potenza
        ev.append({"uid": bers.uid, "delta": 0, "resiste": True})
        return
    stato.corsie[bers.corsia][bers.lato].remove(bers)
    stato.lati[bers.lato].distrutte.append(bers.carta)
    ev.append({"uid": bers.uid, "delta": 0, "distrutta": True})


SCHIVANO = ("dodge", "schivata")  # «schivata»: solo la schivata, senza il bonus (Ultra Istinto)


def _funzione(stato: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    """Milestone 60: le funzioni di ingegno, sostegno e tecnica (Duello sperimentale)."""
    cosa, lato, nem = i.carta.mossa, i.lato, altro(i.lato)
    bers: list[dict[str, Any]] = []
    extra: dict[str, Any] = {}
    nemici = _forti(stato, _nemici(stato, i, True))
    if cosa == "deduzione":  # L: vede le tecniche nemiche, −1 ai nemici della corsia
        stato.svela.add(lato)
        for b in list(nemici):
            _riduci(stato, b, 1, i, bers)
    elif cosa == "ombra" and nemici:  # Shikamaru: il più forte resta fermo un turno
        nemici[0].ombra_fino = stato.turno + 1
        bers.append({"uid": nemici[0].uid, "delta": 0})
    elif cosa == "capsula":  # Bulma: pesca una carta
        L = stato.lati[lato]
        if L.mazzo and len(L.mano) < MANO_MAX:
            L.mano.append(L.mazzo.pop(0))
            extra["pescata"] = True
    elif cosa == "scudo":  # Orihime: il primo effetto nemico su un alleato qui è annullato
        stato.scudi.add((i.corsia, lato))
    elif cosa == "boogie":  # Todo: scambia di posto con la tua carta più forte altrove
        altre = [
            a for a in _forti(stato, _tutte(stato, lato))
            if a.corsia != i.corsia and a.ombra_fino < stato.turno
        ]  # fmt: skip
        if altre:
            a, da = altre[0], i.corsia
            stato.corsie[da][lato].remove(i)
            stato.corsie[a.corsia][lato].remove(a)
            i.corsia, a.corsia = a.corsia, da
            stato.corsie[i.corsia][lato].append(i)
            stato.corsie[da][lato].append(a)
            extra.update({"con": a.uid, "da": da, "a": i.corsia})
    elif cosa == "taglio" and nemici:  # Levi: ignora armatura, schivata e scudi
        nemici[0].mod -= P.TAGLIO
        bers.append({"uid": nemici[0].uid, "delta": -P.TAGLIO})
    elif cosa == "contromossa":  # Urahara: annulla preavvisi e tecniche nemiche della corsia
        prima = len(stato.preavvisi) + len(stato.dichiarazioni)
        stato.preavvisi = [
            p for p in stato.preavvisi
            if p.lato != nem or (base := _istanza(stato, nem, p.uid)) is None
            or base.corsia != i.corsia
        ]  # fmt: skip
        stato.dichiarazioni = [
            d for d in stato.dichiarazioni if d.lato != nem or d.corsia != i.corsia
        ]
        extra["annullati"] = prima - len(stato.preavvisi) - len(stato.dichiarazioni)
    ev.append(
        {"t": "funzione", "cosa": cosa, "lato": lato, "uid": i.uid, "corsia": i.corsia,
         "bers": bers, **extra}
    )  # fmt: skip


def _quaderni(stato: Stato, ev: list[dict[str, Any]]) -> None:
    """Light: nel turno dopo la carta più forte giocata dal rivale nella corsia perde 3."""
    for s in _attivi(stato, "quaderno"):
        if s.da != stato.turno:
            continue
        s.usato = True
        nuove = [x for x in stato.corsie[s.corsia][altro(s.lato)] if x.turno == stato.turno]
        bers: list[dict[str, Any]] = []
        if nuove:
            _riduci(stato, _forti(stato, nuove)[0], P.QUADERNO, None, bers)
        ev.append(
            {"t": "funzione", "cosa": "quaderno", "lato": s.lato, "uid": s.fonte,
             "corsia": s.corsia, "bers": bers}
        )  # fmt: skip


def _spine_all_ingresso(stato: Stato, entra: Istanza, ev: list[dict[str, Any]]) -> None:
    """Spine: ogni nemico che entra nella corsia di una carta con le spine perde 1."""
    for sp in list(stato.corsie[entra.corsia][altro(entra.lato)]):
        if sp.carta.passiva == "thorns" and entra in stato.corsie[entra.corsia][entra.lato]:
            bers: list[dict[str, Any]] = []
            _riduci(stato, entra, 1, None, bers)
            if bers:
                ev.append({"t": "effetto", "uid": sp.uid, "mossa": "thorns", "bers": bers})


def _applica_mossa(stato: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    m = i.carta.magnitudo
    mezzi = (m + 1) // 2
    eff = i.carta.mossa
    alleati = [a for a in stato.corsie[i.corsia][i.lato] if a is not i]
    nem_c = _nemici(stato, i, True)
    if eff == "strike":
        i.mod += 2 * m
        ev.append({"uid": i.uid, "delta": 2 * m})
    elif eff == "pierce":
        i.ignora_luogo = True
        i.mod += m
        ev.append({"uid": i.uid, "delta": m})
    elif eff == "heal":
        bers = (_deboli(stato, alleati) or [i])[0]
        bers.mod += m + 1
        ev.append({"uid": bers.uid, "delta": m + 1})
    elif eff == "stun":
        for b in _forti(stato, nem_c)[:1]:
            _riduci(stato, b, m + 1, i, ev)
    elif eff == "multi":
        for b in _forti(stato, _nemici(stato, i, False))[:3]:
            _riduci(stato, b, 1, i, ev)
    elif eff == "aoe":
        for b in list(nem_c):
            _riduci(stato, b, mezzi, i, ev)
    elif eff == "execute":
        deboli = _deboli(stato, nem_c)
        if deboli and potenza(stato, deboli[0]) <= 2 * m + 1:
            _distruggi(stato, deboli[0], ev)
        elif deboli:  # troppo forte per essere distrutto: perde comunque
            _riduci(stato, deboli[0], m + 1, i, ev)
    elif eff == "haste":
        stato.lati[i.lato].energia_prossima += 1
    elif eff == "revive":
        L = stato.lati[i.lato]
        if L.distrutte and len(L.mano) < MANO_MAX:
            L.mano.append(L.distrutte.pop(0))
        else:  # nessuna carta distrutta: +1 energia al prossimo turno
            L.energia_prossima += 1
    elif eff == "snipe":
        for b in _forti(stato, _nemici(stato, i, False))[:1]:
            _riduci(stato, b, m + 1, i, ev)
    elif eff == "healall":
        for a in _tutte(stato, i.lato):
            if a is not i:
                a.mod += mezzi
                ev.append({"uid": a.uid, "delta": mezzi})
    elif eff == "drain":
        for b in _forti(stato, nem_c)[:1]:
            _riduci(stato, b, m, i, ev)
            i.mod += m
            ev.append({"uid": i.uid, "delta": m})
    elif eff == "barrier":
        stato.barriere.add((i.corsia, i.lato))
    elif eff == "debuff":
        for b in _nemici(stato, i, False):
            _riduci(stato, b, mezzi, i, ev)
    elif eff == "buff":
        for a in alleati:
            a.mod += m
            ev.append({"uid": a.uid, "delta": m})


# ---------- turno ----------
def scomponi(cid: str) -> tuple[str, list[str]]:
    """Duello sperimentale: «usopp|2» = carta + corsia del segnale; «!gear4|7» = azione di forma."""
    parti = cid.split("|")
    return parti[0], parti[1:]


def _istanza(stato: Stato, lato: int, uid: int) -> Istanza | None:
    return next((i for i in _tutte(stato, lato) if i.uid == uid), None)


def _preavviso_attivo(stato: Stato, lato: int) -> Preavviso | None:
    """La forma annunciata che si trasforma in questo turno, se la base c'è ancora."""
    for p in stato.preavvisi:
        if p.lato == lato and p.turno == stato.turno:
            i = _istanza(stato, lato, p.uid)
            if i is not None and i.carta.id == _base_di(p.forma):
                return p
    return None


def _base_di(forma: str) -> str:
    """L'id della carta base da cui si evolve la forma."""
    return P.FAMIGLIA_DI[forma]


def riserva(stato: Stato, lato: int) -> int:
    """Energia già impegnata a inizio turno (forma annunciata al turno prima)."""
    p = _preavviso_attivo(stato, lato) if stato.prova else None
    if p is None:
        return 0
    lorda = stato.turno + ENERGIA_IN_PIU + stato.lati[lato].energia_extra
    costo = P.FORME[p.forma].supplemento
    return costo if lorda >= costo else 0


def energia(stato: Stato, lato: int) -> int:
    """Energia che il lato può ancora spendere in questo turno (al netto della riserva)."""
    return stato.turno + ENERGIA_IN_PIU + stato.lati[lato].energia_extra - riserva(stato, lato)


def costo_in(stato: Stato, carta: Carta, corsia: int, lato: int | None = None) -> int:
    """Energia per giocare la carta nella corsia: la Gravità aggiunge 1; con `lato`, un amico
    già in campo in quella corsia toglie `SCONTO_LEGAME` (minimo 1)."""
    costo = carta.costo + (1 if stato.luoghi[corsia] == "gravita" else 0)
    if lato is not None and any(
        frozenset({a.carta.base_id, carta.base_id}) in stato.legami
        for a in stato.corsie[corsia][lato]
    ):
        costo = max(1, costo - SCONTO_LEGAME)
    return costo


def giocabile_ora(stato: Stato, carta: Carta) -> bool:
    """La carta si può giocare dalla mano in questo turno (una forma diretta ha un turno minimo)."""
    f = P.FORME.get(carta.id) if stato.prova else None
    return f is None or stato.turno >= f.dal_turno


def mano_giocabile(stato: Stato, lato: int) -> list[Carta]:
    """Le carte in mano che si possono giocare ora (per la CPU e i suggerimenti)."""
    return [c for c in stato.lati[lato].mano if giocabile_ora(stato, c)]


def limite(stato: Stato, corsia: int) -> int:
    return 3 if stato.luoghi[corsia] == "ghiaccio" else POSTI


def _base_pronta(stato: Stato, lato: int, opz: list[str], forma: P.Forma) -> Istanza:
    """La base della forma indicata dall'azione, già in campo da almeno un turno."""
    try:
        uid = int(opz[0])
    except (IndexError, ValueError):
        raise MossaNonValida("carta da trasformare non indicata") from None
    i = _istanza(stato, lato, uid)
    if i is None or i.carta.id != _base_di(forma.id):
        raise MossaNonValida("serve la carta base in campo")
    if stato.turno - i.turno < forma.attesa:
        raise MossaNonValida(
            "una forma non si attiva nel turno in cui la base entra"
            if forma.attesa == 1
            else f"questa forma vuole la base in campo da {forma.attesa} turni"
        )
    if any(p.uid == uid for p in stato.preavvisi):
        raise MossaNonValida("una forma è già annunciata")
    if i.ombra_fino >= stato.turno:
        raise MossaNonValida("bloccata dall'ombra: non può trasformarsi in questo turno")
    return i


def annunciata(stato: Stato, f: P.Forma) -> bool:
    """La forma passa dal preavviso? Col risveglio (upgrade B) no: si attiva subito."""
    return f.preavviso and not stato.risveglio


def risvegliato(stato: Stato, lato: int) -> bool:
    return stato.risveglio_punti[lato] >= P.RISVEGLIO.soglia


def _finestra(stato: Stato, f: P.Forma, lato: int) -> bool:
    """La forma si può attivare (o annunciare) in questo turno."""
    if f.preavviso and stato.risveglio:  # conquistata: basta il contatore
        return risvegliato(stato, lato)
    if f.preavviso:  # si annuncia il turno prima e si trasforma dal turno `dal_turno`
        return f.dal_turno - 1 <= stato.turno < TURNI
    return stato.turno >= f.dal_turno


def azioni_forma(stato: Stato, lato: int) -> list[dict[str, Any]]:
    """Le azioni di forma possibili ora (per l'interfaccia), lette dalle schede delle famiglie."""
    out: list[dict[str, Any]] = []
    if not stato.prova or stato.finita:
        return out
    for i in _tutte(stato, lato):
        fam = P.FAMIGLIE.get(i.carta.id)
        if fam is None or i.turno >= stato.turno:
            continue
        if any(p.uid == i.uid for p in stato.preavvisi) or i.ombra_fino >= stato.turno:
            continue
        for f in fam.forme:
            if not _finestra(stato, f, lato) or stato.turno - i.turno < f.attesa:
                continue
            a: dict[str, Any] = {
                "uid": i.uid,
                "forma": f.azione,
                "costo": f.supplemento,
                "nome": stato.forme[f.id].forma or f.id,
                "potenza": f.potenza_evoluta,
                "effetto": f.effetto_evoluzione,
                "preavviso": annunciata(stato, f),
            }
            if f.effetto_evoluzione == "salto":
                a["corsie"] = [k for k in range(CORSIE) if abs(k - i.corsia) <= 1]
            elif f.effetto_evoluzione == "scambio":
                a["bersagli"] = [x.uid for x in _tutte(stato, lato)]
            out.append(a)
    return out


def _valida_forma(stato: Stato, lato: int, azione: str, opz: list[str], corsia: int) -> int:
    """Controlla un'azione di forma e restituisce l'energia che costa in questo turno."""
    if not stato.prova:
        raise MossaNonValida("le forme ci sono solo nel Duello sperimentale")
    f = P.AZIONI.get(azione[1:])
    if f is None:
        raise MossaNonValida("azione sconosciuta")
    base = _base_pronta(stato, lato, opz, f)
    if not _finestra(stato, f, lato):
        if f.preavviso and stato.risveglio:
            raise MossaNonValida(
                f"questa forma si risveglia a {P.RISVEGLIO.soglia} punti "
                f"(ne hai {stato.risveglio_punti[lato]})"
            )
        quando = (
            f"al turno {f.dal_turno - 1} o {f.dal_turno}"
            if f.preavviso
            else f"dal turno {f.dal_turno}"
        )
        raise MossaNonValida(f"questa forma si usa {quando}")
    if f.effetto_evoluzione != "scambio" and len(opz) != 1:
        raise MossaNonValida("opzione non valida")
    if f.effetto_evoluzione == "salto" and abs(corsia - base.corsia) > 1:
        raise MossaNonValida("il salto va solo in una corsia adiacente")
    if f.effetto_evoluzione == "scambio":
        if len(opz) not in (1, 3):
            raise MossaNonValida("lo scambio vuole due carte")
        if len(opz) == 3:
            try:
                a, b = _istanza(stato, lato, int(opz[1])), _istanza(stato, lato, int(opz[2]))
            except ValueError:
                raise MossaNonValida("carte dello scambio non valide") from None
            if a is None or b is None or a is b:
                raise MossaNonValida("lo scambio vuole due tue carte in campo")
            if a.corsia == b.corsia:
                raise MossaNonValida("le due carte devono stare in corsie diverse")
            if max(a.ombra_fino, b.ombra_fino) >= stato.turno:
                raise MossaNonValida("una delle due carte è bloccata dall'ombra")
    # con il preavviso il supplemento si paga (riservato) il turno dopo
    return 0 if annunciata(stato, f) else f.supplemento


def valida(stato: Stato, lato: int, mosse: list[Mossa]) -> None:
    mano = {c.id for c in stato.lati[lato].mano}
    visti: set[str] = set()
    luffy_usati: set[str] = set()
    tecnica = False
    arena = ponte = False
    passata: str | None = None
    speso = 0
    nuove = [0] * CORSIE
    for cid, corsia in mosse:
        if not 0 <= corsia < CORSIE:
            raise MossaNonValida("corsia non valida")
        base, opz = scomponi(cid)
        if base == "!tecnica":
            if tecnica:
                raise MossaNonValida("una sola tecnica per turno")
            speso += _valida_tecnica(stato, lato, opz, corsia)
            tecnica = True
            continue
        if base == "!arena":
            if arena:
                raise MossaNonValida("l'arena si sceglie una volta")
            _valida_arena(stato, lato, opz)
            arena = True
            continue
        if base == "!passa":
            if passata is not None:
                raise MossaNonValida("si passa una carta per turno")
            passata = _valida_passaggio(stato, lato, opz)
            speso += P.STAFFETTA.costo_passaggio
            continue
        if base == "!ponte":
            if ponte:
                raise MossaNonValida("si attraversa il ponte una volta per turno")
            speso += _valida_ponte(stato, lato, opz, corsia)
            ponte = True
            continue
        if base.startswith("!"):
            if opz[:1] and opz[0] in luffy_usati:
                raise MossaNonValida("una sola azione di forma per turno")
            speso += _valida_forma(stato, lato, base, opz, corsia)
            luffy_usati.add(opz[0])
            continue
        if base not in mano or base in visti:
            raise MossaNonValida(f"carta non in mano: {base}")
        visti.add(base)
        carta = next(c for c in stato.lati[lato].mano if c.id == base)
        if opz:
            tipo = P.CON_CORSIA.get(carta.mossa) if stato.prova else None
            if tipo is None or len(opz) != 1 or not opz[0].isdigit():
                raise MossaNonValida("opzione non valida")
            k = int(opz[0])
            if not 0 <= k < CORSIE or (tipo == "vicina" and abs(k - corsia) != 1):
                raise MossaNonValida("corsia del segnale non valida")
        if not giocabile_ora(stato, carta):
            raise MossaNonValida(
                f"{carta.forma or carta.nome} si gioca dalla mano dal turno "
                f"{P.FORME[carta.id].dal_turno}"
            )
        speso += costo_in(stato, carta, corsia, lato)
        nuove[corsia] += 1
    if passata is not None and passata in visti:
        raise MossaNonValida("la carta passata al compagno non si gioca")
    if speso > energia(stato, lato):
        raise MossaNonValida("energia insufficiente")
    for c in range(CORSIE):
        if len(stato.corsie[c][lato]) + nuove[c] > limite(stato, c):
            raise MossaNonValida("corsia piena")


# ---------- Duello sperimentale: segnali e movimenti ----------
def _attivi(stato: Stato, tipo: str) -> list[Segnale]:
    t = stato.turno
    return [s for s in stato.segnali if s.tipo == tipo and s.da <= t <= s.scade and not s.usato]


def _crea_segnale(stato: Stato, ist: Istanza, scelta: int | None, ev: list[dict[str, Any]]) -> None:
    """Effetto «Al rivelarsi» delle comuni cambiate: un segnale pubblico per il turno dopo."""
    tipo = ist.carta.mossa
    # all'ultimo turno non c'è un turno dopo: non si prepara (la porzione vale già in questo turno)
    if stato.turno >= TURNI and tipo not in P.BONUS_INGRESSO:
        ev.append({"t": "segnale", "lato": ist.lato, "tipo": tipo, "uid": ist.uid, "nullo": True})
        return
    vicine = [k for k in (ist.corsia - 1, ist.corsia + 1) if 0 <= k < CORSIE]
    nem, mie = altro(ist.lato), ist.lato
    corsia, verso = ist.corsia, None
    if tipo == "trappola":
        corsia = (
            scelta if scelta in vicine else max(vicine, key=lambda k: (totali(stato)[k][nem], -k))
        )
        seg = Segnale(tipo, mie, corsia, ist.uid, stato.turno + 1, stato.turno + 1)
    elif tipo in ("temporale", "quaderno"):
        corsia = (
            scelta
            if scelta is not None and 0 <= scelta < CORSIE
            else max(range(CORSIE), key=lambda k: (len(stato.corsie[k][nem]), -k))
        )
        seg = Segnale(tipo, mie, corsia, ist.uid, stato.turno + 1, stato.turno + 1)
    elif tipo == "portale":
        occupate = [k for k in vicine if stato.corsie[k][mie]]
        verso = scelta if scelta in occupate else (occupate[0] if occupate else None)
        if verso is None:
            ev.append({"t": "segnale", "lato": mie, "tipo": tipo, "uid": ist.uid, "nullo": True})
            return
        seg = Segnale(tipo, mie, corsia, ist.uid, stato.turno + 1, stato.turno + 1, verso)
    else:  # pozione, alzata: vale già per le carte rivelate dopo nello stesso turno
        seg = Segnale(tipo, mie, corsia, ist.uid, stato.turno, stato.turno + 1)
    stato.segnali.append(seg)
    ev.append(
        {"t": "segnale", "lato": mie, "tipo": tipo, "uid": ist.uid, "corsia": corsia,
         "verso": verso, "da": seg.da}
    )  # fmt: skip


def _ingresso_prova(
    stato: Stato, ist: Istanza, transiti: list[tuple[Istanza, Segnale]], ev: list[dict[str, Any]]
) -> None:
    """Una carta giocata dalla mano incontra i segnali attivi della sua corsia."""
    for s in _attivi(stato, "trappola"):
        if s.lato != ist.lato and s.corsia == ist.corsia:
            s.usato = True
            bers: list[dict[str, Any]] = []
            if stato.luoghi[ist.corsia] != "nebbia":
                _riduci(stato, ist, 2, None, bers)
            ev.append({"t": "trappola", "lato": s.lato, "uid": ist.uid, "bers": bers})
            break
    for tipo, bonus in P.BONUS_INGRESSO.items():
        for s in _attivi(stato, tipo):
            if s.lato == ist.lato and s.corsia == ist.corsia and s.fonte != ist.uid:
                s.usato = True
                ist.mod += bonus
                ev.append(
                    {"t": tipo, "lato": s.lato, "uid": ist.uid,
                     "bers": [{"uid": ist.uid, "delta": bonus}]}
                )  # fmt: skip
                break
    for s in _attivi(stato, "portale"):
        if s.lato == ist.lato and s.corsia == ist.corsia and 1 <= ist.carta.costo <= 3:
            s.usato = True
            transiti.append((ist, s))
            break


def _sposta(stato: Stato, i: Istanza, verso: int, motivo: str, ev: list[dict[str, Any]]) -> bool:
    if verso == i.corsia:
        return False
    if len(stato.corsie[verso][i.lato]) >= limite(stato, verso):
        ev.append(
            {"t": "bloccato", "lato": i.lato, "uid": i.uid, "corsia": verso, "motivo": motivo}
        )
        return False
    stato.corsie[i.corsia][i.lato].remove(i)
    ev.append({"t": "sposta", "lato": i.lato, "uid": i.uid, "da": i.corsia, "a": verso,
               "motivo": motivo})  # fmt: skip
    i.corsia = verso
    stato.corsie[verso][i.lato].append(i)
    return True


def _trasforma(stato: Stato, i: Istanza, forma: Carta, ev: list[dict[str, Any]]) -> None:
    """La forma conserva identità, segnalini e modifiche; non conta come nuovo ingresso."""
    i.carta = forma
    ev.append({"t": "forma", "lato": i.lato, "uid": i.uid, "carta": forma.id})


def _movimenti(
    stato: Stato,
    ordine: list[int],
    azioni: dict[int, list[tuple[int, str, list[str], int]]],
    transiti: list[tuple[Istanza, Segnale]],
    attivi: dict[int, Preavviso],
    ev: list[dict[str, Any]],
) -> None:
    """Dopo gli ingressi: la forma annunciata, poi le mosse del proprietario nell'ordine dato."""
    forme = stato.forme
    mossi: set[int] = set()
    for s in ordine:
        p = attivi.get(s)
        if p is not None and p in stato.preavvisi:  # Urahara può averlo annullato
            stato.preavvisi.remove(p)
            base = _istanza(stato, s, p.uid)
            if base is not None and base.carta.id == _base_di(p.forma):
                _trasforma(stato, base, forme[p.forma], ev)
                _effetto_evoluzione(stato, base, P.FORME[p.forma], base.corsia, mossi, ev)
                if p.scambio and P.FORME[p.forma].effetto_evoluzione == "scambio":
                    _scambia(stato, s, p.uid, p.forma, p.scambio, mossi, ev)
        for _, tipo, opz, corsia in sorted(azioni.get(s, []), key=lambda a: a[0]):
            if tipo == "!ponte":
                ist = _istanza(stato, s, int(opz[0]))
                if ist is not None and ist.uid not in mossi:
                    if _sposta(stato, ist, corsia, "ponte", ev):
                        mossi.add(ist.uid)
                continue
            if tipo == "!transito":
                ist, seg = next(x for x in transiti if x[0].uid == int(opz[0]))
                presente = any(x is ist for x in _tutte(stato, s))
                if ist.uid not in mossi and seg.verso is not None and presente:
                    if _sposta(stato, ist, seg.verso, "portale", ev):
                        mossi.add(ist.uid)
            else:  # evoluzione: subito (es. Gear 4, con salto) oppure annunciata (es. Gear 5)
                f = P.AZIONI[tipo[1:]]
                base = _istanza(stato, s, int(opz[0]))
                if base is None or base.carta.id != _base_di(f.id):
                    ev.append({"t": "forma_saltata", "lato": s, "uid": int(opz[0])})
                    continue
                if annunciata(stato, f):
                    scambio = (int(opz[1]), int(opz[2])) if len(opz) == 3 else None
                    pv = Preavviso(s, base.uid, stato.turno + 1, scambio, f.id)
                    stato.preavvisi.append(pv)
                    ev.append(
                        {
                            "t": "preavviso",
                            "lato": s,
                            "uid": base.uid,
                            "turno": pv.turno,
                            "forma": f.id,
                            "scambio": list(scambio) if scambio else None,
                        }
                    )
                    continue
                _trasforma(stato, base, forme[f.id], ev)
                _effetto_evoluzione(stato, base, f, corsia, mossi, ev)
                if f.effetto_evoluzione == "scambio" and len(opz) == 3:  # risvegliata: subito
                    _scambia(stato, s, base.uid, f.id, (int(opz[1]), int(opz[2])), mossi, ev)


def _scambia(
    stato: Stato,
    s: int,
    uid: int,
    forma: str,
    coppia: tuple[int, int],
    mossi: set[int],
    ev: list[dict[str, Any]],
) -> None:
    """Lo scambio di corsia di due alleati (es. Gear 5)."""
    a, b = (_istanza(stato, s, u) for u in coppia)
    if a is None or b is None or a.corsia == b.corsia:
        ev.append({"t": "scambio_saltato", "lato": s, "uid": uid, "forma": forma})
        return
    # lo scambio libera i due posti insieme: si fa anche su corsie piene
    ca, cb = a.corsia, b.corsia
    stato.corsie[ca][s].remove(a)
    stato.corsie[cb][s].remove(b)
    a.corsia, b.corsia = cb, ca
    stato.corsie[cb][s].append(a)
    stato.corsie[ca][s].append(b)
    mossi |= {a.uid, b.uid}
    ev.append({"t": "scambio", "lato": s, "uid": uid, "forma": forma,
               "carte": [a.uid, b.uid], "corsie": [ca, cb]})  # fmt: skip


def _conta_risveglio(stato: Stato, ev: list[dict[str, Any]]) -> None:
    """Upgrade B, a fine turno: un punto pubblico per ogni corsia in cui sei in svantaggio."""
    tot = totali(stato)
    for lato in (0, 1):
        perse = sum(1 for t in tot if t[lato] < t[1 - lato])
        if not perse:
            continue
        prima = risvegliato(stato, lato)
        stato.risveglio_punti[lato] += perse * P.RISVEGLIO.per_corsia
        ev.append({"t": "risveglio", "lato": lato, "punti": stato.risveglio_punti[lato],
                   "perse": perse, "pronto": risvegliato(stato, lato) and not prima})  # fmt: skip


def _effetto_evoluzione(
    stato: Stato, i: Istanza, f: P.Forma, corsia: int, mossi: set[int], ev: list[dict[str, Any]]
) -> None:
    """L'effetto della forma raggiunta sul campo (lo «scambio» lo gestisce il preavviso)."""
    eff = f.effetto_evoluzione
    if eff == "salto" and i.uid not in mossi:
        if _sposta(stato, i, corsia, "salto", ev):
            mossi.add(i.uid)
    elif eff == "colpo":
        bers: list[dict[str, Any]] = []
        nemici = _forti(stato, _nemici(stato, i, True))
        if nemici:
            _riduci(stato, nemici[0], 2, i, bers)
        ev.append({"t": "colpo", "lato": i.lato, "uid": i.uid, "corsia": i.corsia, "bers": bers})
    elif eff == "orgoglio":
        mia = potenza(stato, i)
        sfida = any(potenza(stato, n) > mia for n in stato.corsie[i.corsia][altro(i.lato)])
        if sfida:
            i.mod += 2
        ev.append({"t": "orgoglio", "lato": i.lato, "uid": i.uid, "attivo": sfida})
    elif eff == "condivisione":
        alleati = [a for a in stato.corsie[i.corsia][i.lato] if a is not i]
        for a in alleati:
            a.mod += 1
        ev.append({"t": "condivisione", "lato": i.lato, "uid": i.uid,
                   "bers": [{"uid": a.uid, "delta": 1} for a in alleati]})  # fmt: skip
    elif eff == "energia":
        stato.lati[i.lato].energia_prossima += 1
        ev.append({"t": "chakra", "lato": i.lato, "uid": i.uid})


def _temporali(stato: Stato, ev: list[dict[str, Any]]) -> None:
    for s in _attivi(stato, "temporale"):
        if s.scade != stato.turno:
            continue
        s.usato = True
        nemici = stato.corsie[s.corsia][altro(s.lato)]
        bers: list[dict[str, Any]] = []
        if len(nemici) >= 2 and stato.luoghi[s.corsia] != "nebbia":
            for n in list(nemici):
                _riduci(stato, n, 1, None, bers)
        ev.append({"t": "temporale", "lato": s.lato, "corsia": s.corsia, "bers": bers})


def tecnica_possibile(stato: Stato, lato: int) -> list[int]:
    """Upgrade A: le corsie dove ora puoi preparare una tecnica ([] = nessuna)."""
    T = P.TECNICA
    if not stato.tecniche or stato.finita or not T.dal_turno <= stato.turno <= T.al_turno:
        return []
    if stato.tecniche_usate[lato] >= T.massimo:
        return []
    if any(d.lato == lato for d in stato.dichiarazioni):
        return []
    return [k for k in range(CORSIE) if stato.corsie[k][lato]]


def membro_attivo(stato: Stato) -> int:
    """Upgrade E: chi della squadra gioca questo turno (0 ai turni dispari, 1 ai pari)."""
    return (stato.turno - 1) % 2


def _valida_passaggio(stato: Stato, lato: int, opz: list[str]) -> str:
    if not stato.staffetta:
        raise MossaNonValida("il passaggio c'è solo nella staffetta")
    mano = stato.lati[lato].mano
    if len(opz) != 1 or not opz[0].isdigit() or not 0 <= int(opz[0]) < len(mano):
        raise MossaNonValida("carta da passare non valida")
    if stato.turno >= TURNI:
        raise MossaNonValida("all'ultimo turno il compagno non gioca più")
    return mano[int(opz[0])].id


def _esiti(stato: Stato) -> list[int | None]:
    """Chi vince ogni corsia adesso (None = pari)."""
    return [None if a == b else (0 if a > b else 1) for a, b in totali(stato)]


def _conta_svolte(stato: Stato, prima: list[int | None], ev: list[dict[str, Any]]) -> None:
    """Upgrade E: le corsie passate a favore di una squadra nel turno contano per chi giocava."""
    k = membro_attivo(stato)
    dopo = _esiti(stato)
    for lato in (0, 1):
        girate = [c for c in range(CORSIE) if dopo[c] == lato and prima[c] != lato]
        if girate:
            stato.svolte[lato][k] += len(girate)
            ev.append({"t": "svolta", "lato": lato, "membro": k, "corsie": girate})


def arena_da_scegliere(stato: Stato, lato: int) -> bool:
    """Upgrade C: il lato deve (e può) scegliere ora la forma dell'arena centrale."""
    return (
        stato.arene
        and not stato.finita
        and stato.arena_di == lato
        and stato.turno == P.ARENA.turno_scelta + 1
    )


def ponte_possibile(stato: Stato, lato: int) -> list[int]:
    """Le tue carte che ora possono attraversare il ponte (in campo da prima di questo turno)."""
    if stato.finita or stato.luoghi[P.CENTRO] != "ponte":
        return []
    return [
        i.uid for i in _tutte(stato, lato) if i.turno < stato.turno and i.ombra_fino < stato.turno
    ]


def _valida_arena(stato: Stato, lato: int, opz: list[str]) -> None:
    if not arena_da_scegliere(stato, lato):
        raise MossaNonValida("l'arena la sceglie chi tiene il centro, nel turno dopo il 3")
    if opz not in (["0"], ["1"]):
        raise MossaNonValida("l'arena diventa ponte (0) o porto (1)")


def _valida_ponte(stato: Stato, lato: int, opz: list[str], corsia: int) -> int:
    try:
        uid = int(opz[0])
    except (IndexError, ValueError):
        raise MossaNonValida("carta da spostare non indicata") from None
    if len(opz) != 1 or uid not in ponte_possibile(stato, lato):
        raise MossaNonValida("il ponte sposta una tua carta già in campo")
    i = _istanza(stato, lato, uid)
    assert i is not None
    if i.corsia == corsia or P.CENTRO not in (i.corsia, corsia):
        raise MossaNonValida("il ponte collega il centro a una corsia laterale")
    return P.ARENA.costo_ponte


def _trasforma_arena(stato: Stato, lato: int, tipo: str, ev: list[dict[str, Any]]) -> None:
    """Prima delle giocate del turno: l'arena centrale cambia per tutti e due."""
    stato.luoghi[P.CENTRO] = tipo
    stato.arena_di = None
    ev.append({"t": "arena", "lato": lato, "luogo": tipo, "corsia": P.CENTRO})


def _valida_tecnica(stato: Stato, lato: int, opz: list[str], corsia: int) -> int:
    T = P.TECNICA
    if not stato.tecniche:
        raise MossaNonValida("le tecniche non sono attive in questa partita")
    if opz not in (["0"], ["1"]):
        raise MossaNonValida("una tecnica è vera (1) o finta (0)")
    if not T.dal_turno <= stato.turno <= T.al_turno:
        raise MossaNonValida(f"le tecniche si preparano dal turno {T.dal_turno} al {T.al_turno}")
    if corsia not in tecnica_possibile(stato, lato):
        raise MossaNonValida(
            "la tecnica vuole una tua carta già in quella corsia, una alla volta, "
            f"al massimo {T.massimo} a partita"
        )
    return T.preparazione


def _risolvi_tecniche(stato: Stato, ev: list[dict[str, Any]]) -> None:
    """Le tecniche preparate il turno prima scattano (vere) o si scoprono (finte)."""
    for d in [x for x in stato.dichiarazioni if x.turno == stato.turno]:
        stato.dichiarazioni.remove(d)
        base = {"lato": d.lato, "corsia": d.corsia}
        if not d.vera:
            ev.append({"t": "finta", **base})
            continue
        mie = stato.corsie[d.corsia][d.lato]
        if not mie:
            ev.append({"t": "tecnica_svanita", **base})
            continue
        fonte = _forti(stato, mie)[0]
        bers: list[dict[str, Any]] = []
        nemici = _forti(stato, _nemici(stato, fonte, True))
        if nemici:
            _riduci(stato, nemici[0], P.TECNICA.danno, fonte, bers)
        ev.append({"t": "tecnica", "uid": fonte.uid, "bers": bers, **base})


def _fine_turno(stato: Stato, ev: list[dict[str, Any]]) -> None:
    for s in (0, 1):
        for i in sorted(_tutte(stato, s), key=lambda x: x.uid):
            p = i.carta.passiva
            if p == "regen" and i.regen_dato < i.carta.magnitudo:
                i.mod += 1
                i.regen_dato += 1
                ev.append(
                    {
                        "t": "effetto",
                        "uid": i.uid,
                        "mossa": "regen",
                        "bers": [{"uid": i.uid, "delta": 1}],
                    }
                )
            elif p == "cura":  # Shoko: +1 all'alleato più debole della corsia
                altri = [a for a in stato.corsie[i.corsia][s] if a is not i]
                if altri:
                    deb = _deboli(stato, altri)[0]
                    deb.mod += 1
                    ev.append(
                        {"t": "funzione", "cosa": "cura", "lato": s, "uid": i.uid,
                         "corsia": i.corsia, "bers": [{"uid": deb.uid, "delta": 1}]}
                    )  # fmt: skip
            elif p == "lifesteal":
                nem = _forti(stato, _nemici(stato, i, True))
                if nem:
                    bers: list[dict[str, Any]] = []
                    _riduci(stato, nem[0], 1, i, bers)
                    i.mod += 1
                    bers.append({"uid": i.uid, "delta": 1})
                    ev.append({"t": "effetto", "uid": i.uid, "mossa": "lifesteal", "bers": bers})
    for c in range(CORSIE):
        if stato.luoghi[c] == "vulcano":
            bers = []
            for s in (0, 1):
                for i in stato.corsie[c][s]:
                    if potenza(stato, i) > 1 and not _protetta(stato, i):
                        i.mod -= 1
                        bers.append({"uid": i.uid, "delta": -1})
            if bers:
                ev.append({"t": "luogo", "corsia": c, "luogo": "vulcano", "bers": bers})
    if stato.luoghi[P.CENTRO] == "porto":
        a, b = totali(stato)[P.CENTRO]
        if a != b:
            chi = 0 if a > b else 1
            stato.lati[chi].energia_prossima += P.ARENA.energia_porto
            ev.append({"t": "porto", "lato": chi, "energia": P.ARENA.energia_porto})
    if stato.arene and stato.turno == P.ARENA.turno_scelta:
        a, b = totali(stato)[P.CENTRO]
        stato.arena_di = None if a == b else (0 if a > b else 1)
        ev.append({"t": "arena_pronta", "lato": stato.arena_di})
    if stato.prova:
        _quaderni(stato, ev)
        for s in (0, 1):  # Kenma: entrato in una corsia che sta perdendo, +1 energia
            for i in _tutte(stato, s):
                t = totali(stato)[i.corsia]
                if i.carta.mossa == "regia" and i.turno == stato.turno and t[s] < t[altro(s)]:
                    stato.lati[s].energia_prossima += 1
                    ev.append(
                        {"t": "funzione", "cosa": "regia", "lato": s, "uid": i.uid,
                         "corsia": i.corsia, "bers": []}
                    )  # fmt: skip
        _temporali(stato, ev)
        stato.segnali = [s for s in stato.segnali if s.scade > stato.turno and not s.usato]
        stato.preavvisi = [p for p in stato.preavvisi if p.turno > stato.turno]


def _ordine_rivelazione(stato: Stato) -> list[int]:
    v = corsie_vinte(stato)
    if v[0] != v[1]:
        return [0, 1] if v[0] > v[1] else [1, 0]
    return [0, 1] if stato.turno % 2 == 1 else [1, 0]


def gioca_turno(
    stato: Stato,
    mosse0: list[Mossa],
    mosse1: list[Mossa],
    registra: bool = True,
) -> list[dict[str, Any]]:
    """Risolve un turno con le mosse segrete dei due lati; restituisce gli eventi."""
    if stato.finita:
        raise MossaNonValida("partita finita")
    valida(stato, 0, mosse0)
    valida(stato, 1, mosse1)
    ev: list[dict[str, Any]] = []
    ordine = _ordine_rivelazione(stato)
    energie = [energia(stato, 0), energia(stato, 1)]
    turno_ev: dict[str, Any] = {
        "t": "turno", "turno": stato.turno, "energia": energie, "primo": ordine[0]
    }  # fmt: skip
    if stato.prova:
        turno_ev["riserva"] = [riserva(stato, 0), riserva(stato, 1)]
    ev.append(turno_ev)
    # Gear 5 annunciato: si trasforma ora (l'energia è già riservata); senza Luffy decade
    attivi: dict[int, Preavviso] = {}
    for p in list(stato.preavvisi):
        if p.turno == stato.turno:
            if _preavviso_attivo(stato, p.lato) is p and riserva(stato, p.lato):
                attivi[p.lato] = p
            else:
                stato.preavvisi.remove(p)
                ev.append({"t": "decaduto", "lato": p.lato, "uid": p.uid, "forma": p.forma})
    mosse = {0: mosse0, 1: mosse1}
    giocate: dict[int, dict[str, Carta]] = {}
    scelte: dict[int, list[tuple[str, int, list[str]]]] = {}
    azioni: dict[int, list[tuple[int, str, list[str], int]]] = {0: [], 1: []}
    preparate: list[Dichiarazione] = []
    passate: dict[int, str] = {}
    esiti_prima = _esiti(stato)
    for s in (0, 1):
        scelte[s] = []
        for n, (cid, corsia) in enumerate(mosse[s]):
            base, opz = scomponi(cid)
            if base == "!tecnica":
                preparate.append(Dichiarazione(s, corsia, stato.turno + 1, opz == ["1"]))
            elif base == "!passa":
                passate[s] = stato.lati[s].mano[int(opz[0])].id
            elif base == "!arena":
                _trasforma_arena(stato, s, P.SCELTE_ARENA[int(opz[0])], ev)
            elif base.startswith("!"):
                azioni[s].append((n, base, opz, corsia))
            else:
                scelte[s].append((base, corsia, opz))
        ids = {b for b, _, _ in scelte[s]}
        giocate[s] = {c.id: c for c in stato.lati[s].mano if c.id in ids}
        stato.lati[s].mano = [c for c in stato.lati[s].mano if c.id not in ids]
        if s in passate:  # upgrade E: la carta va al compagno, il rivale vede solo il passaggio
            L = stato.lati[s]
            c = next(x for x in L.mano if x.id == passate[s])
            L.mano.remove(c)
            assert L.compagno is not None
            L.compagno.append(c)
            ev.append({"t": "passaggio", "lato": s})
    transiti: list[tuple[Istanza, Segnale]] = []
    # in ogni lato prima le carte «prima rivelazione», poi le altre nell'ordine scelto
    for s in ordine:
        carte = giocate[s]
        ordinate = sorted(scelte[s], key=lambda m: 0 if carte[m[0]].passiva == "firststrike" else 1)
        posizione = {scomponi(cid)[0]: n for n, (cid, _) in enumerate(mosse[s])}
        for cid, corsia, opz in ordinate:
            carta = carte[cid]
            ist = Istanza(
                uid=stato.prossimo_uid, carta=carta, lato=s, corsia=corsia, turno=stato.turno
            )
            stato.prossimo_uid += 1
            stato.corsie[corsia][s].append(ist)
            ev.append(
                {"t": "rivela", "lato": s, "corsia": corsia, "uid": ist.uid, "carta": carta.id}
            )
            _spine_all_ingresso(stato, ist, ev)
            L = stato.lati[s]
            if carta.passiva == "energy":
                L.energia_prossima += 1
            if stato.luoghi[corsia] == "torneo" and corsia not in L.torneo:
                L.torneo.add(corsia)
                L.energia_prossima += 1
            if stato.prova:
                prima = len(transiti)
                _ingresso_prova(stato, ist, transiti, ev)
                if len(transiti) > prima:  # il transito si esegue dopo gli ingressi
                    azioni[s].append((posizione[cid], "!transito", [str(ist.uid)], corsia))
                if carta.mossa in P.SEGNALI:
                    _crea_segnale(stato, ist, int(opz[0]) if opz else None, ev)
                    continue
                if carta.mossa in P.FUNZIONI:
                    _funzione(stato, ist, ev)
                    continue
            bers: list[dict[str, Any]] = []
            _applica_mossa(stato, ist, bers)
            if bers or carta.mossa in ("haste", "revive", "barrier"):
                ev.append({"t": "effetto", "uid": ist.uid, "mossa": carta.mossa, "bers": bers})
    if stato.prova:
        _movimenti(stato, ordine, azioni, transiti, attivi, ev)
    if stato.tecniche:
        _risolvi_tecniche(stato, ev)
        for d in preparate:
            stato.dichiarazioni.append(d)
            stato.tecniche_usate[d.lato] += 1
            ev.append({"t": "dichiara", "lato": d.lato, "corsia": d.corsia, "turno": d.turno})
    _fine_turno(stato, ev)
    if stato.risveglio and stato.turno < TURNI:
        _conta_risveglio(stato, ev)
    if stato.staffetta:
        _conta_svolte(stato, esiti_prima, ev)
    ev.append({"t": "punteggi", "corsie": totali(stato)})
    if stato.turno >= TURNI:
        _concludi(stato, ev)
    else:
        stato.turno += 1
        for L in stato.lati:
            L.energia_extra = L.energia_prossima
            L.energia_prossima = 0
            if L.compagno is not None:  # staffetta: entra il compagno, con la sua mano
                L.mano, L.compagno = L.compagno, L.mano
            if L.mazzo and len(L.mano) < MANO_MAX:
                L.mano.append(L.mazzo.pop(0))
    return ev if registra else []


def _concludi(stato: Stato, ev: list[dict[str, Any]]) -> None:
    v = corsie_vinte(stato)
    tot = totali(stato)
    if v[0] != v[1]:
        stato.vincitore = 0 if v[0] > v[1] else 1
    else:
        a = sum(t[0] for t in tot)
        b = sum(t[1] for t in tot)
        stato.vincitore = None if a == b else (0 if a > b else 1)
    stato.finita = True
    ev.append({"t": "fine", "vincitore": stato.vincitore, "corsie_vinte": v, "corsie": tot})
