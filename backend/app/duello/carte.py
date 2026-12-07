"""Le carte del Duello. Funzioni pure.

Ogni carta ha una scheda del Duello propria (`data/duello.json`, milestone 56), separata dal voto
del personaggio: il voto resta per asta, album e rarità.

costo     = energia da 1 a 6
potenza   = forza in corsia
mossa     = effetto «Al rivelarsi» (la mossa speciale del personaggio, in versione semplice)
passiva   = effetto «Continuo» (la passiva del personaggio)
magnitudo = 1..3, cresce con il costo: scala l'intensità degli effetti

La vecchia formula dal voto (`scheda_da_voto`) serve solo a creare la prima versione delle schede
e alle carte senza scheda (personaggi nuovi non ancora schedati).
"""

from dataclasses import dataclass

from app.engine.models import Character

POTENZA_MIN, POTENZA_MAX = 1, 11
COSTO_PER_POTENZA = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5, 10: 5, 11: 6}


@dataclass(frozen=True)
class Carta:
    id: str
    nome: str
    anime: str
    arch: str
    potenza: int
    costo: int
    mossa: str  # modello dell'effetto «Al rivelarsi»
    passiva: str  # modello dell'effetto «Continuo»
    magnitudo: int
    base_id: str  # personaggio base (le forme condividono legami e rivalità)
    forma: str | None = None
    rating: int = 0


@dataclass(frozen=True)
class SchedaDuello:
    costo: int
    potenza: int
    mossa: str
    passiva: str


def potenza_da_voto(rating: int) -> int:
    return max(POTENZA_MIN, min(POTENZA_MAX, round((rating - 50) / 4.5)))


def scheda_da_voto(c: Character) -> SchedaDuello:
    """La scheda ricavata dal voto, come prima della milestone 56."""
    p = potenza_da_voto(c.rating)
    return SchedaDuello(COSTO_PER_POTENZA[p], p, c.mossa.effetto, c.passiva.effetto)


def magnitudo_da_costo(costo: int) -> int:
    return 1 + (costo - 1) // 2


def carta_da(c: Character, scheda: SchedaDuello | None = None) -> Carta:
    s = scheda or scheda_da_voto(c)
    return Carta(
        id=c.id,
        nome=c.nome,
        anime=c.anime,
        arch=c.arch,
        potenza=s.potenza,
        costo=s.costo,
        mossa=s.mossa,
        passiva=s.passiva,
        magnitudo=magnitudo_da_costo(s.costo),
        base_id=c.base_id or c.id,
        forma=c.forma,
        rating=c.rating,
    )


# ---------- testi in italiano (una riga per effetto) ----------
def _mezzi(m: int) -> int:
    return (m + 1) // 2


def descr_mossa(eff: str, m: int) -> str:
    return {
        "strike": f"Al rivelarsi: +{2 * m} a questa carta.",
        "pierce": f"Al rivelarsi: +{m} a questa carta; ignora le regole del luogo.",
        "heal": f"Al rivelarsi: +{m + 1} all'alleato più debole della corsia.",
        "stun": f"Al rivelarsi: −{m + 1} al nemico più forte della corsia.",
        "multi": "Al rivelarsi: −1 alle 3 carte nemiche più forti.",
        "aoe": f"Al rivelarsi: −{_mezzi(m)} a tutti i nemici della corsia.",
        "execute": f"Al rivelarsi: distrugge il nemico più debole della corsia se ha {2 * m + 1} "
        f"o meno, altrimenti gli toglie {m + 1}.",
        "haste": "Al rivelarsi: +1 energia al prossimo turno.",
        "revive": "Al rivelarsi: riprendi in mano la prima tua carta distrutta; se non ce "
        "ne sono, +1 energia al prossimo turno.",
        "snipe": f"Al rivelarsi: −{m + 1} alla carta nemica più forte in assoluto.",
        "healall": f"Al rivelarsi: +{_mezzi(m)} a tutte le tue altre carte.",
        "drain": f"Al rivelarsi: −{m} al nemico più forte della corsia, +{m} a questa carta.",
        "barrier": "Al rivelarsi: le tue carte in questa corsia non possono essere ridotte né distrutte.",
        "debuff": f"Al rivelarsi: −{_mezzi(m)} a tutte le carte nemiche.",
        "buff": f"Al rivelarsi: +{m} a tutte le tue altre carte nella corsia.",
        # Duello sperimentale (schede dedicate in prova.py)
        "capitano": "Capitano. Dal turno dopo l'ingresso scegli una forma: Gear 4 (dal turno 4, "
        "+2 energia) oppure annuncia Gear 5 (dal turno 5, +3 energia riservate).",
        "gear4": "Forma: potenza 8. Trasformandosi può balzare in una corsia adiacente con un "
        "posto libero.",
        "gear5": "Forma: potenza 7. Dopo il preavviso può scambiare di corsia due tue carte in "
        "corsie diverse (anche Luffy).",
        "evolve": "Dal turno dopo l'ingresso può trasformarsi sul campo: tocca «Forme».",
        "super_saiyan": "Forma: trasformandosi dà −2 al nemico più forte della corsia.",
        "ultra_istinto": "Forma annunciata il turno prima: schiva la prima riduzione.",
        "super_saiyan_blue": "Forma: +2 se nella corsia c'è un nemico più forte.",
        "eremita": "Forma: dopo due turni fermo si trasforma gratis e dà +1 energia al turno dopo.",
        "kurama": "Forma: trasformandosi dà +1 a ogni altro alleato della corsia.",
        "diretta": "Forma giocata dalla mano: entra già trasformata nella corsia scelta, senza "
        "salto, preavviso né scambio.",
        "trappola": "Al rivelarsi: trappola in una corsia vicina. Nel turno dopo la prima carta "
        "rivale giocata lì perde 2.",
        "portale": "Al rivelarsi: portale verso una corsia vicina con un tuo alleato. Nel turno "
        "dopo il primo alleato da 1-3 energia giocato qui ci passa, se c'è posto.",
        "temporale": "Al rivelarsi: temporale su una corsia. A fine turno dopo, se lì ci sono "
        "almeno 2 nemici, ognuno perde 1.",
        "deduzione": "Al rivelarsi: −1 a tutti i nemici della corsia. Da ora vedi se le "
        "tecniche nemiche sono vere o finte.",
        "quaderno": "Al rivelarsi: scrivi su una corsia. Nel turno dopo la carta più forte che "
        "il rivale gioca lì perde 3.",
        "ombra": "Al rivelarsi: il nemico più forte della corsia non può spostarsi né "
        "trasformarsi fino alla fine del turno dopo.",
        "regia": "Se a fine turno la sua corsia sta perdendo: +1 energia al prossimo turno.",
        "alzata": "Al rivelarsi: il primo altro tuo alleato giocato qui entro il turno dopo "
        "riceve +3.",
        "capsula": "Al rivelarsi: pesca una carta.",
        "scudo": "Al rivelarsi: scudo sulla corsia. Il primo effetto nemico contro un tuo "
        "alleato qui viene annullato.",
        "boogie": "Al rivelarsi: scambia di posto con la tua carta più forte di un'altra corsia.",
        "taglio": "Al rivelarsi: −3 al nemico più forte della corsia, ignora armatura, "
        "schivata e scudi.",
        "contromossa": "Al rivelarsi: annulla le forme annunciate e le tecniche nemiche in "
        "questa corsia.",
        "pozione": "Al rivelarsi: porzione in questa corsia. Il primo altro tuo alleato giocato "
        "qui entro il turno dopo riceve +2.",
    }.get(eff, "")


def descr_passiva(eff: str, m: int) -> str:
    return {
        "aura_atk": "Continuo: +1 a ogni altra tua carta nella corsia.",
        "crit": f"Continuo: +{m}; +{2 * m} se è la sola tua carta nella corsia.",
        "firststrike": "Continuo: +1; si rivela sempre per prima.",
        "armor": "Continuo: non può essere ridotta né distrutta.",
        "energy": "Quando entra in gioco: +1 energia al prossimo turno.",
        "rage": f"Continuo: +{m} se la tua corsia sta perdendo.",
        "laststand": f"Dal turno 5: +{m}. Se verrebbe distrutta, resta in gioco con potenza 1 "
        "(una volta).",
        "dodge": f"Continuo: +{m} finché ha la schivata pronta. Ignora il primo effetto nemico che "
        "la colpisce.",
        "regen": f"Fine turno: +1 (al massimo +{m} in tutto).",
        "lifesteal": "Fine turno: −1 al nemico più forte della corsia e +1 a questa carta.",
        "schivata": "Ignora il primo effetto nemico che la colpisce.",
        "straordinario": "Continuo: dal turno 5, +3 (lo straordinario).",
        "comando": "Continuo: +1 a ogni tua carta nelle corsie vicine.",
        "cura": "Fine turno: +1 all'alleato più debole della corsia.",
        "thorns": "Ogni nemico che entra nella sua corsia perde 1; chi la riduce perde 1.",
    }.get(eff, "")
