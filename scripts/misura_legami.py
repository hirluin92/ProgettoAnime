"""Amicizie e rivalità con le regole della milestone 58. Uso, dalla cartella backend:
    uv run python ../scripts/misura_legami.py [--partite N] [--varianti]

Stesse misure del censimento (sezioni 5 e 6), sulle 32 amicizie e 38 rivalità:
- A = CPU normale con la coppia contro lo stesso mazzo con una copia senza legame (quanto vale
  il legame giocando come capita; sopra ~58 la coppia diventerebbe obbligatoria);
- B = CPU che mette il secondo amico nella corsia del primo; B − A > 0: unirli conviene;
- rivalità: quota di partite faccia a faccia con e senza rivalità, e punti di chi cerca lo
  scontro.
Con --varianti prova anche altre combinazioni dei valori delle amicizie.
"""

import argparse
import statistics
import sys
from dataclasses import replace
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))
sys.path.insert(0, str(RADICE / "scripts"))

from censimento_catalogo import (  # noqa: E402
    CURVA,
    _json,
    cerca,
    confronto,
    corsia_di,
    fante,
    gioca,
)

from app.duello import motore  # noqa: E402
from app.duello_api import _legami, _tutte  # noqa: E402


def amicizie(n: int, righe: bool) -> tuple[float, float, float]:
    tutte = {cid: c for cid, (c, _) in _tutte().items()}
    hawk = tutte["hawk"]
    fanti = [fante(hawk, i, c, p) for i, (c, p) in enumerate(CURVA)]
    legami, _ = _legami()
    va, vb = [], []
    for d in _json("duos.json"):
        a, b = tutte[d["a"]], tutte[d["b"]]
        b_finto = replace(b, id=b.id + "-x", base_id=b.base_id + "-x")
        suo = [*fanti, a, b_finto]
        pa, _ = confronto(n, [*fanti, a, b], suo, legami=legami)
        pb, _ = confronto(n, [*fanti, a, b], suo, cerca(a.id, b.id), legami=legami)
        va.append(pa)
        vb.append(pb - pa)
        if righe:
            print(f"| {a.nome} + {b.nome} | {d['nome']} | {pa:.0f} | {pb - pa:+.0f} |", flush=True)
    return statistics.mean(va), max(va), statistics.mean(vb)


def rivalita(n: int) -> None:
    tutte = {cid: c for cid, (c, _) in _tutte().items()}
    hawk = tutte["hawk"]
    fanti = [fante(hawk, i, c, p) for i, (c, p) in enumerate(CURVA)]
    extra = replace(fante(hawk, 10, 3, 6), mossa="strike", magnitudo=2)
    legami, riv = _legami()
    print("| Rivali | Faccia a faccia | Senza rivalità | Cercare lo scontro |")
    print("| --- | --- | --- | --- |")
    for r in _json("rivalita.json"):
        a, b = tutte[r["a"]], tutte[r["b"]]
        quote = []
        for rv in (riv, frozenset()):
            fronte = campo = 0
            for k in range(n // 2):
                s = gioca(k, [*fanti, a, extra], [*fanti, b, extra], legami=legami, rivalita=rv)
                ca, cb = corsia_di(s, 0, a.id), corsia_di(s, 1, b.id)
                if ca is not None and cb is not None:
                    campo += 1
                    fronte += ca == cb
            quote.append(100 * fronte / campo if campo else 0.0)
        cercare, _ = confronto(
            n, [*fanti, a, extra], [*fanti, b, extra], cerca(a.id, "", nemico=b.id),
            legami=legami, rivalita=riv,
        )  # fmt: skip
        print(f"| {a.nome} – {b.nome} | {quote[0]:.0f}% | {quote[1]:.0f}% | {cercare:.0f} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=600)
    ap.add_argument("--varianti", action="store_true")
    ap.add_argument("--valori", default="", help="corsia,altrove,sconto[,solo_secondo]")
    a = ap.parse_args()
    if a.valori:
        v = [int(x) for x in a.valori.split(",")]
        motore.LEGAME_CORSIA, motore.LEGAME_ALTROVE, motore.SCONTO_LEGAME = v[:3]
        motore.LEGAME_ALTROVE_SOLO_SECONDO = len(v) > 3 and bool(v[3])
        m, mx, u = amicizie(a.partite, False)
        print(f"| {a.valori} | {m:.1f} | {mx:.0f} | {u:+.1f} |")
        return
    if a.varianti:
        print("| Stessa corsia | Altrove | Sconto | Valore medio (A) | A massimo | Unirli (B − A) |")
        print("| --- | --- | --- | --- | --- | --- |")
        for corsia, altrove, sconto in ((2, 0, 0), (2, 1, 0), (1, 1, 1), (2, 1, 1), (3, 1, 1)):
            motore.LEGAME_CORSIA, motore.LEGAME_ALTROVE, motore.SCONTO_LEGAME = (
                corsia, altrove, sconto,
            )  # fmt: skip
            m, mx, u = amicizie(a.partite, False)
            print(f"| +{corsia} | +{altrove} | {sconto} | {m:.1f} | {mx:.0f} | {u:+.1f} |",
                  flush=True)  # fmt: skip
        return
    print("| Coppia | Nome | Valore (A) | Unirli (B − A) |")
    print("| --- | --- | --- | --- |")
    m, mx, u = amicizie(a.partite, True)
    print(f"\nMedia A {m:.1f}, massimo {mx:.0f}, unirli in media {u:+.1f}\n")
    rivalita(a.partite)


if __name__ == "__main__":
    main()
