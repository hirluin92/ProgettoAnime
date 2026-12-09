"""Esiti di fine partita del Duello a basi per Classificata e Scala (milestone 80).

Stanno qui, e non in `ranked.py` o `scala_basi.py`, perché li usa anche `basi_api.py` nella
risposta del turno finale: così nessuno dei moduli deve importare l'altro all'avvio.
"""

from app.engine.models import Model
from app.profilo import Premio


class RankedEsito(Model):
    mmr_prima: int
    mmr_dopo: int
    lega_prima: str
    divisione_prima: str | None
    lega_dopo: str
    divisione_dopo: str | None
    promosso: bool
    retrocesso: bool
    in_piazzamento: bool
    avversario: str


class PotenziamentoView(Model):
    tipo: str  # vita | attacco | difesa
    carta_id: str
    carta_nome: str
    quanto: int
    testo: str


class ScalaEsito(Model):
    gradino: int  # gradino appena giocato
    vinto: bool | None
    finita: bool
    completata: bool
    vinti: int
    offerte: list[PotenziamentoView]
    premio: Premio | None
