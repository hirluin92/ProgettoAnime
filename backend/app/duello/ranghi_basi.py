"""I ranghi delle carte nel Duello a basi (milestone 99, regole di prova «posizioni»).

Quattro ranghi, dal più debole al più forte: scarse, medie, forti, campioni. Dentro un rango le
carte costano uguale e hanno numeri vicini; il ruolo dà la forma (chi colpisce, chi regge) e
l'indole del personaggio la sposta di poco. Solo dati e funzioni pure: il rango viene dalla
rarità della carta, l'indole dai segni del personaggio nel catalogo.
"""

from collections.abc import Sequence

RANGHI = ("scarsa", "media", "forte", "campione")
# quanto costa schierare una carta di ogni rango
COSTO_RANGO = {"scarsa": 2, "media": 3, "forte": 4, "campione": 6}
# le scarse col voto più basso costano 1 (e hanno i numeri del costo 1)
VOTO_SCARSA_LEGGERA = 72
RANGO_DA_RARITA = {"comune": "scarsa", "rara": "media", "epica": "forte", "leggendaria": "forte"}
# quante carte di un rango può avere un mazzo (gli altri ranghi sono liberi)
TETTO_RANGO = {"campione": 2, "forte": 3}

# L'indole: da che parte pende il personaggio. Sposta Attacco, Difesa e Vita senza cambiare il
# peso della carta (misurato: un mazzo tutto di un'indole non batte lo stesso mazzo senza).
INDOLI = ("aggressiva", "guardinga", "coriacea")
INDOLE: dict[str, tuple[int, int, int]] = {
    "aggressiva": (1, 0, -2),
    "guardinga": (0, 2, -1),
    "coriacea": (-1, 0, 3),
}
# cosa dice ogni segno del catalogo. MELEE non dice niente: ce l'ha quasi metà dei personaggi
INDOLE_DEL_SEGNO = {
    "ENERGY": "aggressiva", "ELEMENT": "aggressiva", "RANGE": "aggressiva", "SPEED": "aggressiva",
    "BARRIER": "guardinga", "AURA": "guardinga", "STEALTH": "guardinga", "PSYCHIC": "guardinga",
    "MOBILITY": "guardinga",
    "GIANT": "coriacea", "REGEN": "coriacea", "HEAL": "coriacea", "SUMMON": "coriacea",
    "TRANSFORM": "coriacea",
}  # fmt: skip


def rango_di(rarita: str, campione: bool) -> str:
    """Il rango di una carta: campione se ha una trasformazione, altrimenti dalla rarità."""
    return "campione" if campione else RANGO_DA_RARITA.get(rarita, "scarsa")


def indole_di(segni: Sequence[str]) -> str:
    """L'indole che esce dai segni del personaggio: quella che ne raccoglie di più; a parità
    decide il segno scritto prima (è il più suo). Nessun segno che parli: nessuna indole."""
    voti: dict[str, int] = {}
    for s in segni:
        if (i := INDOLE_DEL_SEGNO.get(s)) is not None:
            voti[i] = voti.get(i, 0) + 1
    if not voti:
        return ""
    piu = max(voti.values())
    return next(i for i in voti if voti[i] == piu)  # i dict tengono l'ordine dei segni


def costo_di(rango: str, voto: int) -> int:
    """Il costo di una carta di questo rango (0 se il rango non si sa)."""
    if rango == "scarsa" and voto < VOTO_SCARSA_LEGGERA:
        return 1
    return COSTO_RANGO.get(rango, 0)


def con_indole(numeri: tuple[int, int, int], indole: str) -> tuple[int, int, int]:
    """Attacco, Difesa e Vita spostati dall'indole. Se lo spostamento porterebbe l'Attacco o la
    Vita sotto 1 la carta resta com'è: una carta già al minimo non ha niente da cedere."""
    d = INDOLE.get(indole)
    if d is None:
        return numeri
    att, dif, pv = numeri[0] + d[0], numeri[1] + d[1], numeri[2] + d[2]
    return numeri if att < 1 or pv < 1 or dif < 0 else (att, dif, pv)


def errori_ranghi(ranghi: Sequence[str]) -> list[str]:
    """Perché un mazzo non rispetta i tetti dei ranghi (lista vuota: li rispetta)."""
    nomi = {"campione": "campioni", "forte": "carte forti"}
    return [
        f"al massimo {tetto} {nomi[r]} (ora {n})"
        for r, tetto in TETTO_RANGO.items()
        if (n := sum(1 for x in ranghi if x == r)) > tetto
    ]
