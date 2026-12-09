"""Equilibrio delle carte del Duello a basi fuori dai mazzi pronti (milestone 81). Uso, dalla
cartella backend:
    uv run python ../scripts/bilancia_carte_basi.py [MAZZI] [SEME]

Gioca MAZZI mazzi casuali da 14 carte (fra tutte quelle usabili) contro i 4 mazzi pronti, 2 partite
per lato, con la CPU «pensata». Il voto di una carta è la media dei mazzi che la contengono meno
la media generale; il riferimento è la media delle carte ritoccate (schede) dello stesso costo.
Stampa le carte più fuori misura e la Vita da aggiungere (+) o togliere (−) con 1 Vita ≈ 1,6
punti percentuali; scrive tutto in `bilancia_MAZZI.json` accanto allo script.
"""

import json
import random
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.basi_api import _tutte, carte_di  # noqa: E402
from app.duello import basi2 as B  # noqa: E402
from app.duello.ai_basi2 import piano_pensato  # noqa: E402
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI  # noqa: E402
from app.duello.schede_basi2 import SCHEDE, forme2  # noqa: E402
from app.mazzi_basi_api import giocabile  # noqa: E402

PRONTI = {k: v[1] for k, v in MAZZI_PRONTI_BASI.items()}


def partita(args):
    ia, ib, seed, lato_a = args
    ma, mb = carte_di(ia), carte_di(ib)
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


PP_PER_VITA = 1.6


def misura(pool, ids, n_mazzi, n, seme):
    rnd = random.Random(seme)
    mazzi = [rnd.sample(ids, 14) for _ in range(n_mazzi)]
    lav, chi = [], []
    for d, deck in enumerate(mazzi):
        b = rnd.randint(0, 10**7)
        for k in PRONTI:
            for i in range(n):
                for lato in (0, 1):
                    lav.append((deck, PRONTI[k], b + i, lato))
                    chi.append(d)
    res = pool.map(partita, lav, chunksize=16)
    pt = defaultdict(float)
    ct = defaultdict(int)
    for d, r in zip(chi, res, strict=True):
        pt[d] += r
        ct[d] += 1
    media = {d: pt[d] / ct[d] for d in pt}
    tot = sum(media.values()) / len(media)
    voto = {}
    for i in ids:
        v = [media[d] for d, m in enumerate(mazzi) if i in m]
        voto[i] = (sum(v) / len(v) - tot, len(v))
    return voto, tot


def riga(x: dict) -> None:  # type: ignore[type-arg]
    segno = "P" if x["pronta"] else "-"
    print(f"{x['eccesso']:+.3f} {segno} c{x['costo']} v{x['vita']} {x['nome']} ({x['delta']:+.1f})")


if __name__ == "__main__":
    n_mazzi = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    ids = [i for i in _tutte() if giocabile(i)]
    t = time.time()
    with Pool(7) as pool:
        voto, tot = misura(pool, ids, n_mazzi, 2, int(sys.argv[2]) if len(sys.argv) > 2 else 11)
    carte = {c.id: c for c in carte_di(ids)}
    rif = defaultdict(list)
    for i in ids:
        if i in SCHEDE:
            rif[carte[i].costo].append(voto[i][0])
    rif = {c: sum(v) / len(v) for c, v in rif.items()}
    out = []
    for i in ids:
        c = carte[i]
        v, n = voto[i]
        ecc = v - rif.get(c.costo, 0)
        out.append(
            {
                "id": i,
                "nome": c.nome,
                "costo": c.costo,
                "pronta": i in SCHEDE,
                "voto": v,
                "n": n,
                "eccesso": ecc,
                "vita": c.pv,
                "delta": -ecc * 100 / PP_PER_VITA,
            }
        )
    out.sort(key=lambda x: -x["eccesso"])
    Path(__file__).with_name(f"bilancia_{n_mazzi}.json").write_text(
        json.dumps({"rif": rif, "carte": out}, ensure_ascii=False)
    )
    print(
        "tempo",
        round(time.time() - t),
        "s, media",
        round(tot, 3),
        "rif",
        {k: round(v, 3) for k, v in sorted(rif.items())},
    )
    for p in (True, False):
        g = [x for x in out if x["pronta"] == p]
        print(
            "pronte" if p else "calcolate",
            len(g),
            "eccesso medio",
            round(sum(x["eccesso"] for x in g) / len(g), 4),
        )
    for x in out[:25]:
        riga(x)
    print("...")
    for x in out[-10:]:
        riga(x)
