"""Censimento del catalogo e revisione del roster per il Duello (piano Inkiri, ultimo punto).

Scrive CENSIMENTO_CATALOGO_DATI.md nella radice del repo. Riproducibile: stessi semi, stessi numeri.
Uso (dalla cartella backend):  uv run python ../scripts/censimento_catalogo.py [--partite N]

Misure con il motore del Duello (regole di base) e la CPU euristica:
- valore di ogni effetto: la stessa carta con l'effetto contro una copia senza effetti, allo
  stesso costo e potenza, in mazzi altrimenti identici (lati scambiati a metà delle partite);
- doppioni effettivi: carte con archetipo, costo, potenza, mossa e passiva identici;
- amicizie (duos.json): tre giocatori contro lo stesso avversario. A = CPU normale con la
  coppia; B = CPU che «cerca il legame» (gioca il secondo amico nella corsia del primo) con la
  coppia; C = la stessa CPU che cerca il legame ma con una copia senza legame. B − C è quanto
  vale il legame quando lo si usa; B − A dice se conviene metterli insieme o tenerli separati;
- rivalità (rivalita.json): quanto spesso i rivali finiscono nella stessa corsia, con e senza
  rivalità, e quanto vale la rivalità per chi cerca lo scontro.

Mazzi di prova da 8 carte: 3 in mano + 5 pescate, così entro il turno 6 tutte le carte passano
dalla mano e quelle in esame arrivano davvero in campo.
"""

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.duello.ai import mosse_euristiche  # noqa: E402
from app.duello.carte import Carta  # noqa: E402
from app.duello.motore import (  # noqa: E402
    CORSIE,
    Mossa,
    MossaNonValida,
    Stato,
    gioca_turno,
    limite,
    nuovo,
    valida,
)
from app.duello_api import _legami, _tutte  # noqa: E402

DATI = RADICE / "backend" / "data"
USCITA = RADICE / "CENSIMENTO_CATALOGO_DATI.md"

# i «fanti» senza effetti che riempiono i mazzi di prova (costo, potenza)
CURVA = [(1, 2), (2, 4), (2, 3), (3, 6), (3, 5), (4, 8)]

Politica = Callable[[Stato, int, random.Random], list[Mossa]]


def _json(nome: str):  # type: ignore[no-untyped-def]
    return json.loads((DATI / nome).read_text(encoding="utf-8"))


def fante(base: Carta, i: int, costo: int, potenza: int) -> Carta:
    return replace(
        base,
        id=f"f{i}",
        nome=f"f{i}",
        mossa="-",
        passiva="-",
        costo=costo,
        potenza=potenza,
        magnitudo=1,
        base_id=f"f{i}",
        forma=None,
    )


def corsia_di(s: Stato, lato: int, cid: str) -> int | None:
    for c in range(CORSIE):
        if any(i.carta.id == cid for i in s.corsie[c][lato]):
            return c
    return None


def cerca(a: str, b: str, nemico: str | None = None) -> Politica:
    """CPU euristica che, giocando `a` o `b`, li mette insieme (e, se dato, davanti a `nemico`)."""

    def pol(s: Stato, lato: int, rng: random.Random) -> list[Mossa]:
        mosse = mosse_euristiche(s, lato, rng)
        mie = {cid: k for cid, k in mosse}
        for cid, compagno in ((a, b), (b, a)):
            if cid not in mie:
                continue
            dove = corsia_di(s, lato, compagno) if compagno else None
            if dove is None and compagno in mie:
                dove = mie[compagno]
            if dove is None and nemico is not None:
                dove = corsia_di(s, 1 - lato, nemico)
            if dove is None or dove == mie[cid]:
                continue
            gia = len(s.corsie[dove][lato]) + sum(1 for k in mie.values() if k == dove)
            if gia < limite(s, dove):
                mie[cid] = dove
        nuove = [(cid, mie[cid]) for cid, _ in mosse]
        try:  # es. in Gravità pesante giocare costa 1 in più: se non basta, resta com'era
            valida(s, lato, nuove)
        except MossaNonValida:
            return mosse
        return nuove

    return pol


def gioca(
    seed: int,
    m0: list[Carta],
    m1: list[Carta],
    pol0: Politica = mosse_euristiche,
    pol1: Politica = mosse_euristiche,
    legami: frozenset[frozenset[str]] = frozenset(),
    rivalita: frozenset[frozenset[str]] = frozenset(),
) -> Stato:
    s = nuovo(seed, m0, m1, legami, rivalita)
    rng = random.Random(seed)
    while not s.finita:
        gioca_turno(s, pol0(s, 0, rng), pol1(s, 1, rng))
    return s


def punti(s: Stato, lato: int) -> float:
    return 0.5 if s.vincitore is None else float(s.vincitore == lato)


def confronto(
    n: int,
    mio: list[Carta],
    suo: list[Carta],
    pol: Politica = mosse_euristiche,
    **kw: frozenset[frozenset[str]],
) -> tuple[float, list[tuple[Stato, int]]]:
    """% di punti di `mio` (giocato da `pol`) contro `suo` (CPU normale). Ogni seme si gioca
    due volte, a lati invertiti: se le due versioni sono uguali il risultato è esattamente 50."""
    tot, partite = 0.0, []
    for k in range(n // 2):
        for lato in (0, 1):
            m0, m1 = (mio, suo) if lato == 0 else (suo, mio)
            p0, p1 = (pol, mosse_euristiche) if lato == 0 else (mosse_euristiche, pol)
            s = gioca(k, m0, m1, p0, p1, **kw)
            tot += punti(s, lato)
            partite.append((s, lato))
    return 100 * tot / (2 * (n // 2)), partite


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partite", type=int, default=1000)
    n = ap.parse_args().partite

    tutte = {cid: c for cid, (c, _) in _tutte().items()}
    personaggi = {c["id"]: c for c in _json("characters.json")}
    forme = _json("forme.json")
    famiglie: dict[str, list[str]] = defaultdict(list)
    for f in forme:
        famiglie[f["base"]].append(f["forma"])
    hawk = tutte["hawk"]
    fanti = [fante(hawk, i, c, p) for i, (c, p) in enumerate(CURVA)]
    # l'ottavo posto di entrambi i mazzi: un attaccante, così anche le difese hanno da fare
    extra = replace(fante(hawk, 10, 3, 6), mossa="strike", magnitudo=2)
    legami, rivalita = _legami()
    out: list[str] = []
    w = out.append

    w("# Censimento del catalogo: dati\n")
    w(
        f"Generato da `scripts/censimento_catalogo.py`: {n} partite simulate per misura, CPU "
        "euristica, regole di base del Duello, mazzi di prova da 8 carte (sei «fanti» senza "
        "effetti, un attaccante da 3 con «strike» e le carte in esame). Ogni seme si gioca due "
        "volte a lati invertiti, così due versioni uguali danno esattamente 50; con 1000 partite "
        "lo scarto casuale è di circa ±3 punti. "
        "Lettura e proposte in `CENSIMENTO_CATALOGO.md`.\n"
    )
    senza = [p for p in personaggi if p not in famiglie]
    w("## 1. Numeri\n")
    w(
        f"- Personaggi base: {len(personaggi)}; forme: {len(forme)}; carte in tutto: "
        f"{len(personaggi) + len(forme)}."
    )
    w(f"- Famiglie con forme: {len(famiglie)}; personaggi base senza varianti: {len(senza)}.")
    costi = Counter(tutte[p].costo for p in personaggi)
    w("- Carte base per costo: " + ", ".join(f"{k}⚡ {costi[k]}" for k in sorted(costi)) + ".\n")

    # ---------- 2. valore degli effetti ----------
    w("## 2. Valore di ogni effetto allo stesso costo\n")
    w(
        "Punti % del mazzo con la carta con l'effetto contro lo stesso mazzo con la carta senza "
        "effetti (50 = l'effetto non cambia nulla). Due fasce: costo 2 (potenza 4, magnitudo 1) e "
        "costo 4 (potenza 8, magnitudo 2).\n"
    )
    usi_m = Counter(c.mossa for c in tutte.values())
    usi_p = Counter(c.passiva for c in tutte.values())
    w("| Effetto | Tipo | Carte che lo usano | Costo 2 | Costo 4 |")
    w("| --- | --- | --- | --- | --- |")
    for tipo, usi in (("mossa", usi_m), ("passiva", usi_p)):
        for eff in sorted(usi, key=lambda e: -usi[e]):
            if eff == "-":
                continue
            valori = []
            for costo, pot, mag in ((2, 4, 1), (4, 8, 2)):
                nudo = replace(fante(hawk, 99, costo, pot), id="prova", magnitudo=mag)
                conx = replace(nudo, mossa=eff) if tipo == "mossa" else replace(nudo, passiva=eff)
                v, _ = confronto(n, [*fanti, conx, extra], [*fanti, nudo, extra])
                valori.append(f"{v:.0f}")
            w(f"| {eff} | {tipo} | {usi[eff]} | {valori[0]} | {valori[1]} |")
    w("")

    # ---------- 3. doppioni ----------
    w("## 3. Doppioni effettivi\n")
    w(
        "Carte con archetipo, costo, potenza, mossa e passiva identici: in partita sono la stessa "
        "carta con un altro nome (contano solo legami, rivalità e tratti). Le forme sono tra "
        "parentesi quadre: una forma uguale alla sua base non cambia nulla nel Duello di base (nel "
        "Duello sperimentale le forme hanno schede proprie).\n"
    )
    gruppi: dict[tuple, list[str]] = defaultdict(list)  # type: ignore[type-arg]
    for cid, c in tutte.items():
        gruppi[(c.arch, c.costo, c.potenza, c.mossa, c.passiva)].append(cid)
    dop = [(k, v) for k, v in gruppi.items() if len(v) > 1]
    w(f"Gruppi: {len(dop)}, carte coinvolte: {sum(len(v) for _, v in dop)}.\n")
    w("| Archetipo | Costo | Potenza | Mossa | Passiva | Carte |")
    w("| --- | --- | --- | --- | --- | --- |")
    for (arch, costo, pot, m, p), ids in sorted(dop, key=lambda x: (-len(x[1]), x[0])):
        nomi = ", ".join(
            f"{tutte[i].nome}{f' [{tutte[i].forma}]' if tutte[i].forma else ''} ({tutte[i].anime})"
            for i in sorted(ids)
        )
        w(f"| {arch} | {costo} | {pot} | {m} | {p} | {nomi} |")
    w("")

    # ---------- 4. voto narrativo e carta ----------
    w("## 4. Voto narrativo, costo e potenza\n")
    w(
        "Oggi potenza e costo derivano solo dal voto (`carte.py`: potenza = (voto − 50) / 4,5, "
        "costo dalla tabella). Il voto narrativo decide quindi anche la forza in partita.\n"
    )
    w("| Anime | Carte | Voto medio | Costo medio | Costo 5-6 | Archetipi più frequenti |")
    w("| --- | --- | --- | --- | --- | --- |")
    per_anime: dict[str, list[Carta]] = defaultdict(list)
    for p in personaggi:
        per_anime[tutte[p].anime].append(tutte[p])
    for anime, cs in sorted(
        per_anime.items(), key=lambda x: -sum(c.rating for c in x[1]) / len(x[1])
    ):
        arch = Counter(c.arch for c in cs).most_common(2)
        w(
            f"| {anime} | {len(cs)} | {sum(c.rating for c in cs) / len(cs):.1f} | "
            f"{sum(c.costo for c in cs) / len(cs):.1f} | {sum(c.costo >= 5 for c in cs)} | "
            f"{', '.join(f'{a} {k}' for a, k in arch)} |"
        )
    w("")

    # ---------- 5. amicizie ----------
    w("## 5. Amicizie (legami): metterli insieme conviene?\n")
    w(
        "Tre giocatori con lo stesso mazzo (sei fanti più la coppia) contro la CPU normale con lo "
        "stesso mazzo senza legame. **A** = CPU normale con la coppia. **B** = CPU che gioca il "
        "secondo amico nella corsia del primo, con la coppia. **C** = come B, ma con una copia "
        "senza legame. «Valore del legame» = B − C (quanto rende quando li metti insieme); "
        "«Insieme conviene» = B − A (positivo: conviene unirli; negativo: conviene separarli). "
        "«Insieme» = quota di partite in cui la CPU normale li ha lasciati nella stessa corsia.\n"
    )
    w("| Coppia | Nome | A | B | C | Valore del legame | Insieme conviene | Insieme (A) |")
    w("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for d in _json("duos.json"):
        a, b = tutte[d["a"]], tutte[d["b"]]
        b_finto = replace(b, id=b.id + "-x", base_id=b.base_id + "-x")
        suo = [*fanti, a, b_finto]
        pa, partite = confronto(n, [*fanti, a, b], suo, legami=legami)
        pb, _ = confronto(n, [*fanti, a, b], suo, cerca(a.id, b.id), legami=legami)
        pc, _ = confronto(n, [*fanti, a, b_finto], suo, cerca(a.id, b_finto.id), legami=legami)
        campo = insieme = 0
        for s, lato in partite:
            ca, cb = corsia_di(s, lato, a.id), corsia_di(s, lato, b.id)
            if ca is not None and cb is not None:
                campo += 1
                insieme += ca == cb
        quota = f"{100 * insieme / campo:.0f}%" if campo else "—"
        w(
            f"| {a.nome} + {b.nome} | {d['nome']} | {pa:.0f} | {pb:.0f} | {pc:.0f} | "
            f"{pb - pc:+.0f} | {pb - pa:+.0f} | {quota} |"
        )
    w("")

    # ---------- 6. rivalità ----------
    w("## 6. Rivalità: lo scontro diretto conviene?\n")
    w(
        "Il primo rivale in un mazzo, il secondo nell'altro (sei fanti più l'attaccante da 3). "
        "«Faccia a faccia» = quota di partite in cui la CPU normale li ha lasciati nella stessa "
        "corsia, con la rivalità e in un controllo senza. «Cercare lo scontro» = punti % di chi "
        "gioca il primo rivale davanti al secondo, contro la CPU normale (50 = né meglio né peggio "
        "di giocarlo dove capita): la rivalità dà +2 a entrambi, quindi conta chi ne approfitta.\n"
    )
    w("| Rivali | Nome | Faccia a faccia | Senza rivalità | Cercare lo scontro |")
    w("| --- | --- | --- | --- | --- |")
    for r in _json("rivalita.json"):
        a, b = tutte[r["a"]], tutte[r["b"]]
        quote = []
        for riv in (rivalita, frozenset()):
            fronte = campo = 0
            for k in range(n // 2):
                s = gioca(k, [*fanti, a, extra], [*fanti, b, extra], legami=legami, rivalita=riv)
                ca, cb = corsia_di(s, 0, a.id), corsia_di(s, 1, b.id)
                if ca is not None and cb is not None:
                    campo += 1
                    fronte += ca == cb
            quote.append(100 * fronte / campo if campo else 0.0)
        cercare, _ = confronto(
            n,
            [*fanti, a, extra],
            [*fanti, b, extra],
            cerca(a.id, "", nemico=b.id),
            legami=legami,
            rivalita=rivalita,
        )
        w(
            f"| {a.nome} – {b.nome} | {r['nome']} | {quote[0]:.0f}% | {quote[1]:.0f}% | "
            f"{cercare:.0f} |"
        )
    w("")

    # ---------- 7. famiglie ----------
    w("## 7. Le 36 famiglie con forme\n")
    w("| Anime | Personaggio | Voto | Carta base | Forme registrate |")
    w("| --- | --- | --- | --- | --- |")
    for bid, fs in sorted(famiglie.items(), key=lambda x: (personaggi[x[0]]["anime"], x[0])):
        c = tutte[bid]
        w(
            f"| {c.anime} | {c.nome} | {c.rating} | {c.costo}⚡ {c.potenza} · {c.arch} | "
            f"{', '.join(fs)} |"
        )
    w("")

    # ---------- 8. senza varianti ----------
    w(f"## 8. I {len(senza)} personaggi base senza varianti\n")
    w("Per anime, dal voto più alto. Mossa e passiva sono gli effetti in partita.\n")
    for anime in sorted({personaggi[p]["anime"] for p in senza}):
        cs = sorted(
            (tutte[p] for p in senza if personaggi[p]["anime"] == anime), key=lambda c: -c.rating
        )
        w(f"### {anime} ({len(cs)})\n")
        w("| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |")
        w("| --- | --- | --- | --- | --- | --- | --- |")
        for c in cs:
            w(
                f"| {c.nome} | {c.rating} | {c.costo} | {c.potenza} | {c.arch} | {c.mossa} | "
                f"{c.passiva} |"
            )
        w("")
    USCITA.write_text("\n".join(out), encoding="utf-8")
    print(f"scritto {USCITA.name}")


if __name__ == "__main__":
    main()
