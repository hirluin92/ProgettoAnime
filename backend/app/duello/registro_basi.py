"""Registro di una partita del Duello a basi (milestone 71): quanto basta per rigiocarla uguale.

Il motore è deterministico: seme, mazzi (nell'ordine prima del mescolamento), poteri delle corsie,
forme scelte e i piani dei due lati a ogni turno ricostruiscono la partita colpo per colpo.
Funzioni pure: ricevono e restituiscono dati (dict serializzabili in JSON).
"""

from collections.abc import Iterator
from dataclasses import asdict, replace
from typing import Any

from app.duello import basi2 as B

VERSIONE = 2  # dalla 2 i poteri seguono il disegno dell'arena (vulcano sulla lava…)


def carta_a_dict(c: B.Carta2) -> dict[str, Any]:
    return asdict(c)


def carta_da_dict(d: dict[str, Any]) -> B.Carta2:
    return B.Carta2(**{**d, "passiva": B.Abilita(**d["passiva"]),
                       "attiva": B.Abilita(**d["attiva"]),
                       "dono": B.Abilita(**d["dono"]) if "dono" in d else B.NESSUNA})  # fmt: skip


def piano_a_dict(p: B.Piano) -> dict[str, Any]:
    return asdict(p)


def piano_da_dict(d: dict[str, Any]) -> B.Piano:
    return B.Piano(
        tuple(
            B.Schiera(**{**x, "tributi": tuple(x.get("tributi", ()))}) for x in d.get("schiera", [])
        ),
        tuple(B.Ordine(**x) for x in d.get("ordini", [])),
        tuple(B.Trappola(**x) for x in d.get("trappole", [])),
        tuple(B.Scarto(**x) for x in d.get("scarti", [])),
    )


def nuovo_registro(
    tipo: str,
    seed: int,
    mazzi: list[list[B.Carta2]],
    poteri: list[str],
    forme: list[dict[str, B.Forma2]],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """`tipo`: "cpu" o "amici". `extra`: dati in più da leggere (livello, nomi dei mazzi)."""
    return {
        "versione": VERSIONE,
        "tipo": tipo,
        "seed": seed,
        "mazzi": [[carta_a_dict(c) for c in m] for m in mazzi],
        "poteri": list(poteri),
        "forme": [
            {
                k: {
                    "carta": carta_a_dict(f.carta),
                    "supplemento": f.supplemento,
                    "attesa": f.attesa,
                }
                for k, f in fs.items()
            }  # fmt: skip
            for fs in forme
        ],
        "piani": [],
        "finita": False,
        "vincitore": None,
        **(extra or {}),
    }


def aggiungi_turno(reg: dict[str, Any], p0: B.Piano, p1: B.Piano, s: B.Stato) -> None:
    """Dopo aver giocato il turno: i due piani e, se è finita, chi ha vinto."""
    reg["piani"].append([piano_a_dict(p0), piano_a_dict(p1)])
    reg["finita"] = s.finita
    reg["vincitore"] = s.vincitore


def stato_iniziale(reg: dict[str, Any]) -> B.Stato:
    mazzi = [[carta_da_dict(c) for c in m] for m in reg["mazzi"]]
    forme = [
        {
            k: B.Forma2(carta_da_dict(f["carta"]), f["supplemento"], f["attesa"])
            for k, f in fs.items()
        }  # fmt: skip
        for fs in reg["forme"]
    ]
    # i poteri delle corsie vengono dal seme (passarli cambierebbe il mescolamento dei mazzi):
    # quelli salvati servono solo da controllo
    disegno = int(reg.get("versione", 1)) >= 2
    # dalla milestone 90 il registro dice con quali regole si è giocato (mazzi e forme sono
    # salvati come sono scritti: li adatta `nuovo`)
    regole = B.REGOLE[reg.get("regole", "classiche")]
    if regole.piste and not reg.get("piste"):
        # una partita con le regole nuove di prima della milestone 92 (piste e campioni assi)
        regole = replace(regole, piste=False, asso=0)
    # i potenziamenti della Scala (dalla milestone 94 si sommano dopo l'adattamento alle regole)
    bonus = [{k: (v[0], v[1], v[2]) for k, v in b.items()} for b in reg.get("bonus", [])]
    s = B.nuovo(reg["seed"], mazzi[0], mazzi[1], forme=forme, disegno=disegno, regole=regole,
                bonus=bonus or None)  # fmt: skip
    if s.poteri != reg["poteri"]:
        raise ValueError("il registro non corrisponde al seme")
    return s


def rigioca(
    reg: dict[str, Any],
) -> Iterator[tuple[B.Stato, B.Piano, B.Piano, list[dict[str, Any]]]]:
    """Turno per turno: lo stato PRIMA del turno (copia), i due piani e gli eventi del turno."""
    s = stato_iniziale(reg)
    for p0d, p1d in reg["piani"]:
        prima = B.clona(s)
        p0, p1 = piano_da_dict(p0d), piano_da_dict(p1d)
        ev = B.gioca_turno(s, p0, p1)
        yield prima, p0, p1, ev
