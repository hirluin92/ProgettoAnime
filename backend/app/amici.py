"""Amici e sfide a duello.

Si aggiunge un amico per nome utente: serve un account da entrambe le parti. Una richiesta resta in
attesa finché l'altro non accetta; se i due si chiedono l'amicizia a vicenda diventano subito amici.
Una sfida è un invito a una stanza a due (draft a specchio con duelli a corsie) creata da chi sfida:
l'amico lo vede apparire entro pochi secondi e lo accetta con un tocco. Gli inviti durano 10 minuti.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import Amicizia, InvitoSfida, ProfileRow
from app.db.session import session_scope
from app.engine.models import Model
from app.profilo import UUID_RE
from app.rooms.manager import manager

router = APIRouter(prefix="/api/amici")

MAX_AMICI = 50
MAX_IN_ATTESA = 20
DURATA_INVITO = timedelta(minutes=10)


class AmicoView(Model):
    username: str
    nome: str
    livello: int
    elo: int


class InvitoView(Model):
    id: int
    da_username: str
    da_nome: str
    codice: str


class AmiciOut(Model):
    amici: list[AmicoView]
    ricevute: list[AmicoView]  # chi mi ha chiesto l'amicizia
    inviate: list[AmicoView]  # a chi l'ho chiesta io


class RichiestaIn(Model):
    profile_id: str
    username: str = Field(min_length=1, max_length=20)


class RispostaIn(RichiestaIn):
    accetta: bool


class ProfiloIn(Model):
    profile_id: str


class SfidaIn(RichiestaIn):
    codice: str = Field(min_length=3, max_length=12)


def _profilo_con_account(s: Session, profile_id: str) -> ProfileRow:
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    row = s.get(ProfileRow, profile_id)
    if row is None:
        raise HTTPException(404, "profilo non trovato")
    if not row.username:
        raise HTTPException(403, "serve un account per usare gli amici")
    return row


def _per_nome(s: Session, username: str) -> ProfileRow:
    row = s.scalar(select(ProfileRow).where(ProfileRow.username == username.strip().lower()))
    if row is None:
        raise HTTPException(404, "nessun giocatore con questo nome utente")
    return row


def _vista(row: ProfileRow) -> AmicoView:
    from app.profilo import livello_per_xp

    return AmicoView(
        username=row.username or "", nome=row.name, livello=livello_per_xp(row.xp), elo=row.elo
    )


def _coppia(s: Session, a: str, b: str) -> list[Amicizia]:
    return list(
        s.scalars(
            select(Amicizia).where(
                or_(
                    (Amicizia.da_id == a) & (Amicizia.a_id == b),
                    (Amicizia.da_id == b) & (Amicizia.a_id == a),
                )
            )
        )
    )


def _sono_amici(s: Session, a: str, b: str) -> bool:
    return any(r.stato == "amici" for r in _coppia(s, a, b))


@router.get("/{profile_id}")
def elenco(profile_id: str) -> AmiciOut:
    with session_scope() as s:
        io = _profilo_con_account(s, profile_id)
        righe = list(
            s.scalars(select(Amicizia).where(or_(Amicizia.da_id == io.id, Amicizia.a_id == io.id)))
        )
        amici: list[AmicoView] = []
        ricevute: list[AmicoView] = []
        inviate: list[AmicoView] = []
        for r in righe:
            altro_id = r.a_id if r.da_id == io.id else r.da_id
            altro = s.get(ProfileRow, altro_id)
            if altro is None or not altro.username:
                continue
            if r.stato == "amici":
                amici.append(_vista(altro))
            elif r.a_id == io.id:
                ricevute.append(_vista(altro))
            else:
                inviate.append(_vista(altro))
        amici.sort(key=lambda a: a.username)
        return AmiciOut(amici=amici, ricevute=ricevute, inviate=inviate)


@router.post("/richiesta")
def richiedi(body: RichiestaIn) -> AmiciOut:
    with session_scope() as s:
        io = _profilo_con_account(s, body.profile_id)
        altro = _per_nome(s, body.username)
        if altro.id == io.id:
            raise HTTPException(422, "non puoi aggiungere te stesso")
        esistenti = _coppia(s, io.id, altro.id)
        if any(r.stato == "amici" for r in esistenti):
            raise HTTPException(409, "siete già amici")
        inversa = next((r for r in esistenti if r.da_id == altro.id), None)
        if inversa is not None:  # l'altro l'aveva già chiesta: ci si accetta a vicenda
            inversa.stato = "amici"
        elif any(r.da_id == io.id for r in esistenti):
            raise HTTPException(409, "richiesta già inviata")
        else:
            miei = s.scalars(select(Amicizia).where(Amicizia.da_id == io.id)).all()
            if sum(1 for r in miei if r.stato == "attesa") >= MAX_IN_ATTESA:
                raise HTTPException(429, "troppe richieste in attesa")
            if len(_tutti_amici(s, io.id)) >= MAX_AMICI:
                raise HTTPException(409, "hai già il massimo di amici")
            s.add(Amicizia(da_id=io.id, a_id=altro.id, stato="attesa"))
    return elenco(body.profile_id)


def _tutti_amici(s: Session, pid: str) -> list[Amicizia]:
    return list(
        s.scalars(
            select(Amicizia).where(
                Amicizia.stato == "amici", or_(Amicizia.da_id == pid, Amicizia.a_id == pid)
            )
        )
    )


@router.post("/rispondi")
def rispondi(body: RispostaIn) -> AmiciOut:
    with session_scope() as s:
        io = _profilo_con_account(s, body.profile_id)
        altro = _per_nome(s, body.username)
        riga = s.scalar(
            select(Amicizia).where(
                Amicizia.da_id == altro.id, Amicizia.a_id == io.id, Amicizia.stato == "attesa"
            )
        )
        if riga is None:
            raise HTTPException(404, "nessuna richiesta da questo giocatore")
        if body.accetta:
            if len(_tutti_amici(s, io.id)) >= MAX_AMICI:
                raise HTTPException(409, "hai già il massimo di amici")
            riga.stato = "amici"
        else:
            s.delete(riga)
    return elenco(body.profile_id)


@router.post("/rimuovi")
def rimuovi(body: RichiestaIn) -> AmiciOut:
    """Toglie un amico o annulla una richiesta (in entrambi i versi)."""
    with session_scope() as s:
        io = _profilo_con_account(s, body.profile_id)
        altro = _per_nome(s, body.username)
        for r in _coppia(s, io.id, altro.id):
            s.delete(r)
    return elenco(body.profile_id)


@router.post("/sfida")
def sfida(body: SfidaIn) -> dict[str, int]:
    """Invita un amico alla stanza `codice` (creata da chi sfida)."""
    with session_scope() as s:
        io = _profilo_con_account(s, body.profile_id)
        altro = _per_nome(s, body.username)
        if not _sono_amici(s, io.id, altro.id):
            raise HTTPException(403, "puoi sfidare solo i tuoi amici")
        codice = body.codice.strip().upper()
        if manager.get(codice) is None:
            raise HTTPException(404, "stanza non trovata o scaduta")
        for vecchio in s.scalars(
            select(InvitoSfida).where(
                InvitoSfida.da_id == io.id, InvitoSfida.a_id == altro.id, ~InvitoSfida.chiuso
            )
        ):
            vecchio.chiuso = True
        inv = InvitoSfida(da_id=io.id, a_id=altro.id, codice=codice)
        s.add(inv)
        s.flush()
        return {"id": inv.id}


@router.get("/{profile_id}/inviti")
def inviti(profile_id: str) -> list[InvitoView]:
    """Le sfide ricevute ancora valide: la pagina le chiede ogni pochi secondi."""
    limite = datetime.now(UTC) - DURATA_INVITO
    with session_scope() as s:
        io = _profilo_con_account(s, profile_id)
        out: list[InvitoView] = []
        for inv in s.scalars(
            select(InvitoSfida)
            .where(InvitoSfida.a_id == io.id, ~InvitoSfida.chiuso)
            .order_by(InvitoSfida.id.desc())
        ):
            creato = inv.created_at
            if creato.tzinfo is None:
                creato = creato.replace(tzinfo=UTC)
            stanza = manager.get(inv.codice)
            if creato < limite or stanza is None or stanza.phase != "lobby":
                inv.chiuso = True
                continue
            da = s.get(ProfileRow, inv.da_id)
            if da is None or not da.username:
                continue
            out.append(
                InvitoView(id=inv.id, da_username=da.username, da_nome=da.name, codice=inv.codice)
            )
        return out


@router.post("/inviti/{invito_id}/chiudi")
def chiudi(invito_id: int, body: ProfiloIn) -> dict[str, bool]:
    with session_scope() as s:
        io = _profilo_con_account(s, body.profile_id)
        inv = s.get(InvitoSfida, invito_id)
        if inv is None or inv.a_id != io.id:
            raise HTTPException(404, "invito non trovato")
        inv.chiuso = True
    return {"ok": True}
