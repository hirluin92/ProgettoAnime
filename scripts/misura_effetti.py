"""Valore di ogni effetto in mazzi veri (milestone 57). Uso, dalla cartella backend:
    uv run python ../scripts/misura_effetti.py [--partite N] [--effetti dodge,crit,...]

Come il censimento (tabella 2), ma i mazzi non sono «fanti» senza effetti: per ogni seme si
pescano 7 carte a caso dal catalogo e i due lati hanno lo stesso mazzo, uno con la carta in prova
con l'effetto e l'altro con la stessa carta senza. Ogni seme si gioca a lati invertiti, quindi
50 = l'effetto non cambia nulla. Così le difese incontrano gli effetti nemici veri.
"""

import argparse
import random
import sys
from dataclasses import replace
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))
sys.path.insert(0, str(RADICE / "scripts"))

from censimento_catalogo import gioca, punti  # noqa: E402

from app.data_loader import load_carte_duello  # noqa: E402
from app.duello.carte import Carta, magnitudo_da_costo  # noqa: E402

MOSSE = ["strike", "pierce", "heal", "stun", "multi", "aoe", "execute", "haste", "revive",
         "snipe", "healall", "drain", "barrier", "debuff", "buff"]  # fmt: skip
PASSIVE = ["aura_atk", "crit", "firststrike", "armor", "energy", "rage", "laststand", "dodge",
           "regen", "lifesteal", "thorns"]  # fmt: skip


def valore(tipo: str, eff: str, costo: int, potenza: int, n: int) -> float:
    carte = [c for c in load_carte_duello().values() if c.forma is None]
    base = carte[0]
    nudo = replace(
        base, id="prova", nome="prova", costo=costo, potenza=potenza, mossa="-", passiva="-",
        magnitudo=magnitudo_da_costo(costo), base_id="prova", anime="prova",
    )  # fmt: skip
    conx = replace(nudo, mossa=eff) if tipo == "mossa" else replace(nudo, passiva=eff)
    tot = 0.0
    for k in range(n // 2):
        rng = random.Random(1000 + k)
        resto: list[Carta] = rng.sample(carte, 7)
        mio, suo = [*resto, conx], [*resto, nudo]
        tot += punti(gioca(k, mio, suo), 0) + punti(gioca(k, suo, mio), 1)
    return 100 * tot / (2 * (n // 2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=600)
    ap.add_argument("--effetti", default="")
    a = ap.parse_args()
    scelti = set(a.effetti.split(",")) if a.effetti else None
    conta: dict[str, int] = {}
    for c in load_carte_duello().values():
        conta[c.mossa] = conta.get(c.mossa, 0) + 1
        conta[c.passiva] = conta.get(c.passiva, 0) + 1
    print("| Effetto | Tipo | Carte | Costo 2 | Costo 4 |")
    print("| --- | --- | --- | --- | --- |")
    for tipo, effetti in (("mossa", MOSSE), ("passiva", PASSIVE)):
        for eff in effetti:
            if scelti and eff not in scelti:
                continue
            v2 = valore(tipo, eff, 2, 4, a.partite)
            v4 = valore(tipo, eff, 4, 8, a.partite)
            print(f"| {eff} | {tipo} | {conta.get(eff, 0)} | {v2:.0f} | {v4:.0f} |", flush=True)


if __name__ == "__main__":
    main()
