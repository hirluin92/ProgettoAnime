"""Carte ritirate dal catalogo e pulizia di collezioni e mazzi salvati. Funzioni pure.

Le forme che nel Duello erano identiche alla loro base sono state tolte (milestone 56). Chi le
possedeva riceve al loro posto il personaggio base, se non lo aveva già; nei mazzi salvati la
forma diventa la base, o sparisce se la base c'è già (il mazzo va poi completato a mano).

Gotenks è stato tolto da tutto il gioco (milestone 97, decisione dell'utente): «la fusione si
scioglie». Chi lo possedeva riceve Goten e Trunks, quelli che non ha già; se li aveva già tutti e
due riceve un rimborso in Kiri. Nei mazzi salvati il suo posto resta vuoto.
"""

RITIRATE: dict[str, str] = {
    "natsu-dragneel--dragon-force": "natsu-dragneel",
    "meliodas--assalto": "meliodas",
    "freezer--golden": "freezer",
    "erza-scarlet--armatura-purgatorio": "erza-scarlet",
    "denji--chainsaw-man": "denji",
}
# carte tolte che non hanno una base: al loro posto arrivano queste, se mancano
SCIOLTE: dict[str, tuple[str, ...]] = {"gotenks": ("goten", "trunks")}
RIMBORSO_SCIOLTA = 60  # Kiri, se le carte al suo posto c'erano già tutte


def pulisci_collezione(ids: list[str]) -> list[str]:
    """La collezione senza carte ritirate (sostituite dalla base, o dalle carte in cui si
    scioglie), ordinata e senza ripetizioni."""
    out: set[str] = set()
    for i in ids:
        out.update(SCIOLTE.get(i) or (RITIRATE.get(i, i),))
    return sorted(out)


def rimborso_sciolte(ids: list[str]) -> int:
    """I Kiri dovuti per le carte sciolte possedute di cui si avevano già tutti i pezzi."""
    mie = set(ids)
    return sum(
        RIMBORSO_SCIOLTA for i, pezzi in SCIOLTE.items() if i in mie and mie.issuperset(pezzi)
    )


def pulisci_mazzo(ids: list[str]) -> list[str]:
    """Il mazzo senza carte ritirate: la base al posto della forma, se non c'è già; una carta
    sciolta lascia il posto vuoto."""
    out: list[str] = []
    for i in ids:
        if i in SCIOLTE:
            continue
        nuovo = RITIRATE.get(i, i)
        if nuovo not in out:
            out.append(nuovo)
    return out


def _tolta(i: str) -> bool:
    return i in RITIRATE or i in SCIOLTE


def da_pulire(collezione: list[str], mazzi: list[dict[str, object]]) -> bool:
    """True se collezione o mazzi contengono ancora carte ritirate."""
    if any(_tolta(i) for i in collezione):
        return True
    return any(_tolta(i) for m in mazzi for i in m.get("carte", []))  # type: ignore[attr-defined]


def ripulisci(row: object) -> None:
    """Aggiorna sul posto un profilo (`collezione`, `mazzi`, `mazzi_basi`, `crediti`) se contiene
    carte ritirate. Il rimborso delle carte sciolte si dà una volta sola: dopo, la carta non è
    più nella collezione."""
    coll: list[str] = list(getattr(row, "collezione", None) or [])
    mazzi: list[dict[str, object]] = list(getattr(row, "mazzi", None) or [])
    basi: list[dict[str, object]] = list(getattr(row, "mazzi_basi", None) or [])
    if not da_pulire(coll, [*mazzi, *basi]):
        return
    if rimborso := rimborso_sciolte(coll):
        row.crediti = (getattr(row, "crediti", 0) or 0) + rimborso  # type: ignore[attr-defined]
    row.collezione = pulisci_collezione(coll)  # type: ignore[attr-defined]
    row.mazzi = [  # type: ignore[attr-defined]
        {**m, "carte": pulisci_mazzo(list(m.get("carte", [])))}  # type: ignore[call-overload]
        for m in mazzi
    ]
    if basi:
        row.mazzi_basi = [  # type: ignore[attr-defined]
            {**m, "carte": pulisci_mazzo(list(m.get("carte", [])))}  # type: ignore[call-overload]
            for m in basi
        ]
