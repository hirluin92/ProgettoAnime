"""Milestone 91, «base semplice»: il ruolo di ogni personaggio, preso dal suo anime. Dati puri.

Cinque ruoli, ognuno con una forma di numeri che si riconosce (vedi `basi2.semplice`):
attaccante (tanto Attacco, niente Difesa, poca Vita), tank (il «difensore»: Difesa e Vita, poco
Attacco), lottatore (l'«equilibrato»), veloce (si sposta e colpisce), supporto (il «sostegno»:
poco Attacco, la sua forza è la mossa).

Una forma («son-goku--super-saiyan») ha il ruolo del personaggio, se non è scritta qui.
"""

_PER_RUOLO: dict[str, str] = {
    "attaccante": """
        sasuke-uchiha itachi-uchiha might-guy
        roronoa-zoro portgas-d-ace dracule-mihawk sabo
        vegeta trunks tenshinhan yamcha broly beerus gotenks
        inosuke-hashibira tengen-uzui kyojuro-rengoku sanemi-shinazugawa
        kokushibo akaza
        genya-shinazugawa
        nobara-kugisaki ryomen-sukuna jogo hajime-kashimo mai-zenin
        katsuki-bakugo tomura-shigaraki denki-kaminari
        mikasa-ackerman sasha-blouse
        roy-mustang riza-hawkeye scar
        gon-freecss isaac-netero
        kenpachi-zaraki grimmjow-jaegerjaquez byakuya-kuchiki
        light-yagami mello teru-mikami
        denji power reze
        saitama tatsumaki genos
        natsu-dragneel zeref laxus-dreyar
        asta mereoleona-vermillion
        escanor
        arthur-boyle benimaru-shinmon takehisa-hinawa
        rain-ames dot-barrett
        sung-jinwoo choi-jong-in
        seishiro-nagi rin-itoshi shoei-barou ryusei-shidou
        ryunosuke-tanaka asahi-azumane wakatoshi-ushijima
    """,
    "tank": """
        gaara kisame-hoshigaki
        jinbe franky kaido
        majin-bu jiren
        gyomei-himejima muzan-kibutsuji
        panda hanami kinji-hakari
        eijiro-kirishima
        reiner-braun annie-leonhart
        alphonse-elric greed olivier-mira-armstrong
        ryuk rem soichiro-yagami
        zombieman puri-puri-prisoner boros
        gajeel-redfox
        noelle-silva
        ban diane
        akitaru-oubi
        mash-burnedead
        igris yu-jin-ho iron
        rensuke-kunigami gin-gagamaru
        yu-nishinoya kei-tsukishima tetsuro-kuroo daichi-sawamura
    """,
    "lottatore": """
        naruto-uzumaki kakashi-hatake jiraiya madara-uchiha orochimaru pain obito-uchiha
        neji-hyuga killer-bee
        monkey-d-luffy trafalgar-law shanks boa-hancock charlotte-katakuri marshall-d-teach
        barbabianca
        son-goku piccolo son-gohan freezer cell numero-18
        tanjiro-kamado giyu-tomioka obanai-iguro nezuko-kamado douma daki
        yuji-itadori satoru-gojo megumi-fushiguro kento-nanami yuta-okkotsu mahito aoi-todo
        izuku-midoriya shoto-todoroki all-might fumikage-tokoyami
        eren-yeager jean-kirstein
        edward-elric alex-louis-armstrong envy
        kurapika hisoka-morow meruem kite chrollo-lucilfer
        ichigo-kurosaki rukia-kuchiki sousuke-aizen toshiro-hitsugaya shunsui-kyoraku
        ulquiorra-cifer
        touta-matsuda naomi-misora
        aki-hayakawa pochita kishibe
        garou bang
        erza-scarlet gray-fullbuster juvia-lockser mirajane-strauss
        yami-sukehiro nacht-faust julius-novachrono
        meliodas zeldris gilthunder arthur-pendragon
        maki-oze joker
        lance-crown abel-walker innocent-zero
        baek-yoon-ho woo-jin-cheol
        yoichi-isagi
        tooru-oikawa hajime-iwaizumi
    """,
    "veloce": """
        zenitsu-agatsuma
        minato-namikaze rock-lee
        sanji brook
        goten
        shinobu-kocho muichiro-tokito mitsuri-kanroji kanao-tsuyuri
        maki-zenin toji-fushiguro
        tsuyu-asui
        levi-ackerman ymir
        ling-yao
        killua-zoldyck feitan-portor neferpitou
        yoruichi-shihouin
        kobeni-higashiyama beam
        sonic-supersonico
        jellal-fernandes
        yuno luck-voltia
        shinra-kusakabe
        cha-hae-in
        meguru-bachira hyoma-chigiri
        shoyo-hinata
    """,
    "supporto": """
        sakura-haruno hinata-hyuga shikamaru-nara tsunade
        nami tony-tony-chopper nico-robin usopp
        crilin whis bulma dende
        toge-inumaki kenjaku shoko-ieiri
        shota-aizawa ochako-uraraka momo-yaoyorozu
        armin-arlert hange-zoe erwin-smith historia-reiss
        winry-rockbell maes-hughes
        leorio-paradinight illumi-zoldyck
        kisuke-urahara orihime-inoue
        l-lawliet misa-amane near quillsh-wammy
        makima diavolo-dell-angelo himeno
        fubuki king
        lucy-heartfilia happy wendy-marvell
        zora-ideale vanessa-enoteca charmy-pappitson mimosa-vermillion
        finral-roulacase
        gowther merlin elizabeth-liones hawk
        tamaki-kotatsu iris princess-hibana
        finn-ames lemon-irvine
        lee-ju-hee sung-jin-ah go-gun-hee
        reo-mikage sae-itoshi jinpachi-ego
        tobio-kageyama kenma-kozume koshi-sugawara tadashi-yamaguchi
    """,
}

RUOLI: dict[str, str] = {i: ruolo for ruolo, ids in _PER_RUOLO.items() for i in ids.split()}

# i ruoli di prima che non sono fra i cinque, se una carta non è nella tabella
_VECCHI = {"capitano": "lottatore", "tattico": "supporto", "guaritore": "supporto"}
CINQUE = ("attaccante", "tank", "lottatore", "veloce", "supporto")


def ruolo_di(id: str, scritto: str = "lottatore") -> str:
    """Il ruolo «dall'anime» della carta: il suo, quello del personaggio di cui è una forma,
    oppure quello scritto sulla carta riportato ai cinque."""
    r = RUOLI.get(id) or RUOLI.get(id.split("--")[0]) or _VECCHI.get(scritto, scritto)
    return r if r in CINQUE else "lottatore"
