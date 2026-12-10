"""Le carte del Duello a basi 2 (proposta milestone 70). Solo dati e conti puri.

Ogni personaggio ha un ruolo (dall'anime), un costo, Attacco, Difesa, una passiva e un'attiva.
La Vita non si sceglie a mano: è quello che resta del budget del costo, così nessuna carta vale più
di quanto costa.

    valore = 2,8·Attacco + 3,3·Difesa + Vita + valore della passiva + valore dell'attiva
    budget(costo) = 7·costo + 2

Il valore delle abilità è nelle tabelle VALORE_PASSIVA e VALORE_ATTIVA (stime da misurare con
`scripts/misura_basi2.py`); l'attiva vale meno quanto più energia costa.
"""

from collections.abc import Callable

from app.duello.basi2 import NESSUNA, Abilita, Carta2, Forma2

PESO_ATT, PESO_DIF = 2.8, 3.3  # misurati: +1 Attacco vale 2,8 Vita, +1 Difesa 3,3


def budget(costo: int) -> int:
    return 7 * costo + 2


# Valori misurati il 2026-12-08: 10 carte ricevono l'abilità e perdono la Vita stimata, 120 partite
# contro lo stesso mazzo senza abilità (1 Vita su 10 carte ≈ 16 punti percentuali); poi corretti
# togliendo l'abilità a una carta per volta dentro i quattro mazzi veri.
VALORE_PASSIVA: dict[str, Callable[[int], float]] = {
    "-": lambda n: 0,
    "furia": lambda n: 1.0 * n,
    "solitario": lambda n: 0.9 * n,
    "orgoglio": lambda n: 1.6 * n,
    "crescita": lambda n: 1.75 * n,
    "assalto": lambda n: 1.0 * n,
    "maledetto": lambda n: 1.2 * n,
    "ego": lambda n: 3,
    "aura_att": lambda n: 3.2 * n,
    "aura_dif": lambda n: 2.1 * n,
    "intimorisce": lambda n: 4.5 * n,
    "rigenera": lambda n: 1.8 * n,
    "medico": lambda n: 2.5 * n,
    "guardiano": lambda n: 2.1 * n,
    "riparatore": lambda n: 2.0 * n,
    "spine": lambda n: 3.0 * n,
    "perfora": lambda n: 2.75,
    "vampiro": lambda n: 4.2,
    "resiste": lambda n: 3.6,
    "riflessi": lambda n: 1.0 * n,
    "energia": lambda n: 3.5,
    "pesca": lambda n: 2.1,
    "spazza": lambda n: 1.0 * n,
    "fuga": lambda n: 1.1,
    "demolitore": lambda n: 0.4 * n,
    "fulmineo": lambda n: 0.6,
}

# valore dell'effetto, prima di togliere l'energia che costa (stesse misure)
VALORE_ATTIVA: dict[str, Callable[[int], float]] = {
    "-": lambda n: 0,
    "colpo": lambda n: 1.8 * n,
    "cecchino": lambda n: 1.9 * n,
    "raffica": lambda n: 3.4 * n,
    "stordisci": lambda n: 5.5 + 1.8 * n,
    "assorbi": lambda n: 3.0 * n,
    "esegui": lambda n: 2.2 * n,
    "sacrificio": lambda n: 0.7 * n,
    "cura": lambda n: 1.0 * n,
    "cura_tutti": lambda n: 4.1 * n,
    "ripristina": lambda n: 7.0,
    "scudo": lambda n: 1.3 * n,
    "carica": lambda n: 1.3 * n,
    "provoca": lambda n: 2.1 + 1.5 * n,
    "calma": lambda n: 5.0,
    "contrattacco": lambda n: 5.0,
    "schiva": lambda n: 4.0,
    "balzo": lambda n: 3.5,
    "pesca": lambda n: 3.7,
    "energia": lambda n: 3.0 * n,
}
PREZZO_ENERGIA = 3.4  # ogni energia che l'attiva costa toglie questo al suo valore
PREZZO_VITA = 1.5  # ogni Vita che l'attiva fa perdere a chi la usa


def valore_passiva(p: Abilita) -> float:
    return VALORE_PASSIVA[p.tipo](p.n)


def valore_attiva(a: Abilita) -> float:
    if a.tipo == "-":
        return 0.0
    return max(0.3, VALORE_ATTIVA[a.tipo](a.n) - PREZZO_ENERGIA * a.costo - PREZZO_VITA * a.k)


def vita_da_budget(costo: int, att: int, dif: int, p: Abilita, a: Abilita) -> int:
    resto = budget(costo) - PESO_ATT * att - PESO_DIF * dif - valore_passiva(p) - valore_attiva(a)
    return max(1, round(resto))


P, A = Abilita, Abilita


def _p(tipo: str, n: int = 0, nome: str = "") -> Abilita:
    return Abilita(tipo, n, nome=nome)


def _a(tipo: str, n: int, costo: int, nome: str, k: int = 0) -> Abilita:
    return Abilita(tipo, n, costo, k, nome)


# id: (ruolo, costo, attacco, difesa, passiva, attiva)
Riga = tuple[str, int, int, int, Abilita, Abilita]
SCHEDE: dict[str, Riga] = {
    # ---------------------------------------------------------------- Ciurma (One Piece)
    "monkey-d-luffy": ("capitano", 5, 5, 1, _p("furia", 2, "Non si arrende"),
                       _a("raffica", 2, 2, "Gatling di gomma")),
    "roronoa-zoro": ("attaccante", 5, 6, 1, _p("solitario", 2, "Lupo solitario"),
                     _a("colpo", 5, 2, "Shishi Sonson")),
    "sanji": ("veloce", 4, 5, 0, _p("assalto", 2, "Diable Jambe"),
              _a("cura_tutti", 2, 2, "Pranzo di bordo")),
    "nami": ("supporto", 2, 2, 0, _p("energia", 0, "Navigatrice"),
             _a("raffica", 2, 2, "Zeus Breeze Tempo")),
    "usopp": ("supporto", 2, 2, 0, _p("fuga", 0, "Tattica della fuga"),
              _a("cecchino", 3, 1, "Kabuto")),
    "tony-tony-chopper": ("supporto", 3, 2, 1, _p("medico", 2, "Dottore di bordo"),
                          _a("carica", 3, 1, "Rumble Ball")),
    "nico-robin": ("supporto", 3, 2, 0, _p("pesca", 0, "Archeologa"),
                   _a("stordisci", 1, 2, "Clutch")),
    "franky": ("tank", 4, 3, 2, _p("riparatore", 2, "Carpentiere"),
               _a("colpo", 4, 2, "Radical Beam")),
    "brook": ("veloce", 3, 4, 0, _p("resiste", 0, "Già morto una volta"),
              _a("colpo", 3, 1, "Fendente gelido")),
    "jinbe": ("tank", 5, 3, 2, _p("aura_dif", 1, "Timoniere"),
              _a("provoca", 1, 1, "Karate degli uomini-pesce")),
    "portgas-d-ace": ("attaccante", 4, 5, 0, _p("spine", 1, "Corpo di fuoco"),
                      _a("colpo", 4, 2, "Pugno di fuoco")),
    "sabo": ("attaccante", 4, 5, 1, _p("perfora", 0, "Artiglio del drago"),
             _a("raffica", 2, 2, "Fiamma del drago")),
    "marshall-d-teach": ("lottatore", 5, 5, 1, _p("vampiro", 0, "Oscurità"),
                         _a("assorbi", 3, 2, "Kurouzu")),
    "charlotte-katakuri": ("lottatore", 5, 5, 2, _p("riflessi", 2, "Ambizione della percezione"),
                           _a("stordisci", 2, 2, "Mochi")),
    # ---------------------------------------------------------------- Shinobi (Naruto)
    "naruto-uzumaki": ("capitano", 5, 5, 1, _p("aura_att", 1, "Volontà del fuoco"),
                       _a("colpo", 5, 2, "Rasengan")),
    "sasuke-uchiha": ("attaccante", 5, 6, 1, _p("orgoglio", 2, "Vendicatore"),
                      _a("raffica", 3, 3, "Kirin")),
    "kakashi-hatake": ("tattico", 4, 4, 1, _p("intimorisce", 1, "Sharingan"),
                       _a("stordisci", 1, 2, "Cani ninja")),
    "sakura-haruno": ("supporto", 3, 3, 1, _p("demolitore", 2, "Pugno di Tsunade"),
                      _a("cura", 4, 1, "Ninjutsu medico")),
    "shikamaru-nara": ("tattico", 3, 2, 0, _p("pesca", 0, "Stratega"),
                       _a("stordisci", 1, 1, "Tecnica dell'ombra")),
    "hinata-hyuga": ("supporto", 2, 1, 0, _p("guardiano", 1, "Gentilezza"),
                     _a("scudo", 3, 1, "Protezione degli otto trigrammi")),
    "rock-lee": ("veloce", 4, 5, 1, _p("crescita", 2, "Porte interne"),
                 _a("colpo", 5, 1, "Loto primario", k=2)),
    "might-guy": ("lottatore", 5, 5, 1, _p("furia", 2, "Gioventù"),
                  _a("sacrificio", 10, 2, "Notte della falce")),
    "neji-hyuga": ("attaccante", 3, 3, 1, _p("perfora", 0, "Byakugan"),
                   _a("raffica", 1, 1, "Rotazione celeste")),
    "gaara": ("tank", 4, 3, 2, _p("riflessi", 2, "Difesa assoluta"),
              _a("stordisci", 2, 2, "Bara di sabbia")),
    "jiraiya": ("supporto", 4, 4, 1, _p("energia", 0, "Eremita dei rospi"),
                _a("raffica", 2, 2, "Fiamme del rospo")),
    "tsunade": ("guaritore", 4, 3, 1, _p("rigenera", 2, "Creazione e rinascita"),
                _a("cura_tutti", 2, 2, "Katsuyu")),
    "itachi-uchiha": ("tattico", 5, 5, 1, _p("intimorisce", 1, "Genjutsu"),
                      _a("stordisci", 3, 2, "Tsukuyomi")),
    "minato-namikaze": ("veloce", 5, 6, 1, _p("fulmineo", 0, "Lampo giallo"),
                        _a("balzo", 0, 1, "Dio del tuono volante")),
    # ---------------------------------------------------------------- Saiyan (Dragon Ball)
    "son-goku": ("lottatore", 6, 7, 2, _p("furia", 2, "Sangue saiyan"),
                 _a("colpo", 6, 3, "Kamehameha")),
    "vegeta": ("attaccante", 5, 6, 1, _p("orgoglio", 2, "Principe dei Saiyan"),
               _a("colpo", 5, 2, "Galick Gun")),
    "piccolo": ("tattico", 4, 4, 1, _p("rigenera", 2, "Rigenerazione namecciana"),
                _a("colpo", 5, 2, "Makankosappo")),
    "son-gohan": ("lottatore", 5, 5, 1, _p("furia", 3, "Potenziale nascosto"),
                  _a("colpo", 5, 2, "Masenko")),
    "crilin": ("supporto", 3, 2, 1, _p("aura_dif", 1, "Amico fidato"),
               _a("colpo", 4, 1, "Kienzan")),
    "trunks": ("attaccante", 4, 5, 1, _p("pesca", 0, "Dal futuro"),
               _a("colpo", 4, 1, "Burning Attack")),
    "tenshinhan": ("attaccante", 3, 3, 1, _p("perfora", 0, "Terzo occhio"),
                   _a("colpo", 5, 1, "Kikoho", k=2)),
    "yamcha": ("attaccante", 2, 3, 0, _p("solitario", 1, "Zanna del lupo"),
               _a("cecchino", 2, 1, "Sokidan")),
    "goten": ("veloce", 3, 4, 0, _p("assalto", 2, "Piccolo Saiyan"),
              _a("colpo", 3, 1, "Kamehameha")),
    "bulma": ("supporto", 1, 1, 0, _p("energia", 0, "Capsule Corp"),
              _a("pesca", 0, 1, "Radar del drago")),
    "dende": ("guaritore", 2, 1, 0, _p("guardiano", 1, "Guardiano della Terra"),
              _a("cura", 5, 1, "Cura namecciana")),
    "numero-18": ("attaccante", 4, 5, 1, _p("rigenera", 1, "Energia infinita"),
                  _a("raffica", 2, 2, "Raffica di energia")),
    "majin-bu": ("lottatore", 5, 5, 0, _p("rigenera", 3, "Corpo di gomma"),
                 _a("esegui", 5, 3, "Diventa caramella")),
    "whis": ("supporto", 5, 4, 3, _p("aura_dif", 1, "Maestro degli dei"),
             _a("ripristina", 0, 2, "Riavvolgere il tempo")),
    # ---------------------------------------------------------------- Cacciatori (Demon Slayer)
    "tanjiro-kamado": ("capitano", 3, 3, 1, _p("perfora", 0, "Olfatto"),
                       _a("colpo", 3, 1, "Danza del dio del fuoco")),
    "gyomei-himejima": ("lottatore", 5, 5, 3, _p("spazza", 1, "Ascia e mazza"),
                        _a("raffica", 3, 2, "Respirazione della pietra")),
    "obanai-iguro": ("veloce", 4, 5, 0, _p("perfora", 0, "Lama sinuosa"),
                     _a("colpo", 4, 1, "Serpente attorcigliato")),
    "nezuko-kamado": ("lottatore", 3, 3, 1, _p("rigenera", 1, "Demone"),
                      _a("raffica", 2, 2, "Sangue esplosivo")),
    "tengen-uzui": ("attaccante", 4, 5, 1, _p("demolitore", 2, "Spettacolare"),
                    _a("colpo", 4, 1, "Esplosivi")),
    "genya-shinazugawa": ("attaccante", 2, 2, 0, _p("vampiro", 0, "Mangia demoni"),
                          _a("colpo", 3, 1, "Fucile")),
    "muichiro-tokito": ("veloce", 4, 5, 0, _p("riflessi", 2, "Nebbia"),
                        _a("colpo", 4, 1, "Nuvole fluttuanti")),
    "giyu-tomioka": ("attaccante", 4, 5, 2, _p("solitario", 2, "Pilastro solitario"),
                     _a("calma", 0, 1, "Calma piatta")),
    "kyojuro-rengoku": ("attaccante", 4, 5, 1, _p("resiste", 0, "Cuore ardente"),
                        _a("colpo", 6, 3, "Purgatorio")),
    "mitsuri-kanroji": ("veloce", 4, 4, 1, _p("spazza", 1, "Lama flessibile"),
                        _a("raffica", 2, 2, "Danza dell'amore")),
    "zenitsu-agatsuma": ("veloce", 3, 4, 0, _p("assalto", 2, "Colpisce nel sonno"),
                         _a("colpo", 4, 1, "Primo fulmine")),
    "sanemi-shinazugawa": ("lottatore", 4, 5, 1, _p("intimorisce", 1, "Sangue raro"),
                           _a("raffica", 2, 2, "Respirazione del vento")),
    "kokushibo": ("lottatore", 6, 7, 2, _p("spazza", 2, "Lame della luna"),
                  _a("raffica", 3, 2, "Luna crescente")),
    "inosuke-hashibira": ("veloce", 3, 4, 0, _p("furia", 2, "Testardo"),
                          _a("colpo", 3, 1, "Zanne della bestia")),
    # ---------------------------------------------------------------- fuori dai mazzi (per dopo)
    "akaza": ("lottatore", 5, 6, 1, _p("rigenera", 2, "Rigenerazione"),
              _a("contrattacco", 0, 1, "Ago della bussola")),
}  # fmt: skip

# forme: id della base -> [(id forma, nome, supplemento, attesa, attacco, difesa, passiva, attiva)]
RigaForma = tuple[str, str, int, int, int, int, Abilita, Abilita]
FORME2: dict[str, list[RigaForma]] = {
    "monkey-d-luffy": [
        ("monkey-d-luffy--gear-4", "Gear 4", 2, 1, 8, 2, _p("riflessi", 2, "Gomma pompata"),
         _a("colpo", 7, 2, "Kong Gun")),
        ("monkey-d-luffy--gear-5", "Gear 5", 3, 2, 8, 1,
         _p("intimorisce", 1, "Risata della libertà"),
         _a("raffica", 4, 3, "Bajrang Gun")),
    ],
    "roronoa-zoro": [
        ("roronoa-zoro--asura", "Asura", 2, 1, 8, 1, _p("spazza", 2, "Nove spade"),
         _a("colpo", 6, 2, "Ichibugin")),
        ("roronoa-zoro--re-degli-inferi", "Re degli Inferi", 3, 2, 9, 1,
         _p("perfora", 0, "Ambizione del re"), _a("colpo", 8, 3, "Re degli Inferi: Shishi Sonson")),
    ],
    "naruto-uzumaki": [
        ("naruto-uzumaki--eremita", "Modalità Eremita", 1, 2, 7, 1,
         _p("rigenera", 2, "Energia naturale"), _a("raffica", 3, 2, "Rasen-shuriken")),
        ("naruto-uzumaki--modalita-kurama", "Modalità Kurama", 3, 1, 7, 2,
         _p("aura_att", 2, "Chakra condiviso"), _a("colpo", 7, 2, "Bijudama")),
    ],
    "sasuke-uchiha": [
        ("sasuke-uchiha--segno-maledetto", "Segno maledetto", 1, 1, 8, 0,
         _p("maledetto", 2, "Segno maledetto"), _a("raffica", 2, 1, "Chidori Nagashi")),
        ("sasuke-uchiha--rinnegan", "Rinnegan", 3, 2, 8, 2, _p("perfora", 0, "Rinnegan"),
         _a("colpo", 7, 2, "Amaterasu")),
    ],
    "son-goku": [
        ("son-goku--super-saiyan", "Super Saiyan", 2, 1, 8, 2, _p("furia", 3, "Rabbia del Saiyan"),
         _a("colpo", 7, 3, "Kamehameha")),
        ("son-goku--ultra-istinto", "Ultra Istinto", 3, 2, 9, 2, _p("riflessi", 4, "Istinto"),
         _a("colpo", 8, 3, "Kamehameha divina")),
    ],
    "vegeta": [
        ("vegeta--super-saiyan-blue", "Super Saiyan Blue", 2, 1, 8, 2,
         _p("orgoglio", 2, "Orgoglio del principe"), _a("colpo", 7, 3, "Final Flash")),
        ("vegeta--ultra-ego", "Ultra Ego", 3, 2, 8, 1, _p("ego", 0, "Ultra Ego"),
         _a("esegui", 8, 3, "Hakai")),
    ],
    "tanjiro-kamado": [
        ("tanjiro-kamado--segno", "Segno del cacciatore", 2, 1, 5, 1,
         _p("resiste", 0, "Volontà del Segno"), _a("colpo", 5, 1, "Hinokami Kagura")),
    ],
    "zenitsu-agatsuma": [
        ("zenitsu-agatsuma--dio-del-tuono", "Dio del tuono", 2, 1, 6, 0,
         _p("perfora", 0, "Velocità del fulmine"), _a("colpo", 7, 2, "Honoikazuchi no Kami")),
    ],
}  # fmt: skip


# Ritocchi della Vita misurati nei mazzi veri (milestone 70): quanto la carta rende più o meno del
# suo budget, per come la usano i mazzi. Si aggiungono alla Vita del budget. Milestone 82 (chi cade
# non colpisce): +1 a Giyu, Tanjiro, Zenitsu e Muichiro, perché i Cacciatori scendevano al 46%.
# Milestone 83 (energia che si accumula): la Ciurma scendeva al 45% → Nami da -1 a 0, +1 a Usopp,
# Nico Robin, Chopper e Sabo, +2 a Jinbe; Shinobi al 47% → Gaara da -1 a 0, +1 a Shikamaru.
RITOCCHI: dict[str, int] = {
    "charlotte-katakuri": -1,
    "genya-shinazugawa": 1,
    "giyu-tomioka": 3,
    "gyomei-himejima": 2,
    "inosuke-hashibira": 1,
    "itachi-uchiha": 1,
    "jinbe": 2,
    "kokushibo": 3,
    "kyojuro-rengoku": 2,
    "majin-bu": -2,
    "might-guy": 1,
    "minato-namikaze": 1,
    "mitsuri-kanroji": 1,
    "muichiro-tokito": 1,
    "naruto-uzumaki": 1,
    "nezuko-kamado": 1,
    "nico-robin": 1,
    "numero-18": -1,
    "obanai-iguro": 2,
    "piccolo": -1,
    "portgas-d-ace": -2,
    "sabo": 1,
    "sanemi-shinazugawa": 2,
    "sasuke-uchiha": 1,
    "shikamaru-nara": 1,
    "son-gohan": -1,
    "son-goku": -2,
    "tanjiro-kamado": 2,
    "tengen-uzui": 2,
    "tony-tony-chopper": 1,
    "usopp": 1,
    "vegeta": -2,
    "whis": -2,
    "zenitsu-agatsuma": 2,
}


def carta2(id: str, nome: str) -> Carta2:
    ruolo, costo, att, dif, p, a = SCHEDE[id]
    pv = max(1, vita_da_budget(costo, att, dif, p, a) + RITOCCHI.get(id, 0))
    return Carta2(id, nome, ruolo, costo, att, dif, pv, p, a)


def forme2(base: Carta2) -> list[Forma2]:
    out = []
    for fid, nome, sup, attesa, att, dif, p, a in FORME2.get(base.id, []):
        costo = base.costo + sup
        pv = vita_da_budget(costo, att, dif, p, a)
        c = Carta2(fid, base.nome, base.ruolo, costo, att, dif, pv, p, a, forma=nome)
        out.append(Forma2(c, sup, attesa))
    return out


def valore(c: Carta2) -> float:
    """Il valore della carta secondo il budget (senza il ritocco misurato)."""
    numeri = PESO_ATT * c.att + PESO_DIF * c.dif + c.pv - RITOCCHI.get(c.id, 0) * (c.forma is None)
    return numeri + valore_passiva(c.passiva) + valore_attiva(c.attiva)


# Per i personaggi senza scheda (mazzi personali dall'album): ruolo e abilità ricavati dalla
# vecchia scheda del Duello, numeri dal budget del costo.
_ATTIVA_DA_MOSSA: dict[str, Abilita] = {
    "strike": _a("carica", 3, 1, "Colpo potente"),
    "pierce": _a("colpo", 3, 1, "Colpo perforante"),
    "heal": _a("cura", 4, 1, "Cura"),
    "stun": _a("stordisci", 1, 2, "Stordimento"),
    "multi": _a("cecchino", 2, 1, "Raffica"),
    "aoe": _a("raffica", 2, 2, "Onda d'urto"),
    "execute": _a("esegui", 4, 2, "Colpo di grazia"),
    "haste": _a("energia", 1, 1, "Slancio"),
    "revive": _a("pesca", 0, 1, "Rinforzi"),
    "snipe": _a("cecchino", 3, 1, "Tiro di precisione"),
    "healall": _a("cura_tutti", 1, 1, "Cura di gruppo"),
    "drain": _a("assorbi", 2, 1, "Assorbimento"),
    "barrier": _a("scudo", 3, 1, "Barriera"),
    "debuff": _a("raffica", 1, 1, "Maledizione"),
    "buff": _a("cura_tutti", 2, 2, "Incoraggiamento"),
}
_PASSIVA_DA_VECCHIA: dict[str, Abilita] = {
    "aura_atk": _p("aura_att", 1, "Guida"),
    "crit": _p("solitario", 2, "Colpo critico"),
    "firststrike": _p("assalto", 2, "Primo colpo"),
    "energy": _p("energia", 0, "Energia"),
    "rage": _p("furia", 2, "Furia"),
    "laststand": _p("resiste", 0, "Ultima resistenza"),
    "dodge": _p("riflessi", 2, "Riflessi"),
    "regen": _p("rigenera", 1, "Rigenerazione"),
    "lifesteal": _p("vampiro", 0, "Vampiro"),
    "thorns": _p("spine", 1, "Spine"),
}


# Correzioni di Vita per le carte fuori dai mazzi pronti (milestone 81, 2026-12-09): misurate con
# ~24.000 partite simulate (1.500 mazzi casuali da 14 contro i 4 mazzi pronti, CPU «pensata»).
# Il valore di ogni carta è confrontato con la media delle carte ritoccate dello stesso costo;
# si corregge il 75% dello scarto (1 Vita ≈ 1,6 punti percentuali), solo oltre il 2%, al massimo
# ±4. Script: scripts/bilancia_carte_basi.py.
CORREZIONI_VITA: dict[str, int] = {
    "abel-walker": -2,  # Abel Walker
    "daki": -2,  # Daki
    "edward-elric": -2,  # Edward Elric
    "gray-fullbuster": -2,  # Gray Fullbuster
    "kenma-kozume": -2,  # Kenma Kozume
    "kobeni-higashiyama": -2,  # Kobeni Higashiyama
    "koshi-sugawara": -2,  # Koshi Sugawara
    "pain": -2,  # Pain
    "puri-puri-prisoner": -2,  # Puri-Puri Prisoner
    "sasha-blouse": -2,  # Sasha Blouse
    "shoei-barou": -2,  # Shoei Barou
    "alex-louis-armstrong": -1,  # Alex Louis Armstrong
    "armin-arlert": -1,  # Armin Arlert
    "arthur-pendragon": -1,  # Arthur Pendragon
    "baek-yoon-ho": -1,  # Baek Yoon-Ho
    "beam": -1,  # Beam
    "byakuya-kuchiki": -1,  # Byakuya Kuchiki
    "cell": -1,  # Cell
    "charmy-pappitson": -1,  # Charmy Pappitson
    "denji": -1,  # Denji
    "fubuki": -1,  # Fubuki
    "hajime-iwaizumi": -1,  # Hajime Iwaizumi
    "illumi-zoldyck": -1,  # Illumi Zoldyck
    "iron": -1,  # Iron
    "kei-tsukishima": -1,  # Kei Tsukishima
    "lucy-heartfilia": -1,  # Lucy Heartfilia
    "makima": -1,  # Makima
    "mello": -1,  # Mello
    "obito-uchiha": -1,  # Obito Uchiha
    "princess-hibana": -1,  # Princess Hibana
    "quillsh-wammy": -1,  # Quillsh Wammy
    "ryusei-shidou": -1,  # Ryusei Shidou
    "seishiro-nagi": -1,  # Seishiro Nagi
    "shoyo-hinata": -1,  # Shoyo Hinata
    "tamaki-kotatsu": -1,  # Tamaki Kotatsu
    "tatsumaki": -1,  # Tatsumaki
    "trafalgar-law": -1,  # Trafalgar Law
    "yami-sukehiro": -1,  # Yami Sukehiro
    "yu-nishinoya": -1,  # Yu Nishinoya
    "aki-hayakawa": +1,  # Aki Hayakawa
    "all-might": +1,  # All Might
    "alphonse-elric": +1,  # Alphonse Elric
    "asahi-azumane": +1,  # Asahi Azumane
    "barbabianca": +1,  # Barbabianca
    "diane": +1,  # Diane
    "elizabeth-liones": +1,  # Elizabeth Liones
    "madara-uchiha": +1,  # Madara Uchiha
    "mahito": +1,  # Mahito
    "meruem": +1,  # Meruem
    "orochimaru": +1,  # Orochimaru
    "shinra-kusakabe": +1,  # Shinra Kusakabe
    "shoko-ieiri": +1,  # Shoko Ieiri
    "sonic-supersonico": +1,  # Sonic Supersonico
    "sung-jinwoo": +1,  # Sung Jinwoo
    "teru-mikami": +1,  # Teru Mikami
    "wendy-marvell": +1,  # Wendy Marvell
    "yoichi-isagi": +1,  # Yoichi Isagi
    "zombieman": +1,  # Zombieman
    "annie-leonhart": +2,  # Annie Leonhart
    "beerus": +2,  # Beerus
    "daichi-sawamura": +2,  # Daichi Sawamura
    "douma": +2,  # Douma
    "freezer": +2,  # Freezer
    "garou": +2,  # Garou
    "greed": +2,  # Greed
    "hajime-kashimo": +2,  # Hajime Kashimo
    "ichigo-kurosaki": +2,  # Ichigo Kurosaki
    "innocent-zero": +2,  # Innocent Zero
    "iris": +2,  # Iris
    "kento-nanami": +2,  # Kento Nanami
    "king": +2,  # King
    "kinji-hakari": +2,  # Kinji Hakari
    "mash-burnedead": +2,  # Mash Burnedead
    "misa-amane": +2,  # Misa Amane
    "noelle-silva": +2,  # Noelle Silva
    "ochako-uraraka": +2,  # Ochako Uraraka
    "power": +2,  # Power
    "rensuke-kunigami": +2,  # Rensuke Kunigami
    "ryomen-sukuna": +2,  # Ryomen Sukuna
    "wakatoshi-ushijima": +2,  # Wakatoshi Ushijima
    "ymir": +2,  # Ymir
    "zeldris": +2,  # Zeldris
    "zeref": +2,  # Zeref
    "asta": +3,  # Asta
    "diavolo-dell-angelo": +3,  # Diavolo dell'Angelo
    "envy": +3,  # Envy
    "igris": +3,  # Igris
    "kisame-hoshigaki": +3,  # Kisame Hoshigaki
    "tomura-shigaraki": +4,  # Tomura Shigaraki
}


def carta2_da_catalogo(id: str, nome: str, costo: int, mossa: str, passiva: str) -> Carta2:
    """La carta del Duello a basi 2: la scheda se c'è, altrimenti ricavata dalla vecchia."""
    if id in SCHEDE:
        return carta2(id, nome)
    costo = max(1, min(6, costo))
    p = _PASSIVA_DA_VECCHIA.get(passiva, NESSUNA)
    a = _ATTIVA_DA_MOSSA.get(mossa, NESSUNA)
    att = min(costo, 7)
    dif = (1 if costo >= 4 else 0) + (1 if passiva == "armor" else 0)
    ruolo = "tank" if passiva == "armor" else "lottatore"
    pv = max(1, vita_da_budget(costo, att, dif, p, a) + CORREZIONI_VITA.get(id, 0))
    return Carta2(id, nome, ruolo, costo, att, dif, pv, p, a)
