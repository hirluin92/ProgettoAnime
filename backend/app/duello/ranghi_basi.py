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


def livello_di(rango: str, voto: int, risvegliato: bool = False) -> int:
    """Le stelle della carta, da 1 a 10: tre gradini fra le scarse, uno per le medie, due per
    le forti e due per i campioni, secondo il voto del personaggio. Il Risveglio ne aggiunge due."""
    if rango == "campione":
        return (7 if voto < 90 else 8) + (2 if risvegliato else 0)
    if rango == "forte":
        return 5 if voto <= 93 else 6
    if rango == "media":
        return 4
    return 1 if voto <= 67 else 2 if voto <= 74 else 3


def grado_di(segni: Sequence[str]) -> int:
    """Quanto è marcata l'indole: quanti segni del personaggio la dicono (0 se non ne ha)."""
    indole = indole_di(segni)
    return sum(1 for s in segni if INDOLE_DEL_SEGNO.get(s) == indole) if indole else 0


# Scala larga (milestone 100): i numeri in centinaia. L'indole pesa di più se è più marcata;
# le proporzioni sono quelle misurate per `INDOLE` (un punto d'Attacco vale due di Vita).
INDOLE_LARGA: dict[str, tuple[tuple[int, int, int], ...]] = {
    "aggressiva": ((3, 0, -6), (4, 0, -8), (5, 0, -10)),
    "guardinga": ((0, 6, -3), (0, 8, -4), (0, 10, -5)),
    "coriacea": ((-3, 0, 9), (-4, 0, 12), (-5, 0, 15)),
}
# dove sta una carta dentro il suo rango, dal voto: (voto più basso, voto più alto, riga di
# partenza e riga d'arrivo nella tabella del ruolo, quanta strada fa fra le due)
FASCIA_RANGO = {
    "scarsa": (60, 80, 0, 1, 1.0),
    "media": (85, 90, 2, 3, 0.4),
    "forte": (91, 97, 3, 4, 0.4),
    "campione": (80, 98, 5, 5, 0.0),
}
ATTACCO_MINIMO, VITA_MINIMA = 2, 3  # in centinaia


def numeri_larghi(
    rango: str,
    voto: int,
    indole: str,
    grado: int,
    righe: Sequence[tuple[int, int, int]],
) -> tuple[int, int, int]:
    """Attacco, Difesa e Vita a centinaia di una carta di questo rango. `righe`: i numeri del
    suo ruolo per gradino (in punti, uno vale 500). Dentro il rango la carta sale col voto del
    personaggio; l'indole la sposta, tanto più quanto è marcata (se non c'è spazio, di meno)."""
    basso, alto, da, a, strada = FASCIA_RANGO.get(rango, FASCIA_RANGO["scarsa"])
    t = strada * min(1.0, max(0.0, (voto - basso) / (alto - basso)))
    cento = [round((righe[da][k] + (righe[a][k] - righe[da][k]) * t) * 5) for k in range(3)]
    for g in range(min(grado, 3), 0, -1):
        d = INDOLE_LARGA.get(indole, ((0, 0, 0),) * 3)[g - 1]
        att, dif, pv = cento[0] + d[0], cento[1] + d[1], cento[2] + d[2]
        if att >= ATTACCO_MINIMO and pv >= VITA_MINIMA and dif >= 0:
            cento = [att, dif, pv]
            break
    return cento[0] * 100, cento[1] * 100, max(1, cento[2]) * 100


# Milestone 101: gli effetti delle carte scarse, sul modello delle carte deboli che nei giochi di
# carte coi mostri si giocano lo stesso perché portano un vantaggio. Ogni scarsa ne ha uno solo,
# preso dai segni del personaggio (il primo di quest'ordine che ha) o scritto a mano per i
# personaggi più noti. Il numero è in centinaia (0: l'effetto non ha numeri).
EFFETTO_DEL_SEGNO: tuple[tuple[str, str], ...] = (
    ("HEAL", "mano_cura"),  # chi cura soccorre dalla mano
    ("PSYCHIC", "mano_blocca"),  # chi lega o confonde intralcia un nemico dalla mano
    ("BARRIER", "baluardo"),  # chi ha barriere fa muro
    ("STEALTH", "agguato"),  # ninja e assassini colpiscono chi li tocca
    ("SUMMON", "ritorno"),  # chi evoca torna in mano se lo sacrifichi
    ("AURA", "sprone"),  # la sua caduta dà forza a un compagno
    ("REGEN", "resiste"),  # chi si rigenera non cade al primo colpo
    ("MOBILITY", "mano_riparo"),  # chi si muove svelto si mette in mezzo
    ("SPEED", "assalto"),  # chi è veloce colpisce forte appena entra
    ("GIANT", "resiste"),
    ("TRANSFORM", "resiste"),
)
EFFETTO_DI_TUTTI = "lascito"  # chi non ha altro: quando cade, peschi
EFFETTO_A_MANO: dict[str, str] = {
    # I quattro mazzi pronti hanno la stessa dote: un Intralcio e un aiuto dalla mano, tre effetti
    # in campo. Con doti diverse (tre effetti dalla mano a un mazzo, uno a un altro) i mazzi si
    # sbilanciavano: l'ha notato l'utente guardando l'elenco, e le misure lo confermavano.
    # Saiyan
    "tenshinhan": "mano_blocca",  # il Colpo del sole acceca
    "yamcha": "mano_riparo",  # si mette in mezzo
    "crilin": "sprone",  # l'amico che cade e fa infuriare i compagni
    "bulma": "pesca",  # il genio: quando entra peschi
    "goten": "assalto",
    "numero-18": "assalto",
    # Shinobi
    "shikamaru-nara": "mano_blocca",  # il controllo dell'ombra
    "sakura-haruno": "mano_cura",
    "hinata-hyuga": "sprone",  # cade davanti a Naruto, e lui si scatena
    "rock-lee": "assalto",  # apre le porte appena entra
    "neji-hyuga": "baluardo",  # la rotazione
    # Ciurma
    "nico-robin": "mano_blocca",  # le sue mani trattengono chiunque
    "tony-tony-chopper": "mano_cura",
    "brook": "resiste",  # è già morto una volta
    "jinbe": "baluardo",
    "franky": "assalto",
    # Cacciatori
    "obanai-iguro": "mano_blocca",  # il serpente avvolge
    "mitsuri-kanroji": "mano_riparo",  # la frusta che copre i compagni
    "tengen-uzui": "agguato",  # era uno shinobi
    "inosuke-hashibira": "assalto",  # carica a testa bassa
    "nezuko-kamado": "baluardo",  # fa scudo ai suoi
}
EFFETTO_NUMERO = {  # in centinaia
    "mano_cura": 10,
    "mano_blocca": 10,
    "mano_riparo": 10,
    "agguato": 10,
    "sprone": 3,
    "assalto": 5,
}
EFFETTI_DALLA_MANO = {"mano_cura": "alleato", "mano_riparo": "alleato", "mano_blocca": "nemico"}
NOME_EFFETTO = {
    "pesca": "Ricerca",
    "lascito": "Lascito",
    "baluardo": "Baluardo",
    "agguato": "Agguato",
    "ritorno": "Ritorno",
    "sprone": "Sprone",
    "resiste": "Tenacia",
    "assalto": "Assalto",
    "mano_cura": "Soccorso",
    "mano_riparo": "Riparo",
    "mano_blocca": "Intralcio",
}


def effetto_di(carta_id: str, rango: str, segni: Sequence[str]) -> str:
    """L'effetto di una carta scarsa (vuoto per gli altri ranghi)."""
    if rango != "scarsa":
        return ""
    if carta_id in EFFETTO_A_MANO:
        return EFFETTO_A_MANO[carta_id]
    return next((e for s, e in EFFETTO_DEL_SEGNO if s in segni), EFFETTO_DI_TUTTI)


def errori_ranghi(ranghi: Sequence[str]) -> list[str]:
    """Perché un mazzo non rispetta i tetti dei ranghi (lista vuota: li rispetta)."""
    nomi = {"campione": "campioni", "forte": "carte forti"}
    return [
        f"al massimo {tetto} {nomi[r]} (ora {n})"
        for r, tetto in TETTO_RANGO.items()
        if (n := sum(1 for x in ranghi if x == r)) > tetto
    ]
