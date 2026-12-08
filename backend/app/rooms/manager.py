from __future__ import annotations

import asyncio
import contextlib
import os
import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.basi_api import PianoIn, piano_da
from app.data_loader import load_characters, load_forms, load_ruleset
from app.db import repo
from app.duello import prova as P
from app.duello import serie as S
from app.duello.basi2 import MossaNonValida as BasiNonValida
from app.duello.carte import Carta
from app.duello.mazzi_basi import MAZZI_PRONTI_BASI, ORDINE_MAZZI_BASI
from app.duello.motore import MossaNonValida, corsie_vinte
from app.duello_api import _legami, _pool, _tutte, eventi_per_lato, vista_carta, vista_stato
from app.engine import tattiche as tat
from app.engine.arene import ARENE, arena_per_seme
from app.engine.formazioni import DEFAULT as FORM_DEFAULT
from app.engine.formazioni import FORMAZIONI
from app.engine.missioni import BONUS, MISSIONI, completata, missione_per_seme
from app.engine.models import Team
from app.engine.roles import ROLES
from app.engine.scoring import potenza_ruolo
from app.engine.simulate import simulate
from app.raid import boss_team, load_bosses
from app.rooms import tournament
from app.rooms.auction import Auction, BidError
from app.rooms.basi_stanza import StanzaBasi
from app.rooms.duelli import Aggiornamento, Giocatore, TorneoDuelli
from app.rooms.models import (
    CODE_ALPHABET,
    COLORS,
    MAX_PLAYERS,
    MIN_PLAYERS,
    CambioSerieView,
    ChatDuelloView,
    DuelliView,
    DuelloPubblico,
    MatchRef,
    MazzoProvaView,
    MissionResult,
    OpzioneChat,
    PartitaSerieView,
    Player,
    RaidView,
    RoomArena,
    RoomSettings,
    RoomView,
    SerieView,
    TournamentView,
    now,
)  # fmt: skip
from app.rooms.protocol import (
    AreneProva,
    AssignRole,
    Ban,
    BasiAggiornamento,
    BasiPiano,
    BasiProva,
    Bid,
    CambioMercato,
    ClientMessage,
    DuelloAggiornamento,
    DuelloMosse,
    ErrorMsg,
    Join,
    Joined,
    MazzoBasi,
    MazzoProprio,
    Mission,
    Pass,
    Pick,
    Plan,
    QuizEsito,
    QuizLobby,
    QuizRisposta,
    RisveglioProva,
    Rivincita,
    RoomState,
    SerieProva,
    ServerMessage,
    Spectate,
    StaffettaProva,
    Start,
    TecnicheProva,
    TournamentResult,
    UpdateSettings,
    VersioneProva,
)  # fmt: skip
from app.rooms.quiz import BLOCCO, BLOCCO_SERIE, QuizErrore, QuizPartita
from app.rooms.raid_room import Raid
from app.rooms.specchio import Specchio, SpecchioError
from app.rooms.store import InMemoryRoomStore, RoomStore

ROOM_TTL = 30 * 60
PAUSA_FINE_PROVA = 15.0  # secondi tra l'ultimo turno del Duello sperimentale e la classifica


def _rinforzi_possibili() -> list[str]:
    """Serie con mercato: i rinforzi sono comuni senza forme (così non sforano i limiti di
    rarità del mazzo)."""
    from app.album import rarita

    return [
        c.id
        for c in _pool()
        if c.forma is None and c.id not in P.FAMIGLIE and rarita(c.rating) == "comune"
    ]


REJOIN_WINDOW = 60
TICK = 0.1
BAN_SECONDS = 30


class Socket(Protocol):
    async def send_text(self, data: str) -> None: ...


def _arena_info(seed: int, settings: RoomSettings | None = None) -> RoomArena:
    if settings is not None and settings.modalita == "raid" and settings.boss in load_bosses():
        a = ARENE[load_bosses()[settings.boss].arena]  # nel raid l'arena la decide il boss
    else:
        a = arena_per_seme(seed)
    return RoomArena(id=a.id, nome=a.nome, descrizione=a.descrizione)


class RoomError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Room:
    code: str
    settings: RoomSettings
    host_id: str
    seed: int
    players: dict[str, Player] = field(default_factory=dict)
    phase: str = "lobby"
    auction: Auction | None = None
    tournament: TournamentView | None = None
    bans: dict[str, list[str]] = field(default_factory=dict)  # id giocatore -> id personaggi
    ban_deadline: float | None = None
    plan_deadline: float | None = None
    specchio: Specchio | Raid | None = None
    raid: RaidView | None = None
    streamer_channel: str | None = None
    last_activity: float = field(default_factory=now)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    sockets: dict[str, Socket] = field(default_factory=dict)
    spectators: list[Socket] = field(default_factory=list)
    task: asyncio.Task[None] | None = None
    extras: dict[str, Any] = field(default_factory=dict)  # es. stato chat Twitch
    versioni_prova: dict[str, str] = field(default_factory=dict)  # giocatore -> versione scelta
    # giocatore -> (nome, carte, tolte, aggiunte) del suo mazzo salvato adattato al formato
    mazzi_propri: dict[str, tuple[str, list[str], list[str], list[str]]] = field(
        default_factory=dict
    )
    invii: list[tuple[str, ServerMessage]] = field(default_factory=list)  # messaggi privati
    serie_tipo: str = "singola"  # prova: singola | fissi | mercato (scelta dell'host in lobby)
    serie: S.Serie | None = None  # prova: serie al meglio delle tre in corso
    tecniche: bool = False  # prova: tecniche dichiarate e finte (upgrade A)
    risveglio: bool = False  # prova: risveglio conquistato (upgrade B)
    arene: bool = False  # prova: arene trasformabili (upgrade C)
    staffetta: bool = False  # prova: staffetta due contro due (upgrade E)
    staffetta_svolte: dict[str, int] = field(default_factory=dict)  # ultima partita
    basi: bool = False  # prova: Duello a basi (milestone 62)
    mazzi_basi: dict[str, str] = field(default_factory=dict)  # giocatore -> mazzo pronto
    forme_basi: dict[str, dict[str, str]] = field(default_factory=dict)  # segrete: non in view()

    def view(self) -> RoomView:
        a = self.auction
        chars = load_characters()
        return RoomView(
            code=self.code, phase=self.phase, host_id=self.host_id,  # type: ignore[arg-type]
            settings=self.settings, players=[p.view() for p in self.players.values()],
            lot=a.view() if a else None, lots_left=a.lots_left if a else 0,
            bans={pid: [chars[c] for c in ids if c in chars] for pid, ids in self.bans.items()},
            ban_deadline=self.ban_deadline, plan_deadline=self.plan_deadline,
            draft=self.specchio.view() if self.specchio else None,
            chat_plan=(
                self.extras["chat_plan"].tally()
                if self.phase == "plan" and "chat_plan" in self.extras
                else None
            ),
            arena=_arena_info(self.seed, self.settings), raid=self.raid,
            tournament=self.tournament,
            duelli=self._duelli_view(),
            chat_duello=self._chat_duello_view(),
            quiz=self._quiz_view(),
            rivincita=sorted(self.extras.get("rivincita", ())),
            mazzi_prova=self._mazzi_prova_view(),
            serie_tipo=self.serie_tipo,  # type: ignore[arg-type]
            serie=self._serie_view(),
            tecniche=self.tecniche,
            risveglio=self.risveglio,
            arene=self.arene,
            arene_regole=[
                P.ARENA.turno_scelta,
                P.ARENA.costo_ponte,
                P.ARENA.energia_porto,
            ],
            risveglio_soglia=P.RISVEGLIO.soglia,
            staffetta=self.staffetta,
            staffetta_costo=P.STAFFETTA.costo_passaggio,
            squadre=self.squadre(),
            staffetta_svolte=self.staffetta_svolte,
            basi=self.basi,
            mazzi_basi=self.mazzi_basi,
            mazzi_basi_nomi=[[k, MAZZI_PRONTI_BASI[k][0]] for k in ORDINE_MAZZI_BASI],
            streamer_channel=self.streamer_channel,
            server_time=now(),
        )  # fmt: skip

    def squadre(self) -> list[list[str]]:
        """Staffetta: host e terzo arrivato contro secondo e quarto (in ordine di ingresso)."""
        if not (self.settings.prova and self.staffetta):
            return []
        umani = [p.id for p in self.players.values() if not p.is_chat]
        umani.sort(key=lambda pid: pid != self.host_id)
        return [umani[0::2][:2], umani[1::2][:2]]

    def mazzi_prova(self) -> dict[str, str]:
        """Duello sperimentale: id del giocatore -> id del mazzo pronto (host = primo mazzo).
        Nella staffetta il mazzo è della squadra: lo sceglie il primo dei due."""
        umani = [p.id for p in self.players.values() if not p.is_chat]
        umani.sort(key=lambda pid: pid != self.host_id)
        if self.settings.prova and self.staffetta:
            umani = [s[0] for s in self.squadre() if s]
        ordine = list(P.ORDINE_MAZZI)
        if self.settings.inverti_mazzi:
            ordine.reverse()
        return {pid: ordine[n] for n, pid in enumerate(umani[:2])}

    def _mazzi_prova_view(self) -> list[MazzoProvaView]:
        if not self.settings.prova:
            return []
        chi = {m: pid for pid, m in self.mazzi_prova().items()}
        out = []
        for m in P.ORDINE_MAZZI:
            pid = chi.get(m)
            ids = self.carte_prova(m, pid)
            proprio = self.mazzi_propri.get(pid) if pid else None
            versione = next((c for c in ids if c in P.FAMIGLIA_DI), "")
            out.append(
                MazzoProvaView(
                    id=m,
                    nome=proprio[0] if proprio else P.MAZZI_PRONTI[m][0],
                    giocatore=pid,
                    carte=[vista_carta(P.carta_prova(_tutte()[c][0])) for c in ids],
                    versione=versione,
                    versioni=[]  # col mazzo salvato la versione è quella del mazzo
                    if proprio or not versione
                    else [
                        vista_carta(P.carta_prova(_tutte()[v][0])) for v in P.tutte_le_versioni()
                    ],
                    proprio=proprio[0] if proprio else None,
                    tolte=proprio[2] if proprio else [],
                    aggiunte=proprio[3] if proprio else [],
                )
            )
        return out

    def _serie_view(self) -> SerieView | None:
        s = self.serie
        if s is None:
            return None

        def v(cid: str) -> Any:
            return vista_carta(P.carta_prova(_tutte()[cid][0]))

        return SerieView(
            tipo=s.tipo,  # type: ignore[arg-type]
            vittorie=S.vittorie(s),
            partite=[
                PartitaSerieView(
                    numero=n + 1,
                    vincitore=p.vincitore,
                    cambi=[
                        CambioSerieView(giocatore=g, tolta=v(a), presa=v(b))
                        for g, (a, b) in p.cambi.items()
                    ],
                )
                for n, p in enumerate(s.partite)
            ],
            finita=S.finita(s),
            vincitore=S.vincitore(s),
            mercato=S.in_pausa_mercato(s),
            rinforzi=[v(c) for c in s.rinforzi],
            pronti=sorted(self.extras.get("rivincita", ())),
            mazzi={pid: [v(c) for c in ids] for pid, ids in s.mazzi.items()},
        )

    def carte_prova(self, mazzo: str, pid: str | None) -> list[str]:
        """Il mazzo pronto con la versione della famiglia scelta da chi lo gioca."""
        if pid and self.serie is not None and pid in self.serie.mazzi:
            return list(self.serie.mazzi[pid])  # in serie: il mazzo attuale (con i cambi)
        if pid and pid in self.mazzi_propri:
            return list(self.mazzi_propri[pid][1])
        ids = P.MAZZI_PRONTI[mazzo][1]
        scelta = self.versioni_prova.get(pid) if pid else None
        return P.con_versione(ids, scelta) if scelta else list(ids)

    def _quiz_view(self) -> Any:
        q: QuizPartita | None = self.extras.get("quiz")
        if q is None or self.phase != "quiz":
            return None
        return q.view(now())

    def _chat_duello_view(self) -> ChatDuelloView | None:
        t: TorneoDuelli | None = self.extras.get("duelli")
        if t is None or self.phase != "duelli":
            return None
        trovato = t.duello_chat()
        if trovato is None:
            return None
        d, lato = trovato
        assert d.stato is not None
        conta = t.conteggio_voti()
        altro = d.b if lato == 0 else d.a
        return ChatDuelloView(
            turno=min(d.stato.turno, 6),
            avversario=altro.id if altro else None,
            opzioni=[
                OpzioneChat(id=k, testo=testo, voti=conta[k])
                for k, (testo, _) in zip("abc", t.piani_chat(d, lato), strict=True)
            ],
            scadenza=d.scadenza,
        )

    def _duelli_view(self) -> DuelliView | None:
        t: TorneoDuelli | None = self.extras.get("duelli")
        if t is None or self.phase != "duelli":
            return None
        return DuelliView(
            giornata=len(t.rounds) + 1,
            giornate=len(t._giornate),
            duelli=[
                DuelloPubblico(
                    a=d.a.id,
                    b=d.b.id if d.b else None,
                    turno=min(d.stato.turno, 6) if d.stato else 0,
                    corsie_vinte=corsie_vinte(d.stato) if d.stato else [0, 0],
                    finito=d.finito,
                    vincitore=d.vincitore,
                )
                for d in t.corrente
            ],
        )

    async def broadcast(self, msgs: list[ServerMessage]) -> None:
        targets = [*self.sockets.values(), *self.spectators]
        for m in msgs:
            data = m.model_dump_json()
            for ws in list(targets):
                try:
                    # un client lento non deve bloccare la stanza per tutti
                    await asyncio.wait_for(ws.send_text(data), 3)
                except Exception:
                    for pid, s in list(self.sockets.items()):
                        if s is ws:
                            self.sockets.pop(pid, None)
                    if ws in self.spectators:
                        self.spectators.remove(ws)
                    if ws in targets:
                        targets.remove(ws)

    async def send(self, ws: Socket, msg: ServerMessage) -> None:
        with contextlib.suppress(Exception):
            await ws.send_text(msg.model_dump_json())


class RoomManager:
    def __init__(self, store: RoomStore | None = None) -> None:
        self.store: RoomStore = store or InMemoryRoomStore()
        self._sweeper: asyncio.Task[None] | None = None

    # ---- creazione ----
    def _new_code(self) -> str:
        while True:
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(5))
            if self.store.get(code) is None:
                return code

    def create_room(
        self,
        host_name: str,
        streamer_channel: str | None = None,
        chat_threshold: int | None = None,
        modo: str | None = None,
    ) -> tuple[Room, Player]:
        channel = streamer_channel.lower().lstrip("#") if streamer_channel else None
        if channel and any(r.streamer_channel == channel for r in self.store.all()):
            raise RoomError("channel_busy", "Esiste già una stanza streamer per questo canale")
        settings = RoomSettings()
        if chat_threshold:
            settings.chat_threshold = chat_threshold
        if modo in ("duello", "prova"):  # 1 contro 1 tra amici: duello a corsie, niente asta
            settings.modalita = "specchio"
            settings.regole = "duello"
            settings.prova = modo == "prova"  # sperimentale: mazzi pronti al posto del draft
        host = Player(id=secrets.token_hex(4), name=host_name.strip()[:24] or "Host",
                      color=COLORS[0], budget=settings.budget)  # fmt: skip
        room = Room(code=self._new_code(), settings=settings, host_id=host.id,
                    seed=secrets.randbelow(2**31), streamer_channel=channel)  # fmt: skip
        room.players[host.id] = host
        if channel:
            chat = Player(id="chat", name=f"Chat di {channel}", color=COLORS[1],
                          budget=settings.budget, is_chat=True)  # fmt: skip
            room.players[chat.id] = chat
        self.store.add(room)
        return room, host

    def get(self, code: str) -> Room | None:
        return self.store.get(code.upper())

    # ---- ingresso ----
    def join(self, room: Room, name: str, token: str | None) -> Player:
        if token:
            for p in room.players.values():
                if p.token == token and not p.is_chat:
                    p.left_at = None
                    return p
            raise RoomError("bad_token", "Sessione non valida o scaduta")
        if room.phase != "lobby":
            raise RoomError("game_started", "La partita è già iniziata")
        if len(room.players) >= MAX_PLAYERS:
            raise RoomError("room_full", "Stanza piena")
        name = name.strip()[:24]
        if not name:
            raise RoomError("bad_name", "Serve un nome")
        if any(p.name.lower() == name.lower() for p in room.players.values()):
            raise RoomError("name_taken", "Nome già usato")
        used = {p.color for p in room.players.values()}
        color = next((c for c in COLORS if c not in used), COLORS[0])
        p = Player(id=secrets.token_hex(4), name=name, color=color, budget=room.settings.budget)
        room.players[p.id] = p
        return p

    # ---- gestione messaggi (sempre sotto il lock della stanza) ----
    async def handle(self, room: Room, pid: str, msg: ClientMessage) -> None:
        room.last_activity = now()
        async with room.lock:
            out: list[ServerMessage] = []
            try:
                out = await self._dispatch(room, pid, msg)
            except (BidError, RoomError, SpecchioError) as e:
                ws = room.sockets.get(pid)
                if ws:
                    await room.send(ws, ErrorMsg(code=e.code, message=e.message))
                return
            if out:
                await room.broadcast(out)
            await self._after(room)
            await self._flush(room)

    async def _flush(self, room: Room) -> None:
        """Invia i messaggi privati accumulati (mano e plancia dei duelli)."""
        invii, room.invii = room.invii, []
        for pid, msg in invii:
            if ws := room.sockets.get(pid):
                await room.send(ws, msg)

    async def _after(self, room: Room) -> None:
        """Passaggi di fase dopo un messaggio o un tick: missioni private, piano, torneo."""
        if room.phase in ("auction", "draft"):
            await self._send_missions(room)
        if room.phase == "draft" and room.specchio and room.specchio.finished:
            await self._finish_auction(room)
        if room.extras.pop("avvia_duelli", False):
            await self._begin_duelli(room)
        if room.auction and room.auction.finished and room.phase == "auction":
            await self._finish_auction(room)
        if room.phase == "plan" and self._plan_over(room):
            await self._run_tournament(room)

    async def _dispatch(self, room: Room, pid: str, msg: ClientMessage) -> list[ServerMessage]:
        match msg:
            case Start():
                self._require_host(room, pid)
                return self._start(room)
            case UpdateSettings():
                self._require_host(room, pid)
                if room.phase != "lobby":
                    raise RoomError("not_lobby", "Impostazioni modificabili solo in lobby")
                room.settings = msg.settings
                for p in room.players.values():
                    p.budget = msg.settings.budget
                return [RoomState(room=room.view())]
            case Ban():
                return self._ban(room, pid, msg.character_id)
            case Bid():
                return self._auction(room).place_bid(pid, msg.amount, now())
            case Pass():
                return self._auction(room).pass_lot(pid, now())
            case Pick():
                return self._pick(room, pid, msg)
            case Plan():
                return self._set_plan(room, pid, msg)
            case DuelloMosse():
                return self._duello_mosse(room, pid, msg)
            case QuizRisposta():
                return self._quiz_risposta(room, pid, msg)
            case QuizLobby():
                self._require_host(room, pid)
                return self._quiz_lobby(room)
            case Rivincita():
                if room.phase == "basi":
                    return self._basi_rivincita(room, pid)
                return self._rivincita(room, pid)
            case VersioneProva():
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "La versione si sceglie in lobby")
                if msg.carta not in P.FAMIGLIA_DI:
                    raise RoomError("bad_version", "Versione sconosciuta")
                room.versioni_prova[pid] = msg.carta
                return [RoomState(room=room.view())]
            case MazzoProprio():
                return self._mazzo_proprio(room, pid, msg)
            case SerieProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "La serie si sceglie in lobby")
                room.serie_tipo = msg.tipo
                return [RoomState(room=room.view())]
            case TecnicheProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "Le tecniche si scelgono in lobby")
                room.tecniche = msg.attive
                return [RoomState(room=room.view())]
            case RisveglioProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "Il risveglio si sceglie in lobby")
                room.risveglio = msg.attivo
                return [RoomState(room=room.view())]
            case AreneProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "Le arene si scelgono in lobby")
                room.arene = msg.attive
                return [RoomState(room=room.view())]
            case StaffettaProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "La staffetta si sceglie in lobby")
                room.staffetta = msg.attiva
                return [RoomState(room=room.view())]
            case BasiProva():
                self._require_host(room, pid)
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "Il Duello a basi si sceglie in lobby")
                room.basi = msg.attivo
                return [RoomState(room=room.view())]
            case MazzoBasi():
                if not room.settings.prova or room.phase != "lobby":
                    raise RoomError("not_lobby", "Il mazzo si sceglie in lobby")
                if msg.mazzo not in MAZZI_PRONTI_BASI:
                    raise RoomError("bad_deck", "Mazzo sconosciuto")
                room.mazzi_basi[pid] = msg.mazzo
                room.forme_basi[pid] = dict(msg.forme)
                return [RoomState(room=room.view())]
            case BasiPiano():
                return self._basi_piano(room, pid, msg)
            case CambioMercato():
                s = room.serie
                if s is None or room.phase != "tournament":
                    raise RoomError("no_market", "Ora non c'è il mercato")
                try:
                    S.scegli(s, pid, msg.tolta, msg.presa)
                except S.CambioNonValido as e:
                    raise RoomError("bad_swap", str(e)) from e
                return self._rivincita(room, pid)
            case AssignRole():
                if msg.role not in ROLES:
                    raise BidError("bad_role", "Ruolo sconosciuto")
                return self._auction(room).assign_role(pid, msg.role, now())
            case _:
                return []

    @staticmethod
    def _require_host(room: Room, pid: str) -> None:
        if pid != room.host_id:
            raise RoomError("not_host", "Solo l'host può farlo")

    @staticmethod
    def _auction(room: Room) -> Auction:
        if room.auction is None or room.phase != "auction":
            raise BidError("no_auction", "L'asta non è in corso")
        return room.auction

    def pool(self, room: Room) -> list[Any]:
        chars = list(load_characters().values())
        if room.settings.anime:
            chars = [c for c in chars if c.anime in room.settings.anime]
        banned = {c for ids in room.bans.values() for c in ids}
        return [c for c in chars if c.id not in banned]

    def _start(self, room: Room) -> list[ServerMessage]:
        if room.phase != "lobby":
            raise RoomError("already_started", "Partita già iniziata")
        if len(room.players) < MIN_PLAYERS:
            raise RoomError("few_players", "Servono almeno 2 giocatori")
        if room.settings.modalita == "specchio" and room.settings.prova and room.basi:
            return self._begin_basi(room)
        if room.settings.modalita == "specchio" and room.settings.prova:
            return self._begin_prova(room)
        if room.settings.modalita == "specchio":
            return self._begin_specchio(room)
        if room.settings.modalita == "raid":
            return self._begin_raid(room)
        if room.settings.modalita == "quiz":
            return self._begin_quiz(room)
        pool = self.pool(room)
        humans = [p for p in room.players.values() if not p.is_chat]
        max_bans = room.settings.bans_per_player * len(humans)
        if len(room.players) * len(ROLES) > len(pool) - max_bans:
            raise RoomError("few_characters", "Troppi giocatori per i personaggi disponibili")
        for p in room.players.values():
            p.budget = room.settings.budget
        if room.settings.bans_per_player > 0:
            room.phase = "ban"
            room.bans = {p.id: [] for p in humans}
            room.ban_deadline = now() + BAN_SECONDS
            return [RoomState(room=room.view())]
        return self._begin_auction(room)

    def _begin_specchio(self, room: Room) -> list[ServerMessage]:
        humans = [p for p in room.players.values() if not p.is_chat]
        if len(humans) != 2 or len(room.players) != 2:
            raise RoomError("two_players", "Il draft a specchio è per esattamente 2 giocatori")
        for p in room.players.values():
            p.budget = room.settings.budget
            p.slots = dict.fromkeys(ROLES)
            # senza budget da spendere, le missioni sul budget non hanno senso;
            # nei duelli a corsie le missioni non contano: non si assegnano
            p.missione = (
                None
                if room.settings.regole == "duello"
                else missione_per_seme(
                    room.seed, p.id, escludi=("risparmiatore", "spendaccione")
                ).id
            )
        room.extras["missions_sent"] = False
        room.phase = "draft"
        room.specchio = Specchio(
            humans, room.seed, list(load_characters().values()), load_forms(),
            room.settings.pick_timeout, now(),
        )  # fmt: skip
        return [RoomState(room=room.view())]

    def _begin_prova(self, room: Room) -> list[ServerMessage]:
        """Duello sperimentale: nessun draft, ognuno gioca il suo mazzo pronto."""
        humans = [p for p in room.players.values() if not p.is_chat]
        quanti = 4 if room.staffetta else 2
        if len(humans) != quanti or len(room.players) != quanti:
            raise RoomError(
                "two_players",
                "La staffetta è per esattamente 4 giocatori"
                if room.staffetta
                else "Il Duello sperimentale è per esattamente 2 giocatori",
            )
        for p in humans:
            p.missione = None
        room.specchio = None
        if room.serie_tipo != "singola" and room.serie is None:
            room.serie = S.nuova(
                room.serie_tipo,
                {p.id: room.carte_prova(m, p.id) for p_id, m in room.mazzi_prova().items()
                 if (p := room.players[p_id])},
            )  # fmt: skip
        room.extras["avvia_duelli"] = True  # i duelli partono subito dopo (in `_after`)
        return []

    # ---- Duello a basi (milestone 62) ----
    def _begin_basi(self, room: Room) -> list[ServerMessage]:
        humans = [p for p in room.players.values() if not p.is_chat]
        if len(humans) != 2 or len(room.players) != 2:
            raise RoomError("two_players", "Il Duello a basi è per esattamente 2 giocatori")
        predefiniti = list(ORDINE_MAZZI_BASI)
        mazzi = [room.mazzi_basi.get(p.id, predefiniti[k]) for k, p in enumerate(humans)]
        for p in humans:
            p.missione = None
        sb = StanzaBasi([p.id for p in humans], mazzi, room.seed,
                        float(room.settings.turno_duello + 30))  # fmt: skip
        sb.forme = [dict(room.forme_basi.get(p.id, {})) for p in humans]
        sb.avvia(now())
        room.extras["basi"] = sb
        room.phase = "basi"
        self._accoda_basi(room)
        return [RoomState(room=room.view())]

    def _accoda_basi(self, room: Room, solo: str | None = None) -> None:
        sb: StanzaBasi | None = room.extras.get("basi")
        if sb is None:
            return
        nomi = {p.id: p.name for p in room.players.values()}
        for pid in sb.giocatori:
            if solo is None or pid == solo:
                room.invii.append((pid, BasiAggiornamento(**sb.messaggio(pid, nomi, now()))))

    def _basi_piano(self, room: Room, pid: str, msg: BasiPiano) -> list[ServerMessage]:
        sb: StanzaBasi | None = room.extras.get("basi")
        if room.phase != "basi" or sb is None or pid not in sb.giocatori:
            raise RoomError("not_basi", "Non è il momento del Duello a basi")
        try:
            sb.invia(pid, piano_da(PianoIn(schiera=msg.schiera, ordini=msg.ordini)), now())
        except BasiNonValida as e:
            raise RoomError("bad_moves", str(e)) from e
        self._accoda_basi(room)
        return []

    def _basi_rivincita(self, room: Room, pid: str) -> list[ServerMessage]:
        sb: StanzaBasi | None = room.extras.get("basi")
        if sb is None or pid not in sb.giocatori:
            raise RoomError("no_rematch", "Solo chi ha giocato può chiedere la rivincita")
        try:
            sb.chiedi_rivincita(pid, now())
        except BasiNonValida as e:
            raise RoomError("no_rematch", str(e)) from e
        self._accoda_basi(room)
        return []

    def _rivincita(self, room: Room, pid: str) -> list[ServerMessage]:
        """Duello 1 contro 1 finito: quando la chiedono entrambi riparte un draft nuovo."""
        st = room.settings
        if room.phase != "tournament" or st.modalita != "specchio" or st.regole != "duello":
            raise RoomError("no_rematch", "La rivincita c'è solo dopo un duello 1 contro 1")
        humans = [p for p in room.players.values() if not p.is_chat]
        if pid not in {p.id for p in humans}:
            raise RoomError("no_rematch", "Solo chi ha giocato può chiedere la rivincita")
        s = room.serie
        if s is not None and S.in_pausa_mercato(s) and pid not in s.scelte:
            S.scegli(s, pid, None, None)  # «pronto» senza cambio
        voti: set[str] = room.extras.setdefault("rivincita", set())
        voti.add(pid)
        if len(voti) < len(humans):
            return [RoomState(room=room.view())]
        room.extras.pop("rivincita", None)
        giri = room.extras["rivincite"] = room.extras.get("rivincite", 0) + 1
        room.seed = secrets.randbelow(2**31)  # carte e luoghi nuovi
        room.tournament = None
        if st.prova and room.serie is not None and not S.finita(room.serie):
            S.applica(room.serie)  # partita dopo della serie: stessi lati, cambi scoperti
            return self._begin_prova(room)
        room.serie = None  # serie finita: la rivincita ne comincia una nuova
        if st.prova:  # stessi mazzi, lati invertiti
            st.inverti_mazzi = not st.inverti_mazzi
            return self._begin_prova(room)
        out = self._begin_specchio(room)
        if giri % 2 and isinstance(room.specchio, Specchio):
            room.specchio.players.reverse()  # a ogni rivincita comincia l'altro
            out = [RoomState(room=room.view())]
        return out

    def _begin_raid(self, room: Room) -> list[ServerMessage]:
        humans = [p for p in room.players.values() if not p.is_chat]
        if not 2 <= len(humans) <= 4 or len(room.players) != len(humans):
            raise RoomError("raid_players", "Il raid è per 2-4 giocatori, senza chat")
        if room.settings.boss not in load_bosses():
            raise RoomError("bad_boss", "Boss sconosciuto")
        for p in humans:
            p.slots = dict.fromkeys(ROLES)
            p.missione = None  # nel raid non ci sono missioni segrete
            p.plan = None
        room.raid = None
        room.phase = "draft"
        room.specchio = Raid(
            humans, room.seed, list(load_characters().values()), load_forms(),
            room.settings.pick_timeout, now(),
        )  # fmt: skip
        return [RoomState(room=room.view())]

    def _raid_plan(self, room: Room, humans: list[Player]) -> dict[str, Any]:
        """Il piano di tutti: per ogni scelta vince la più votata (a parità, a caso dal seme)."""
        piani = [p.plan for p in humans if p.plan]
        rnd = random.Random(f"{room.seed}:raid")

        def maggioranza(valori: list[Any], default: Any) -> Any:
            if not valori:
                return default
            conta = {v: valori.count(v) for v in set(map(str, valori))}
            top = max(conta.values())
            return rnd.choice(sorted(v for v, c in conta.items() if c == top))

        tattiche = []
        for f in range(tat.FASI):
            voti = [p["tattiche"][f] for p in piani if p.get("tattiche")]
            tattiche.append(maggioranza(voti, rnd.choice(tat.TATTICHE)))
        return {
            "tattiche": tattiche,
            "carica": maggioranza([p["carica"] for p in piani], "subito"),
            "formazione": maggioranza([p["formazione"] for p in piani], FORM_DEFAULT),
        }

    async def _run_raid(self, room: Room) -> None:
        humans = self._humans(room)
        room.plan_deadline = None
        piano = self._raid_plan(room, humans)
        team = Team(nome="La squadra", members=[humans[0].slots[r] for r in ROLES])  # type: ignore[misc]
        boss = load_bosses()[room.settings.boss]
        bt = boss_team(boss.id, room.settings.difficolta)
        rules = load_ruleset()
        res = simulate(
            team,
            bt,
            room.seed,
            rules,
            tattiche={"A": piano["tattiche"], "B": tat.cpu_tattiche(room.seed, piano["tattiche"])},
            arena=boss.arena,
            carica={"A": piano["carica"], "B": tat.cpu_carica(room.seed)},
            formazione={"A": piano["formazione"], "B": "classica"},
        )
        mid = await asyncio.to_thread(repo.save_match, res, room.code)
        room.raid = RaidView(
            boss_id=boss.id,
            boss_nome=boss.nome,
            boss_descrizione=boss.descrizione,
            difficolta=room.settings.difficolta,
            match_id=mid,
            vinto=res.vincitore == "A",
            boss=bt.members,
        )
        room.phase = "raid_result"
        await room.broadcast([RoomState(room=room.view())])

    def _pick(self, room: Room, pid: str, msg: Pick) -> list[ServerMessage]:
        if room.phase != "draft" or room.specchio is None:
            raise RoomError("no_draft", "Il draft non è in corso")
        room.specchio.pick(pid, msg.character_id, msg.role, now())
        return [RoomState(room=room.view())]

    def _begin_auction(self, room: Room) -> list[ServerMessage]:
        room.phase = "auction"
        room.ban_deadline = None
        room.auction = Auction(room.players, room.settings, self.pool(room), room.seed)
        room.extras["missions_sent"] = False
        for p in room.players.values():
            p.missione = None if p.is_chat else missione_per_seme(room.seed, p.id).id
        return [RoomState(room=room.view()), *room.auction.start(now())]

    def _ban(self, room: Room, pid: str, character_id: str) -> list[ServerMessage]:
        if room.phase != "ban" or pid not in room.bans:
            raise RoomError("not_ban_phase", "Non è il momento dei ban")
        if len(room.bans[pid]) >= room.settings.bans_per_player:
            raise RoomError("no_bans_left", "Hai finito i tuoi ban")
        if character_id not in load_characters():
            raise RoomError("bad_character", "Personaggio sconosciuto")
        if any(character_id in ids for ids in room.bans.values()):
            raise RoomError("already_banned", "Già bannato")
        room.bans[pid].append(character_id)
        if all(len(ids) >= room.settings.bans_per_player for ids in room.bans.values()):
            return self._begin_auction(room)
        return [RoomState(room=room.view())]

    # ---- missioni, piano e torneo ----
    async def _send_missions(self, room: Room) -> None:
        """Manda a ciascun giocatore, e solo a lui, la sua missione segreta."""
        if room.extras.get("missions_sent"):
            return
        room.extras["missions_sent"] = True
        for pid, p in room.players.items():
            ws = room.sockets.get(pid)
            if ws and p.missione:
                m = MISSIONI[p.missione]
                await room.send(ws, Mission(id=m.id, nome=m.nome, descrizione=m.descrizione))

    def _humans(self, room: Room) -> list[Player]:
        return [p for p in room.players.values() if not p.is_chat and p.complete]

    def _plan_over(self, room: Room) -> bool:
        if room.plan_deadline is not None and now() >= room.plan_deadline:
            return True
        if room.streamer_channel:  # c'è la chat che vota: si aspetta tutto il tempo
            return False
        return all(p.plan is not None for p in self._humans(room))

    def _set_plan(self, room: Room, pid: str, msg: Plan) -> list[ServerMessage]:
        p = room.players.get(pid)
        if room.phase != "plan" or p is None or p.is_chat or not p.complete:
            raise RoomError("not_plan_phase", "Non è il momento del piano di battaglia")
        if msg.tattiche is not None and not tat.valida(msg.tattiche):
            raise RoomError("bad_plan", "Tattiche non valide")
        if msg.formazione not in FORMAZIONI:
            raise RoomError("bad_plan", "Formazione non valida")
        p.plan = {"tattiche": msg.tattiche, "carica": msg.carica, "formazione": msg.formazione}
        return [RoomState(room=room.view())]

    def _plan_of(self, room: Room, p: Player) -> dict[str, Any]:
        """Il piano consegnato; se manca (chat, tempo scaduto) uno predefinito e deterministico."""
        plan = p.plan or {}
        if p.is_chat and (chat := room.extras.get("chat_plan")) is not None:
            plan = self._chat_plan(room, chat)
        tattiche = plan.get("tattiche")
        if not tattiche:
            rnd = random.Random(f"{room.seed}:{p.id}:piano")
            tattiche = [rnd.choice(tat.TATTICHE) for _ in range(tat.FASI)]
        return {
            "tattiche": tattiche,
            "carica": plan.get("carica", "subito"),
            "formazione": plan.get("formazione", FORM_DEFAULT),
        }

    @staticmethod
    def _chat_plan(room: Room, chat: Any) -> dict[str, Any]:
        """Il piano scelto dalla chat: per ogni casella vince il valore più votato."""
        seed = str(room.seed)
        fasi = [chat.winner(f"f{i}", seed) for i in (1, 2, 3)]
        plan: dict[str, Any] = {}
        if all(fasi):
            plan["tattiche"] = fasi
        if c := chat.winner("carica", seed):
            plan["carica"] = c
        if f := chat.winner("form", seed):
            plan["formazione"] = f
        return plan

    async def _finish_auction(self, room: Room) -> None:
        if room.settings.regole == "duello" and room.settings.modalita != "raid":
            await self._begin_duelli(room)
            return
        if room.settings.plan_timeout > 0 and self._humans(room):
            room.phase = "plan"
            room.plan_deadline = now() + room.settings.plan_timeout
            await room.broadcast([RoomState(room=room.view())])
            return
        await self._run_tournament(room)

    # ---- torneo a duelli ----
    def _mazzo_di(self, p: Player) -> list[Carta]:
        return [_tutte()[c.id][0] for r in ROLES if (c := p.slots[r]) is not None]

    # ---------- quiz tra amici ----------
    def _begin_quiz(self, room: Room) -> list[ServerMessage]:
        st = room.settings
        umani = [p.id for p in room.players.values() if not p.is_chat]
        room.phase = "quiz"
        room.extras["quiz_giri"] = room.extras.get("quiz_giri", 0) + 1
        room.extras["quiz"] = QuizPartita.nuova(
            room.seed + 7919 * room.extras["quiz_giri"],
            st.quiz_tipo,
            st.quiz_round,
            st.quiz_tempo,
            umani,
            now(),
            st.quiz_clip,
            st.quiz_loop,
            st.quiz_chiede,
            st.quiz_progressivo,
            room.extras.setdefault("quiz_visti", {}),
        )
        return [RoomState(room=room.view())]

    def _quiz_risposta(self, room: Room, pid: str, msg: QuizRisposta) -> list[ServerMessage]:
        q: QuizPartita | None = room.extras.get("quiz")
        if room.phase != "quiz" or q is None:
            raise RoomError("not_quiz", "Non è il momento del quiz")
        try:
            esito = q.rispondi(pid, msg.risposta_id, now(), msg.tipo)
        except QuizErrore as e:
            raise RoomError(e.code, e.message) from e
        blocco = {"giusto": 0.0, "parziale": 0.0, "serie": BLOCCO_SERIE, "no": BLOCCO}[esito]
        comp, punti = (
            q.ultimo.get(pid, ("anime", 0)) if esito in ("giusto", "parziale") else ("", 0)
        )
        room.invii.append(
            (
                pid,
                QuizEsito(
                    giusto=esito in ("giusto", "parziale"),
                    blocco=blocco,
                    stessa_serie=esito == "serie",
                    componente=comp or msg.tipo,
                    punti=punti,
                ),
            )
        )
        # se hanno risposto tutti si chiude subito, altrimenti si aggiornano i punteggi
        q.tick(now(), self._quiz_attivi(room))
        return [RoomState(room=room.view())]

    @staticmethod
    def _quiz_attivi(room: Room) -> list[str]:
        return [p.id for p in room.players.values() if not p.is_chat and p.connected]

    def _mazzo_proprio(self, room: Room, pid: str, msg: MazzoProprio) -> list[ServerMessage]:
        from fastapi import HTTPException

        from app.album import adatta_per_prova, mazzo_salvato

        if not room.settings.prova or room.phase != "lobby":
            raise RoomError("not_lobby", "Il mazzo si sceglie in lobby")
        if msg.indice is None:
            room.mazzi_propri.pop(pid, None)
            return [RoomState(room=room.view())]
        try:
            nome, ids, possedute = mazzo_salvato(msg.profile_id, msg.indice)
            a = adatta_per_prova(nome, ids, possedute, msg.tieni)
        except HTTPException as e:
            raise RoomError("bad_deck", str(e.detail)) from None

        room.mazzi_propri[pid] = (
            nome,
            [c.id for c in a.carte],
            [a.nomi[x] for x in a.tolte],
            [a.nomi[x] for x in a.aggiunte],
        )
        return [RoomState(room=room.view())]

    def _quiz_lobby(self, room: Room) -> list[ServerMessage]:
        q: QuizPartita | None = room.extras.get("quiz")
        if q is None or q.fase != "fine":
            raise RoomError("not_finished", "Il quiz non è finito")
        room.extras.pop("quiz", None)
        room.phase = "lobby"
        return [RoomState(room=room.view())]

    async def _begin_duelli(self, room: Room) -> None:
        room.phase = "duelli"
        room.plan_deadline = None
        leg, riv = _legami()
        forme: dict[str, Carta] | None = None
        if room.settings.prova:
            assegnati = room.mazzi_prova()
            players = sorted(
                (p for p in room.players.values() if p.id in assegnati),
                key=lambda p: P.ORDINE_MAZZI.index(assegnati[p.id]),
            )
            giocatori = [
                Giocatore(p.id, p.name, [_tutte()[c][0] for c in room.carte_prova(mazzo, p.id)])
                for p in players
                if (mazzo := assegnati[p.id])
            ]
            squadra_di = {sq[0]: sq for sq in room.squadre() if sq}  # staffetta: per capitano
            for g in giocatori:
                if g.id in squadra_di:
                    g.membri = list(squadra_di[g.id])
                    g.nome = " e ".join(room.players[x].name for x in g.membri)
            forme = {f: _tutte()[f][0] for f in P.FORME}
        else:
            players = [p for p in room.players.values() if p.complete]
            giocatori = [
                Giocatore(p.id, p.name, self._mazzo_di(p), bot=p.is_chat, chat=p.is_chat)
                for p in players
            ]
        t = TorneoDuelli(
            room.seed, giocatori, room.settings.formato, room.settings.turno_duello,
            leg, riv, _pool(), forme, tecniche=room.tecniche and room.settings.prova,
            risveglio=room.risveglio and room.settings.prova,
            arene=room.arene and room.settings.prova,
            staffetta=room.staffetta and room.settings.prova,
        )  # fmt: skip
        room.staffetta_svolte = {}
        room.extras["duelli"] = t
        self._accoda(room, t.avvia(now()))
        await room.broadcast([RoomState(room=room.view())])

    def _accoda(self, room: Room, aggiornamenti: list[Aggiornamento]) -> None:
        t: TorneoDuelli = room.extras["duelli"]
        for pid, d, eventi, nuovo in aggiornamenti:
            lato = d.lato_di(pid)
            if lato is None or d.stato is None:
                continue
            altro = d.b if lato == 0 else d.a
            nomi = None
            if d.stato.staffetta and altro is not None:
                mia = d.giocatore(lato)
                assert mia is not None
                nomi = [[room.players[x].name for x in g.membri] for g in (mia, altro)]
            room.invii.append(
                (
                    pid,
                    DuelloAggiornamento(
                        avversario=altro.id if altro else None,
                        vista=vista_stato(d.stato, lato, d.membro_di(pid), nomi),
                        eventi=eventi_per_lato(eventi, lato, d.stato.prova),
                        scadenza=d.scadenza,
                        now=now(),
                        inviate=d.mosse[lato] is not None,
                        avversario_pronto=d.mosse[1 - lato] is not None,
                        nuovo=nuovo,
                        giornata=len(t.rounds) + 1,
                    ),
                )
            )

    def _duello_mosse(self, room: Room, pid: str, msg: DuelloMosse) -> list[ServerMessage]:
        t: TorneoDuelli | None = room.extras.get("duelli")
        if room.phase != "duelli" or t is None:
            raise RoomError("not_duel_phase", "Non è il momento dei duelli")
        try:
            agg = t.invia(pid, [(m.chiave(), m.corsia) for m in msg.mosse], now())
        except MossaNonValida as e:
            raise RoomError("bad_moves", str(e)) from e
        self._accoda(room, agg)
        return [RoomState(room=room.view())] if any(ev for _, _, ev, _ in agg) else []

    async def _duelli_tick(self, room: Room) -> list[ServerMessage]:
        t: TorneoDuelli | None = room.extras.get("duelli")
        if t is None:
            return []
        round_prima = len(t.rounds)
        agg = t.tick(now())
        self._accoda(room, agg)
        if t.finito and room.settings.prova:
            # Duello sperimentale: la classifica aspetta che si veda il racconto dell'ultimo turno
            fine = room.extras.setdefault("duelli_fine", now() + PAUSA_FINE_PROVA)
            if now() < fine:
                return []
            room.extras.pop("duelli_fine", None)
        if t.finito:
            ids = [g.id for g in t.giocatori]
            room.tournament = (
                tournament.build_eliminazione(ids, t.rounds)
                if t.formato == "eliminazione"
                else tournament.build(ids, t.rounds)
            )
            room.phase = "tournament"
            room.extras.pop("duelli", None)
            room.staffetta_svolte = {
                pid: d.stato.svolte[lato][k]
                for d in t.ultimi
                if d.stato is not None and d.stato.staffetta
                for lato in (0, 1)
                if (g := d.giocatore(lato)) is not None
                for k, pid in enumerate(g.membri)
            }
            if room.serie is not None:
                S.registra(room.serie, t.rounds[-1][0].winner, room.seed, _rinforzi_possibili())
            return [RoomState(room=room.view()), TournamentResult(tournament=room.tournament)]
        voti_dopo = tuple(t.conteggio_voti().items())
        if (
            any(ev for _, _, ev, _ in agg)
            or len(t.rounds) != round_prima
            or room.extras.get("voti_visti") != voti_dopo
        ):
            room.extras["voti_visti"] = voti_dopo
            return [RoomState(room=room.view())]
        return []

    async def _run_tournament(self, room: Room) -> None:
        if room.settings.modalita == "raid":
            await self._run_raid(room)
            return
        room.phase = "tournament"
        room.plan_deadline = None
        players = [p for p in room.players.values() if p.complete]
        ids = [p.id for p in players]
        rounds: list[list[MatchRef]] = []
        rules = load_ruleset()
        arena = arena_per_seme(room.seed).id
        # missioni: svelate ora; chi le ha completate ha +3% attacco e vita in ogni scontro
        missioni: list[MissionResult] = []
        bonus: dict[str, float] = {}
        for p in players:
            if not p.missione:
                continue
            team = Team(nome=p.name, members=[p.slots[r] for r in ROLES])  # type: ignore[misc]
            ok = completata(p.missione, team, p.budget, rules)
            m = MISSIONI[p.missione]
            missioni.append(
                MissionResult(
                    player_id=p.id, id=m.id, nome=m.nome, descrizione=m.descrizione, riuscita=ok
                )
            )
            bonus[p.id] = BONUS if ok else 0.0

        async def gioca(pa: Player, pb: Player) -> MatchRef:
            i, j = players.index(pa), players.index(pb)
            team_a = Team(nome=pa.name, members=[pa.slots[r] for r in ROLES],  # type: ignore[misc]
                          bonus_missione=bonus.get(pa.id, 0.0))  # fmt: skip
            team_b = Team(nome=pb.name, members=[pb.slots[r] for r in ROLES],  # type: ignore[misc]
                          bonus_missione=bonus.get(pb.id, 0.0))  # fmt: skip
            plan_a, plan_b = self._plan_of(room, pa), self._plan_of(room, pb)
            res = simulate(
                team_a,
                team_b,
                tournament.match_seed(room.seed, i, j),
                rules,
                tattiche={"A": plan_a["tattiche"], "B": plan_b["tattiche"]},
                arena=arena,
                carica={"A": plan_a["carica"], "B": plan_b["carica"]},
                formazione={"A": plan_a["formazione"], "B": plan_b["formazione"]},
            )
            mid = await asyncio.to_thread(repo.save_match, res, room.code)
            if room.settings.formato == "eliminazione":  # niente pareggi: avanza chi ha la meglio
                winner: str | None = pa.id if res.vincitore == "A" else pb.id
            else:
                winner = None if res.pareggio else (pa.id if res.vincitore == "A" else pb.id)
            return MatchRef(match_id=mid, a=pa.id, b=pb.id, winner=winner,
                            total_a=res.totali["A"], total_b=res.totali["B"])  # fmt: skip

        if room.settings.formato == "eliminazione":
            # teste di serie: la squadra più forte (somma delle potenze negli slot) è la prima
            def forza(p: Player) -> int:
                return sum(potenza_ruolo(c, r) for r in ROLES if (c := p.slots[r]) is not None)

            players.sort(key=lambda p: (-forza(p), p.id))
            ids = [p.id for p in players]
            accoppiati = [
                (players[a], players[b] if b is not None else None)
                for a, b in tournament.primo_turno(len(players))
            ]
            while True:
                refs: list[MatchRef] = []
                vincitori: list[Player] = []
                for pa, pb in accoppiati:
                    if pb is None:
                        refs.append(MatchRef(match_id="", a=pa.id, b="", winner=pa.id,
                                             total_a=0, total_b=0, bye=True))  # fmt: skip
                        vincitori.append(pa)
                        continue
                    ref = await gioca(pa, pb)
                    refs.append(ref)
                    vincitori.append(pa if ref.winner == pa.id else pb)
                rounds.append(refs)
                if len(vincitori) == 1:
                    break
                accoppiati = [(vincitori[i], vincitori[i + 1]) for i in range(0, len(vincitori), 2)]
            room.tournament = tournament.build_eliminazione(ids, rounds)
        else:
            for rnd in tournament.schedule(len(players)):
                rounds.append([await gioca(players[i], players[j]) for i, j in rnd])
            room.tournament = tournament.build(ids, rounds)
        room.tournament.missioni = missioni
        await room.broadcast(
            [RoomState(room=room.view()), TournamentResult(tournament=room.tournament)]
        )

    # ---- connessioni ----
    async def connect(self, room: Room, player: Player, ws: Socket) -> None:
        async with room.lock:
            player.connected = True
            player.left_at = None
            room.sockets[player.id] = ws
            await room.send(ws, Joined(player_id=player.id, token=player.token))
            await room.broadcast([RoomState(room=room.view())])
            if room.tournament:
                await room.send(ws, TournamentResult(tournament=room.tournament))
            if room.phase == "basi":
                self._accoda_basi(room, player.id)
                await self._flush(room)
            if room.phase == "duelli" and (t := room.extras.get("duelli")) is not None:
                d = t.duello_di(player.id)
                if d is not None and not d.finito:
                    self._accoda(room, [(player.id, d, [], True)])
                    await self._flush(room)
            if player.missione and room.phase in ("auction", "plan"):
                m = MISSIONI[player.missione]
                await room.send(ws, Mission(id=m.id, nome=m.nome, descrizione=m.descrizione))

    async def disconnect(self, room: Room, player: Player, ws: Socket) -> None:
        async with room.lock:
            if room.sockets.get(player.id) is ws:
                room.sockets.pop(player.id, None)
                player.connected = False
                player.left_at = now()
                await room.broadcast([RoomState(room=room.view())])

    async def spectate(self, room: Room, ws: Socket) -> None:
        async with room.lock:
            room.spectators.append(ws)
            await room.send(ws, RoomState(room=room.view()))

    def start_chat(self, room: Room) -> None:
        """Stanza streamer: aggrega i voti della chat e (se abilitato) legge Twitch."""
        if not room.streamer_channel or "chat_votes" in room.extras:
            return
        from app.twitch.chat import TwitchChatReader
        from app.twitch.votes import ChatPlan, ChatVotes, feed_message, make_chat_tick

        votes = ChatVotes(room.settings.chat_threshold)
        room.extras["chat_plan"] = ChatPlan()
        room.extras["chat_votes"] = votes
        room.extras["chat_tick"] = make_chat_tick(votes)
        if os.environ.get("TWITCH_READER", "1") == "1":
            reader = TwitchChatReader(room.streamer_channel, lambda u, t: feed_message(room, u, t))
            room.extras["chat_reader"] = reader
            reader.start()
        self.ensure_loop(room)

    # ---- ciclo della stanza ----
    def ensure_loop(self, room: Room) -> None:
        if room.task is None or room.task.done():
            room.task = asyncio.create_task(self._loop(room))

    async def _loop(self, room: Room) -> None:
        while self.store.get(room.code) is room:
            await asyncio.sleep(TICK)
            async with room.lock:
                out: list[ServerMessage] = []
                if room.phase == "auction" and room.auction:
                    out += await self._chat_tick(room)
                    out += room.auction.tick(now())
                elif (
                    room.phase == "ban"
                    and room.ban_deadline is not None
                    and now() >= room.ban_deadline
                ):
                    out += self._begin_auction(room)
                elif room.phase == "draft" and room.specchio:
                    sp = room.specchio
                    prima = (sp.round, sp.picks_in_round)
                    sp.tick(now())
                    if (sp.round, sp.picks_in_round) != prima:
                        out += [RoomState(room=room.view())]
                elif room.phase == "duelli":
                    out += await self._duelli_tick(room)
                elif room.phase == "basi":
                    sb = room.extras.get("basi")
                    if sb is not None and sb.tick(now()):
                        self._accoda_basi(room)
                elif room.phase == "quiz":
                    q: QuizPartita | None = room.extras.get("quiz")
                    if q is not None and (
                        q.tick(now(), self._quiz_attivi(room))
                        or q.fase == "domanda"
                        and q.livello(now()) != room.extras.get("quiz_livello")
                    ):
                        room.extras["quiz_livello"] = q.livello(now())
                        out += [RoomState(room=room.view())]
                elif room.phase == "lobby":
                    out += self._prune_lobby(room)
                if out:
                    await room.broadcast(out)
                await self._after(room)
                await self._flush(room)

    async def _chat_tick(self, room: Room) -> list[ServerMessage]:
        hook = room.extras.get("chat_tick")
        if hook is None or room.auction is None:
            return []
        try:
            return list(hook(room, now()))
        except BidError:
            return []

    def _prune_lobby(self, room: Room) -> list[ServerMessage]:
        """Toglie dalla lobby chi è assente da più di 60 s; passa l'host se serve."""
        t = now()
        gone = [
            p.id
            for p in room.players.values()
            if not p.is_chat and not p.connected and p.left_at and t - p.left_at > REJOIN_WINDOW
        ]
        if not gone:
            return []
        for pid in gone:
            room.players.pop(pid, None)
        if room.host_id not in room.players:
            humans = [p for p in room.players.values() if not p.is_chat]
            if humans:
                room.host_id = humans[0].id
        return [RoomState(room=room.view())]

    # ---- scadenza ----
    def start_sweeper(self) -> None:
        if self._sweeper is None:
            self._sweeper = asyncio.create_task(self._sweep())

    async def _sweep(self) -> None:
        while True:
            await asyncio.sleep(60)
            self.sweep_once()

    def sweep_once(self, ttl: float = ROOM_TTL) -> int:
        t = now()
        expired = [r for r in self.store.all() if t - r.last_activity > ttl]
        for r in expired:
            self.store.remove(r.code)
            if r.task:
                r.task.cancel()
            reader = r.extras.get("chat_reader")
            if reader:
                reader.stop()
        return len(expired)


manager = RoomManager()


async def serve_socket(room: Room, ws: Any, first: Join | Spectate) -> None:
    """Gestisce un client già accettato dopo il primo messaggio."""
    mgr = manager
    mgr.ensure_loop(room)
    if isinstance(first, Spectate):
        await mgr.spectate(room, ws)
        with contextlib.suppress(Exception):
            while True:
                await ws.receive_text()
        if ws in room.spectators:
            room.spectators.remove(ws)
        return
    async with room.lock:
        try:
            player = mgr.join(room, first.name, first.token)
        except RoomError as e:
            await room.send(ws, ErrorMsg(code=e.code, message=e.message))
            return
    await mgr.connect(room, player, ws)
    from pydantic import TypeAdapter

    adapter = TypeAdapter(ClientMessage)
    try:
        while True:
            raw = await ws.receive_text()
            room.last_activity = now()
            try:
                msg = adapter.validate_json(raw)
            except Exception:
                await room.send(ws, ErrorMsg(code="bad_message", message="Messaggio non valido"))
                continue
            await mgr.handle(room, player.id, msg)
    except Exception:
        pass
    finally:
        await mgr.disconnect(room, player, ws)
