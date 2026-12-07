"""Milestone 56: scheda del Duello separata dal voto e forme doppione ritirate."""

from types import SimpleNamespace

from app.data_loader import (
    load_carte_duello,
    load_characters,
    load_forms,
    load_schede_duello,
    validate,
)
from app.duello.carte import carta_da
from app.ritirate import RITIRATE, pulisci_collezione, pulisci_mazzo, ripulisci


def test_ogni_carta_ha_la_sua_scheda() -> None:
    assert validate() == []
    tutte = {*load_characters(), *load_forms()}
    assert set(load_schede_duello()) == tutte == set(load_carte_duello())


def test_il_voto_non_cambia_la_scheda_del_duello() -> None:
    c = load_characters()["l-lawliet"]
    s = load_schede_duello()[c.id]
    altro_voto = c.model_copy(update={"rating": 60})
    a, b = carta_da(c, s), carta_da(altro_voto, s)
    assert (a.costo, a.potenza, a.mossa, a.passiva) == (b.costo, b.potenza, b.mossa, b.passiva)
    assert a.rating == 95 and b.rating == 60  # il voto resta per asta e album


def test_le_forme_ritirate_non_ci_sono_piu() -> None:
    assert not set(RITIRATE) & {*load_forms(), *load_schede_duello()}
    assert all(base in load_characters() for base in RITIRATE.values())


def test_pulizia_della_collezione_e_dei_mazzi() -> None:
    assert pulisci_collezione(["denji--chainsaw-man", "nami"]) == ["denji", "nami"]
    assert pulisci_collezione(["denji--chainsaw-man", "denji"]) == ["denji"]
    # nel mazzo la forma diventa la base, o sparisce se la base c'è già
    assert pulisci_mazzo(["a", "freezer--golden", "b"]) == ["a", "freezer", "b"]
    assert pulisci_mazzo(["freezer", "freezer--golden"]) == ["freezer"]
    row = SimpleNamespace(
        collezione=["meliodas--assalto"], mazzi=[{"nome": "x", "carte": ["meliodas--assalto"]}]
    )
    ripulisci(row)
    assert row.collezione == ["meliodas"] and row.mazzi == [{"nome": "x", "carte": ["meliodas"]}]


def test_nessuna_forma_identica_alla_sua_base() -> None:
    carte = load_carte_duello()

    def chiave(cid: str) -> tuple[int, int, str, str]:
        c = carte[cid]
        return c.costo, c.potenza, c.mossa, c.passiva

    uguali = [f for f, c in load_forms().items() if chiave(f) == chiave(c.base_id)]
    assert uguali == []


def test_i_personaggi_di_ingegno_non_valgono_per_il_voto() -> None:
    carte = load_carte_duello()
    for cid in ("l-lawliet", "light-yagami", "erwin-smith"):
        assert carte[cid].rating >= 90 and carte[cid].costo == 3 and carte[cid].potenza == 5


def test_forme_della_milestone_59() -> None:
    forme = load_forms()
    nuove = [
        "son-goku--super-saiyan-3",
        "vegeta--ultra-ego",
        "monkey-d-luffy--gear-2",
        "naruto-uzumaki--sei-sentieri",
        "natsu-dragneel--end",
        "meliodas--re-dei-demoni",
    ]
    for f in nuove:
        assert f in forme and f in load_schede_duello()
        assert forme[f].immagine_url == load_characters()[forme[f].base_id].immagine_url
    assert len(forme) == 35 + 19
