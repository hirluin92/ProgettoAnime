from typing import Annotated, Any, Literal

from pydantic import Field

from app.basi_api import AnteprimaView, OrdineIn, SchieraIn, StatoBasiView, TrappolaIn
from app.duello_api import MossaIn, StatoView
from app.engine.models import Character, Model
from app.rooms.models import RoomSettings, RoomView, TournamentView

# ---- Client -> server ----


class Join(Model):
    type: Literal["join"] = "join"
    name: str = Field(default="", max_length=24)
    token: str | None = None


class Spectate(Model):
    type: Literal["spectate"] = "spectate"


class Start(Model):
    type: Literal["start"] = "start"


class Ban(Model):
    type: Literal["ban"] = "ban"
    character_id: str


class Bid(Model):
    type: Literal["bid"] = "bid"
    amount: int


class Pass(Model):
    type: Literal["pass"] = "pass"


class AssignRole(Model):
    type: Literal["assign_role"] = "assign_role"
    role: str


class Pick(Model):
    """Draft a specchio: carta scelta e slot dove metterla."""

    type: Literal["pick"] = "pick"
    character_id: str
    role: str


class DuelloMosse(Model):
    """Le carte giocate in questo turno del duello (segrete fino alla rivelazione)."""

    type: Literal["duello_mosse"] = "duello_mosse"
    mosse: list[MossaIn] = Field(default_factory=list, max_length=12)


class QuizRisposta(Model):
    """Risposta a una domanda del quiz: id dell'anime o del personaggio scelto dall'elenco."""

    type: Literal["quiz_risposta"] = "quiz_risposta"
    risposta_id: int
    tipo: Literal["anime", "brano", "artista"] = "anime"  # nelle sigle anche titolo o artista


class QuizLobby(Model):
    """A fine quiz l'host riporta tutti in lobby per rigiocare."""

    type: Literal["quiz_lobby"] = "quiz_lobby"


class Rivincita(Model):
    """A fine duello 1 contro 1: chiedo la rivincita (parte quando la chiedono tutti e due)."""

    type: Literal["rivincita"] = "rivincita"


class SerieProva(Model):
    """Duello sperimentale, in lobby (host): partita singola o serie al meglio delle tre,
    a mazzi fissi oppure con il mercato fra una partita e l'altra."""

    type: Literal["serie_prova"] = "serie_prova"
    tipo: Literal["singola", "fissi", "mercato"]


class TecnicheProva(Model):
    """Duello sperimentale, in lobby (host): attiva o spegne le tecniche dichiarate e finte."""

    type: Literal["tecniche_prova"] = "tecniche_prova"
    attive: bool


class RisveglioProva(Model):
    """Duello sperimentale, in lobby (host): le forme annunciate si conquistano perdendo corsie
    (upgrade B) invece che col preavviso."""

    type: Literal["risveglio_prova"] = "risveglio_prova"
    attivo: bool


class AreneProva(Model):
    """Duello sperimentale, in lobby (host): arene trasformabili (upgrade C)."""

    type: Literal["arene_prova"] = "arene_prova"
    attive: bool


class StaffettaProva(Model):
    """Duello sperimentale, in lobby (host): staffetta due contro due (upgrade E)."""

    type: Literal["staffetta_prova"] = "staffetta_prova"
    attiva: bool


class BasiProva(Model):
    """Duello sperimentale, in lobby (host): Duello a basi al posto delle corsie (milestone 62)."""

    type: Literal["basi_prova"] = "basi_prova"
    attivo: bool


class BasiRegole(Model):
    """Duello a basi, in lobby (host): regole classiche o regole nuove di prova (milestone 90)."""

    type: Literal["basi_regole"] = "basi_regole"
    regole: Literal["classiche", "nuove"]


class MazzoBasi(Model):
    """Duello a basi, in lobby: il mio mazzo pronto."""

    type: Literal["mazzo_basi"] = "mazzo_basi"
    mazzo: str
    forme: dict[str, str] = Field(default_factory=dict)  # campione -> forma (segreta)


class BasiPiano(Model):
    """Duello a basi: il mio piano del turno (segreto fino alla risoluzione)."""

    type: Literal["basi_piano"] = "basi_piano"
    schiera: list[SchieraIn] = Field(default_factory=list, max_length=7)
    ordini: list[OrdineIn] = Field(default_factory=list, max_length=2)
    trappole: list[TrappolaIn] = Field(default_factory=list, max_length=3)
    # il turno per cui vale: un piano arrivato dopo la scadenza non passa al turno seguente
    turno: int | None = None


class BasiAnteprima(Model):
    """Duello a basi: cosa succederebbe con questo piano se il rivale non facesse nulla."""

    type: Literal["basi_anteprima"] = "basi_anteprima"
    schiera: list[SchieraIn] = Field(default_factory=list, max_length=7)
    ordini: list[OrdineIn] = Field(default_factory=list, max_length=2)
    trappole: list[TrappolaIn] = Field(default_factory=list, max_length=3)
    rid: int = 0  # numero della richiesta, rimandato nella risposta


class CambioMercato(Model):
    """Serie con mercato, nella pausa: il mio cambio segreto (tolta e presa) oppure nessuno
    (entrambi None). Vale anche come «pronto per la partita dopo»."""

    type: Literal["cambio_mercato"] = "cambio_mercato"
    tolta: str | None = None
    presa: str | None = None


class VersioneProva(Model):
    """Duello sperimentale, in lobby: quale versione della famiglia metto nel mio mazzo pronto
    (es. Luffy base, Gear 4 o Gear 5 da giocare dalla mano)."""

    type: Literal["versione_prova"] = "versione_prova"
    carta: str


class MazzoProprio(Model):
    """Duello sperimentale, in lobby: gioco con un mio mazzo salvato (adattato al formato:
    una versione per famiglia; l'originale resta com'è). `indice` None: torno al mazzo pronto."""

    type: Literal["mazzo_proprio"] = "mazzo_proprio"
    profile_id: str = ""
    indice: int | None = None
    tieni: str | None = None  # versione della famiglia da tenere, se ce n'è più d'una


class QuizEsito(Model):
    """Esito della risposta di un giocatore (messaggio privato)."""

    type: Literal["quiz_esito"] = "quiz_esito"
    giusto: bool
    blocco: float  # secondi di attesa prima di poter riprovare (0 se giusto)
    stessa_serie: bool = False  # era un'altra stagione della stessa serie
    componente: str = "anime"  # cosa hai indovinato: anime, brano o artista
    punti: int = 0  # punti presi con questa risposta


class UpdateSettings(Model):
    type: Literal["update_settings"] = "update_settings"
    settings: RoomSettings


ClientMessage = Annotated[
    Join
    | Spectate
    | Start
    | Ban
    | Bid
    | Pass
    | AssignRole
    | Pick
    | DuelloMosse
    | QuizRisposta
    | QuizLobby
    | Rivincita
    | VersioneProva
    | MazzoProprio
    | SerieProva
    | TecnicheProva
    | RisveglioProva
    | AreneProva
    | StaffettaProva
    | BasiProva
    | BasiRegole
    | MazzoBasi
    | BasiPiano
    | BasiAnteprima
    | CambioMercato
    | UpdateSettings,
    Field(discriminator="type"),
]

# ---- Server -> client ----


class Joined(Model):
    type: Literal["joined"] = "joined"
    player_id: str
    token: str


class RoomState(Model):
    type: Literal["room_state"] = "room_state"
    room: RoomView


class LotStarted(Model):
    type: Literal["lot_started"] = "lot_started"
    number: int
    character: Character
    deadline: float
    now: float
    affinita: dict[str, int]


class Mission(Model):
    """Missione segreta del giocatore (messaggio privato)."""

    type: Literal["mission"] = "mission"
    id: str
    nome: str
    descrizione: str


class BidPlaced(Model):
    type: Literal["bid_placed"] = "bid_placed"
    player_id: str
    amount: int
    deadline: float
    now: float


class PlayerPassed(Model):
    type: Literal["player_passed"] = "player_passed"
    player_id: str


class LotWon(Model):
    type: Literal["lot_won"] = "lot_won"
    player_id: str
    amount: int
    role_deadline: float | None  # None = ruolo scelto subito dal server


class LotAssigned(Model):
    type: Literal["lot_assigned"] = "lot_assigned"
    player_id: str
    character: Character
    role: str
    amount: int


class LotSkipped(Model):
    type: Literal["lot_skipped"] = "lot_skipped"
    character: Character


class AuctionFinished(Model):
    type: Literal["auction_finished"] = "auction_finished"
    teams: dict[str, dict[str, Character | None]]


class TournamentResult(Model):
    type: Literal["tournament_result"] = "tournament_result"
    tournament: TournamentView


class DuelloAggiornamento(Model):
    """Il duello del giocatore (messaggio privato): plancia, mano, eventi dell'ultimo turno."""

    type: Literal["duello"] = "duello"
    avversario: str | None  # id dell'avversario; None = turno di riposo
    vista: StatoView
    eventi: list[dict[str, Any]]  # eventi dell'ultimo turno risolto (dal tuo punto di vista)
    scadenza: float
    now: float
    inviate: bool  # hai già consegnato le mosse di questo turno
    avversario_pronto: bool
    nuovo: bool  # primo messaggio di un duello (anche dopo una riconnessione)
    giornata: int


class BasiAggiornamento(Model):
    """Il Duello a basi del giocatore (messaggio privato): plancia, eventi dell'ultimo turno."""

    type: Literal["basi"] = "basi"
    vista: StatoBasiView
    eventi: list[dict[str, Any]]
    scadenza: float
    now: float
    inviato: bool
    avversario_pronto: bool
    avversario: str
    mazzi: list[str]  # [mio, suo]
    rivincita: list[str]  # chi ha chiesto la rivincita
    partita: int
    codice: str = ""  # codice del registro, per «Segnala un problema» (milestone 71)


class BasiAnteprimaEsito(Model):
    """Risposta privata a `basi_anteprima` (None: piano non valido o partita finita)."""

    type: Literal["basi_anteprima"] = "basi_anteprima"
    rid: int
    anteprima: AnteprimaView | None


class ErrorMsg(Model):
    type: Literal["error"] = "error"
    code: str
    message: str


ServerMessage = Annotated[
    Joined | RoomState | Mission | LotStarted | BidPlaced | PlayerPassed | LotWon | LotAssigned
    | LotSkipped | AuctionFinished | TournamentResult | DuelloAggiornamento | BasiAggiornamento
    | BasiAnteprimaEsito
    | QuizEsito | ErrorMsg,
    Field(discriminator="type"),
]  # fmt: skip
