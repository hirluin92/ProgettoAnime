"""Duello a basi fra due amici in una stanza (milestone 62): piani segreti, timer, rivincita."""

import random
from dataclasses import dataclass, field
from typing import Any

from app import basi_registro
from app.basi_api import (
    carte_di,
    carte_note,
    eventi_basi,
    forme_forti,
    forme_per,
    vista_basi,
)
from app.duello import basi2 as B
from app.duello import registro_basi as REG
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI

MARGINE_RACCONTO = 6.0  # secondi in più dopo un turno, per leggere il racconto


@dataclass
class StanzaBasi:
    giocatori: list[str]  # [lato 0, lato 1]
    mazzi: list[str]  # id dei mazzi pronti
    seed: int
    durata: float  # secondi per turno
    stato: B.Stato = field(init=False)
    piani: list[B.Piano | None] = field(init=False)
    eventi: list[list[dict[str, Any]]] = field(init=False)
    scadenza: float = 0.0
    rivincita: set[str] = field(default_factory=set)
    partita: int = 1
    forme: list[dict[str, str]] = field(default_factory=lambda: [{}, {}])  # segrete, per lato
    regole: str = "nuove"  # nome delle regole: quelle del gioco, o "classiche"
    codice: str = ""  # codice del registro della partita (milestone 71)
    registro: dict[str, Any] = field(default_factory=dict)

    def avvia(self, adesso: float) -> None:
        m0, m1 = (carte_di(MAZZI_PRONTI_BASI[m][1]) for m in self.mazzi)
        if B.REGOLE[self.regole].base_semplice:  # una sola forma: la più forte
            forme = [forme_forti(m0), forme_forti(m1)]
        else:
            forme = [forme_per(m0, self.forme[0]), forme_per(m1, self.forme[1])]
        self.stato = B.nuovo(self.seed, m0, m1, forme=forme, regole=B.REGOLE[self.regole])
        self.codice = basi_registro.nuovo_codice()
        extra = {"mazzi_nomi": list(self.mazzi), "regole": self.regole,
                 "piste": B.REGOLE[self.regole].piste}  # fmt: skip
        self.registro = REG.nuovo_registro("amici", self.seed, [m0, m1], self.stato.poteri, forme,
                                           extra)  # fmt: skip
        basi_registro.salva(self.codice, self.registro)
        self.piani = [None, None]
        self.eventi = [[], []]
        self.scadenza = adesso + self.durata
        self.rivincita = set()

    def lato(self, pid: str) -> int:
        return self.giocatori.index(pid)

    def invia(self, pid: str, piano: B.Piano, adesso: float) -> bool:
        """Consegna il piano del giocatore; True se il turno si è risolto."""
        if self.stato.finita:
            raise B.MossaNonValida("la partita è finita")
        lato = self.lato(pid)
        B.valida(self.stato, lato, piano)
        self.piani[lato] = piano
        if all(p is not None for p in self.piani):
            self._risolvi(adesso)
            return True
        return False

    def tick(self, adesso: float) -> bool:
        if self.stato.finita or adesso < self.scadenza:
            return False
        self._risolvi(adesso)
        return True

    def _risolvi(self, adesso: float) -> None:
        piani = [p or B.Piano() for p in self.piani]
        carte = carte_note(self.stato)
        ev = B.gioca_turno(self.stato, piani[0], piani[1])
        REG.aggiungi_turno(self.registro, piani[0], piani[1], self.stato)
        basi_registro.salva(self.codice, self.registro)
        self.eventi = [eventi_basi(ev, 0, carte), eventi_basi(ev, 1, carte)]
        self.piani = [None, None]
        self.scadenza = adesso + self.durata + MARGINE_RACCONTO

    def chiedi_rivincita(self, pid: str, adesso: float) -> bool:
        """Quando la chiedono entrambi riparte con i mazzi scambiati; True se è ripartita."""
        if not self.stato.finita:
            raise B.MossaNonValida("la partita non è finita")
        self.rivincita.add(pid)
        if len(self.rivincita) < 2:
            return False
        self.mazzi = self.mazzi[::-1]
        self.forme = self.forme[::-1]  # le forme scelte seguono il mazzo
        self.seed = random.Random(self.seed).randrange(2**31)
        self.partita += 1
        self.avvia(adesso)
        return True

    def messaggio(self, pid: str, nomi: dict[str, str], adesso: float) -> dict[str, Any]:
        lato = self.lato(pid)
        altro = self.giocatori[1 - lato]
        return {
            "vista": vista_basi(self.stato, lato),
            "eventi": self.eventi[lato],
            "scadenza": self.scadenza,
            "now": adesso,
            "inviato": self.piani[lato] is not None,
            "avversario_pronto": self.piani[1 - lato] is not None,
            "avversario": nomi.get(altro, ""),
            "mazzi": [
                MAZZI_PRONTI_BASI[self.mazzi[lato]][0],
                MAZZI_PRONTI_BASI[self.mazzi[1 - lato]][0],
            ],  # fmt: skip
            "rivincita": sorted(nomi.get(p, "") for p in self.rivincita),
            "partita": self.partita,
            "codice": self.codice,
        }
