"""Mazzi pronti da 14 carte per il Duello a basi e valori propri del formato (milestone 66).

Mazzi e valori sono stati misurati con la CPU che ragiona (`ai_basi.piano_pensato`), 600 partite
per sfida: ogni mazzo pronto sta fra 49,8 e 50,3 punti, ogni sfida fra 48 e 52. Ogni mazzo ha due
campioni che più avanti potranno trasformarsi; i personaggi storici della serie restano tutti, le
ultime due carte sono quelle che equilibrano."""

from dataclasses import replace

from app.duello.carte import Carta

MAZZI_PRONTI_BASI: dict[str, tuple[str, list[str]]] = {
    "ciurma": (
        "Ciurma",
        ["monkey-d-luffy", "roronoa-zoro", "sanji", "nami", "usopp", "tony-tony-chopper",
         "nico-robin", "franky", "brook", "jinbe", "portgas-d-ace", "sabo",
         "marshall-d-teach", "charlotte-katakuri"],
    ),
    "shinobi": (
        "Shinobi",
        ["naruto-uzumaki", "sasuke-uchiha", "kakashi-hatake", "sakura-haruno", "shikamaru-nara",
         "hinata-hyuga", "rock-lee", "might-guy", "neji-hyuga", "gaara", "jiraiya", "tsunade",
         "itachi-uchiha", "minato-namikaze"],
    ),
    "saiyan": (
        "Saiyan",
        ["son-goku", "vegeta", "piccolo", "son-gohan", "crilin", "trunks", "tenshinhan",
         "yamcha", "goten", "bulma", "dende", "numero-18", "majin-bu", "whis"],
    ),
    "cacciatori": (
        "Cacciatori di demoni",
        ["tanjiro-kamado", "gyomei-himejima", "obanai-iguro", "nezuko-kamado",
         "tengen-uzui", "genya-shinazugawa", "muichiro-tokito", "giyu-tomioka",
         "kyojuro-rengoku", "mitsuri-kanroji", "zenitsu-agatsuma", "sanemi-shinazugawa",
         "kokushibo", "inosuke-hashibira"],
    ),
}  # fmt: skip
ORDINE_MAZZI_BASI = ("ciurma", "shinobi", "saiyan", "cacciatori")

# Milestone 99, regole di prova a ranghi: i mazzi pronti con la stessa ricetta (2 campioni, 2
# forti, 5 medie, 5 scarse; i Saiyan hanno solo 4 medie in catalogo e una scarsa in più). Dove un
# mazzo qui non c'è vale quello di sopra. Misurati su 480 partite: ogni mazzo fra 47 e 55 su 100.
MAZZI_PRONTI_RANGHI: dict[str, list[str]] = {
    "ciurma": ["monkey-d-luffy", "roronoa-zoro", "kaido", "dracule-mihawk", "sanji",
               "portgas-d-ace", "sabo", "marshall-d-teach", "charlotte-katakuri", "brook",
               "jinbe", "tony-tony-chopper", "nico-robin", "franky"],
    "saiyan": ["son-goku", "vegeta", "majin-bu", "whis", "piccolo", "son-gohan", "trunks",
               "cell", "crilin", "tenshinhan", "yamcha", "goten", "bulma", "numero-18"],
    "cacciatori": ["tanjiro-kamado", "zenitsu-agatsuma", "kokushibo", "muzan-kibutsuji",
                   "gyomei-himejima", "muichiro-tokito", "giyu-tomioka", "kyojuro-rengoku",
                   "sanemi-shinazugawa", "obanai-iguro", "nezuko-kamado", "tengen-uzui",
                   "mitsuri-kanroji", "inosuke-hashibira"],
}  # fmt: skip


def mazzo_pronto(nome: str, ranghi: bool = False) -> list[str]:
    """Le carte di un mazzo pronto; `ranghi`: quelle delle regole di prova a ranghi."""
    if ranghi and nome in MAZZI_PRONTI_RANGHI:
        return list(MAZZI_PRONTI_RANGHI[nome])
    return list(MAZZI_PRONTI_BASI[nome][1])


# Campioni con trasformazione: due per mazzo (decisione del 2026-12-07).
CAMPIONI_BASI = {
    "ciurma": ("monkey-d-luffy", "roronoa-zoro"),
    "shinobi": ("naruto-uzumaki", "sasuke-uchiha"),
    "saiyan": ("son-goku", "vegeta"),
    "cacciatori": ("tanjiro-kamado", "zenitsu-agatsuma"),
}

# Costo e potenza nel Duello a basi, dove diversi dal catalogo. La forza segue gli anime (Goku 11,
# Vegeta 9, sopra Luffy e Naruto), il costo la paga; Tanjiro, Zenitsu e Nezuko costano 3 per dare
# ai Cacciatori qualcosa da giocare nei primi turni. Gli altri modi di gioco non cambiano.
VALORI_BASI: dict[str, tuple[int, int]] = {
    "monkey-d-luffy": (5, 8),
    "naruto-uzumaki": (5, 8),
    "vegeta": (5, 9),
    "tanjiro-kamado": (3, 6),
    "zenitsu-agatsuma": (3, 6),
    "nezuko-kamado": (3, 6),
}


def in_basi(c: Carta) -> Carta:
    """La carta con i valori del Duello a basi."""
    v = VALORI_BASI.get(c.id)
    return c if v is None else replace(c, costo=v[0], potenza=v[1])
