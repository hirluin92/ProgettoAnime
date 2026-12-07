"""Carte ritirate dal catalogo e pulizia di collezioni e mazzi salvati. Funzioni pure.

Le forme che nel Duello erano identiche alla loro base sono state tolte (milestone 56). Chi le
possedeva riceve al loro posto il personaggio base, se non lo aveva già; nei mazzi salvati la
forma diventa la base, o sparisce se la base c'è già (il mazzo va poi completato a mano).
"""

RITIRATE: dict[str, str] = {
    "natsu-dragneel--dragon-force": "natsu-dragneel",
    "meliodas--assalto": "meliodas",
    "freezer--golden": "freezer",
    "erza-scarlet--armatura-purgatorio": "erza-scarlet",
    "denji--chainsaw-man": "denji",
}


def pulisci_collezione(ids: list[str]) -> list[str]:
    """La collezione senza carte ritirate (sostituite dalla base), ordinata e senza ripetizioni."""
    return sorted({RITIRATE.get(i, i) for i in ids})


def pulisci_mazzo(ids: list[str]) -> list[str]:
    """Il mazzo senza carte ritirate: la base al posto della forma, se non c'è già."""
    out: list[str] = []
    for i in ids:
        nuovo = RITIRATE.get(i, i)
        if nuovo not in out:
            out.append(nuovo)
    return out


def da_pulire(collezione: list[str], mazzi: list[dict[str, object]]) -> bool:
    """True se collezione o mazzi contengono ancora carte ritirate."""
    if any(i in RITIRATE for i in collezione):
        return True
    return any(i in RITIRATE for m in mazzi for i in m.get("carte", []))  # type: ignore[attr-defined]


def ripulisci(row: object) -> None:
    """Aggiorna sul posto un profilo (`collezione`, `mazzi`) se contiene carte ritirate."""
    coll: list[str] = list(getattr(row, "collezione", None) or [])
    mazzi: list[dict[str, object]] = list(getattr(row, "mazzi", None) or [])
    if not da_pulire(coll, mazzi):
        return
    row.collezione = pulisci_collezione(coll)  # type: ignore[attr-defined]
    row.mazzi = [  # type: ignore[attr-defined]
        {**m, "carte": pulisci_mazzo(list(m.get("carte", [])))}  # type: ignore[call-overload]
        for m in mazzi
    ]
