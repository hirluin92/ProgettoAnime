"""Equilibrio dei mazzi pronti del Duello a basi (milestone 66). Uso, dalla cartella backend:
    uv run python ../scripts/misura_mazzi_basi.py [--partite N] [--semplice] [--senza-forme]
        [--forma 0|1]

Ogni coppia di mazzi gioca N partite per lato (stessi semi, lati scambiati), con la CPU che ragiona
(`piano_pensato`) o, con --semplice, con quella euristica. Stampa i punti di ogni mazzo (vittoria 1,
pareggio ½) e di ogni sfida. Obiettivo: mazzi fra 48 e 52, sfide fra 45 e 55.
Le forme dei campioni (milestone 67) sono scelte a caso per ogni partita; --forma 0/1 le fissa
(la seconda, se il campione ne ha una sola, è la prima); --senza-forme gioca senza trasformazioni.
Stampa anche quante trasformazioni e annunci ci sono a partita, forma per forma.
"""

import argparse
import itertools
import random
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from collections import Counter  # noqa: E402

from app.basi_api import carte_di, forme_per  # noqa: E402
from app.duello import basi as B  # noqa: E402
from app.duello.ai_basi import piano_cpu, piano_pensato  # noqa: E402
from app.duello.forme_basi import FORME_BASI  # noqa: E402
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI  # noqa: E402
from app.duello_api import _legami  # noqa: E402

LEGAMI, RIVALI = _legami()


def partita(args: tuple[str, str, int, bool, int | None]) -> tuple[int | None, Counter[str]]:
    a, b, seed, semplice, forma = args
    cpu = piano_cpu if semplice else piano_pensato
    m0, m1 = carte_di(MAZZI_PRONTI_BASI[a][1]), carte_di(MAZZI_PRONTI_BASI[b][1])
    r = random.Random(seed * 7 + 1)
    forme = None
    if forma is not None:

        def scelte(m):  # type: ignore[no-untyped-def]
            return {c.id: (f[forma] if len(f) > forma else f[0]).id if forma >= 0
                    else r.choice(f).id for c in m if (f := FORME_BASI.get(c.id))}  # fmt: skip

        forme = [forme_per(m0, scelte(m0)), forme_per(m1, scelte(m1))]
    s = B.nuovo(seed, m0, m1, LEGAMI, RIVALI, forme=forme)
    rng = random.Random(seed)
    uso: Counter[str] = Counter()
    while not s.finita:
        for e in B.gioca_turno(s, cpu(s, 0, rng), cpu(s, 1, rng)):
            if e["t"] in ("trasforma", "annuncia"):
                uso[f"{e['t']} {e['forma']}"] += 1
    return s.vincitore, uso


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=300, help="partite per lato e per sfida")
    ap.add_argument("--semplice", action="store_true", help="CPU euristica (più veloce)")
    ap.add_argument("--senza-forme", action="store_true", help="nessuna trasformazione")
    ap.add_argument("--forma", type=int, default=-1, help="0 o 1: forma fissa (-1: a caso)")
    a = ap.parse_args()
    forma = None if a.senza_forme else a.forma
    coppie = list(itertools.combinations(ORDINE_MAZZI_BASI, 2))
    lavori, chi = [], []
    for x, y in coppie:
        for k in range(a.partite):
            lavori += [(x, y, 70_000 + k, a.semplice, forma), (y, x, 70_000 + k, a.semplice, forma)]
            chi += [(x, y, 0), (x, y, 1)]
    with Pool() as pool:
        esiti = pool.map(partita, lavori, chunksize=20)
    punti: dict[tuple[str, str], list[float]] = {}
    uso: Counter[str] = Counter()
    for _, u in esiti:
        uso.update(u)
    for (x, y, lato), (v, _) in zip(chi, esiti, strict=True):
        punti.setdefault((x, y), []).append(0.5 if v is None else float(v == lato))
    sfide = {k: 100 * statistics.mean(v) for k, v in punti.items()}
    print("| Mazzo | Punti |\n|---|---|")
    for m in ORDINE_MAZZI_BASI:
        altri = [o for o in ORDINE_MAZZI_BASI if o != m]
        v = [sfide[(m, o)] if (m, o) in sfide else 100 - sfide[(o, m)] for o in altri]
        print(f"| {MAZZI_PRONTI_BASI[m][0]} | {statistics.mean(v):.1f} |")
    print("\n| Sfida | Punti del primo |\n|---|---|")
    for (x, y), p in sfide.items():
        print(f"| {MAZZI_PRONTI_BASI[x][0]} – {MAZZI_PRONTI_BASI[y][0]} | {p:.0f} |")
    if uso:
        print(f"\nPer partita ({len(esiti)} partite):")
        for k, v in sorted(uso.items()):
            print(f"- {k}: {v / len(esiti):.2f}")


if __name__ == "__main__":
    main()
