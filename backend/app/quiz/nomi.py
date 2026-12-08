"""Nomi dei personaggi nell'ordine e nella grafia usati in Italia.

AniList scrive il nome prima del cognome («Luffy Monkey») e le vocali lunghe doppie
(«Satoru Gojou»). In Italia si dice «Monkey D. Luffy» e «Satoru Gojo».
"""

import re

# nomi che in Italia si dicono in un altro ordine o con un'altra forma
NOMI = {
    "Luffy Monkey": "Monkey D. Luffy",
    "Zoro Roronoa": "Roronoa Zoro",
    "Robin Nico": "Nico Robin",
    "Law Trafalgar": "Trafalgar Law",
    "Ace Portgas": "Portgas D. Ace",
    "Chopper Tony Tony": "Tony Tony Chopper",
    "Hancock Boa": "Boa Hancock",
    "Doflamingo Donquixote": "Donquixote Doflamingo",
    "Newgate Edward": "Edward Newgate",
    "Gokuu Son": "Goku",
    "Gohan Son": "Gohan",
    "Asuka Langley Souryuu": "Asuka Langley Soryu",
    "Hange Zoe": "Hange Zoë",
}

# parole non giapponesi in cui «ou» va lasciato com'è
_INTATTE = {"Lelouch", "Lamperouge", "Blouse", "Soul", "Makunouchi", "Garou"}


def _parola(p: str) -> str:
    if p in _INTATTE:
        return p
    p = p.replace("uu", "u")
    # vocale lunga «ou» (Gojou, Tanjirou), ma non «Inoue»
    return re.sub(r"ou(?![aeiou])", "o", p)


def nome_it(nome: str) -> str:
    if nome in NOMI:
        return NOMI[nome]
    return " ".join(_parola(p) for p in nome.split(" "))
