"""Mazzi pronti da 12 carte per il Duello a basi (milestone 62), per chi non ha ancora un mazzo
proprio. Uno per serie, con carte economiche per i primi turni e qualche coppia di amici."""

MAZZI_PRONTI_BASI: dict[str, tuple[str, list[str]]] = {
    "ciurma": (
        "Ciurma",
        ["monkey-d-luffy", "roronoa-zoro", "sanji", "nami", "usopp", "tony-tony-chopper",
         "nico-robin", "franky", "brook", "jinbe", "portgas-d-ace", "sabo"],
    ),
    "shinobi": (
        "Shinobi",
        ["naruto-uzumaki", "sasuke-uchiha", "kakashi-hatake", "sakura-haruno", "shikamaru-nara",
         "hinata-hyuga", "rock-lee", "might-guy", "neji-hyuga", "gaara", "jiraiya", "tsunade"],
    ),
    "saiyan": (
        "Saiyan",
        ["son-goku", "vegeta", "piccolo", "son-gohan", "crilin", "trunks", "tenshinhan",
         "yamcha", "goten", "bulma", "dende", "numero-18"],
    ),
    "cacciatori": (
        "Cacciatori di demoni",
        ["tanjiro-kamado", "gyomei-himejima", "obanai-iguro", "nezuko-kamado",
         "tengen-uzui", "genya-shinazugawa", "muichiro-tokito", "giyu-tomioka",
         "kyojuro-rengoku", "mitsuri-kanroji", "zenitsu-agatsuma", "sanemi-shinazugawa"],
    ),
}  # fmt: skip
ORDINE_MAZZI_BASI = ("ciurma", "shinobi", "saiyan", "cacciatori")
