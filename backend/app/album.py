"""Album delle carte e mazzi personali.

L'album mostra tutte le carte e quali si possiedono (la collezione del profilo). Un mazzo personale
è di 8 carte possedute, con dei tetti perché la collezione non decida da sola le partite: al più 2
leggendarie, 4 tra epiche e leggendarie, costo totale limitato.
"""

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.db.models import ProfileRow
from app.db.session import session_scope
from app.duello.carte import Carta
from app.duello.mazzi_basi import CAMPIONI_BASI
from app.duello_api import CartaView, _tutte, vista_carta
from app.engine.models import Model
from app.profilo import UUID_RE
from app.ritirate import ripulisci

router = APIRouter(prefix="/api/album")

MAZZO = 8
MAX_MAZZI = 5
MAX_LEGGENDARIE = 2
MAX_EPICHE_O_MEGLIO = 4
MAX_COSTO = 30


# Milestone 96: la rarità dice quanto è difficile trovare la carta, non quanto è forte. Prima le
# soglie erano 90, 82 e 72 e, con i voti alti del catalogo, una carta su tre era leggendaria.
VOTO_LEGGENDARIA = 95
VOTO_EPICA = 91
VOTO_RARA = 85
# i voti sotto cui una carta era «comune» e «comune o rara» prima della milestone 96: servono a
# chi deve restare com'era (carte iniziali, rinforzi delle serie, collezione di prova)
VOTO_RARA_DI_PRIMA = 72
VOTO_EPICA_DI_PRIMA = 82
CAMPIONI = frozenset(c for coppia in CAMPIONI_BASI.values() for c in coppia)


def rarita(rating: int) -> str:
    """La rarità che spetta a un voto. Per una carta usa `rarita_carta`: i campioni del Duello a
    basi sono leggendari qualunque voto abbiano."""
    if rating >= VOTO_LEGGENDARIA:
        return "leggendaria"
    if rating >= VOTO_EPICA:
        return "epica"
    if rating >= VOTO_RARA:
        return "rara"
    return "comune"


def rarita_carta(c: Carta) -> str:
    """La rarità della carta: leggendaria se è un campione (o una sua forma), altrimenti quella
    del suo voto."""
    if c.id.split("--")[0] in CAMPIONI:
        return "leggendaria"
    return rarita(c.rating)


def errori_mazzo(ids: list[str], possedute: set[str]) -> list[str]:
    """Le ragioni per cui un mazzo non è valido (lista vuota = valido)."""
    tutte = _tutte()
    err: list[str] = []
    if len(ids) != MAZZO:
        err.append(f"servono esattamente {MAZZO} carte")
    if len(set(ids)) != len(ids):
        err.append("ci sono carte ripetute")
    sconosciute = [i for i in ids if i not in tutte]
    if sconosciute:
        return [*err, "carte sconosciute nel mazzo"]
    mancanti = [i for i in ids if i not in possedute]
    if mancanti:
        err.append("puoi usare solo carte che possiedi")
    carte: list[Carta] = [tutte[i][0] for i in ids]
    leggendarie = sum(1 for c in carte if rarita_carta(c) == "leggendaria")
    alte = sum(1 for c in carte if rarita_carta(c) in ("leggendaria", "epica"))
    costo = sum(c.costo for c in carte)
    if leggendarie > MAX_LEGGENDARIE:
        err.append(f"al massimo {MAX_LEGGENDARIE} carte leggendarie")
    if alte > MAX_EPICHE_O_MEGLIO:
        err.append(f"al massimo {MAX_EPICHE_O_MEGLIO} carte epiche o leggendarie")
    if costo > MAX_COSTO:
        err.append(f"costo totale massimo {MAX_COSTO} (il tuo è {costo})")
    return err


class AlbumCarta(Model):
    carta: CartaView
    rarita: str
    posseduta: bool


class MazzoPersonale(Model):
    nome: str = Field(min_length=1, max_length=24)
    carte: list[str]


class AlbumOut(Model):
    carte: list[AlbumCarta]
    posseduti: int
    totale: int
    mazzi: list[MazzoPersonale]
    limiti: dict[str, int]


class MazziIn(Model):
    mazzi: list[MazzoPersonale] = Field(max_length=MAX_MAZZI)


def _limiti() -> dict[str, int]:
    return {
        "mazzo": MAZZO,
        "mazzi": MAX_MAZZI,
        "leggendarie": MAX_LEGGENDARIE,
        "epiche_o_meglio": MAX_EPICHE_O_MEGLIO,
        "costo": MAX_COSTO,
    }


@router.get("/{profile_id}")
def album(profile_id: str) -> AlbumOut:
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        ripulisci(row)
        possedute = set(row.collezione or [])
        mazzi = [MazzoPersonale(**m) for m in (row.mazzi or [])]
    tutte = _tutte()
    carte = [
        AlbumCarta(carta=vista_carta(c), rarita=rarita_carta(c), posseduta=c.id in possedute)
        for c, _ in tutte.values()
    ]

    def base_di(cid: str) -> str:
        return cid.split("--")[0]

    def rating_base(cid: str) -> int:
        b = base_di(cid)
        return tutte[b][0].rating if b in tutte else tutte[cid][0].rating

    # Le forme (es. «Naruto, Modalità Kurama») sono carte a sé: stanno subito dopo il loro
    # personaggio, così non sembrano doppioni sparsi nell'album.
    carte.sort(
        key=lambda a: (
            a.carta.anime,
            -rating_base(a.carta.id),
            base_di(a.carta.id),
            "--" in a.carta.id,
            -a.carta.rating,
        )
    )
    return AlbumOut(
        carte=carte,
        posseduti=sum(1 for a in carte if a.posseduta),
        totale=len(carte),
        mazzi=mazzi,
        limiti=_limiti(),
    )


@router.put("/{profile_id}/mazzi")
def salva_mazzi(profile_id: str, body: MazziIn) -> list[MazzoPersonale]:
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        ripulisci(row)
        possedute = set(row.collezione or [])
        for m in body.mazzi:
            err = errori_mazzo(m.carte, possedute)
            if err:
                raise HTTPException(422, f"«{m.nome}»: " + "; ".join(err))
        row.mazzi = [m.model_dump() for m in body.mazzi]
        return body.mazzi


def mazzo_salvato(profile_id: str, indice: int) -> tuple[str, list[str], set[str]]:
    """Nome e carte del mazzo personale `indice` di un profilo, con le carte possedute."""
    if not UUID_RE.match(profile_id):
        raise HTTPException(422, "id profilo non valido")
    with session_scope() as s:
        row = s.get(ProfileRow, profile_id)
        if row is None:
            raise HTTPException(404, "profilo non trovato")
        ripulisci(row)
        mazzi = row.mazzi or []
        if not 0 <= indice < len(mazzi):
            raise HTTPException(404, "mazzo non trovato")
        return str(mazzi[indice]["nome"]), list(mazzi[indice]["carte"]), set(row.collezione or [])


def mazzo_di_profilo(profile_id: str, indice: int) -> list[Carta]:
    """Il mazzo personale `indice` di un profilo, già validato (per le partite)."""
    _, ids, possedute = mazzo_salvato(profile_id, indice)
    err = errori_mazzo(ids, possedute)
    if err:
        raise HTTPException(422, "mazzo non valido: " + "; ".join(err))
    return [_tutte()[i][0] for i in ids]


# ---------- Duello sperimentale: un mazzo salvato adattato al formato di prova ----------
class AdattamentoProva(Model):
    """Il mazzo salvato com'è e la copia che si usa nel Duello sperimentale (l'originale resta)."""

    nome: str
    originale: list[str]
    carte: list[CartaView]  # la copia valida per il formato, con le schede dedicate
    conflitti: list[str]  # spiegazioni (vuota: il mazzo va bene così)
    versioni: list[str]  # le versioni in conflitto fra cui scegliere quella da tenere
    tenuta: str | None  # la versione tenuta
    tolte: list[str]
    aggiunte: list[str]
    nomi: dict[str, str]  # id -> nome da mostrare (con la forma), per tutte le carte citate


def adatta_per_prova(
    nome: str, ids: list[str], possedute: set[str], tieni: str | None
) -> AdattamentoProva:
    """Una versione per famiglia: si tiene `tieni` (o la prima nel mazzo) e i posti liberati vanno
    alle comuni possedute più economiche, così il mazzo resta di 8 carte e dentro i limiti."""
    from app.duello import prova as P

    err = errori_mazzo(ids, possedute)
    if err:
        raise HTTPException(422, "mazzo non valido: " + "; ".join(err))
    conflitti = P.conflitti(ids)
    versioni = [c for c in ids if P.FAMIGLIA_DI.get(c) and len(
        [x for x in ids if P.FAMIGLIA_DI.get(x) == P.FAMIGLIA_DI[c]]) > 1]  # fmt: skip
    tenuta = tieni if tieni in versioni else (versioni[0] if versioni else None)
    adattato = list(ids)
    if conflitti:
        tutte = _tutte()
        candidate = sorted(
            (c for c in possedute if c in tutte and c not in ids and c not in P.FAMIGLIA_DI),
            key=lambda c: (rarita_carta(tutte[c][0]) != "comune", tutte[c][0].costo, c),
        )
        tieni_per = {P.FAMIGLIA_DI[tenuta]: tenuta} if tenuta else {}
        try:
            adattato = P.adatta(ids, tieni_per, candidate)
        except ValueError:
            raise HTTPException(
                422, "non hai abbastanza carte per sostituire le versioni tolte"
            ) from None
        if errori_mazzo(adattato, possedute):
            raise HTTPException(422, "l'adattamento non rispetta i limiti del mazzo")
    return AdattamentoProva(
        nome=nome,
        originale=ids,
        carte=[vista_carta(P.carta_prova(_tutte()[c][0])) for c in adattato],
        conflitti=conflitti,
        versioni=versioni,
        tenuta=tenuta,
        tolte=[c for c in ids if c not in adattato],
        aggiunte=[c for c in adattato if c not in ids],
        nomi={c: nome_carta(_tutte()[c][0]) for c in {*ids, *adattato}},
    )


def nome_carta(c: Carta) -> str:
    """Il nome da mostrare: con la forma, se è una forma (es. «Monkey D. Luffy Gear 5»)."""
    return f"{c.nome} {c.forma}" if c.forma else c.nome


@router.get("/{profile_id}/mazzi/{indice}/prova")
def mazzo_per_prova(profile_id: str, indice: int, tieni: str | None = None) -> AdattamentoProva:
    """Anteprima: come entra il mazzo salvato nel Duello sperimentale (niente viene salvato)."""
    nome, ids, possedute = mazzo_salvato(profile_id, indice)
    return adatta_per_prova(nome, ids, possedute, tieni)
