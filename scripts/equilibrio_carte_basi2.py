"""Equilibrio carta per carta del Duello a basi 2. Uso, dalla cartella backend:
    uv run python ../scripts/equilibrio_carte_basi2.py [--partite N] [--solo id,id] [--json FILE]

Per ogni carta dei quattro mazzi pronti: il suo mazzo gioca contro gli altri tre (N partite per
lato, stessi semi) una volta con la carta e una volta con una carta «liscia» dello stesso costo al
suo posto (numeri dal budget, nessuna abilità, nessuna forma). La differenza di vittorie dice
quanto la carta rende più o meno del suo costo; la colonna «vita» la traduce in punti di Vita da
aggiungere (+) o togliere (−) alla carta, con la misura del 2026-12-08: 1 Vita su una carta del
mazzo ≈ 1,6 punti percentuali.
"""

import argparse
import json
import random
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.duello import basi2 as B  # noqa: E402
from app.duello.ai_basi2 import piano_pensato  # noqa: E402
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI  # noqa: E402
from app.duello.schede_basi2 import carta2, forme2, vita_da_budget  # noqa: E402

PP_PER_VITA = 1.6
NOMI = {
    c["id"]: c["nome"]
    for c in json.loads((RADICE / "backend/data/characters.json").read_text(encoding="utf-8"))
}


def liscia(c: B.Carta2) -> B.Carta2:
    """Una carta dello stesso costo senza abilità, con i numeri del budget."""
    att = min(c.costo, 7)
    dif = 1 if c.costo >= 4 else 0
    pv = vita_da_budget(c.costo, att, dif, B.NESSUNA, B.NESSUNA)
    return B.Carta2("liscia-" + c.id, "Liscia", "lottatore", c.costo, att, dif, pv)


def mazzo(k: str, togli: str | None) -> list[B.Carta2]:
    out = []
    for i in MAZZI_PRONTI_BASI[k][1]:
        c = carta2(i, NOMI.get(i, i))
        out.append(liscia(c) if i == togli else c)
    return out


def partita(args: tuple[str, str, int, str | None, int]) -> float:
    """Punti del mazzo `a` (1, ½ o 0) quando gioca dal lato `lato_a`."""
    a, b, seed, togli, lato_a = args
    ma, mb = mazzo(a, togli), mazzo(b, None)
    m = [ma, mb] if lato_a == 0 else [mb, ma]
    r = random.Random(seed * 7 + 1)
    forme = [{c.id: r.choice(f) for c in x if (f := forme2(c))} for x in m]
    s = B.nuovo(seed, m[0], m[1], forme=forme)
    rng = random.Random(seed)
    while not s.finita:
        B.gioca_turno(s, piano_pensato(s, 0, rng), piano_pensato(s, 1, rng))
    if s.vincitore is None:
        return 0.5
    return 1.0 if s.vincitore == lato_a else 0.0


def lavori(k: str, togli: str | None, n: int) -> list[tuple[str, str, int, str | None, int]]:
    return [
        (k, o, 5000 + i, togli, lato)
        for o in ORDINE_MAZZI_BASI
        if o != k
        for i in range(n)
        for lato in (0, 1)
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=150)
    ap.add_argument("--solo", default="")
    ap.add_argument("--json")
    a = ap.parse_args()
    solo = set(filter(None, a.solo.split(",")))
    out: dict[str, dict[str, float]] = {}
    with Pool() as pool:
        for k in ORDINE_MAZZI_BASI:
            base = pool.map(partita, lavori(k, None, a.partite), chunksize=8)
            print(f"\n{MAZZI_PRONTI_BASI[k][0]}: {100 * statistics.mean(base):.1f}%", flush=True)
            print("carta                 costo   senza la carta   resa (pp)   vita")
            for i in MAZZI_PRONTI_BASI[k][1]:
                if solo and i not in solo:
                    continue
                senza = pool.map(partita, lavori(k, i, a.partite), chunksize=8)
                resa = 100 * (statistics.mean(base) - statistics.mean(senza))
                vita = -resa / PP_PER_VITA
                c = carta2(i, NOMI.get(i, i))
                out[i] = {"resa": round(resa, 1), "vita": round(vita, 1)}
                print(f"{c.nome[:20]:20} {c.costo:6} {100 * statistics.mean(senza):15.1f} "
                      f"{resa:11.1f} {vita:6.1f}", flush=True)  # fmt: skip
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
