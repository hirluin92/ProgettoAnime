"""Equilibrio del Duello a basi 2 (prototipo milestone 70). Uso, dalla cartella backend:
    uv run python ../scripts/misura_basi2.py [--partite N] [--semplice] [--json FILE]

Ogni coppia dei quattro mazzi gioca N partite per lato (stessi semi, lati scambiati); le forme dei
campioni sono scelte a caso. Stampa i punti di ogni mazzo e di ogni sfida (vittoria 1, pareggio ½),
la durata, e per ogni carta: quante volte entra, danni fatti e subiti per energia, e la percentuale
di vittorie di chi la gioca. Con --json salva tutto per la pagina della proposta.
"""

import argparse
import itertools
import json
import random
import statistics
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.duello import basi2 as B  # noqa: E402
from app.duello.ai_basi2 import piano_cpu, piano_pensato  # noqa: E402
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI  # noqa: E402
from app.duello.schede_basi2 import carta2, forme2  # noqa: E402

NOMI = {
    c["id"]: c["nome"]
    for c in json.loads((RADICE / "backend/data/characters.json").read_text(encoding="utf-8"))
}


def mazzo(k: str) -> list[B.Carta2]:
    return [carta2(i, NOMI.get(i, i)) for i in MAZZI_PRONTI_BASI[k][1]]


def forme(m: list[B.Carta2], r: random.Random) -> dict[str, B.Forma2]:
    return {c.id: r.choice(f) for c in m if (f := forme2(c))}


def partita(args: tuple[str, str, int, bool]) -> dict:
    a, b, seed, semplice = args
    cpu = piano_cpu if semplice else piano_pensato
    m0, m1 = mazzo(a), mazzo(b)
    r = random.Random(seed * 7 + 1)
    s = B.nuovo(seed, m0, m1, forme=[forme(m0, r), forme(m1, r)])
    rng = random.Random(seed)
    carta_di: dict[int, tuple[int, str]] = {}
    fatti: dict[str, float] = defaultdict(float)
    subiti: dict[str, float] = defaultdict(float)
    entrate: dict[str, int] = defaultdict(int)
    cadute_subito = 0
    tot_entrate = 0
    giocate: list[set[str]] = [set(), set()]
    forme_usate: dict[str, int] = defaultdict(int)
    abilita: dict[str, int] = defaultdict(int)
    while not s.finita:
        ev = B.gioca_turno(s, cpu(s, 0, rng), cpu(s, 1, rng))
        fonte = None
        nuove = set()
        for e in ev:
            t = e["t"]
            if t == "schiera":
                carta_di[e["uid"]] = (e["lato"], e["carta"])
                entrate[e["carta"]] += 1
                giocate[e["lato"]].add(e["carta"])
                nuove.add(e["uid"])
                tot_entrate += 1
            elif t == "trasforma":
                forme_usate[e["forma"]] += 1
            elif t == "abilita":
                fonte = e["uid"]
                abilita[carta_di[e["uid"]][1]] += 1
            elif t == "colpo":
                fonte = e["uid"]
                if e["base"]:
                    fatti[carta_di[e["uid"]][1]] += e["n"] * 0.5
            elif t == "danno":
                if e["uid"] in carta_di:
                    subiti[carta_di[e["uid"]][1]] += e["n"]
                if fonte in carta_di and e.get("fonte") in ("colpo", "abilita"):
                    fatti[carta_di[fonte][1]] += e["n"]
            elif t == "cade" and e["uid"] in nuove:
                cadute_subito += 1
    return {
        "v": s.vincitore,
        "turni": s.turno,
        "fatti": dict(fatti),
        "subiti": dict(subiti),
        "entrate": dict(entrate),
        "giocate": [sorted(g) for g in giocate],
        "cadute_subito": cadute_subito,
        "tot_entrate": tot_entrate,
        "forme": dict(forme_usate),
        "abilita": dict(abilita),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=60)
    ap.add_argument("--semplice", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    lavori, chi = [], []
    for x, y in itertools.combinations(ORDINE_MAZZI_BASI, 2):
        for k in range(a.partite):
            lavori.append((x, y, 1000 + k, a.semplice))
            chi.append((x, y, 0))
            lavori.append((y, x, 1000 + k, a.semplice))
            chi.append((x, y, 1))
    with Pool() as pool:
        ris = pool.map(partita, lavori, chunksize=4)
    punti: dict[str, list[float]] = defaultdict(list)
    sfide: dict[tuple[str, str], list[float]] = defaultdict(list)
    primo: list[float] = []
    turni = []
    win_carta: dict[str, list[float]] = defaultdict(list)
    fatti: dict[str, float] = defaultdict(float)
    subiti: dict[str, float] = defaultdict(float)
    entrate: dict[str, int] = defaultdict(int)
    abil: dict[str, int] = defaultdict(int)
    forme_usate: dict[str, int] = defaultdict(int)
    cs = te = 0
    for (x, y, scambio), r in zip(chi, ris, strict=True):
        v = r["v"]
        px = 0.5 if v is None else (1.0 if v == scambio else 0.0)
        punti[x].append(px)
        punti[y].append(1 - px)
        sfide[(x, y)].append(px)
        primo.append(0.5 if v is None else float(v == 0))
        turni.append(r["turni"])
        for lato in (0, 1):
            p = 0.5 if v is None else float(v == lato)
            for c in r["giocate"][lato]:
                win_carta[c].append(p)
        for d, src in ((fatti, "fatti"), (subiti, "subiti"), (entrate, "entrate"),
                       (abil, "abilita"), (forme_usate, "forme")):  # fmt: skip
            for k2, n in r[src].items():
                d[k2] += n
        cs += r["cadute_subito"]
        te += r["tot_entrate"]
    out: dict = {"mazzi": {}, "sfide": {}, "carte": {}}
    print(f"partite: {len(ris)}  turni medi {statistics.mean(turni):.1f}  "
          f"lato 0 {100 * statistics.mean(primo):.1f}%  "
          f"carte cadute nel turno d'ingresso {100 * cs / max(te, 1):.1f}%")  # fmt: skip
    for k in ORDINE_MAZZI_BASI:
        m = 100 * statistics.mean(punti[k])
        out["mazzi"][k] = round(m, 1)
        print(f"  {MAZZI_PRONTI_BASI[k][0]:22} {m:5.1f}")
    for (x, y), v in sfide.items():
        m = 100 * statistics.mean(v)
        out["sfide"][f"{x}-{y}"] = round(m, 1)
        print(f"  {x:10} vs {y:10} {m:5.1f}")
    print("\ncarta                costo entrate  fatti/en  subiti/en  abil  vittorie%")
    for k in ORDINE_MAZZI_BASI:
        for c in mazzo(k):
            n = max(entrate[c.id], 1)
            f, sb = fatti[c.id] / n / c.costo, subiti[c.id] / n / c.costo
            w = 100 * statistics.mean(win_carta[c.id]) if win_carta[c.id] else 0
            out["carte"][c.id] = {"entrate": entrate[c.id], "fatti": round(f, 2),
                                  "subiti": round(sb, 2), "vittorie": round(w, 1),
                                  "abilita": abil[c.id]}  # fmt: skip
            print(f"{c.nome[:20]:20} {c.costo:5} {entrate[c.id]:7} {f:9.2f} {sb:10.2f} "
                  f"{abil[c.id]:5} {w:9.1f}")  # fmt: skip
    print("\nforme:", dict(sorted(forme_usate.items())))
    out["forme"] = forme_usate
    out["cadute_subito"] = round(100 * cs / max(te, 1), 1)
    out["turni"] = round(statistics.mean(turni), 1)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
