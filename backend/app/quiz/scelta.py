"""Scelta dei bersagli dei quiz senza ripetizioni. Funzioni pure.

Si risponde con il nome dell'anime, senza la stagione: per chi gioca due stagioni della stessa
serie sono «la stessa cosa». Perciò si sorteggia prima la serie e poi una sua stagione (prima una
serie con 7 stagioni usciva 7 volte più spesso) e non si ripropone ciò che è già uscito finché non
è passato tutto il resto.
"""

import hashlib
import random
from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

Voce = dict[str, Any]
Chiave = Callable[[Voce], int]


def chiave_serie(t: Voce) -> int:
    """La serie di un anime (o di una sigla, che porta i dati del suo anime)."""
    s = t.get("serie")
    return int(s if s is not None else t["id"])


def chiave_id(t: Voce) -> int:
    return int(t["id"])


def chiave_di(gioco: str) -> Chiave:
    """Che cosa conta come «già uscito»: il personaggio, oppure tutta la serie dell'anime."""
    return chiave_id if gioco == "personaggio" else chiave_serie


def gruppi(pool: Sequence[Voce], chiave: Chiave) -> dict[int, list[Voce]]:
    out: dict[int, list[Voce]] = {}
    for t in pool:
        out.setdefault(chiave(t), []).append(t)
    return out


def scegli(pool: Sequence[Voce], chiave: Chiave, visti: Sequence[int], rng: random.Random) -> Voce:
    """Un bersaglio a caso tra quelli non ancora usciti.

    `visti` sono le chiavi già uscite, dalla più vecchia alla più recente. Quando è uscito tutto
    si dimentica la metà più vecchia, così le ultime uscite restano escluse.
    """
    g = gruppi(pool, chiave)
    recenti = list(visti)
    while True:
        esclusi = set(recenti)
        liberi = [k for k in g if k not in esclusi]
        if liberi:
            break
        recenti = recenti[(len(recenti) + 1) // 2 :]
    return rng.choice(g[rng.choice(liberi)])


def campione(
    pool: Sequence[Voce], chiave: Chiave, n: int, visti: Sequence[int], rng: random.Random
) -> list[Voce]:
    """`n` bersagli per una partita: mai due della stessa serie finché ce ne sono altre.

    Prima ciò che non è ancora uscito, poi il resto partendo da ciò che è uscito più tempo fa.
    """
    g = gruppi(pool, chiave)
    ultimo = {k: i for i, k in enumerate(visti)}  # posizione dell'uscita più recente
    nuovi = [k for k in g if k not in ultimo]
    rng.shuffle(nuovi)
    ordine = nuovi + sorted((k for k in g if k in ultimo), key=lambda k: ultimo[k])
    out = [rng.choice(g[k]) for k in ordine[:n]]
    while len(out) < n and len(out) < len(pool):  # più domande che serie: si completa a caso
        resto = [t for t in pool if t not in out]
        out.append(rng.choice(resto))
    return out


def del_giorno(gioco: str, day: str, pool: Sequence[Voce], chiave: Chiave, segreto: bytes) -> Voce:
    """Il bersaglio di una data: ogni serie esce una volta sola prima che il giro ricominci.

    I giorni sono divisi in giri lunghi quanto il numero di serie; ogni giro ha un suo ordine
    mescolato (imprevedibile senza il segreto). A ogni giro la serie propone una stagione diversa.
    """
    g = gruppi(pool, chiave)
    ordine = sorted(g)
    giro, pos = divmod(date.fromisoformat(day).toordinal(), len(ordine))
    random.Random(segreto + f":{gioco}:giro:{giro}".encode()).shuffle(ordine)
    membri = g[ordine[pos]]
    h = hashlib.sha256(segreto + f":{gioco}:{ordine[pos]}".encode()).digest()
    return membri[(giro + h[0]) % len(membri)]
