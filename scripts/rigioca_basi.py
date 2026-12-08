"""Rigioca una partita del Duello a basi dal suo registro (milestone 71). Dalla cartella backend:
    uv run python ../scripts/rigioca_basi.py CODICE            # registro segnalato sul sito
    uv run python ../scripts/rigioca_basi.py --file reg.json   # registro salvato in un file
    uv run python ../scripts/rigioca_basi.py CODICE --turno 5  # solo il turno 5

Il codice si ottiene dal tasto «Segnala un problema» nella partita. Per ogni turno stampa la plancia
prima del turno (Attacco/Difesa/Vita di ogni carta, vita delle basi), i piani dei due lati e tutti
gli eventi, fase per fase, con i numeri. Il lato 0 è chi ha giocato dal sito (contro la CPU) o
l'ospite della stanza (fra amici).
"""

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.duello import basi2 as B  # noqa: E402
from app.duello.registro_basi import rigioca  # noqa: E402

SITO = "https://arena-anime-backend.onrender.com"


def scarica(codice: str, sito: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"{sito}/api/basi/registro/{codice.upper()}", timeout=90) as r:
        out: dict[str, Any] = json.load(r)
    if out.get("nota"):
        print(f"Nota del giocatore: {out['nota']}\n")
    return dict(out["dati"])


def scheda(i: B.Istanza, s: B.Stato) -> str:
    extra = ""
    if i.stordita:
        extra += " stordita"
    if i.base is not None:
        extra += " (forma)"
    return f"{i.carta.nome} A{B.attacco(s, i)} D{B.difesa(s, i)} V{i.vita}/{i.vita_max}{extra}"


def plancia(s: B.Stato) -> None:
    for lato in (0, 1):
        L = s.lati[lato]
        mano = ", ".join(f"{c.nome}({c.costo})" for c in L.mano)
        print(f"  Lato {lato}: energia {L.energia}, mano [{mano}], mazzo {len(L.mazzo)}")
    for c in range(B.CORSIE):
        basi = " / ".join(
            f"base{lato} {'CADUTA' if s.lati[lato].basi[c].caduta else s.lati[lato].basi[c].vita}"
            for lato in (0, 1)
        )
        print(f"  Corsia {c + 1} ({s.poteri[c]}): {basi}")
        for lato in (0, 1):
            posti = [scheda(x, s) if x else "—" for x in s.campo[c][lato]]
            print(f"     lato {lato}: " + " | ".join(posti))


def nomi_di(s: B.Stato) -> dict[int, str]:
    return {i.uid: i.carta.nome for i in B.carte_in_campo(s)}


def piano_testo(p: B.Piano, s: B.Stato, nomi: dict[int, str]) -> list[str]:
    righe = []
    for x in p.schiera:
        righe.append(
            f"schiera {NOMI_CARTE.get(x.carta, x.carta)} "
            f"in corsia {x.corsia + 1}, posto {x.posto + 1}"
        )
    for o in p.ordini:
        t = f"{o.tipo} {nomi.get(o.uid, o.uid)}"
        if o.tipo == "abilita":
            i = B.trova(s, o.uid)
            t += f" «{i.carta.attiva.nome}»" if i else ""
        if o.bersaglio is not None:
            t += f" → {nomi.get(o.bersaglio, o.bersaglio)}"
        if o.corsia is not None:
            t += f" → corsia {o.corsia + 1}, posto {(o.posto or 0) + 1}"
        righe.append(t)
    return righe or ["(niente)"]


NOMI_CARTE: dict[str, str] = {}  # id -> nome, dai mazzi del registro


def evento_testo(e: dict[str, Any], nomi: dict[int, str]) -> str:
    def n(k: str) -> str:
        v = e.get(k)
        return str(nomi.get(v, v)) if isinstance(v, int) else str(v)

    t = e["t"]
    if t == "schiera":
        nomi[e["uid"]] = NOMI_CARTE.get(e["carta"], e["carta"])
        dove = f"corsia {e['corsia'] + 1}"
        return f"lato {e['lato']} schiera {nomi[e['uid']]} ({dove}), vita {e['vita']}"
    if t == "colpo":
        dove = "la BASE" if e.get("base") else n("bersaglio")
        return f"{n('uid')} colpisce {dove}: {e['n']}"
    if t == "danno":
        return f"{n('uid')} perde {e['n']} ({e.get('fonte', '')}), vita {e.get('vita')}"
    if t == "base":
        return f"base lato {e['lato']} corsia {e['corsia'] + 1}: −{e['n']} → {e['vita']}"
    if t == "abilita":
        b = f" su {n('bersaglio')}" if e.get("bersaglio") is not None else ""
        return f"{n('uid')} usa «{e.get('nome', e.get('tipo'))}»{b}"
    if t == "trasforma":
        return f"{n('uid')} si trasforma: {e.get('nome')} (+{e.get('n')} vita)"
    resto = {k: v for k, v in e.items() if k != "t"}
    for k in ("uid", "bersaglio"):
        if k in resto:
            resto[k] = n(k)
    return f"{t} {resto}"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser()
    ap.add_argument("codice", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--sito", default=SITO)
    ap.add_argument("--turno", type=int)
    a = ap.parse_args()
    if a.file:
        reg = json.loads(Path(a.file).read_text(encoding="utf-8"))
        reg = reg.get("dati", reg)
    elif a.codice:
        reg = scarica(a.codice, a.sito)
    else:
        ap.error("serve il codice o --file")
    print(f"Partita {reg['tipo']} · seme {reg['seed']} · mazzi {reg.get('mazzi_nomi')} · "
          f"turni {len(reg['piani'])} · vincitore {reg.get('vincitore')}")  # fmt: skip
    NOMI_CARTE.update({c["id"]: c["nome"] for m in reg["mazzi"] for c in m})
    nomi: dict[int, str] = {}
    for prima, p0, p1, ev in rigioca(reg):
        nomi.update(nomi_di(prima))
        if a.turno and prima.turno != a.turno:
            for e in ev:
                if e["t"] == "schiera":
                    nomi[e["uid"]] = NOMI_CARTE.get(e["carta"], e["carta"])
            continue
        print(f"\n===== Turno {prima.turno} (iniziativa lato {B.iniziativa(prima)}) =====")
        plancia(prima)
        for lato, p in ((0, p0), (1, p1)):
            print(f"  Piano lato {lato}: " + "; ".join(piano_testo(p, prima, nomi)))
        print("  --- cosa succede ---")
        for e in ev:
            print("   " + evento_testo(e, nomi))


if __name__ == "__main__":
    main()
