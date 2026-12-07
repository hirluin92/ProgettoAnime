"""Misure del Duello a basi (milestone 62). Uso, dalla cartella backend:
    uv run python ../scripts/misura_basi.py [--partite N] [--parte durata|ordini|poteri|tutto]

Mazzi da 12 carte presi a caso dal catalogo (senza forme), CPU euristica contro CPU euristica.
- durata: turni medi, 9 partite su 10 entro, finite al limite, rimonte (vince chi dopo il turno 4
  aveva meno vita nelle basi), carte cadute, carte pescate, uso degli ordini;
- ordini: CPU con tutti gli ordini contro la stessa CPU senza un ordine (sopra 50: l'ordine serve;
  vicino a 50: non conta), e senza nessun ordine; anche la riserva di energia;
- poteri: durata e rimonte con ciascun potere di corsia su tutte e tre le corsie.
"""

import argparse
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.data_loader import load_carte_duello  # noqa: E402
from app.duello import basi as B  # noqa: E402
from app.duello.ai_basi import piano_cpu, piano_pensato  # noqa: E402
from app.duello_api import _legami  # noqa: E402

CARTE = sorted((c for c in load_carte_duello().values() if c.forma is None), key=lambda c: c.id)
LEGAMI, RIVALI = _legami()


def mazzi(seed: int) -> tuple[list, list]:  # type: ignore[type-arg]
    r = random.Random(10_000 + seed)
    return r.sample(CARTE, B.MAZZO), r.sample(CARTE, B.MAZZO)


SOLO: tuple[str, ...] = ()  # --solo: misura solo questi ordini
PENSA = True  # CPU che prova le alternative (False: solo euristica)


def gioca_cpu(s, lato, rng, cpu):  # type: ignore[no-untyped-def]
    cpu = dict(cpu)
    pensa = cpu.pop("pensa", PENSA)
    return (piano_pensato if pensa else piano_cpu)(s, lato, rng, **cpu)


def partita(seed: int, cpu0: dict, cpu1: dict, poteri: list[str] | None = None) -> dict:  # type: ignore[type-arg]
    m0, m1 = mazzi(seed)
    s = B.nuovo(seed, m0, m1, LEGAMI, RIVALI, poteri)
    rng = random.Random(seed)
    cadute, ordini, capo4 = 0, Counter(), None
    while not s.finita:
        p0, p1 = gioca_cpu(s, 0, rng, cpu0), gioca_cpu(s, 1, rng, cpu1)
        for p in (p0, p1):
            ordini.update(o.tipo for o in p.ordini)
        ev = B.gioca_turno(s, p0, p1)
        cadute += sum(e["t"] == "cade" for e in ev)
        if s.turno == 5 and capo4 is None:
            v = [sum(max(b.vita, 0) for b in s.lati[x].basi) for x in (0, 1)]
            capo4 = None if v[0] == v[1] else (0 if v[0] > v[1] else 1)
    return {"turni": s.turno, "vincitore": s.vincitore, "capo4": capo4, "cadute": cadute,
            "ordini": ordini, "limite": s.turno >= B.TURNI_MAX and
            max(sum(b.caduta for b in L.basi) for L in s.lati) < 2}  # fmt: skip


def durata(n: int, poteri: list[str] | None = None, riga: str = "") -> None:
    r = [partita(k, {}, {}, poteri) for k in range(n)]
    turni = [x["turni"] for x in r]
    rim = sum(
        1 for x in r if None not in (x["vincitore"], x["capo4"]) and x["vincitore"] != x["capo4"]
    )
    pari = sum(x["vincitore"] is None for x in r)
    if riga:
        print(f"| {riga} | {statistics.mean(turni):.1f} | {100 * rim / n:.0f}% | "
              f"{100 * sum(x['limite'] for x in r) / n:.0f}% |", flush=True)  # fmt: skip
        return
    tot = Counter()
    for x in r:
        tot.update(x["ordini"])
    print(f"Turni medi {statistics.mean(turni):.1f}, 9 partite su 10 entro il turno "
          f"{statistics.quantiles(turni, n=10)[8]:.0f}; finite al limite "
          f"{100 * sum(x['limite'] for x in r) / n:.0f}%; pareggi {100 * pari / n:.0f}%; "
          f"rimonte {100 * rim / n:.0f}%")  # fmt: skip
    print(f"Carte cadute a partita {statistics.mean(x['cadute'] for x in r):.1f}; carte pescate "
          f"{B.MANO_INIZIALE + statistics.mean(turni) - 1:.0f} su {B.MAZZO}")  # fmt: skip
    print("Ordini a partita (due giocatori): " + ", ".join(
        f"{k} {v / n:.1f}" for k, v in tot.most_common()))  # fmt: skip


def confronto(n: int, a: dict, b: dict) -> float:  # type: ignore[type-arg]
    """Percentuale di punti della CPU a (vittoria 1, pareggio ½) giocando da entrambi i lati."""
    punti = 0.0
    for k in range(n // 2):
        for lato_a, (c0, c1) in ((0, (a, b)), (1, (b, a))):
            v = partita(k, c0, c1)["vincitore"]
            punti += 0.5 if v is None else float(v == lato_a)
    return 100 * punti / (2 * (n // 2))


def ordini(n: int) -> None:
    print("| CPU con tutti gli ordini contro… | Punti |")
    print("| --- | --- |")
    for o in B.ORDINI if not SOLO else SOLO:
        senza = tuple(x for x in B.ORDINI if x != o)
        print(f"| senza «{o}» | {confronto(n, {}, {'ordini': senza}):.0f} |", flush=True)
    print(f"| senza nessun ordine | {confronto(n, {}, {'ordini': ()}):.0f} |", flush=True)
    print(f"| senza risparmiare energia | {confronto(n, {}, {'risparmia': False}):.0f} |")
    print(f"| CPU solo euristica | {confronto(n, {}, {'pensa': False}):.0f} |")


def poteri(n: int) -> None:
    print("| Potere su tutte le corsie | Turni medi | Rimonte | Al limite |")
    print("| --- | --- | --- | --- |")
    for p in sorted(B.POTERI):
        durata(n, [p] * B.CORSIE, p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=400)
    ap.add_argument("--parte", default="tutto")
    ap.add_argument("--vita", type=int, default=0, help="vita delle basi (0 = quella del motore)")
    ap.add_argument("--solo", default="", help="ordini da misurare, separati da virgole")
    a = ap.parse_args()
    global SOLO
    SOLO = tuple(x for x in a.solo.split(",") if x)
    if a.vita:
        B.VITA_BASE = a.vita
        print(f"Basi da {a.vita}")
    if a.parte in ("durata", "tutto"):
        durata(a.partite)
    if a.parte in ("ordini", "tutto"):
        ordini(a.partite)
    if a.parte in ("poteri", "tutto"):
        poteri(a.partite)


if __name__ == "__main__":
    main()
