"""Limite di richieste per IP: protegge le azioni che creano partite o costano CPU.

In memoria e per processo (basta per un'istanza sola). Si applica alle sole richieste che
scrivono (POST/PUT/DELETE) sotto /api, non alle letture né ai WebSocket.
"""

import os
import time
from collections import deque
from typing import Any

# Davanti al server c'è un proxy (su Render è Cloudflare) che scrive qui l'indirizzo vero di chi
# chiama e sovrascrive quello che il visitatore prova a mandare. «X-Forwarded-For» invece si allunga
# soltanto: la prima voce la sceglie il visitatore, quindi per i limiti non vale (milestone 88).
INTESTAZIONI_IP = tuple(
    h.strip().lower()
    for h in os.environ.get("IP_HEADERS", "cf-connecting-ip,true-client-ip").split(",")
    if h.strip()
)


def ip_cliente(request: Any) -> str:
    """L'indirizzo di chi chiama, per i limiti di richieste e di tentativi."""
    for h in INTESTAZIONI_IP:
        v = request.headers.get(h)
        if v and v.strip():
            return str(v).strip()[:64]
    return request.client.host if request.client else "?"


class LimiteRichieste:
    def __init__(self, massimo: int, finestra: float = 60.0) -> None:
        self.massimo = massimo
        self.finestra = finestra
        self._visti: dict[str, deque[float]] = {}

    def consenti(self, chiave: str, adesso: float | None = None) -> bool:
        """Registra una richiesta di `chiave`; falso se ha superato il massimo nella finestra."""
        if self.massimo <= 0:
            return True
        t = time.monotonic() if adesso is None else adesso
        coda = self._visti.setdefault(chiave, deque())
        while coda and t - coda[0] >= self.finestra:
            coda.popleft()
        if len(coda) >= self.massimo:
            return False
        coda.append(t)
        if len(self._visti) > 10_000:  # chiavi ferme da tempo: si buttano
            for k in [k for k, c in self._visti.items() if not c or t - c[-1] >= self.finestra]:
                del self._visti[k]
        return True
