"""Registri delle partite del Duello a basi nel database (milestone 71).

Ogni partita (contro la CPU o fra amici) ha un codice breve; a ogni turno si salvano i piani.
Se il salvataggio fallisce la partita va avanti lo stesso: il registro serve solo a controllare.
I registri non segnalati si cancellano dopo `GIORNI_REGISTRO` giorni.
"""

import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete

from app.db.models import RegistroBasi
from app.db.session import session_scope

log = logging.getLogger(__name__)
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # niente 0/O, 1/I/L
GIORNI_REGISTRO = 7


def nuovo_codice() -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(6))


def salva(codice: str, dati: dict[str, Any]) -> None:
    """Crea o aggiorna il registro `codice` con i dati di adesso."""
    try:
        with session_scope() as db:
            r = db.get(RegistroBasi, codice)
            if r is None:
                _pulisci(db)
                r = RegistroBasi(codice=codice, tipo=dati.get("tipo", ""), dati=dati)
                db.add(r)
            r.dati = dict(dati)
            r.turni = len(dati.get("piani", []))
            r.finita = bool(dati.get("finita"))
            r.updated_at = datetime.now(UTC)
    except Exception:  # il gioco non si ferma per il registro
        log.exception("registro del Duello a basi non salvato (%s)", codice)


def segnala(codice: str, nota: str) -> bool:
    with session_scope() as db:
        r = db.get(RegistroBasi, codice.upper())
        if r is None:
            return False
        r.segnalato = True
        r.nota = nota[:500] or r.nota
        return True


def leggi_segnalato(codice: str) -> RegistroBasi | None:
    """Solo i registri segnalati dal giocatore si possono leggere."""
    with session_scope() as db:
        r = db.get(RegistroBasi, codice.upper())
        return r if r is not None and r.segnalato else None


def _pulisci(db: Any) -> None:
    limite = datetime.now(UTC) - timedelta(days=GIORNI_REGISTRO)
    db.execute(
        delete(RegistroBasi).where(
            RegistroBasi.segnalato.is_(False), RegistroBasi.updated_at < limite
        )
    )
