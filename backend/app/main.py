import os
import random
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from itertools import zip_longest
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, TypeAdapter, field_validator

from app.account import router as account_router
from app.album import router as album_router
from app.amici import router as amici_router
from app.basi_api import router as basi_router
from app.daily import router as daily_router
from app.data_loader import load_characters, load_ruleset
from app.db import repo
from app.db.session import init_db
from app.duello_api import router as duello_router
from app.engine.models import Character, MatchResult, Team
from app.engine.simulate import simulate
from app.eventi import router as eventi_router
from app.limite import LimiteRichieste
from app.mazzi_basi_api import router as mazzi_basi_router
from app.pacchetti import router as pacchetti_router
from app.profilo import router as profilo_router
from app.quick import router as quick_router
from app.quiz_api import router as quiz_router
from app.ranked import router as ranked_router
from app.rooms.manager import RoomError, manager, serve_socket
from app.rooms.protocol import ClientMessage, ErrorMsg, Join, Spectate
from app.scala import router as scala_router
from app.scala_duelli import router as scala_duelli_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    manager.start_sweeper()
    yield


app = FastAPI(title="Gioco d'asta anime", lifespan=lifespan)

# richieste che scrivono, per IP e al minuto (0 = nessun limite)
_limite = LimiteRichieste(int(os.environ.get("RATE_LIMIT_PER_MIN", "300")))


@app.middleware("http")
async def limita_richieste(request: Request, call_next):  # type: ignore[no-untyped-def]
    p = request.url.path
    if (
        request.method in ("POST", "PUT", "DELETE")
        and p.startswith("/api/")
        and not p.startswith("/api/dev/")
    ):
        ip = request.client.host if request.client else "?"
        if not _limite.consenti(ip):
            return JSONResponse({"detail": "troppe richieste: riprova tra poco"}, status_code=429)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(quick_router)
app.include_router(daily_router)
app.include_router(profilo_router)
app.include_router(scala_router)
app.include_router(duello_router)
app.include_router(basi_router)
app.include_router(mazzi_basi_router)
app.include_router(account_router)
app.include_router(quiz_router)
app.include_router(album_router)
app.include_router(pacchetti_router)
app.include_router(ranked_router)
app.include_router(scala_duelli_router)
app.include_router(eventi_router)
app.include_router(amici_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class SimulateRequest(BaseModel):
    team_a: list[str] = Field(min_length=7, max_length=7)
    team_b: list[str] = Field(min_length=7, max_length=7)
    seed: int | None = None


class StoredMatch(BaseModel):
    id: str
    result: MatchResult


def make_team(name: str, ids: list[str]) -> Team:
    chars = load_characters()
    unknown = [i for i in ids if i not in chars]
    if unknown:
        raise HTTPException(422, f"personaggi inesistenti: {unknown}")
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "personaggi ripetuti nella stessa squadra")
    return Team(nome=name, members=[chars[i] for i in ids])


@app.post("/api/simulate")
def api_simulate(req: SimulateRequest) -> MatchResult:
    seed = req.seed if req.seed is not None else random.randint(1, 2**31 - 1)
    return simulate(make_team("A", req.team_a), make_team("B", req.team_b), seed, load_ruleset())


@app.post("/api/dev/random-match")
def random_match() -> StoredMatch:
    """Scontro tra due squadre casuali, salvato: serve alla pagina /dev/scontro."""
    if os.environ.get("DEV_TOOLS") != "1":
        raise HTTPException(404, "non disponibile")
    chars = list(load_characters().values())
    picks = random.sample(chars, 14)
    result = simulate(
        Team(nome="Lame dell'Alba", members=picks[:7]),
        Team(nome="Corvi del Vuoto", members=picks[7:]),
        random.randint(1, 9999),
        load_ruleset(),
    )
    return StoredMatch(id=repo.save_match(result), result=result)


@app.get("/api/dev/quiz-soluzione/{code}")
def quiz_soluzione(code: str) -> dict[str, str | int]:
    """Solo per i test e2e: la risposta giusta della domanda di quiz in corso in una stanza."""
    if os.environ.get("DEV_TOOLS") != "1":
        raise HTTPException(404, "non disponibile")
    room = manager.get(code.upper())
    q = room.extras.get("quiz") if room else None
    if q is None:
        raise HTTPException(404, "nessun quiz in corso")
    t = q.corrente.target
    out: dict[str, str | int] = {"id": t["id"], "nome": q.corrente.soluzione().nome}
    if q.corrente.kind == "sigla":
        out |= {"brano": t["brano_lat"], "artista": t["artista_lat"]}
    return out


@app.get("/api/dev/quiz-giorno/{gioco}")
def quiz_giorno(gioco: str) -> dict[str, Any]:
    """Solo per i test e2e: la soluzione di oggi di una sfida del giorno."""
    if os.environ.get("DEV_TOOLS") != "1":
        raise HTTPException(404, "non disponibile")
    from app.profilo import oggi
    from app.quiz import animedle, zoom
    from app.quiz_api import _soluzione_zoom, soluzione

    if gioco == "animedle":
        return soluzione(animedle.bersaglio_giorno(oggi())).model_dump()
    return _soluzione_zoom(gioco, zoom.bersaglio_giorno(gioco, oggi())).model_dump()


@app.post("/api/dev/regala-carte/{profile_id}")
def regala_carte(profile_id: str) -> dict[str, int]:
    """Solo per i test e2e: collezione di 12 carte comuni o rare a basso costo e +1000 Kiri."""
    if os.environ.get("DEV_TOOLS") != "1":
        raise HTTPException(404, "non disponibile")
    from app.album import rarita
    from app.db.models import ProfileRow
    from app.db.session import session_scope
    from app.duello_api import _tutte

    per_anime: dict[str, list[str]] = {}
    for c, _ in _tutte().values():
        if rarita(c.rating) in ("comune", "rara") and c.costo <= 3:
            per_anime.setdefault(c.anime, []).append(c.id)
    # una carta per anime alla volta, così la collezione di prova è varia e stabile
    ids = [i for giro in zip_longest(*per_anime.values()) for i in giro if i]
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        row.collezione = sorted(ids[:12])
        row.crediti += 1000
        return {"carte": len(row.collezione), "crediti": row.crediti}


@app.get("/api/matches/{match_id}")
def get_match(match_id: str) -> MatchResult:
    result = repo.get_match(match_id)
    if result is None:
        raise HTTPException(404, "partita non trovata")
    return result


class CreateRoomRequest(BaseModel):
    name: str = Field(min_length=1, max_length=24)
    streamer_channel: str | None = Field(None, max_length=40)
    chat_threshold: int | None = Field(None, ge=1, le=100)
    # «duello»: 1 contro 1, draft a turno, niente asta; «prova»: Duello sperimentale a mazzi pronti
    modo: Literal["duello", "prova"] | None = None

    @field_validator("streamer_channel")
    @classmethod
    def _canale_valido(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        c = v.strip().lstrip("#").lower()
        if not re.fullmatch(r"[a-z0-9_]{3,25}", c):
            raise ValueError("nome del canale non valido")
        return c


class CreatedRoom(BaseModel):
    code: str
    player_id: str
    token: str


@app.post("/api/rooms")
async def create_room(req: CreateRoomRequest) -> CreatedRoom:
    try:
        room, host = manager.create_room(
            req.name, req.streamer_channel, req.chat_threshold, req.modo
        )
    except RoomError as e:
        raise HTTPException(409, e.message) from e
    manager.start_chat(room)
    return CreatedRoom(code=room.code, player_id=host.id, token=host.token)


@app.get("/api/rooms/{code}")
def room_exists(code: str) -> dict[str, str]:
    room = manager.get(code)
    if room is None:
        raise HTTPException(404, "stanza non trovata o scaduta")
    return {"code": room.code, "phase": room.phase}


@app.websocket("/ws/rooms/{code}")
async def ws_room(ws: WebSocket, code: str) -> None:
    await ws.accept()
    room = manager.get(code)
    if room is None:
        await ws.send_text(
            ErrorMsg(code="room_not_found", message="Stanza non trovata").model_dump_json()
        )
        await ws.close()
        return
    try:
        first = TypeAdapter(ClientMessage).validate_json(await ws.receive_text())
    except Exception:
        await ws.close()
        return
    if not isinstance(first, Join | Spectate):
        await ws.close()
        return
    await serve_socket(room, ws, first)


class FakeChatMessage(BaseModel):
    user: str = Field(max_length=40)
    text: str = Field(max_length=500)


class FakeChatRequest(BaseModel):
    messages: list[FakeChatMessage] = Field(max_length=500)


@app.post("/api/dev/fake-chat/{code}")
async def fake_chat(code: str, req: FakeChatRequest) -> dict[str, int]:
    """Simulatore di chat per provare la modalità streamer senza un canale vero."""
    if os.environ.get("DEV_TOOLS") != "1":
        raise HTTPException(404, "non disponibile")
    room = manager.get(code)
    if room is None:
        raise HTTPException(404, "stanza non trovata")
    from app.twitch.votes import feed_message

    async with room.lock:
        used = sum(feed_message(room, m.user, m.text) for m in req.messages)
    return {"accepted": used}


@app.get("/api/characters")
def list_characters() -> list[Character]:
    return list(load_characters().values())
