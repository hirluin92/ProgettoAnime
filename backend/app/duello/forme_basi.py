"""Le forme dei campioni nel Duello a basi (milestone 67). Solo dati: il motore riceve le `Forma`
già costruite da `forma_basi`.

Valori di partenza della proposta (PROPOSTA_TRASFORMAZIONI_BASI.md), da misurare con
`scripts/misura_mazzi_basi.py`. Le forme senza annuncio costano +2 e danno +3/+4; quelle con
annuncio costano +3 e rischiano di andare perse, ma danno di più.
"""

from dataclasses import dataclass, replace

from app.duello.basi import Forma
from app.duello.carte import Carta


@dataclass(frozen=True)
class SchedaForma:
    id: str  # id della forma nel catalogo
    supplemento: int
    aumento: int
    annuncio: bool
    effetto: str
    n: int
    passiva: str
    magnitudo: int = 0
    attesa: int = 1


S = SchedaForma
# per ogni campione: le forme fra cui scegliere, la prima è quella proposta
FORME_BASI: dict[str, tuple[SchedaForma, ...]] = {
    "monkey-d-luffy": (
        S("monkey-d-luffy--gear-4", 2, 4, False, "salto", 0, "rage", 2),
        S("monkey-d-luffy--gear-5", 3, 5, True, "aoe", 2, "dodge"),
    ),
    "roronoa-zoro": (
        S("roronoa-zoro--asura", 2, 3, False, "multi", 2, "crit", 2),
        S("roronoa-zoro--re-degli-inferi", 3, 4, True, "colpo", 4, "perfora"),
    ),
    "naruto-uzumaki": (
        S("naruto-uzumaki--eremita", 0, 3, False, "energia", 0, "regen", 3, attesa=2),
        S("naruto-uzumaki--modalita-kurama", 3, 4, False, "buff", 2, "aura_atk"),
    ),
    "sasuke-uchiha": (
        S("sasuke-uchiha--segno-maledetto", 1, 3, False, "-", 0, "maledetto", 2),
        S("sasuke-uchiha--rinnegan", 3, 4, True, "colpo_perfora", 4, "perfora"),
    ),
    "son-goku": (
        S("son-goku--super-saiyan", 2, 3, False, "colpo", 2, "rage", 2),
        S("son-goku--ultra-istinto", 3, 3, True, "-", 0, "ultra"),
    ),
    "vegeta": (
        S("vegeta--super-saiyan-blue", 2, 3, False, "-", 0, "orgoglio", 2),
        S("vegeta--ultra-ego", 3, 4, True, "-", 0, "ego"),
    ),
    "tanjiro-kamado": (S("tanjiro-kamado--segno", 2, 4, False, "fronte", 3, "laststand", 1),),
    "zenitsu-agatsuma": (
        S("zenitsu-agatsuma--dio-del-tuono", 2, 4, False, "debole", 3, "firststrike"),
    ),
}  # fmt: skip


def scheda(base_id: str, forma_id: str | None) -> SchedaForma | None:
    """La scheda della forma scelta (None o sconosciuta: la prima del campione)."""
    opz = FORME_BASI.get(base_id, ())
    return next((f for f in opz if f.id == forma_id), opz[0] if opz else None)


def forma_basi(base: Carta, carta_forma: Carta, sc: SchedaForma) -> Forma:
    """La `Forma` del motore: la carta della forma con i valori del Duello a basi."""
    carta = replace(
        carta_forma,
        costo=base.costo + sc.supplemento,
        potenza=base.potenza + sc.aumento,
        mossa=base.mossa,
        passiva=sc.passiva,
        magnitudo=sc.magnitudo,
    )
    return Forma(carta, sc.supplemento, sc.aumento, sc.annuncio, sc.effetto, sc.n, sc.attesa)
