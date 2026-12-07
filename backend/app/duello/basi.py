"""Duello a basi (milestone 62, Duello sperimentale). Funzioni pure e deterministiche.

Tre corsie; in ogni corsia ogni giocatore ha una base e tre posti, di fronte a quelli del rivale.
Vince chi distrugge due basi del rivale. Turni simultanei e nascosti: ogni turno i due giocatori
schierano carte (pagando energia) e danno al massimo due ordini alle carte già in campo; poi si
rivela tutto insieme e si combatte.

- La potenza di una carta è insieme forza e vita: i colpi la consumano, a 0 la carta cade e torna
  in fondo al mazzo.
- A fine turno ogni carta colpisce quella che ha di fronte (il 75% della sua potenza); senza nessuno
  di fronte colpisce la base; chi elimina il bersaglio con forza in eccesso manda l'avanzo
  alla base.
- Ordini: attacca (un altro bersaglio della corsia), difendi (prende i colpi diretti a un alleato),
  schiva (evita i colpi, che passano oltre e vanno alla base; non attacca e non due turni di
  fila), sposta (in una corsia vicina; quel turno non attacca), passa il potere (esce e dà
  la vita a un alleato: tutta a un amico, metà agli altri), ritirata (torna in mano, +1 energia).
- Energia: 2 al primo turno, +1 a turno fino a 6; quella non spesa si conserva fino a 3.
- Rimonta: chi perde una base riceve +2 energia al turno dopo e pesca una carta.
- Assedio dal turno 10 (danni alle basi raddoppiati); al turno 12 vince chi ha più vita nelle basi.
- Ogni corsia ha un potere, uguale per le due basi della corsia, che vale finché la base è in piedi.
- Trasformazioni (milestone 67): i campioni hanno una forma scelta prima della partita. Con l'ordine
  «trasforma» (o «annuncia», per le forme potenti: si trasformano da sole al turno dopo) e un
  supplemento di energia diventano la forma: la vita sale dell'aumento, i danni restano. Una volta
  sola a partita; la trasformazione avviene prima di tutto il resto del turno.

Tutti i numeri sono valori di prova, da collaudare.
"""

import random
from dataclasses import dataclass, field
from typing import Any

from app.duello.carte import Carta

CORSIE = 3
POSTI = 3
MAZZO = 14
MANO_INIZIALE = 4
MANO_MAX = 7
VITA_BASE = 24
ENERGIA_MAX = 6
RISERVA_MAX = 3
RIMONTA_ENERGIA = 2
ORDINI_PER_TURNO = 2
ASSEDIO_DAL = 10
TURNI_MAX = 12
COLPO_QUARTI = 3  # colpo = 3/4 della potenza, arrotondato
# chi non ha nessuno di fronte colpisce il nemico più vicino della corsia; la base solo se la
# corsia è vuota (False: colpisce subito la base)
BASE_SOLO_CORSIA_VUOTA = True

ORDINI = ("attacca", "difendi", "schiva", "sposta", "passa", "ritirata", "trasforma", "annuncia")
ORDINI_FORMA = ("trasforma", "annuncia")

# poteri di corsia: valgono per la base finché è in piedi
POTERI: dict[str, str] = {
    "vulcano": "Chi colpisce questa base perde 1.",
    "tempio": "+1 energia a ogni turno.",
    "torre": "Fine turno: la torre colpisce per 2 la carta nemica più forte della corsia.",
    "sorgente": "Fine turno: +1 a ogni tua carta della corsia.",
    "fortezza": f"La base ha {VITA_BASE + 6} di vita invece di {VITA_BASE}.",
    "accademia": "Fine turno: se hai meno di 3 carte in mano, peschi una carta.",
    "dojo": "Le tue carte schierate in questa corsia entrano con +1.",
    "santuario": f"Quando cade, la rimonta dà +{RIMONTA_ENERGIA * 2} energia invece di "
    f"+{RIMONTA_ENERGIA}.",
}
TORRE = 2
NESSUN_POTERE = "-"  # corsia senza potere (per i test e le prove)
AMICI_COLPO = 1
RIVALI_COLPO = 2


class MossaNonValida(ValueError):
    pass


@dataclass(frozen=True)
class Schiera:
    carta: str  # id della carta in mano
    corsia: int
    posto: int


@dataclass(frozen=True)
class Ordine:
    tipo: str
    uid: int
    bersaglio: int | None = None  # attacca, difendi, passa: uid della carta
    corsia: int | None = None  # sposta; trasforma con il salto (facoltativo)
    posto: int | None = None  # sposta; trasforma con il salto (facoltativo)


@dataclass(frozen=True)
class Forma:
    """La forma scelta per un campione. `carta` è la carta della forma con i valori del Duello a
    basi (costo = base + supplemento, potenza = base + aumento, passiva e magnitudo della forma)."""

    carta: Carta
    supplemento: int
    aumento: int
    annuncio: bool  # True: si annuncia, si trasforma da sola all'inizio del turno dopo
    effetto: str  # al trasformarsi: salto, aoe, multi, colpo, colpo_perfora, energia, buff,
    # fronte, debole, «-»
    n: int = 0  # forza dell'effetto
    attesa: int = 1  # turni in campo prima di potersi trasformare (o annunciare)


@dataclass(frozen=True)
class Piano:
    schiera: tuple[Schiera, ...] = ()
    ordini: tuple[Ordine, ...] = ()


@dataclass
class Istanza:
    uid: int
    carta: Carta
    lato: int
    corsia: int
    posto: int
    vita: int
    entrata: int
    schivata_usata: bool = False
    ultima_usata: bool = False
    rigenerata: int = 0
    schivato_al: int = -9  # turno dell'ultima schivata (non si schiva due turni di fila)
    base: Carta | None = None  # la carta di partenza, se si è trasformata
    annuncio: int | None = None  # turno in cui ha annunciato la trasformazione
    schivata_turno: int = -1  # Ultra Istinto: turno dell'ultima schivata


@dataclass
class Base:
    potere: str
    vita: int
    contata: bool = False  # la caduta ha già dato la rimonta

    @property
    def caduta(self) -> bool:
        return self.vita <= 0


@dataclass
class Lato:
    mazzo: list[Carta]
    mano: list[Carta]
    basi: list[Base]
    energia: int = 0
    bonus: int = 0  # energia in più al prossimo turno
    cadute: list[str] = field(default_factory=list)  # id delle carte cadute, in ordine


@dataclass
class Stato:
    seed: int
    lati: list[Lato]
    poteri: list[str]
    campo: list[list[list[Istanza | None]]]  # [corsia][lato][posto]
    legami: frozenset[frozenset[str]] = frozenset()
    rivalita: frozenset[frozenset[str]] = frozenset()
    turno: int = 1
    finita: bool = False
    vincitore: int | None = None
    prossimo_uid: int = 1
    # trasformazioni: forma scelta per ogni campione (id della base -> forma) e campioni che
    # l'hanno già usata (anche solo annunciata), per lato
    forme: list[dict[str, Forma]] = field(default_factory=lambda: [{}, {}])
    usate: list[set[str]] = field(default_factory=lambda: [set(), set()])
    # solo durante la risoluzione di un turno
    protette: set[int] = field(default_factory=set)
    stordite: set[int] = field(default_factory=set)


def altro(lato: int) -> int:
    return 1 - lato


def entrata_energia(turno: int) -> int:
    return min(turno + 1, ENERGIA_MAX)


def colpo_base(potenza: int) -> int:
    return max(1, (COLPO_QUARTI * potenza + 2) // 4)


def _mezzi(m: int) -> int:
    return (m + 1) // 2


# ---------------------------------------------------------------- creazione


def nuovo(
    seed: int,
    mazzo0: list[Carta],
    mazzo1: list[Carta],
    legami: frozenset[frozenset[str]] = frozenset(),
    rivalita: frozenset[frozenset[str]] = frozenset(),
    poteri: list[str] | None = None,
    forme: list[dict[str, Forma]] | None = None,
) -> Stato:
    if len(mazzo0) != MAZZO or len(mazzo1) != MAZZO:
        raise MossaNonValida(f"servono mazzi da {MAZZO} carte")
    rng = random.Random(seed)
    if poteri is None:
        poteri = rng.sample(sorted(POTERI), CORSIE)
    if len(poteri) != CORSIE or any(p not in POTERI and p != NESSUN_POTERE for p in poteri):
        raise MossaNonValida("poteri di corsia non validi")
    lati = []
    for m in (mazzo0, mazzo1):
        mazzo = list(m)
        rng.shuffle(mazzo)
        basi = [Base(p, VITA_BASE + (6 if p == "fortezza" else 0)) for p in poteri]
        lati.append(Lato(mazzo[MANO_INIZIALE:], mazzo[:MANO_INIZIALE], basi))
    s = Stato(
        seed=seed,
        lati=lati,
        poteri=list(poteri),
        campo=[[[None] * POSTI for _ in range(2)] for _ in range(CORSIE)],
        legami=legami,
        rivalita=rivalita,
        forme=[dict(f) for f in forme] if forme else [{}, {}],
    )
    for lato in (0, 1):
        s.lati[lato].energia = _energia_del_turno(s, lato, avanzo=0)
    return s


def _energia_del_turno(s: Stato, lato: int, avanzo: int) -> int:
    L = s.lati[lato]
    tempio = sum(1 for b in L.basi if b.potere == "tempio" and not b.caduta)
    return entrata_energia(s.turno) + min(avanzo, RISERVA_MAX) + L.bonus + tempio


# ---------------------------------------------------------------- lettura


def carte_in_campo(s: Stato, lato: int | None = None) -> list[Istanza]:
    return [
        i
        for c in range(CORSIE)
        for la in ((0, 1) if lato is None else (lato,))
        for i in s.campo[c][la]
        if i is not None
    ]


def trova(s: Stato, uid: int) -> Istanza | None:
    return next((i for i in carte_in_campo(s) if i.uid == uid), None)


def alleati(s: Stato, i: Istanza) -> list[Istanza]:
    return [x for x in s.campo[i.corsia][i.lato] if x is not None and x.uid != i.uid]


def nemici(s: Stato, i: Istanza) -> list[Istanza]:
    return [x for x in s.campo[i.corsia][altro(i.lato)] if x is not None]


def di_fronte(s: Stato, i: Istanza) -> Istanza | None:
    return s.campo[i.corsia][altro(i.lato)][i.posto]


def bersaglio_naturale(s: Stato, i: Istanza) -> Istanza | None:
    """Chi colpisce la carta senza ordini: chi ha di fronte, altrimenti (con la regola della
    corsia vuota) il nemico più vicino; None = la base."""
    f = di_fronte(s, i)
    if f is not None or not BASE_SOLO_CORSIA_VUOTA:
        return f
    vicini = sorted(nemici(s, i), key=lambda x: (abs(x.posto - i.posto), x.posto))
    return vicini[0] if vicini else None


def amici(s: Stato, a: Carta, b: Carta) -> bool:
    return frozenset({a.base_id, b.base_id}) in s.legami


def rivali(s: Stato, a: Carta, b: Carta) -> bool:
    return frozenset({a.base_id, b.base_id}) in s.rivalita


def colpo(s: Stato, i: Istanza, bersaglio: Istanza | None) -> int:
    """Il colpo che la carta porta a fine turno (al bersaglio indicato, se è una carta)."""
    c, m = i.carta, i.carta.magnitudo
    n = colpo_base(i.vita)
    if c.passiva == "crit":
        n += 2 * m if not alleati(s, i) else m
    if c.passiva == "rage":
        mia, sua = s.lati[i.lato].basi[i.corsia], s.lati[altro(i.lato)].basi[i.corsia]
        if mia.vita < sua.vita:
            n += m
    if c.passiva == "laststand" and s.turno >= 5:
        n += m
    if c.passiva == "maledetto":
        n += m
    if c.passiva == "orgoglio" and any(e.vita > i.vita for e in nemici(s, i)):
        n += m
    if c.passiva == "ego":
        n += max(0, c.potenza - i.vita) // 3
    for a in alleati(s, i):
        if a.carta.passiva == "aura_atk":
            n += 1
        if amici(s, c, a.carta):
            n += AMICI_COLPO
    if bersaglio is not None and rivali(s, c, bersaglio.carta):
        n += RIVALI_COLPO
    return max(1, n)


def costo_piano(s: Stato, lato: int, piano: Piano) -> int:
    mano = {c.id: c for c in s.lati[lato].mano}
    n = sum(mano[x.carta].costo for x in piano.schiera if x.carta in mano)
    for o in piano.ordini:
        if o.tipo in ORDINI_FORMA and (i := trova(s, o.uid)) and (f := forma_di(s, i)):
            n += f.supplemento
    return n


def originale(i: Istanza) -> Carta:
    """La carta di partenza (quella che torna in mano o nel mazzo)."""
    return i.base or i.carta


def forma_di(s: Stato, i: Istanza) -> Forma | None:
    """La forma che la carta può ancora prendere, se è un campione che non l'ha già usata."""
    if i.base is not None or i.annuncio is not None:
        return None
    if i.carta.id in s.usate[i.lato]:
        return None
    return s.forme[i.lato].get(i.carta.id)


def motivo_forma(s: Stato, i: Istanza, tipo: str) -> str | None:
    """Perché la carta non può ricevere l'ordine «trasforma»/«annuncia» (None: può)."""
    f = forma_di(s, i)
    if f is None:
        return "questa carta non ha una forma da prendere"
    if s.turno - i.entrata < f.attesa:
        return (
            f"serve stare in campo da {f.attesa} turni"
            if f.attesa > 1
            else ("serve stare in campo dal turno prima")
        )
    if f.annuncio != (tipo == "annuncia"):
        return "questa forma si annuncia" if f.annuncio else "questa forma non si annuncia"
    return None


# ---------------------------------------------------------------- validazione


def valida(s: Stato, lato: int, piano: Piano) -> None:
    if s.finita:
        raise MossaNonValida("la partita è finita")
    L = s.lati[lato]
    # ordini: sulle proprie carte già in campo, uno per carta, al massimo due
    if len(piano.ordini) > ORDINI_PER_TURNO:
        raise MossaNonValida(f"al massimo {ORDINI_PER_TURNO} ordini per turno")
    if len({o.uid for o in piano.ordini}) != len(piano.ordini):
        raise MossaNonValida("un solo ordine per carta")
    occupati = {(c, p) for c in range(CORSIE) for p in range(POSTI) if s.campo[c][lato][p]}
    for o in piano.ordini:
        i = trova(s, o.uid)
        if o.tipo not in ORDINI:
            raise MossaNonValida("ordine sconosciuto")
        if i is None or i.lato != lato:
            raise MossaNonValida("gli ordini si danno alle proprie carte in campo")
        if o.tipo in ORDINI_FORMA:
            if (motivo := motivo_forma(s, i, o.tipo)) is not None:
                raise MossaNonValida(motivo)
            if o.corsia is not None or o.posto is not None:
                f = forma_di(s, i)
                assert f is not None
                if f.effetto != "salto" or o.corsia is None or o.posto is None:
                    raise MossaNonValida("solo questa forma può balzare")
                if abs(o.corsia - i.corsia) != 1 or not (0 <= o.corsia < CORSIE):
                    raise MossaNonValida("si balza in una corsia vicina")
                if not (0 <= o.posto < POSTI) or (o.corsia, o.posto) in occupati:
                    raise MossaNonValida("posto occupato")
                occupati.add((o.corsia, o.posto))
        if o.tipo == "schiva" and i.schivato_al == s.turno - 1:
            raise MossaNonValida("non si schiva due turni di fila")
        if o.tipo == "attacca":
            b = trova(s, o.bersaglio) if o.bersaglio is not None else None
            if b is None or b.lato == lato or b.corsia != i.corsia:
                raise MossaNonValida("si attacca un nemico della stessa corsia")
        elif o.tipo in ("difendi", "passa"):
            b = trova(s, o.bersaglio) if o.bersaglio is not None else None
            if b is None or b.lato != lato or b.corsia != i.corsia or b.uid == i.uid:
                raise MossaNonValida("serve un alleato della stessa corsia")
        elif o.tipo == "sposta":
            if o.corsia is None or o.posto is None or abs(o.corsia - i.corsia) != 1:
                raise MossaNonValida("si sposta in una corsia vicina")
            if not (0 <= o.corsia < CORSIE and 0 <= o.posto < POSTI):
                raise MossaNonValida("posto non valido")
            if (o.corsia, o.posto) in occupati:
                raise MossaNonValida("posto occupato")
            occupati.add((o.corsia, o.posto))
    # chi esce o si sposta libera il suo posto
    for o in piano.ordini:
        if o.tipo in ("sposta", "passa", "ritirata") or (
            o.tipo == "trasforma" and o.corsia is not None
        ):
            i = trova(s, o.uid)
            assert i is not None
            occupati.discard((i.corsia, i.posto))
    # schieramento
    mano = [c.id for c in L.mano]
    for x in piano.schiera:
        if x.carta not in mano:
            raise MossaNonValida("carta non in mano")
        mano.remove(x.carta)
        if not (0 <= x.corsia < CORSIE and 0 <= x.posto < POSTI):
            raise MossaNonValida("posto non valido")
        if (x.corsia, x.posto) in occupati:
            raise MossaNonValida("posto occupato")
        occupati.add((x.corsia, x.posto))
    if costo_piano(s, lato, piano) > L.energia:
        raise MossaNonValida("energia insufficiente")


# ---------------------------------------------------------------- danni


def _cade(s: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    if s.campo[i.corsia][i.lato][i.posto] is not i:
        return
    s.campo[i.corsia][i.lato][i.posto] = None
    L = s.lati[i.lato]
    L.mazzo.append(originale(i))  # torna in fondo al mazzo, intera (e senza forma)
    L.cadute.append(originale(i).id)
    ev.append({"t": "cade", "uid": i.uid, "lato": i.lato, "corsia": i.corsia})


def _danno(s: Stato, b: Istanza, n: int, ev: list[dict[str, Any]], perfora: bool = False) -> int:
    """Infligge n danni a b; restituisce i danni andati a segno."""
    if b.uid in s.protette:
        ev.append({"t": "danno", "uid": b.uid, "n": 0, "protetta": True})
        return 0
    if b.carta.passiva == "ultra" and b.schivata_turno != s.turno:
        b.schivata_turno = s.turno
        ev.append({"t": "danno", "uid": b.uid, "n": 0, "schivata": True})
        return 0
    if b.carta.passiva == "dodge" and not b.schivata_usata:
        b.schivata_usata = True
        ev.append({"t": "danno", "uid": b.uid, "n": 0, "schivata": True})
        return 0
    if b.carta.passiva == "armor" and not perfora:
        n = max(1, n - b.carta.magnitudo)
    if b.vita - n <= 0 and b.carta.passiva == "laststand" and not b.ultima_usata:
        b.ultima_usata = True
        n = b.vita - 1
    b.vita -= n
    ev.append({"t": "danno", "uid": b.uid, "n": n, "vita": b.vita})
    if b.vita <= 0:
        _cade(s, b, ev)
    return n


def _cura(i: Istanza, n: int, ev: list[dict[str, Any]]) -> None:
    if n > 0:
        i.vita += n
        ev.append({"t": "cura", "uid": i.uid, "n": n, "vita": i.vita})


def _danno_base(s: Stato, lato: int, corsia: int, n: int, ev: list[dict[str, Any]]) -> None:
    base = s.lati[lato].basi[corsia]
    if base.caduta or n <= 0:
        return
    if s.turno >= ASSEDIO_DAL:
        n *= 2
    base.vita -= n
    ev.append({"t": "base", "lato": lato, "corsia": corsia, "n": n, "vita": max(base.vita, 0)})


def _forti(xs: list[Istanza]) -> list[Istanza]:
    return sorted(xs, key=lambda x: (-x.vita, x.uid))


def _deboli(xs: list[Istanza]) -> list[Istanza]:
    return sorted(xs, key=lambda x: (x.vita, x.uid))


# ---------------------------------------------------------------- effetti all'ingresso


def _al_rivelarsi(s: Stato, i: Istanza, ev: list[dict[str, Any]]) -> None:
    c, m = i.carta, i.carta.magnitudo
    eff = c.mossa
    nem = nemici(s, i)
    tutti_nem = carte_in_campo(s, altro(i.lato))
    if eff == "strike":
        _cura(i, 2 * m, ev)
    elif eff == "pierce":
        _cura(i, m, ev)
    elif eff == "heal":
        if deb := _deboli([i, *alleati(s, i)]):
            _cura(deb[0], m + 1, ev)
    elif eff == "stun":
        for b in _forti(nem)[:1]:
            s.stordite.add(b.uid)
            _danno(s, b, m + 1, ev)
    elif eff == "multi":
        for b in _forti(tutti_nem)[:3]:
            _danno(s, b, 1, ev)
    elif eff == "aoe":
        for b in list(nem):
            _danno(s, b, _mezzi(m), ev)
    elif eff == "execute":
        if deb := _deboli(nem):
            if deb[0].vita <= 2 * m + 1 and deb[0].uid not in s.protette:
                ev.append({"t": "esegue", "uid": deb[0].uid})
                _cade(s, deb[0], ev)
            else:
                _danno(s, deb[0], m + 1, ev)
    elif eff in ("haste",):
        s.lati[i.lato].bonus += 1
    elif eff == "revive":
        L = s.lati[i.lato]
        ripresa = next(
            (cid for cid in reversed(L.cadute) if any(x.id == cid for x in L.mazzo)), None
        )
        if ripresa is not None and len(L.mano) < MANO_MAX:
            carta = next(x for x in L.mazzo if x.id == ripresa)
            L.mazzo.remove(carta)
            L.mano.append(carta)
            ev.append({"t": "ripresa", "lato": i.lato, "carta": carta.id})
        else:
            L.bonus += 1
    elif eff == "snipe":
        for b in _forti(tutti_nem)[:1]:
            _danno(s, b, m + 1, ev)
    elif eff == "healall":
        for a in carte_in_campo(s, i.lato):
            if a.uid != i.uid:
                _cura(a, _mezzi(m), ev)
    elif eff == "drain":
        for b in _forti(nem)[:1]:
            _cura(i, _danno(s, b, m, ev), ev)
    elif eff == "barrier":
        for a in [i, *alleati(s, i)]:
            s.protette.add(a.uid)
        ev.append({"t": "barriera", "lato": i.lato, "corsia": i.corsia})
    elif eff == "debuff":
        for b in list(tutti_nem):
            _danno(s, b, _mezzi(m), ev)
    elif eff == "buff":
        for a in alleati(s, i):
            _cura(a, m, ev)
    if c.passiva == "energy":
        s.lati[i.lato].bonus += 1
    if c.passiva == "thorns":
        for b in list(nem):
            _danno(s, b, 1, ev)


# ---------------------------------------------------------------- trasformazioni


def _trasforma(s: Stato, i: Istanza, f: Forma, o: Ordine | None, ev: list[dict[str, Any]]) -> None:
    s.usate[i.lato].add(i.carta.id)
    i.base, i.carta = i.carta, f.carta
    i.vita += f.aumento
    ev.append({"t": "trasforma", "uid": i.uid, "lato": i.lato, "forma": f.carta.id,
               "nome": f.carta.forma, "n": f.aumento, "vita": i.vita})  # fmt: skip
    nem = nemici(s, i)
    if f.effetto == "salto" and o is not None and o.corsia is not None and o.posto is not None:
        if s.campo[o.corsia][i.lato][o.posto] is None:
            s.campo[i.corsia][i.lato][i.posto] = None
            ev.append({"t": "sposta", "uid": i.uid, "da": i.corsia, "a": o.corsia})
            i.corsia, i.posto = o.corsia, o.posto
            s.campo[i.corsia][i.lato][i.posto] = i
    elif f.effetto == "aoe":
        for b in list(nem):
            _danno(s, b, f.n, ev)
    elif f.effetto == "multi":
        for b in _forti(carte_in_campo(s, altro(i.lato)))[:3]:
            _danno(s, b, f.n, ev)
    elif f.effetto in ("colpo", "colpo_perfora"):
        for b in _forti(nem)[:1]:
            _danno(s, b, f.n, ev, perfora=f.effetto == "colpo_perfora")
    elif f.effetto == "energia":
        s.lati[i.lato].bonus += 1
    elif f.effetto == "buff":
        for a in alleati(s, i):
            _cura(a, f.n, ev)
    elif f.effetto == "fronte":
        if (fronte := di_fronte(s, i)) is not None:
            _danno(s, fronte, f.n, ev)
    elif f.effetto == "debole":
        for b in _deboli(nem)[:1]:
            _danno(s, b, f.n, ev)


def _trasformazioni(s: Stato, piani: tuple[Piano, Piano], ev: list[dict[str, Any]]) -> None:
    for x in carte_in_campo(s):
        if x.annuncio is not None and x.annuncio < s.turno and x.base is None:
            if (fa := s.forme[x.lato].get(x.carta.id)) is not None:
                _trasforma(s, x, fa, None, ev)
    for lato in (0, 1):
        for o in piani[lato].ordini:
            i = trova(s, o.uid)
            if i is None or o.tipo not in ORDINI_FORMA or (f := forma_di(s, i)) is None:
                continue
            s.usate[lato].add(i.carta.id)
            if o.tipo == "annuncia":
                i.annuncio = s.turno
                ev.append({"t": "annuncia", "uid": i.uid, "lato": lato, "forma": f.carta.id,
                           "nome": f.carta.forma})  # fmt: skip
            else:
                _trasforma(s, i, f, o, ev)


# ---------------------------------------------------------------- il turno


def gioca_turno(s: Stato, piano0: Piano, piano1: Piano) -> list[dict[str, Any]]:
    piani = (piano0, piano1)
    for lato in (0, 1):
        valida(s, lato, piani[lato])
    ev: list[dict[str, Any]] = [{"t": "turno", "turno": s.turno}]
    s.protette, s.stordite = set(), set()
    spesa = [costo_piano(s, lato, piani[lato]) for lato in (0, 1)]
    for lato in (0, 1):
        s.lati[lato].bonus = 0

    # 0. trasformazioni: prima chi aveva annunciato il turno prima, poi gli ordini del turno
    _trasformazioni(s, piani, ev)

    # 1. ordini di movimento: ritirata, passa il potere, sposta
    spostate: set[int] = set()
    for lato in (0, 1):
        for o in piani[lato].ordini:
            i = trova(s, o.uid)
            if i is None:
                continue
            if o.tipo == "ritirata":
                s.campo[i.corsia][lato][i.posto] = None
                L = s.lati[lato]
                if len(L.mano) < MANO_MAX:
                    L.mano.append(originale(i))
                else:
                    L.mazzo.append(originale(i))
                L.bonus += 1
                ev.append({"t": "ritirata", "uid": i.uid, "lato": lato})
            elif o.tipo == "passa":
                dest = trova(s, o.bersaglio) if o.bersaglio is not None else None
                if dest is None:
                    continue
                dono = i.vita if amici(s, i.carta, dest.carta) else i.vita // 2
                s.campo[i.corsia][lato][i.posto] = None
                s.lati[lato].mazzo.append(originale(i))
                ev.append({"t": "passa", "uid": i.uid, "a": dest.uid, "n": dono})
                _cura(dest, dono, ev)
            elif o.tipo == "sposta":
                assert o.corsia is not None and o.posto is not None
                s.campo[i.corsia][lato][i.posto] = None
                ev.append({"t": "sposta", "uid": i.uid, "da": i.corsia, "a": o.corsia})
                i.corsia, i.posto = o.corsia, o.posto
                s.campo[i.corsia][lato][i.posto] = i
                spostate.add(i.uid)

    # 2. schieramento: le carte si rivelano (prima chi colpisce per primo, poi a turno)
    nuove: list[Istanza] = []
    for lato in (0, 1):
        L = s.lati[lato]
        for x in piani[lato].schiera:
            carta = next(c for c in L.mano if c.id == x.carta)
            L.mano.remove(carta)
            vita = carta.potenza + (1 if s.poteri[x.corsia] == "dojo" and
                                     not L.basi[x.corsia].caduta else 0)  # fmt: skip
            i = Istanza(s.prossimo_uid, carta, lato, x.corsia, x.posto, vita, s.turno)
            s.prossimo_uid += 1
            s.campo[x.corsia][lato][x.posto] = i
            nuove.append(i)
            ev.append({"t": "schiera", "uid": i.uid, "lato": lato, "corsia": x.corsia,
                       "posto": x.posto, "carta": carta.id, "vita": vita})  # fmt: skip
    primo = s.turno % 2
    nuove.sort(key=lambda i: (i.carta.passiva != "firststrike", i.lato != primo, i.uid))
    for i in nuove:
        if s.campo[i.corsia][i.lato][i.posto] is i:
            _al_rivelarsi(s, i, ev)

    # 3. ordini di combattimento
    difese: dict[int, int] = {}  # protetto -> difensore
    fermi: set[int] = set(spostate)  # chi si sposta, schiva o difende non attacca
    schive: set[int] = set()
    mira: dict[int, int] = {}
    for lato in (0, 1):
        for o in piani[lato].ordini:
            i = trova(s, o.uid)
            if i is None or i.uid in s.stordite:
                continue
            if o.tipo == "difendi" and o.bersaglio is not None and trova(s, o.bersaglio):
                difese[o.bersaglio] = i.uid
                fermi.add(i.uid)
            elif o.tipo == "schiva":
                schive.add(i.uid)
                i.schivato_al = s.turno
                fermi.add(i.uid)
            elif o.tipo == "attacca" and o.bersaglio is not None:
                mira[i.uid] = o.bersaglio
            if o.tipo in ("difendi", "schiva", "attacca"):
                ev.append({"t": "ordine", "tipo": o.tipo, "uid": i.uid, "lato": lato,
                           "bersaglio": o.bersaglio})  # fmt: skip

    # 4. combattimento: prima chi colpisce per primo, poi tutti gli altri insieme
    attaccanti = [i for i in carte_in_campo(s) if i.uid not in fermi and i.uid not in s.stordite]
    primi = [i for i in attaccanti if i.carta.passiva == "firststrike"]
    secondi = [i for i in attaccanti if i.carta.passiva != "firststrike"]
    for gruppo in (primi, secondi):
        colpi = []
        for i in gruppo:
            if s.campo[i.corsia][i.lato][i.posto] is not i:
                continue  # caduta prima di colpire
            bers = trova(s, mira[i.uid]) if i.uid in mira else None
            if bers is None or bers.corsia != i.corsia:
                bers = bersaglio_naturale(s, i)
            colpi.append((i, bers, colpo(s, i, bers)))
        for i, bers, n in colpi:
            _risolvi_colpo(s, i, bers, n, difese, schive, ev)

    # 5. fine turno
    for i in carte_in_campo(s):
        p, m = i.carta.passiva, i.carta.magnitudo
        if p == "regen" and i.rigenerata < m:
            i.rigenerata += 1
            _cura(i, 1, ev)
        if p == "maledetto":
            i.vita -= 1
            ev.append({"t": "danno", "uid": i.uid, "n": 1, "vita": i.vita, "maledetto": True})
            if i.vita <= 0:
                _cade(s, i, ev)
    for c in range(CORSIE):
        for lato in (0, 1):
            base = s.lati[lato].basi[c]
            if base.caduta:
                continue
            if base.potere == "torre":
                if f := _forti([x for x in s.campo[c][altro(lato)] if x is not None]):
                    ev.append({"t": "potere", "potere": "torre", "lato": lato, "corsia": c})
                    _danno(s, f[0], TORRE, ev)
            elif base.potere == "sorgente":
                for mia in s.campo[c][lato]:
                    if mia is not None:
                        _cura(mia, 1, ev)
            elif base.potere == "accademia":
                L = s.lati[lato]
                if len(L.mano) < 3 and L.mazzo:
                    L.mano.append(L.mazzo.pop(0))
                    ev.append({"t": "potere", "potere": "accademia", "lato": lato, "corsia": c})

    # 6. basi cadute, rimonta, fine partita
    for lato in (0, 1):
        L = s.lati[lato]
        for c, base in enumerate(L.basi):
            if base.caduta and not base.contata:
                base.contata = True
                L.bonus += RIMONTA_ENERGIA * (2 if base.potere == "santuario" else 1)
                if L.mazzo and len(L.mano) < MANO_MAX:
                    L.mano.append(L.mazzo.pop(0))
                ev.append({"t": "caduta_base", "lato": lato, "corsia": c})
    cadute = [sum(b.caduta for b in s.lati[lato].basi) for lato in (0, 1)]
    if max(cadute) >= 2 or s.turno >= TURNI_MAX:
        _fine(s, cadute, ev)
        return ev

    # 7. turno seguente: energia (con la riserva) e una carta
    s.turno += 1
    for lato in (0, 1):
        L = s.lati[lato]
        avanzo = L.energia - spesa[lato]
        L.energia = _energia_del_turno(s, lato, avanzo)
        if L.mazzo and len(L.mano) < MANO_MAX:
            L.mano.append(L.mazzo.pop(0))
    return ev


def _risolvi_colpo(
    s: Stato,
    i: Istanza,
    bers: Istanza | None,
    n: int,
    difese: dict[int, int],
    schive: set[int],
    ev: list[dict[str, Any]],
) -> None:
    nemico = altro(i.lato)
    perfora = i.carta.mossa == "pierce" or i.carta.passiva == "perfora"
    if bers is None:
        base = s.lati[nemico].basi[i.corsia]
        if not base.caduta:
            ev.append({"t": "colpo", "uid": i.uid, "base": True, "n": n})
            _danno_base(s, nemico, i.corsia, n, ev)
            if base.potere == "vulcano":
                _danno(s, i, 1, ev)
        return
    if bers.uid in difese and not perfora:
        d = trova(s, difese[bers.uid])
        if d is not None and d.corsia == bers.corsia:
            ev.append({"t": "difende", "uid": d.uid, "per": bers.uid})
            bers = d
    ev.append({"t": "colpo", "uid": i.uid, "bersaglio": bers.uid, "n": n})
    if bers.uid in schive:  # schiva la carta, ma il colpo passa oltre e va alla base
        ev.append({"t": "danno", "uid": bers.uid, "n": 0, "schivata": True})
        _danno_base(s, nemico, i.corsia, n, ev)
        return
    vivo = s.campo[bers.corsia][bers.lato][bers.posto] is bers
    prima = max(bers.vita, 0) if vivo else 0
    fatti = _danno(s, bers, n, ev, perfora) if vivo else 0
    if bers.carta.passiva == "thorns" and fatti:
        _danno(s, i, 1, ev)
    if i.carta.passiva == "lifesteal" and fatti:
        _cura(i, fatti // 2, ev)
    caduto = s.campo[bers.corsia][bers.lato][bers.posto] is not bers
    if caduto and n > prima:  # il colpo che sfonda
        _danno_base(s, nemico, i.corsia, n - prima, ev)


def _fine(s: Stato, cadute: list[int], ev: list[dict[str, Any]]) -> None:
    s.finita = True
    if cadute[0] != cadute[1] and max(cadute) >= 2:
        s.vincitore = 0 if cadute[1] > cadute[0] else 1
    else:
        vita = [sum(max(b.vita, 0) for b in s.lati[lato].basi) for lato in (0, 1)]
        s.vincitore = None if vita[0] == vita[1] else (0 if vita[0] > vita[1] else 1)
    ev.append({"t": "fine", "vincitore": s.vincitore})


# ---------------------------------------------------------------- testi degli effetti


def descr_mossa(eff: str, m: int) -> str:
    return {
        "strike": f"All'ingresso: +{2 * m} a questa carta.",
        "pierce": f"All'ingresso: +{m}. I suoi colpi passano difese e armature.",
        "heal": f"All'ingresso: +{m + 1} all'alleato più debole della corsia.",
        "stun": f"All'ingresso: {m + 1} danni al nemico più forte della corsia, che in questo "
        "turno non attacca e perde il suo ordine.",
        "multi": "All'ingresso: 1 danno alle 3 carte nemiche più forti.",
        "aoe": f"All'ingresso: {_mezzi(m)} danni a ogni nemico della corsia.",
        "execute": f"All'ingresso: elimina il nemico più debole della corsia se ha {2 * m + 1} "
        f"o meno, altrimenti gli fa {m + 1} danni.",
        "haste": "All'ingresso: +1 energia al prossimo turno.",
        "revive": "All'ingresso: riprendi in mano l'ultima tua carta caduta; se non ce ne "
        "sono, +1 energia al prossimo turno.",
        "snipe": f"All'ingresso: {m + 1} danni alla carta nemica più forte del campo.",
        "healall": f"All'ingresso: +{_mezzi(m)} a tutte le tue altre carte.",
        "drain": f"All'ingresso: {m} danni al nemico più forte della corsia e altrettanta vita "
        "a questa carta.",
        "barrier": "All'ingresso: in questo turno le tue carte della corsia non subiscono danni.",
        "debuff": f"All'ingresso: {_mezzi(m)} danni a tutte le carte nemiche.",
        "buff": f"All'ingresso: +{m} alle tue altre carte della corsia.",
    }.get(eff, "")


def descr_passiva(eff: str, m: int) -> str:
    return {
        "aura_atk": "Le tue altre carte della corsia colpiscono con +1.",
        "crit": f"Colpisce con +{m}; con +{2 * m} se è la sola tua carta nella corsia.",
        "firststrike": "Colpisce per prima: se elimina il bersaglio, non viene colpita da lui.",
        "armor": f"Ogni colpo che riceve fa {m} danni in meno (almeno 1).",
        "energy": "All'ingresso: +1 energia al prossimo turno.",
        "rage": f"Colpisce con +{m} se la tua base della corsia ha meno vita di quella nemica.",
        "laststand": f"Dal turno 5 colpisce con +{m}. La prima volta che cadrebbe resta a 1.",
        "dodge": "Il primo colpo o effetto che la raggiunge va a vuoto.",
        "regen": f"Fine turno: +1 (al massimo +{m} in tutto).",
        "lifesteal": "Recupera metà dei danni che fa.",
        "thorns": "All'ingresso: 1 danno a ogni nemico della corsia. Chi la colpisce subisce 1.",
        "perfora": "I suoi colpi passano difese e armature.",
        "maledetto": f"Colpisce con +{m}, ma a fine turno perde 1.",
        "orgoglio": f"Colpisce con +{m} se nella corsia c'è un nemico più forte.",
        "ego": "Più è ferita più colpisce forte: +1 ogni 3 vita persa.",
        "ultra": "In ogni turno il primo colpo o effetto che la raggiunge va a vuoto.",
    }.get(eff, "")


def descr_effetto_forma(f: Forma) -> str:
    """Cosa succede quando la carta prende la forma."""
    return {
        "salto": "Può balzare in un posto libero di una corsia vicina.",
        "aoe": f"{f.n} danni a ogni nemico della corsia.",
        "multi": f"{f.n} danno alle 3 carte nemiche più forti.",
        "colpo": f"{f.n} danni al nemico più forte della corsia.",
        "colpo_perfora": f"{f.n} danni al nemico più forte della corsia, che passano le difese.",
        "energia": "+1 energia al prossimo turno.",
        "buff": f"+{f.n} alle tue altre carte della corsia.",
        "fronte": f"{f.n} danni al nemico di fronte.",
        "debole": f"{f.n} danni al nemico più debole della corsia.",
    }.get(f.effetto, "")
