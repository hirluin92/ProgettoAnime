"""Duello sperimentale, upgrade D «Rivincita e mercato»: serie al meglio delle tre.

Due tipi di serie, da confrontare:
- «fissi»: tre partite con gli stessi mazzi;
- «mercato»: fra una partita e l'altra si vedono tre rinforzi (uguali per entrambi) e ognuno
  può fare al massimo un cambio: toglie una carta del suo mazzo e prende un rinforzo. I cambi
  si scelgono in segreto e si scoprono all'inizio della partita dopo.

Funzioni pure: ricevono dati e restituiscono dati.
"""

import random
from dataclasses import dataclass, field

PARTITE = 3  # al meglio delle tre
VINCE_CON = 2
RINFORZI = 3
CAMBI_PER_PAUSA = 1

TIPI = ("fissi", "mercato")


class CambioNonValido(ValueError):
    pass


@dataclass
class Partita:
    vincitore: str | None  # id del giocatore, None = pareggio
    cambi: dict[str, tuple[str, str]] = field(default_factory=dict)  # prima di questa partita


@dataclass
class Serie:
    tipo: str
    mazzi: dict[str, list[str]]  # giocatore -> mazzo attuale (copia: l'originale non cambia)
    partite: list[Partita] = field(default_factory=list)
    rinforzi: list[str] = field(default_factory=list)  # visibili nella pausa
    scelte: dict[str, tuple[str, str] | None] = field(default_factory=dict)  # segrete
    cambi_prossima: dict[str, tuple[str, str]] = field(default_factory=dict)


def nuova(tipo: str, mazzi: dict[str, list[str]]) -> Serie:
    if tipo not in TIPI:
        raise ValueError(f"tipo di serie sconosciuto: {tipo}")
    return Serie(tipo, {pid: list(ids) for pid, ids in mazzi.items()})


def vittorie(s: Serie) -> dict[str, int]:
    out = dict.fromkeys(s.mazzi, 0)
    for p in s.partite:
        if p.vincitore in out:
            out[p.vincitore] += 1
    return out


def finita(s: Serie) -> bool:
    return len(s.partite) >= PARTITE or max(vittorie(s).values(), default=0) >= VINCE_CON


def vincitore(s: Serie) -> str | None:
    """Chi ha vinto la serie (None finché non è finita, o in caso di parità)."""
    if not finita(s):
        return None
    v = sorted(vittorie(s).items(), key=lambda x: -x[1])
    if len(v) > 1 and v[0][1] == v[1][1]:
        return None
    return v[0][0]


def proponi_rinforzi(s: Serie, seed: int, candidati: list[str]) -> list[str]:
    """Tre rinforzi a caso fra i candidati che non stanno già in un mazzo della serie."""
    dentro = {c for ids in s.mazzi.values() for c in ids}
    liberi = sorted(c for c in set(candidati) if c not in dentro)
    return random.Random(seed).sample(liberi, min(RINFORZI, len(liberi)))


def registra(s: Serie, vincitore: str | None, seed: int, candidati: list[str]) -> None:
    """Fine di una partita: risultato, poi (se la serie continua col mercato) i rinforzi."""
    s.partite.append(Partita(vincitore, dict(s.cambi_prossima)))
    s.cambi_prossima = {}
    s.scelte = {}
    s.rinforzi = []
    if s.tipo == "mercato" and not finita(s):
        s.rinforzi = proponi_rinforzi(s, seed, candidati)


def in_pausa_mercato(s: Serie) -> bool:
    return s.tipo == "mercato" and bool(s.partite) and not finita(s)


def scegli(s: Serie, pid: str, tolta: str | None, presa: str | None) -> None:
    """La scelta (segreta) di un giocatore nella pausa: un cambio oppure nessuno."""
    if not in_pausa_mercato(s):
        raise CambioNonValido("ora non c'è il mercato")
    if pid not in s.mazzi:
        raise CambioNonValido("non giochi questa serie")
    if tolta is None and presa is None:
        s.scelte[pid] = None
        return
    if tolta is None or presa is None:
        raise CambioNonValido("un cambio vuole una carta da togliere e un rinforzo da prendere")
    if tolta not in s.mazzi[pid]:
        raise CambioNonValido("la carta da togliere non è nel tuo mazzo")
    if presa not in s.rinforzi:
        raise CambioNonValido("si può prendere solo uno dei rinforzi mostrati")
    if presa in s.mazzi[pid]:
        raise CambioNonValido("quella carta è già nel tuo mazzo")
    s.scelte[pid] = (tolta, presa)


def applica(s: Serie) -> dict[str, tuple[str, str]]:
    """Inizio della partita dopo: i cambi scelti entrano nei mazzi e diventano pubblici."""
    cambi = {pid: c for pid, c in s.scelte.items() if c is not None}
    for pid, (tolta, presa) in cambi.items():
        s.mazzi[pid] = [presa if c == tolta else c for c in s.mazzi[pid]]
    s.cambi_prossima = cambi
    s.scelte = {}
    s.rinforzi = []
    return cambi
