# Censimento del catalogo: dati

Generato da `scripts/censimento_catalogo.py`: 1000 partite simulate per misura, CPU euristica, regole di base del Duello, mazzi di prova da 8 carte (sei «fanti» senza effetti, un attaccante da 3 con «strike» e le carte in esame). Ogni seme si gioca due volte a lati invertiti, così due versioni uguali danno esattamente 50; con 1000 partite lo scarto casuale è di circa ±3 punti. Lettura e proposte in `CENSIMENTO_CATALOGO.md`.

## 1. Numeri

- Personaggi base: 285; forme: 40; carte in tutto: 325.
- Famiglie con forme: 36; personaggi base senza varianti: 249.
- Carte base per costo: 1⚡ 3, 2⚡ 27, 3⚡ 54, 4⚡ 102, 5⚡ 98, 6⚡ 1.

## 2. Valore di ogni effetto allo stesso costo

Punti % del mazzo con la carta con l'effetto contro lo stesso mazzo con la carta senza effetti (50 = l'effetto non cambia nulla). Due fasce: costo 2 (potenza 4, magnitudo 1) e costo 4 (potenza 8, magnitudo 2).

| Effetto | Tipo | Carte che lo usano | Costo 2 | Costo 4 |
| --- | --- | --- | --- | --- |
| strike | mossa | 70 | 66 | 64 |
| aoe | mossa | 43 | 58 | 57 |
| pierce | mossa | 40 | 54 | 54 |
| multi | mossa | 35 | 65 | 63 |
| stun | mossa | 23 | 61 | 59 |
| snipe | mossa | 19 | 63 | 62 |
| execute | mossa | 17 | 53 | 58 |
| barrier | mossa | 13 | 55 | 52 |
| buff | mossa | 13 | 58 | 58 |
| heal | mossa | 12 | 65 | 62 |
| drain | mossa | 12 | 60 | 61 |
| debuff | mossa | 11 | 68 | 67 |
| haste | mossa | 10 | 53 | 56 |
| healall | mossa | 5 | 70 | 65 |
| revive | mossa | 2 | 50 | 50 |
| dodge | passiva | 55 | 50 | 50 |
| armor | passiva | 48 | 53 | 51 |
| rage | passiva | 48 | 54 | 62 |
| regen | passiva | 38 | 58 | 57 |
| firststrike | passiva | 34 | 56 | 59 |
| crit | passiva | 33 | 50 | 51 |
| aura_atk | passiva | 26 | 66 | 63 |
| laststand | passiva | 17 | 50 | 50 |
| energy | passiva | 13 | 53 | 56 |
| lifesteal | passiva | 12 | 73 | 60 |
| thorns | passiva | 1 | 50 | 50 |

## 3. Doppioni effettivi

Carte con archetipo, costo, potenza, mossa e passiva identici: in partita sono la stessa carta con un altro nome (contano solo legami, rivalità e tratti). Le forme sono tra parentesi quadre: una forma uguale alla sua base non cambia nulla nel Duello di base (nel Duello sperimentale le forme hanno schede proprie).

Gruppi: 42, carte coinvolte: 113.

| Archetipo | Costo | Potenza | Mossa | Passiva | Carte |
| --- | --- | --- | --- | --- | --- |
| BRU | 5 | 10 | strike | rage | Escanor (seven-deadly-sins), Gon Freecss (hunter-x-hunter), Ichigo Kurosaki (bleach), Izuku Midoriya [Full Cowl 100%] (my-hero-academia), Meliodas (seven-deadly-sins), Meliodas [Modalità Assalto] (seven-deadly-sins), Natsu Dragneel (fairy-tail), Natsu Dragneel [Dragon Force] (fairy-tail), Son Gohan [Bestia] (dragon-ball), Son Goku [Super Saiyan] (dragon-ball) |
| TAN | 4 | 8 | stun | armor | Aoi Todo (jujutsu-kaisen), Diane (seven-deadly-sins), Gaara (naruto), Jinbe (one-piece), Tetsuro Kuroo (haikyuu) |
| BRU | 4 | 7 | strike | rage | Alex Louis Armstrong (fullmetal-alchemist), Baek Yoon-Ho (solo-leveling), Rock Lee (naruto), Ryusei Shidou (blue-lock) |
| BRU | 4 | 8 | strike | rage | Grimmjow Jaegerjaquez (bleach), Mereoleona Vermillion (black-clover), Sanemi Shinazugawa (demon-slayer), Shoei Barou (blue-lock) |
| BRU | 5 | 10 | pierce | rage | Asta [Forma Demone] (black-clover), Ichigo Kurosaki [Hollow] (bleach), Vegeta (dragon-ball), Vegeta [Super Saiyan Blue] (dragon-ball) |
| MAG | 5 | 10 | aoe | armor | Freezer (dragon-ball), Freezer [Golden Freezer] (dragon-ball), Madara Uchiha (naruto), Shoto Todoroki (my-hero-academia) |
| TAN | 4 | 8 | strike | armor | Eijiro Kirishima (my-hero-academia), Greed (fullmetal-alchemist), Killer Bee (naruto), Reiner Braun (attack-on-titan) |
| ASS | 4 | 8 | pierce | firststrike | Cha Hae-In (solo-leveling), Kakashi Hatake (naruto), Sonic Supersonico (one-punch-man) |
| ASS | 5 | 9 | pierce | crit | Sasuke Uchiha (naruto), Yoichi Isagi (blue-lock), Zeldris (seven-deadly-sins) |
| BRU | 4 | 8 | strike | crit | Kento Nanami (jujutsu-kaisen), Tanjiro Kamado (demon-slayer), Trunks (dragon-ball) |
| BRU | 5 | 9 | strike | rage | Kenpachi Zaraki (bleach), Wakatoshi Ushijima (haikyuu), Yami Sukehiro (black-clover) |
| MAG | 4 | 8 | multi | firststrike | Gotenks (dragon-ball), Hajime Kashimo (jujutsu-kaisen), Neferpitou (hunter-x-hunter) |
| MAG | 5 | 10 | aoe | dodge | Merlin (seven-deadly-sins), Satoru Gojo (jujutsu-kaisen), Tatsumaki (one-punch-man) |
| SUP | 5 | 9 | buff | aura_atk | Erwin Smith (attack-on-titan), Kenjaku (jujutsu-kaisen), Tobio Kageyama (haikyuu) |
| TIR | 3 | 6 | snipe | crit | Maki Oze (fire-force), Nobara Kugisaki (jujutsu-kaisen), Tenshinhan (dragon-ball) |
| ASS | 4 | 7 | pierce | dodge | Obanai Iguro (demon-slayer), Tsuyu Asui (my-hero-academia) |
| ASS | 4 | 8 | execute | armor | Annie Leonhart (attack-on-titan), Igris (solo-leveling) |
| ASS | 4 | 8 | haste | firststrike | Hyoma Chigiri (blue-lock), Muichiro Tokito (demon-slayer) |
| ASS | 5 | 9 | pierce | dodge | Charlotte Katakuri (one-piece), Seishiro Nagi (blue-lock) |
| ASS | 5 | 10 | haste | firststrike | Killua Zoldyck (hunter-x-hunter), Minato Namikaze (naruto) |
| ASS | 5 | 10 | pierce | crit | Dracule Mihawk (one-piece), Mikasa Ackerman (attack-on-titan) |
| BRU | 4 | 7 | strike | laststand | All Might [Forma Magra] (my-hero-academia), Yuji Itadori (jujutsu-kaisen) |
| BRU | 4 | 8 | execute | firststrike | Scar (fullmetal-alchemist), Trunks [Super Saiyan] (dragon-ball) |
| BRU | 5 | 10 | multi | armor | Erza Scarlet (fairy-tail), Erza Scarlet [Armatura Purgatorio] (fairy-tail) |
| BRU | 5 | 10 | multi | crit | Kokushibo (demon-slayer), Roronoa Zoro [Re degli Inferi] (one-piece) |
| BRU | 5 | 10 | multi | rage | Garou (one-punch-man), Monkey D. Luffy (one-piece) |
| BRU | 5 | 10 | multi | regen | Denji (chainsaw-man), Denji [Chainsaw Man] (chainsaw-man) |
| BRU | 5 | 10 | strike | aura_atk | All Might (my-hero-academia), Izuku Midoriya (my-hero-academia) |
| EVO | 4 | 8 | multi | energy | Jiraiya (naruto), Lucy Heartfilia (fairy-tail) |
| GUA | 2 | 4 | heal | regen | Charmy Pappitson (black-clover), Lee Ju-Hee (solo-leveling) |
| GUA | 3 | 5 | heal | regen | Historia Reiss (attack-on-titan), Tony Tony Chopper (one-piece) |
| GUA | 3 | 6 | heal | regen | Elizabeth Liones (seven-deadly-sins), Leorio Paradinight (hunter-x-hunter) |
| GUA | 3 | 6 | healall | regen | Orihime Inoue (bleach), Wendy Marvell (fairy-tail) |
| MAG | 2 | 4 | aoe | dodge | Abel Walker (mashle), Nami (one-piece) |
| MAG | 4 | 8 | aoe | rage | Jogo (jujutsu-kaisen), Yuji Itadori [Ricettacolo] (jujutsu-kaisen) |
| MAG | 5 | 9 | drain | lifesteal | Hisoka Morow (hunter-x-hunter), Marshall D. Teach (one-piece) |
| SUP | 2 | 4 | haste | dodge | Finral Roulacase (black-clover), Happy (fairy-tail) |
| SUP | 3 | 6 | buff | aura_atk | Go Gun-Hee (solo-leveling), Koshi Sugawara (haikyuu) |
| SUP | 4 | 8 | debuff | energy | Gowther (seven-deadly-sins), Kenma Kozume (haikyuu) |
| TAN | 3 | 6 | barrier | armor | Akitaru Oubi (fire-force), Rem (death-note) |
| TAN | 4 | 8 | barrier | armor | Alphonse Elric (fullmetal-alchemist), Kei Tsukishima (haikyuu) |
| TIR | 2 | 4 | snipe | crit | Tadashi Yamaguchi (haikyuu), Usopp (one-piece) |

## 4. Voto narrativo, costo e potenza

Oggi potenza e costo derivano solo dal voto (`carte.py`: potenza = (voto − 50) / 4,5, costo dalla tabella). Il voto narrativo decide quindi anche la forza in partita.

| Anime | Carte | Voto medio | Costo medio | Costo 5-6 | Archetipi più frequenti |
| --- | --- | --- | --- | --- | --- |
| bleach | 12 | 89.0 | 4.5 | 7 | MAG 4, BRU 3 |
| hunter-x-hunter | 12 | 88.4 | 4.4 | 7 | ASS 4, MAG 3 |
| naruto | 20 | 86.9 | 4.3 | 7 | ASS 5, BRU 3 |
| my-hero-academia | 12 | 86.4 | 4.2 | 5 | MAG 3, BRU 2 |
| chainsaw-man | 11 | 85.5 | 4.1 | 5 | BRU 3, SUP 3 |
| one-punch-man | 11 | 85.5 | 4.2 | 6 | MAG 5, BRU 4 |
| attack-on-titan | 12 | 85.4 | 4.0 | 4 | ASS 4, EVO 3 |
| one-piece | 20 | 84.9 | 4.0 | 8 | ASS 4, MAG 4 |
| dragon-ball | 20 | 84.6 | 4.0 | 10 | BRU 6, MAG 4 |
| seven-deadly-sins | 11 | 84.1 | 4.0 | 5 | BRU 3, SUP 2 |
| blue-lock | 12 | 84.0 | 4.1 | 5 | ASS 4, BRU 3 |
| fairy-tail | 12 | 83.8 | 4.0 | 4 | MAG 6, BRU 2 |
| demon-slayer | 20 | 83.4 | 4.0 | 4 | BRU 7, ASS 5 |
| fullmetal-alchemist | 12 | 83.2 | 3.9 | 2 | BRU 3, TAN 3 |
| jujutsu-kaisen | 20 | 83.0 | 3.9 | 5 | MAG 4, TAN 4 |
| haikyuu | 14 | 82.8 | 3.9 | 4 | TAN 4, BRU 4 |
| fire-force | 10 | 81.3 | 3.7 | 2 | BRU 2, TIR 2 |
| black-clover | 13 | 80.2 | 3.6 | 4 | MAG 5, BRU 3 |
| death-note | 12 | 77.1 | 3.2 | 2 | SUP 4, TIR 4 |
| mashle | 8 | 76.5 | 3.2 | 2 | MAG 4, BRU 1 |
| solo-leveling | 11 | 75.7 | 3.0 | 1 | ASS 4, SUP 2 |

## 5. Amicizie (legami): metterli insieme conviene?

Tre giocatori con lo stesso mazzo (sei fanti più la coppia) contro la CPU normale con lo stesso mazzo senza legame. **A** = CPU normale con la coppia. **B** = CPU che gioca il secondo amico nella corsia del primo, con la coppia. **C** = come B, ma con una copia senza legame. «Valore del legame» = B − C (quanto rende quando li metti insieme); «Insieme conviene» = B − A (positivo: conviene unirli; negativo: conviene separarli). «Insieme» = quota di partite in cui la CPU normale li ha lasciati nella stessa corsia.

| Coppia | Nome | A | B | C | Valore del legame | Insieme conviene | Insieme (A) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Naruto Uzumaki + Sasuke Uchiha | Rivali eterni | 51 | 41 | 39 | +2 | -10 | 7% |
| Monkey D. Luffy + Roronoa Zoro | Capitano e vice | 50 | 40 | 38 | +2 | -10 | 8% |
| Son Goku + Vegeta | Rivali saiyan | 50 | 42 | 37 | +5 | -8 | 9% |
| Tanjiro Kamado + Zenitsu Agatsuma | Compagni di lama | 55 | 50 | 42 | +9 | -4 | 37% |
| Satoru Gojo + Megumi Fushiguro | Maestro e allievo | 52 | 50 | 45 | +5 | -2 | 31% |
| Son Goku + Son Gohan | Padre e figlio | 51 | 40 | 35 | +6 | -11 | 8% |
| Itachi Uchiha + Sasuke Uchiha | Fratelli Uchiha | 50 | 44 | 42 | +3 | -6 | 8% |
| Minato Namikaze + Naruto Uzumaki | Padre e figlio | 50 | 49 | 44 | +5 | -1 | 7% |
| Monkey D. Luffy + Portgas D. Ace | Fratelli di mare | 50 | 43 | 41 | +3 | -7 | 20% |
| Roronoa Zoro + Sanji | Rivali della ciurma | 52 | 42 | 39 | +3 | -9 | 27% |
| Vegeta + Trunks | Padre e figlio saiyan | 52 | 47 | 41 | +6 | -5 | 30% |
| Kyojuro Rengoku + Tanjiro Kamado | Maestro e allievo | 53 | 44 | 40 | +4 | -8 | 35% |
| Nezuko Kamado + Tanjiro Kamado | Fratello e sorella | 53 | 46 | 42 | +4 | -7 | 39% |
| Satoru Gojo + Yuji Itadori | Maestro e allievo | 51 | 44 | 42 | +2 | -7 | 22% |
| Kento Nanami + Yuji Itadori | Compagni di missione | 52 | 46 | 43 | +2 | -7 | 36% |
| Hinata Hyuga + Naruto Uzumaki | Sguardo e promessa | 54 | 49 | 42 | +7 | -6 | 34% |
| Monkey D. Luffy + Sabo | Fratelli di mare | 51 | 42 | 40 | +2 | -8 | 15% |
| Toji Fushiguro + Megumi Fushiguro | Padre e figlio | 53 | 51 | 45 | +6 | -1 | 30% |
| Killua Zoldyck + Gon Freecss | Migliori amici | 50 | 39 | 36 | +3 | -11 | 8% |
| Edward Elric + Alphonse Elric | Fratelli Elric | 52 | 52 | 44 | +8 | +0 | 39% |
| Natsu Dragneel + Gray Fullbuster | Litigano ma si fidano | 50 | 41 | 38 | +2 | -9 | 10% |
| Asta + Yuno | Amici e rivali | 51 | 50 | 44 | +5 | -1 | 10% |
| Izuku Midoriya + All Might | Maestro e allievo | 50 | 34 | 33 | +1 | -16 | 5% |
| Levi Ackerman + Erwin Smith | Comandante e braccio destro | 51 | 54 | 50 | +4 | +3 | 10% |
| Denji + Power | Compagni di caccia | 51 | 51 | 46 | +5 | +0 | 10% |
| Meliodas + Elizabeth Liones | Amore eterno | 52 | 43 | 36 | +7 | -9 | 21% |
| Ban + King | Amici e compagni | 53 | 48 | 42 | +6 | -5 | 39% |
| Shinra Kusakabe + Arthur Boyle | Compagni di squadra | 52 | 52 | 45 | +8 | +1 | 32% |
| Mash Burnedead + Finn Ames | Fratelli di cuore | 53 | 55 | 49 | +6 | +2 | 36% |
| Sung Jinwoo + Igris | Maestro e soldato | 51 | 52 | 45 | +7 | +0 | 24% |
| Shoyo Hinata + Tobio Kageyama | Il duo bizzarro | 51 | 53 | 49 | +3 | +2 | 8% |
| Yoichi Isagi + Meguru Bachira | Compagni di gol | 50 | 53 | 48 | +5 | +3 | 8% |

## 6. Rivalità: lo scontro diretto conviene?

Il primo rivale in un mazzo, il secondo nell'altro (sei fanti più l'attaccante da 3). «Faccia a faccia» = quota di partite in cui la CPU normale li ha lasciati nella stessa corsia, con la rivalità e in un controllo senza. «Cercare lo scontro» = punti % di chi gioca il primo rivale davanti al secondo, contro la CPU normale (50 = né meglio né peggio di giocarlo dove capita): la rivalità dà +2 a entrambi, quindi conta chi ne approfitta.

| Rivali | Nome | Faccia a faccia | Senza rivalità | Cercare lo scontro |
| --- | --- | --- | --- | --- |
| Naruto Uzumaki – Sasuke Uchiha | Rivali di sempre | 33% | 33% | 63 |
| Son Goku – Vegeta | Orgoglio saiyan | 37% | 37% | 38 |
| Son Goku – Freezer | Vendetta di Namek | 44% | 44% | 41 |
| Monkey D. Luffy – Kaido | Sfida all'Imperatore | 36% | 36% | 44 |
| Roronoa Zoro – Dracule Mihawk | La spada più forte | 40% | 40% | 52 |
| Itachi Uchiha – Sasuke Uchiha | Fratelli | 36% | 36% | 55 |
| Tanjiro Kamado – Muzan Kibutsuji | Il demone e il cacciatore | 50% | 52% | 50 |
| Kyojuro Rengoku – Akaza | Il duello del treno | 57% | 57% | 46 |
| Satoru Gojo – Ryomen Sukuna | I due più forti | 40% | 40% | 40 |
| Satoru Gojo – Toji Fushiguro | Vecchio conto da saldare | 41% | 41% | 50 |
| Naruto Uzumaki – Pain | Dolore e pace | 42% | 42% | 62 |
| Kakashi Hatake – Obito Uchiha | Vecchi compagni | 44% | 44% | 60 |
| Son Gohan – Cell | Il Cell Game | 36% | 36% | 56 |
| Trunks – Freezer | Ritorno dal futuro | 55% | 55% | 54 |
| Monkey D. Luffy – Marshall D. Teach | Il sogno contro l'ombra | 35% | 35% | 55 |
| Giyu Tomioka – Kokushibo | Pilastro contro Luna | 44% | 44% | 38 |
| Yuji Itadori – Mahito | Anima contro anima | 49% | 49% | 51 |
| Minato Namikaze – Obito Uchiha | Il maestro e la maschera | 37% | 37% | 63 |
| Shanks – Barbabianca | Due Imperatori | 42% | 42% | 78 |
| Sanji – Portgas D. Ace | Fuoco contro gamba | 41% | 41% | 56 |
| Vegeta – Broly | Il Saiyan leggendario | 30% | 30% | 38 |
| Megumi Fushiguro – Ryomen Sukuna | Il ricettacolo | 44% | 44% | 38 |
| Rock Lee – Gaara | L'esame dei Chunin | 45% | 45% | 56 |
| Zenitsu Agatsuma – Kokushibo | Il fulmine contro la Luna | 42% | 42% | 38 |
| Light Yagami – L Lawliet | Gatto e topo | 43% | 43% | 27 |
| Ichigo Kurosaki – Sousuke Aizen | Il traditore | 32% | 32% | 66 |
| Izuku Midoriya – Katsuki Bakugo | Rivali d'infanzia | 33% | 33% | 48 |
| Saitama – Garou | Eroe e mostro | 41% | 41% | 38 |
| Eren Yeager – Reiner Braun | Nemici giurati | 39% | 39% | 61 |
| Hisoka Morow – Chrollo Lucilfer | Duello del Ragno | 36% | 36% | 48 |
| Natsu Dragneel – Zeref | Fratelli nemici | 32% | 32% | 72 |
| Meliodas – Zeldris | Fratelli nemici | 31% | 31% | 69 |
| Shinra Kusakabe – Joker | Eroe e ombra | 34% | 34% | 66 |
| Mash Burnedead – Innocent Zero | Muscoli contro magia | 40% | 40% | 46 |
| Yoichi Isagi – Rin Itoshi | Il rivale da superare | 32% | 32% | 32 |
| Rin Itoshi – Sae Itoshi | Fratelli rivali | 28% | 28% | 61 |
| Shoyo Hinata – Kei Tsukishima | Amici-rivali | 43% | 43% | 53 |
| Tooru Oikawa – Tobio Kageyama | Maestro e genio | 40% | 40% | 51 |

## 7. Le 36 famiglie con forme

| Anime | Personaggio | Voto | Carta base | Forme registrate |
| --- | --- | --- | --- | --- |
| attack-on-titan | Eren Yeager | 95 | 5⚡ 10 · EVO | Titano Fondatore |
| black-clover | Asta | 92 | 5⚡ 9 · BRU | Forma Demone |
| bleach | Ichigo Kurosaki | 95 | 5⚡ 10 · BRU | Bankai, Hollow |
| bleach | Sousuke Aizen | 95 | 5⚡ 10 · EVO | Forma Finale |
| chainsaw-man | Denji | 93 | 5⚡ 10 · BRU | Chainsaw Man |
| demon-slayer | Nezuko Kamado | 83 | 4⚡ 7 · TAN | Forma Demone |
| demon-slayer | Tanjiro Kamado | 84 | 4⚡ 8 · BRU | Segno del Cacciatore |
| demon-slayer | Zenitsu Agatsuma | 80 | 4⚡ 7 · ASS | Dio del Tuono |
| dragon-ball | Freezer | 93 | 5⚡ 10 · MAG | Golden Freezer |
| dragon-ball | Son Gohan | 90 | 5⚡ 9 · MAG | Bestia |
| dragon-ball | Son Goku | 98 | 6⚡ 11 · BRU | Super Saiyan, Ultra Istinto |
| dragon-ball | Trunks | 85 | 4⚡ 8 · BRU | Super Saiyan |
| dragon-ball | Vegeta | 94 | 5⚡ 10 · BRU | Super Saiyan Blue |
| fairy-tail | Erza Scarlet | 94 | 5⚡ 10 · BRU | Armatura Purgatorio |
| fairy-tail | Natsu Dragneel | 94 | 5⚡ 10 · BRU | Dragon Force |
| fire-force | Shinra Kusakabe | 93 | 5⚡ 10 · ASS | Adolla Burst |
| hunter-x-hunter | Gon Freecss | 94 | 5⚡ 10 · BRU | Forma Adulta |
| hunter-x-hunter | Killua Zoldyck | 95 | 5⚡ 10 · ASS | Godspeed |
| jujutsu-kaisen | Ryomen Sukuna | 96 | 5⚡ 10 · MAG | Quattro Braccia |
| jujutsu-kaisen | Satoru Gojo | 97 | 5⚡ 10 · MAG | Senza Limiti Aperto |
| jujutsu-kaisen | Yuji Itadori | 82 | 4⚡ 7 · BRU | Ricettacolo |
| jujutsu-kaisen | Yuta Okkotsu | 93 | 5⚡ 10 · EVO | Rika Liberata |
| my-hero-academia | All Might | 95 | 5⚡ 10 · BRU | Forma Magra |
| my-hero-academia | Izuku Midoriya | 93 | 5⚡ 10 · BRU | Full Cowl 100% |
| naruto | Itachi Uchiha | 93 | 5⚡ 10 · MAG | Susanoo |
| naruto | Kakashi Hatake | 88 | 4⚡ 8 · ASS | Mangekyō |
| naruto | Madara Uchiha | 96 | 5⚡ 10 · MAG | Susanoo Perfetto |
| naruto | Naruto Uzumaki | 92 | 5⚡ 9 · BRU | Modalità Kurama, Modalità Eremita |
| naruto | Sasuke Uchiha | 91 | 5⚡ 9 · ASS | Rinnegan |
| one-piece | Monkey D. Luffy | 93 | 5⚡ 10 · BRU | Gear 5, Gear 4 |
| one-piece | Roronoa Zoro | 90 | 5⚡ 9 · BRU | Re degli Inferi |
| one-piece | Sanji | 87 | 4⚡ 8 · ASS | Tuta Germa |
| one-punch-man | Saitama | 95 | 5⚡ 10 · BRU | Serio |
| seven-deadly-sins | Escanor | 95 | 5⚡ 10 · BRU | Mezzogiorno |
| seven-deadly-sins | Meliodas | 94 | 5⚡ 10 · BRU | Modalità Assalto |
| solo-leveling | Sung Jinwoo | 95 | 5⚡ 10 · ASS | Monarca delle Ombre |

## 8. I 249 personaggi base senza varianti

Per anime, dal voto più alto. Mossa e passiva sono gli effetti in partita.

### attack-on-titan (11)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Levi Ackerman | 95 | 5 | 10 | ASS | multi | firststrike |
| Mikasa Ackerman | 94 | 5 | 10 | ASS | pierce | crit |
| Erwin Smith | 91 | 5 | 9 | SUP | buff | aura_atk |
| Armin Arlert | 88 | 4 | 8 | SUP | buff | aura_atk |
| Reiner Braun | 88 | 4 | 8 | TAN | strike | armor |
| Annie Leonhart | 85 | 4 | 8 | ASS | execute | armor |
| Hange Zoe | 84 | 4 | 8 | EVO | debuff | energy |
| Jean Kirstein | 79 | 3 | 6 | ASS | pierce | crit |
| Sasha Blouse | 78 | 3 | 6 | TIR | snipe | dodge |
| Historia Reiss | 74 | 3 | 5 | GUA | heal | regen |
| Ymir | 74 | 3 | 5 | EVO | multi | laststand |

### black-clover (12)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Yami Sukehiro | 92 | 5 | 9 | BRU | strike | rage |
| Julius Novachrono | 92 | 5 | 9 | MAG | buff | aura_atk |
| Yuno | 91 | 5 | 9 | MAG | multi | firststrike |
| Mereoleona Vermillion | 88 | 4 | 8 | BRU | strike | rage |
| Noelle Silva | 80 | 4 | 7 | MAG | aoe | armor |
| Luck Voltia | 80 | 4 | 7 | MAG | multi | firststrike |
| Nacht Faust | 80 | 4 | 7 | MAG | multi | dodge |
| Zora Ideale | 72 | 3 | 5 | TIR | snipe | dodge |
| Vanessa Enoteca | 70 | 2 | 4 | SUP | stun | dodge |
| Mimosa Vermillion | 70 | 2 | 4 | GUA | healall | regen |
| Charmy Pappitson | 68 | 2 | 4 | GUA | heal | regen |
| Finral Roulacase | 68 | 2 | 4 | SUP | haste | dodge |

### bleach (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Kenpachi Zaraki | 92 | 5 | 9 | BRU | strike | rage |
| Ulquiorra Cifer | 91 | 5 | 9 | MAG | pierce | armor |
| Kisuke Urahara | 90 | 5 | 9 | SUP | debuff | firststrike |
| Yoruichi Shihouin | 90 | 5 | 9 | ASS | haste | firststrike |
| Byakuya Kuchiki | 89 | 5 | 9 | MAG | multi | dodge |
| Grimmjow Jaegerjaquez | 88 | 4 | 8 | BRU | strike | rage |
| Toshiro Hitsugaya | 88 | 4 | 8 | MAG | aoe | crit |
| Shunsui Kyoraku | 87 | 4 | 8 | SUP | aoe | laststand |
| Rukia Kuchiki | 85 | 4 | 8 | MAG | stun | dodge |
| Orihime Inoue | 78 | 3 | 6 | GUA | healall | regen |

### blue-lock (12)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Rin Itoshi | 93 | 5 | 10 | BRU | strike | crit |
| Yoichi Isagi | 92 | 5 | 9 | ASS | pierce | crit |
| Seishiro Nagi | 91 | 5 | 9 | ASS | pierce | dodge |
| Meguru Bachira | 90 | 5 | 9 | ASS | haste | dodge |
| Sae Itoshi | 90 | 5 | 9 | MAG | snipe | crit |
| Shoei Barou | 86 | 4 | 8 | BRU | strike | rage |
| Hyoma Chigiri | 84 | 4 | 8 | ASS | haste | firststrike |
| Reo Mikage | 82 | 4 | 7 | SUP | buff | aura_atk |
| Ryusei Shidou | 82 | 4 | 7 | BRU | strike | rage |
| Rensuke Kunigami | 76 | 3 | 6 | TAN | strike | armor |
| Jinpachi Ego | 72 | 3 | 5 | SUP | buff | aura_atk |
| Gin Gagamaru | 70 | 2 | 4 | TAN | barrier | armor |

### chainsaw-man (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Makima | 95 | 5 | 10 | SUP | stun | dodge |
| Power | 93 | 5 | 10 | BRU | pierce | lifesteal |
| Reze | 91 | 5 | 9 | MAG | aoe | rage |
| Aki Hayakawa | 90 | 5 | 9 | ASS | aoe | firststrike |
| Pochita | 87 | 4 | 8 | TAN | execute | laststand |
| Kishibe | 86 | 4 | 8 | TIR | snipe | armor |
| Diavolo dell'Angelo | 82 | 4 | 7 | SUP | drain | lifesteal |
| Himeno | 78 | 3 | 6 | SUP | stun | dodge |
| Beam | 76 | 3 | 6 | BRU | strike | rage |
| Kobeni Higashiyama | 70 | 2 | 4 | TAN | barrier | dodge |

### death-note (12)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| L Lawliet | 95 | 5 | 10 | SUP | debuff | aura_atk |
| Light Yagami | 94 | 5 | 10 | EVO | execute | firststrike |
| Ryuk | 82 | 4 | 7 | MAG | drain | dodge |
| Near | 82 | 4 | 7 | SUP | buff | energy |
| Mello | 80 | 4 | 7 | TIR | snipe | rage |
| Rem | 78 | 3 | 6 | TAN | barrier | armor |
| Misa Amane | 76 | 3 | 6 | SUP | debuff | crit |
| Soichiro Yagami | 72 | 3 | 5 | TIR | strike | armor |
| Teru Mikami | 70 | 2 | 4 | ASS | execute | crit |
| Quillsh Wammy | 68 | 2 | 4 | SUP | barrier | energy |
| Naomi Misora | 66 | 2 | 4 | TIR | pierce | dodge |
| Touta Matsuda | 62 | 2 | 3 | TIR | snipe | laststand |

### demon-slayer (17)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Kokushibo | 93 | 5 | 10 | BRU | multi | crit |
| Muzan Kibutsuji | 92 | 5 | 9 | EVO | drain | regen |
| Akaza | 90 | 5 | 9 | BRU | multi | rage |
| Gyomei Himejima | 89 | 5 | 9 | TAN | stun | armor |
| Kyojuro Rengoku | 88 | 4 | 8 | BRU | strike | laststand |
| Douma | 88 | 4 | 8 | SUP | aoe | lifesteal |
| Muichiro Tokito | 87 | 4 | 8 | ASS | haste | firststrike |
| Giyu Tomioka | 86 | 4 | 8 | ASS | pierce | dodge |
| Sanemi Shinazugawa | 85 | 4 | 8 | BRU | strike | rage |
| Mitsuri Kanroji | 84 | 4 | 8 | BRU | multi | armor |
| Tengen Uzui | 83 | 4 | 7 | TIR | aoe | crit |
| Shinobu Kocho | 82 | 4 | 7 | GUA | revive | dodge |
| Obanai Iguro | 80 | 4 | 7 | ASS | pierce | dodge |
| Inosuke Hashibira | 78 | 3 | 6 | BRU | multi | dodge |
| Kanao Tsuyuri | 74 | 3 | 5 | ASS | pierce | crit |
| Daki | 72 | 3 | 5 | SUP | stun | regen |
| Genya Shinazugawa | 70 | 2 | 4 | TAN | strike | lifesteal |

### dragon-ball (15)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Beerus | 97 | 5 | 10 | MAG | execute | aura_atk |
| Whis | 96 | 5 | 10 | SUP | barrier | dodge |
| Jiren | 95 | 5 | 10 | BRU | strike | armor |
| Broly | 94 | 5 | 10 | TAN | strike | rage |
| Majin Bu | 91 | 5 | 9 | TAN | aoe | regen |
| Cell | 90 | 5 | 9 | TAN | strike | regen |
| Gotenks | 87 | 4 | 8 | MAG | multi | firststrike |
| Piccolo | 86 | 4 | 8 | SUP | pierce | regen |
| Numero 18 | 80 | 4 | 7 | TIR | pierce | crit |
| Tenshinhan | 78 | 3 | 6 | TIR | snipe | crit |
| Goten | 74 | 3 | 5 | BRU | strike | firststrike |
| Crilin | 72 | 3 | 5 | TIR | execute | dodge |
| Yamcha | 68 | 2 | 4 | BRU | multi | dodge |
| Dende | 64 | 2 | 3 | GUA | healall | regen |
| Bulma | 60 | 1 | 2 | GUA | barrier | energy |

### fairy-tail (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Zeref | 91 | 5 | 9 | MAG | execute | laststand |
| Gray Fullbuster | 90 | 5 | 9 | MAG | pierce | dodge |
| Mirajane Strauss | 86 | 4 | 8 | MAG | strike | regen |
| Laxus Dreyar | 85 | 4 | 8 | MAG | aoe | firststrike |
| Lucy Heartfilia | 84 | 4 | 8 | EVO | multi | energy |
| Jellal Fernandes | 84 | 4 | 8 | MAG | strike | firststrike |
| Gajeel Redfox | 82 | 4 | 7 | TAN | strike | armor |
| Wendy Marvell | 76 | 3 | 6 | GUA | healall | regen |
| Juvia Lockser | 74 | 3 | 5 | MAG | aoe | dodge |
| Happy | 66 | 2 | 4 | SUP | haste | dodge |

### fire-force (9)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Benimaru Shinmon | 92 | 5 | 9 | BRU | aoe | rage |
| Arthur Boyle | 87 | 4 | 8 | BRU | pierce | rage |
| Joker | 84 | 4 | 8 | EVO | multi | dodge |
| Iris | 80 | 4 | 7 | GUA | heal | regen |
| Maki Oze | 78 | 3 | 6 | TIR | snipe | crit |
| Akitaru Oubi | 78 | 3 | 6 | TAN | barrier | armor |
| Tamaki Kotatsu | 76 | 3 | 6 | TAN | stun | armor |
| Takehisa Hinawa | 73 | 3 | 5 | TIR | snipe | crit |
| Princess Hibana | 72 | 3 | 5 | MAG | aoe | energy |

### fullmetal-alchemist (12)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Edward Elric | 94 | 5 | 10 | BRU | strike | firststrike |
| Roy Mustang | 93 | 5 | 10 | MAG | aoe | rage |
| Alphonse Elric | 88 | 4 | 8 | TAN | barrier | armor |
| Scar | 86 | 4 | 8 | BRU | execute | firststrike |
| Greed | 85 | 4 | 8 | TAN | strike | armor |
| Riza Hawkeye | 84 | 4 | 8 | TIR | snipe | crit |
| Ling Yao | 82 | 4 | 7 | ASS | pierce | regen |
| Olivier Mira Armstrong | 82 | 4 | 7 | TAN | stun | armor |
| Alex Louis Armstrong | 81 | 4 | 7 | BRU | strike | rage |
| Envy | 80 | 4 | 7 | EVO | drain | regen |
| Maes Hughes | 74 | 3 | 5 | SUP | snipe | dodge |
| Winry Rockbell | 70 | 2 | 4 | GUA | heal | energy |

### haikyuu (14)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Shoyo Hinata | 93 | 5 | 10 | ASS | haste | dodge |
| Tobio Kageyama | 92 | 5 | 9 | SUP | buff | aura_atk |
| Tooru Oikawa | 90 | 5 | 9 | TIR | snipe | crit |
| Wakatoshi Ushijima | 90 | 5 | 9 | BRU | strike | rage |
| Kenma Kozume | 86 | 4 | 8 | SUP | debuff | energy |
| Tetsuro Kuroo | 86 | 4 | 8 | TAN | stun | armor |
| Yu Nishinoya | 84 | 4 | 8 | TAN | barrier | dodge |
| Kei Tsukishima | 84 | 4 | 8 | TAN | barrier | armor |
| Daichi Sawamura | 80 | 4 | 7 | TAN | barrier | armor |
| Koshi Sugawara | 78 | 3 | 6 | SUP | buff | aura_atk |
| Hajime Iwaizumi | 78 | 3 | 6 | BRU | strike | armor |
| Asahi Azumane | 76 | 3 | 6 | BRU | strike | laststand |
| Ryunosuke Tanaka | 74 | 3 | 5 | BRU | strike | rage |
| Tadashi Yamaguchi | 68 | 2 | 4 | TIR | snipe | crit |

### hunter-x-hunter (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Meruem | 95 | 5 | 10 | MAG | aoe | regen |
| Kurapika | 93 | 5 | 10 | SUP | stun | aura_atk |
| Chrollo Lucilfer | 93 | 5 | 10 | EVO | buff | aura_atk |
| Hisoka Morow | 92 | 5 | 9 | MAG | drain | lifesteal |
| Isaac Netero | 92 | 5 | 9 | BRU | execute | armor |
| Neferpitou | 86 | 4 | 8 | MAG | multi | firststrike |
| Illumi Zoldyck | 84 | 4 | 8 | ASS | debuff | dodge |
| Feitan Portor | 82 | 4 | 7 | ASS | strike | crit |
| Kite | 79 | 3 | 6 | ASS | pierce | dodge |
| Leorio Paradinight | 76 | 3 | 6 | GUA | heal | regen |

### jujutsu-kaisen (16)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Toji Fushiguro | 92 | 5 | 9 | ASS | execute | firststrike |
| Kenjaku | 90 | 5 | 9 | SUP | buff | aura_atk |
| Kinji Hakari | 88 | 4 | 8 | TAN | heal | laststand |
| Kento Nanami | 86 | 4 | 8 | BRU | strike | crit |
| Hajime Kashimo | 86 | 4 | 8 | MAG | multi | firststrike |
| Jogo | 85 | 4 | 8 | MAG | aoe | rage |
| Aoi Todo | 84 | 4 | 8 | TAN | stun | armor |
| Megumi Fushiguro | 83 | 4 | 7 | EVO | multi | armor |
| Mahito | 82 | 4 | 7 | SUP | drain | regen |
| Hanami | 80 | 4 | 7 | TAN | drain | regen |
| Maki Zenin | 79 | 3 | 6 | BRU | pierce | armor |
| Nobara Kugisaki | 76 | 3 | 6 | TIR | snipe | crit |
| Toge Inumaki | 76 | 3 | 6 | SUP | debuff | dodge |
| Panda | 72 | 3 | 5 | TAN | strike | regen |
| Mai Zenin | 68 | 2 | 4 | TIR | snipe | dodge |
| Shoko Ieiri | 65 | 2 | 3 | GUA | revive | regen |

### mashle (8)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Mash Burnedead | 92 | 5 | 9 | BRU | strike | armor |
| Innocent Zero | 90 | 5 | 9 | EVO | debuff | laststand |
| Lance Crown | 80 | 4 | 7 | MAG | pierce | firststrike |
| Rain Ames | 78 | 3 | 6 | MAG | multi | crit |
| Dot Barrett | 74 | 3 | 5 | MAG | strike | rage |
| Abel Walker | 70 | 2 | 4 | MAG | aoe | dodge |
| Finn Ames | 66 | 2 | 4 | SUP | buff | aura_atk |
| Lemon Irvine | 62 | 2 | 3 | GUA | heal | regen |

### my-hero-academia (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Shoto Todoroki | 94 | 5 | 10 | MAG | aoe | armor |
| Katsuki Bakugo | 93 | 5 | 10 | MAG | strike | rage |
| Tomura Shigaraki | 90 | 5 | 9 | EVO | drain | lifesteal |
| Shota Aizawa | 88 | 4 | 8 | ASS | stun | dodge |
| Eijiro Kirishima | 85 | 4 | 8 | TAN | strike | armor |
| Ochako Uraraka | 84 | 4 | 8 | SUP | aoe | dodge |
| Tsuyu Asui | 80 | 4 | 7 | ASS | pierce | dodge |
| Momo Yaoyorozu | 79 | 3 | 6 | SUP | barrier | energy |
| Denki Kaminari | 78 | 3 | 6 | MAG | aoe | firststrike |
| Fumikage Tokoyami | 78 | 3 | 6 | EVO | multi | rage |

### naruto (15)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Minato Namikaze | 94 | 5 | 10 | ASS | haste | firststrike |
| Pain | 90 | 5 | 9 | EVO | aoe | aura_atk |
| Might Guy | 89 | 5 | 9 | BRU | execute | rage |
| Tsunade | 88 | 4 | 8 | GUA | healall | regen |
| Jiraiya | 87 | 4 | 8 | EVO | multi | energy |
| Obito Uchiha | 87 | 4 | 8 | SUP | barrier | dodge |
| Orochimaru | 86 | 4 | 8 | EVO | drain | laststand |
| Gaara | 85 | 4 | 8 | TAN | stun | armor |
| Kisame Hoshigaki | 85 | 4 | 8 | TAN | drain | lifesteal |
| Killer Bee | 84 | 4 | 8 | TAN | strike | armor |
| Neji Hyuga | 83 | 4 | 7 | ASS | multi | dodge |
| Rock Lee | 82 | 4 | 7 | BRU | strike | rage |
| Sakura Haruno | 80 | 4 | 7 | GUA | heal | armor |
| Shikamaru Nara | 80 | 4 | 7 | SUP | stun | aura_atk |
| Hinata Hyuga | 78 | 3 | 6 | ASS | stun | dodge |

### one-piece (17)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Barbabianca | 95 | 5 | 10 | TAN | aoe | thorns |
| Shanks | 95 | 5 | 10 | BRU | debuff | aura_atk |
| Kaido | 95 | 5 | 10 | TAN | strike | regen |
| Dracule Mihawk | 94 | 5 | 10 | ASS | pierce | crit |
| Charlotte Katakuri | 90 | 5 | 9 | ASS | pierce | dodge |
| Marshall D. Teach | 90 | 5 | 9 | MAG | drain | lifesteal |
| Portgas D. Ace | 88 | 4 | 8 | MAG | strike | dodge |
| Trafalgar Law | 87 | 4 | 8 | SUP | debuff | firststrike |
| Sabo | 86 | 4 | 8 | MAG | strike | rage |
| Boa Hancock | 85 | 4 | 8 | SUP | stun | dodge |
| Jinbe | 84 | 4 | 8 | TAN | stun | armor |
| Nico Robin | 79 | 3 | 6 | EVO | multi | dodge |
| Franky | 76 | 3 | 6 | TAN | aoe | armor |
| Tony Tony Chopper | 72 | 3 | 5 | GUA | heal | regen |
| Brook | 72 | 3 | 5 | ASS | pierce | dodge |
| Nami | 70 | 2 | 4 | MAG | aoe | dodge |
| Usopp | 70 | 2 | 4 | TIR | snipe | crit |

### one-punch-man (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Tatsumaki | 94 | 5 | 10 | MAG | aoe | dodge |
| Garou | 93 | 5 | 10 | BRU | multi | rage |
| Boros | 91 | 5 | 9 | MAG | aoe | armor |
| Genos | 90 | 5 | 9 | MAG | pierce | regen |
| Bang | 90 | 5 | 9 | BRU | multi | dodge |
| Sonic Supersonico | 85 | 4 | 8 | ASS | pierce | firststrike |
| Fubuki | 80 | 4 | 7 | MAG | aoe | aura_atk |
| Zombieman | 78 | 3 | 6 | TIR | strike | regen |
| King | 75 | 3 | 6 | MAG | aoe | dodge |
| Puri-Puri Prisoner | 70 | 2 | 4 | BRU | stun | laststand |

### seven-deadly-sins (9)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Merlin | 93 | 5 | 10 | MAG | aoe | dodge |
| Ban | 91 | 5 | 9 | BRU | drain | regen |
| Zeldris | 90 | 5 | 9 | ASS | pierce | crit |
| Diane | 86 | 4 | 8 | TAN | stun | armor |
| Gowther | 85 | 4 | 8 | SUP | debuff | energy |
| Arthur Pendragon | 82 | 4 | 7 | EVO | multi | aura_atk |
| Elizabeth Liones | 78 | 3 | 6 | GUA | heal | regen |
| Gilthunder | 76 | 3 | 6 | TIR | snipe | firststrike |
| Hawk | 55 | 1 | 1 | SUP | heal | regen |

### solo-leveling (10)

| Personaggio | Voto | Costo | Potenza | Archetipo | Mossa | Passiva |
| --- | --- | --- | --- | --- | --- | --- |
| Igris | 88 | 4 | 8 | ASS | execute | armor |
| Cha Hae-In | 86 | 4 | 8 | ASS | pierce | firststrike |
| Baek Yoon-Ho | 80 | 4 | 7 | BRU | strike | rage |
| Choi Jong-In | 78 | 3 | 6 | MAG | aoe | energy |
| Go Gun-Hee | 76 | 3 | 6 | SUP | buff | aura_atk |
| Iron | 74 | 3 | 5 | TAN | stun | armor |
| Yu Jin-Ho | 68 | 2 | 4 | TAN | stun | armor |
| Lee Ju-Hee | 66 | 2 | 4 | GUA | heal | regen |
| Woo Jin-Cheol | 64 | 2 | 3 | ASS | pierce | crit |
| Sung Jin-Ah | 58 | 1 | 2 | SUP | buff | aura_atk |
