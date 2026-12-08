# Duello a basi 2: regole rifatte e carte riequilibrate

Proposta della milestone 70. Il sito non cambia finché non dici sì: qui ci sono le regole nuove, le schede di tutti i 56 personaggi e le misure fatte con il simulatore.

## In breve: cosa cambia

1. **Ogni carta ha tre numeri: Attacco, Difesa e Vita.** Il colpo fa Attacco meno Difesa (almeno 1). Guardando le due carte si capisce subito chi vince.
2. **Il turno si scopre per fasi, sempre nello stesso ordine.** Prima le trasformazioni, poi i movimenti, le entrate, le abilità e infine i colpi. Niente più «confermo e succede tutto in un lampo».
3. **Ogni personaggio ha una passiva e un'attiva**, pensate dall'anime. **Nessuna passiva cancella un colpo intero:** può solo cambiare i numeri di poco. L'attiva costa energia.
4. **Ogni carta vale quanto costa.** I numeri si ricavano da un budget per costo, e poi il simulatore li controlla su migliaia di partite.
5. **Meno regole nascoste.** Tolti i legami e le rivalità invisibili, l'ordine «passa il potere» e l'annuncio delle forme. Gli ordini scendono da 8 a 6.

## Le regole

**Il campo non cambia.** Ci sono 3 corsie, 3 posti per lato in ogni corsia e una base da 14 per corsia (la fortezza ne ha 20). Restano i poteri di corsia (vulcano, tempio, torre…). Vince chi distrugge 2 basi; al turno 12 vince chi ha più vita nelle basi. Energia, rimonta e assedio sono come oggi.

**La carta**
- **Attacco:** i danni del suo colpo.
- **Difesa:** quanto toglie a ogni colpo che riceve.
- **Vita:** quando arriva a 0 la carta cade. I danni restano, e le cure non superano la Vita piena.

**Il colpo**
- Ogni carta colpisce **quella che ha davanti**; se davanti non c'è nessuno, il nemico più vicino della corsia.
- **Finché nella corsia c'è un nemico in piedi, la base non si tocca:** le carte proteggono la base.
- **I colpi arrivano uno alla volta.** Se il difensore cade, **l'avanzo del colpo passa alla base**, e chi deve ancora colpire, trovando la corsia vuota, colpisce la base. Bulma da sola non ferma tre attaccanti; un tank che regge sì.
- La base non ha difesa: perde tutto l'Attacco.
- Danno alle carte = **Attacco − Difesa**, almeno 1.
- **Le abilità non guardano la Difesa:** «4 danni» sono 4 danni.

**Il turno**, sempre in quest'ordine, mostrato passo per passo sull'arena:
1. **Trasformazioni.**
2. **Movimenti:** sposta, ritirata.
3. **Entrate:** le carte nuove compaiono al loro posto.
4. **Abilità:** prima quelle di chi ha l'**iniziativa**, poi quelle del rivale. L'iniziativa passa di mano a ogni turno e si vede con un segnalino.
5. **Colpi:** colpiscono tutte le carte in campo, anche quelle che cadono durante la fase, e due carte una davanti all'altra si colpiscono a vicenda, come in Hearthstone. I colpi arrivano uno alla volta: prima quelli di chi ha una carta davanti.
6. **Fine turno:** rigenerazioni, cure e poteri di corsia.

**Gli ordini** (al massimo 2 per turno, uno per carta, solo a carte già in campo)

| Ordine | Cosa fa |
|---|---|
| Attacca | Colpisce un altro nemico della corsia invece di quello davanti. |
| Difendi | Prende lei i colpi diretti a un alleato della corsia; quel turno non colpisce. |
| Sposta | Va in una corsia vicina; quel turno non colpisce. |
| Ritirata | Torna in mano; +1 energia al turno dopo. |
| Abilità | Usa l'attiva della carta, pagando la sua energia. |
| Trasforma | Il campione prende la sua forma, pagando il supplemento. |

**Trasformazioni:** due campioni per mazzo, con la forma scelta (e segreta) nella sala d'attesa come oggi.
- Trasformandosi la carta prende i numeri, la passiva e l'attiva della forma. I danni subiti restano.
- Le forme più forti chiedono 2 turni in campo invece di 1.
- L'annuncio sparisce: era una regola in più che si capiva poco.

## Il budget: ogni carta vale quanto costa

    valore = 2,8 × Attacco + 3,3 × Difesa + Vita + valore della passiva + valore dell'attiva
    budget = 7 × costo + 2      (costo 1 → 9, 3 → 23, 4 → 30, 5 → 37, 6 → 44)

- **I pesi non sono a occhio, li ho misurati.** Ho fatto giocare mazzi senza abilità contro lo stesso mazzo con +1 Attacco (o +1 Difesa) e meno Vita. +1 Attacco vale 2,8 Vita, +1 Difesa vale 3,3 Vita.
- **Anche le abilità sono misurate.** Per ognuna di 48 prove ho dato l'abilità a 10 carte e tolto la Vita stimata, poi ho ripetuto la misura dentro i quattro mazzi veri. Per esempio «Intimorisce 1» vale 4,5 Vita, «Furia 2» vale 2.
- **Un'attiva costa energia, e ogni energia vale 3,4 Vita.** Per questo le attive care valgono poco nel budget: le paghi quando le usi.
- **Prima si sceglie il personaggio, poi la Vita.** Ruolo, Attacco, Difesa, passiva e attiva le scelgo io guardando l'anime. La Vita è quello che resta del budget, più un piccolo ritocco misurato (da −2 a +3) per mettere i mazzi al 50%.

## I ruoli

| Ruolo | Come gioca | Esempi |
|---|---|---|
| Capitano | Numeri equilibrati, la forza vera nelle trasformazioni | Luffy, Naruto, Tanjiro |
| Attaccante | Attacco alto, Difesa bassa | Zoro, Ace, Sasuke, Vegeta, Rengoku |
| Veloce | Entra forte o si muove; poca Vita | Sanji, Minato, Zenitsu, Muichiro |
| Lottatore | Forte sia in attacco sia in difesa, quindi costa caro | Goku, Kokushibo, Katakuri, Gyomei, Akaza |
| Tank | Difesa e Vita alte, Attacco basso | Jinbe, Gaara, Franky |
| Tattico | Ferma o indebolisce i nemici | Itachi, Kakashi, Shikamaru, Piccolo |
| Supporto / Guaritore | Numeri bassi, aiuta i compagni | Nami, Usopp, Hinata, Bulma, Dende, Tsunade |

## Due esempi

**Goku contro Ace, nella stessa corsia, uno davanti all'altro**
- **Goku:** costo 6, Attacco 7, Difesa 2, Vita 13.
- **Ace:** costo 4, Attacco 5, Difesa 0, Vita 11. La sua passiva «Corpo di fuoco» fa perdere 1 Vita a chi lo colpisce.

Come va:
1. **Primo turno:** Goku colpisce per 7, e Ace scende a 4. Ace colpisce per 5 − 2 = 3, poi il fuoco toglie 1: Goku scende a 9.
2. **Secondo turno:** Goku colpisce ancora per 7 e Ace cade. Goku resta in piedi con 5 di Vita (9 − 4).
3. **Con la Kamehameha** (3 energia, 6 danni) Goku butta giù Ace già al primo turno: 6 + 7 = 13, più degli 11 di Ace.

Ace resta forte per quello che costa, ma non batte più Goku.

**Akaza** (per un futuro mazzo dei Demoni, oggi non è in nessun mazzo)
- **Lottatore:** costo 5, Attacco 6, Difesa 1, Vita 12.
- **Rigenerazione:** +2 Vita a fine turno.
- **Ago della bussola** (1 energia): in quel turno chi lo colpisce subisce gli stessi danni.

È forte in attacco e in difesa, ma lo paghi 5.

## Le carte

I numeri sono quelli misurati. La Vita è già quella del budget con il ritocco.

### Ciurma

| Personaggio | Ruolo | Costo | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|---|
| Nami | Supporto | 2 | 2 | 0 | 6 | **Navigatrice**: Quando entra: +1 energia al prossimo turno. | **Zeus Breeze Tempo** (2 en.): 2 danni a ogni nemico della corsia. |
| Usopp | Supporto | 2 | 2 | 0 | 7 | **Tattica della fuga**: Se cade, torna in mano invece che nel mazzo. | **Kabuto** (1 en.): 3 danni a un nemico di qualsiasi corsia. |
| Brook | Veloce | 3 | 4 | 0 | 6 | **Già morto una volta**: La prima volta che cadrebbe, resta a 1 Vita. | **Fendente gelido** (1 en.): 3 danni a un nemico della corsia. |
| Nico Robin | Supporto | 3 | 2 | 0 | 15 | **Archeologa**: Quando entra: peschi una carta. | **Clutch** (2 en.): 1 danno a un nemico della corsia, che in questo turno non colpisce. |
| Tony Tony Chopper | Supporto | 3 | 2 | 1 | 9 | **Dottore di bordo**: Fine turno: +2 Vita alla tua carta più ferita della corsia. | **Rumble Ball** (1 en.): +3 Attacco in questo turno. |
| Franky | Tank | 4 | 3 | 2 | 11 | **Carpentiere**: Fine turno: +2 vita alla tua base della corsia. | **Radical Beam** (2 en.): 4 danni a un nemico della corsia. |
| Portgas D. Ace | Attaccante | 4 | 5 | 0 | 11 | **Corpo di fuoco**: Chi la colpisce perde 1 Vita. | **Pugno di fuoco** (2 en.): 4 danni a un nemico della corsia. |
| Sabo | Attaccante | 4 | 5 | 1 | 10 | **Artiglio del drago**: I suoi colpi non guardano la Difesa. | **Fiamma del drago** (2 en.): 2 danni a ogni nemico della corsia. |
| Sanji | Veloce | 4 | 5 | 0 | 13 | **Diable Jambe**: +2 Attacco nel turno in cui entra. | **Pranzo di bordo** (2 en.): +2 Vita a tutte le tue carte. |
| Charlotte Katakuri | Lottatore | 5 | 5 | 2 | 11 | **Ambizione della percezione**: Il primo colpo che riceve in ogni turno fa 2 danni in meno. | **Mochi** (2 en.): 2 danni a un nemico della corsia, che in questo turno non colpisce. |
| Jinbe | Tank | 5 | 3 | 2 | 20 | **Timoniere**: Le tue altre carte della corsia hanno +1 Difesa. | **Karate degli uomini-pesce** (1 en.): In questo turno i nemici della corsia colpiscono lei; +1 Difesa. |
| Marshall D. Teach | Lottatore | 5 | 5 | 1 | 13 | **Oscurità**: Recupera metà dei danni che fa con i colpi. | **Kurouzu** (2 en.): 3 danni a un nemico della corsia; recupera la Vita tolta. |
| Monkey D. Luffy | Capitano | 5 | 5 | 1 | 17 | **Non si arrende**: +2 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Gatling di gomma** (2 en.): 2 danni a ogni nemico della corsia. |
| Roronoa Zoro | Attaccante | 5 | 6 | 1 | 13 | **Lupo solitario**: +2 Attacco se è la sola tua carta della corsia. | **Shishi Sonson** (2 en.): 5 danni a un nemico della corsia. |

Trasformazioni di Ciurma:

| Forma | Supplemento | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|
| Monkey D. Luffy → Gear 4 | +2 | 8 | 2 | 14 | **Gomma pompata**: Il primo colpo che riceve in ogni turno fa 2 danni in meno. | **Kong Gun** (2 en.): 7 danni a un nemico della corsia. |
| Monkey D. Luffy → Gear 5 | +3 (dopo 2 turni in campo) | 8 | 1 | 24 | **Risata della libertà**: I nemici della corsia hanno 1 Attacco in meno. | **Bajrang Gun** (3 en.): 4 danni a ogni nemico della corsia. |
| Roronoa Zoro → Asura | +2 | 8 | 1 | 19 | **Nove spade**: Il suo colpo fa anche 2 danni agli altri nemici della corsia. | **Ichibugin** (2 en.): 6 danni a un nemico della corsia. |
| Roronoa Zoro → Re degli Inferi | +3 (dopo 2 turni in campo) | 9 | 1 | 23 | **Ambizione del re**: I suoi colpi non guardano la Difesa. | **Re degli Inferi: Shishi Sonson** (3 en.): 8 danni a un nemico della corsia. |

### Shinobi

| Personaggio | Ruolo | Costo | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|---|
| Hinata Hyuga | Supporto | 2 | 1 | 0 | 11 | **Gentilezza**: Fine turno: +1 Vita alle tue altre carte della corsia. | **Protezione degli otto trigrammi** (1 en.): Una tua carta della corsia ha +3 Difesa in questo turno. |
| Neji Hyuga | Attaccante | 3 | 3 | 1 | 8 | **Byakugan**: I suoi colpi non guardano la Difesa. | **Rotazione celeste** (1 en.): 1 danno a ogni nemico della corsia. |
| Sakura Haruno | Supporto | 3 | 3 | 1 | 10 | **Pugno di Tsunade**: I suoi colpi alla base fanno +2. | **Ninjutsu medico** (1 en.): +4 Vita a una tua carta della corsia. |
| Shikamaru Nara | Tattico | 3 | 2 | 0 | 11 | **Stratega**: Quando entra: peschi una carta. | **Tecnica dell'ombra** (1 en.): 1 danno a un nemico della corsia, che in questo turno non colpisce. |
| Gaara | Tank | 4 | 3 | 2 | 10 | **Difesa assoluta**: Il primo colpo che riceve in ogni turno fa 2 danni in meno. | **Bara di sabbia** (2 en.): 2 danni a un nemico della corsia, che in questo turno non colpisce. |
| Jiraiya | Supporto | 4 | 4 | 1 | 12 | **Eremita dei rospi**: Quando entra: +1 energia al prossimo turno. | **Fiamme del rospo** (2 en.): 2 danni a ogni nemico della corsia. |
| Kakashi Hatake | Tattico | 4 | 4 | 1 | 10 | **Sharingan**: I nemici della corsia hanno 1 Attacco in meno. | **Cani ninja** (2 en.): 1 danno a un nemico della corsia, che in questo turno non colpisce. |
| Rock Lee | Veloce | 4 | 5 | 1 | 7 | **Porte interne**: +1 Attacco per ogni turno passato in campo (al massimo +2). | **Loto primario** (1 en.): 5 danni a un nemico della corsia. Perde 2 Vita. |
| Tsunade | Guaritore | 4 | 3 | 1 | 13 | **Creazione e rinascita**: Fine turno: +2 Vita. | **Katsuyu** (2 en.): +2 Vita a tutte le tue carte. |
| Itachi Uchiha | Tattico | 5 | 5 | 1 | 12 | **Genjutsu**: I nemici della corsia hanno 1 Attacco in meno. | **Tsukuyomi** (2 en.): 3 danni a un nemico della corsia, che in questo turno non colpisce. |
| Might Guy | Lottatore | 5 | 5 | 1 | 18 | **Gioventù**: +2 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Notte della falce** (2 en.): 10 danni a un nemico della corsia, poi questa carta cade. |
| Minato Namikaze | Veloce | 5 | 6 | 1 | 17 | **Lampo giallo**: Può spostarsi e colpire nello stesso turno. | **Dio del tuono volante** (1 en.): Va in un posto libero di qualsiasi corsia e colpisce lo stesso. |
| Naruto Uzumaki | Capitano | 5 | 5 | 1 | 15 | **Volontà del fuoco**: Le tue altre carte della corsia hanno +1 Attacco. | **Rasengan** (2 en.): 5 danni a un nemico della corsia. |
| Sasuke Uchiha | Attaccante | 5 | 6 | 1 | 14 | **Vendicatore**: +2 Attacco se nella corsia c'è un nemico con più Vita. | **Kirin** (3 en.): 3 danni a ogni nemico della corsia. |

Trasformazioni di Shinobi:

| Forma | Supplemento | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|
| Naruto Uzumaki → Modalità Eremita | +1 (dopo 2 turni in campo) | 7 | 1 | 14 | **Energia naturale**: Fine turno: +2 Vita. | **Rasen-shuriken** (2 en.): 3 danni a ogni nemico della corsia. |
| Naruto Uzumaki → Modalità Kurama | +3 | 7 | 2 | 20 | **Chakra condiviso**: Le tue altre carte della corsia hanno +2 Attacco. | **Bijudama** (2 en.): 7 danni a un nemico della corsia. |
| Sasuke Uchiha → Segno maledetto | +1 | 8 | 0 | 16 | **Segno maledetto**: +2 Attacco, ma a fine turno perde 1 Vita. | **Chidori Nagashi** (1 en.): 2 danni a ogni nemico della corsia. |
| Sasuke Uchiha → Rinnegan | +3 (dopo 2 turni in campo) | 8 | 2 | 20 | **Rinnegan**: I suoi colpi non guardano la Difesa. | **Amaterasu** (2 en.): 7 danni a un nemico della corsia. |

### Saiyan

| Personaggio | Ruolo | Costo | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|---|
| Bulma | Supporto | 1 | 1 | 0 | 2 | **Capsule Corp**: Quando entra: +1 energia al prossimo turno. | **Radar del drago** (1 en.): Peschi una carta. |
| Dende | Guaritore | 2 | 1 | 0 | 10 | **Guardiano della Terra**: Fine turno: +1 Vita alle tue altre carte della corsia. | **Cura namecciana** (1 en.): +5 Vita a una tua carta della corsia. |
| Yamcha | Attaccante | 2 | 3 | 0 | 6 | **Zanna del lupo**: +1 Attacco se è la sola tua carta della corsia. | **Sokidan** (1 en.): 2 danni a un nemico di qualsiasi corsia. |
| Crilin | Supporto | 3 | 2 | 1 | 8 | **Amico fidato**: Le tue altre carte della corsia hanno +1 Difesa. | **Kienzan** (1 en.): 4 danni a un nemico della corsia. |
| Goten | Veloce | 3 | 4 | 0 | 8 | **Piccolo Saiyan**: +2 Attacco nel turno in cui entra. | **Kamehameha** (1 en.): 3 danni a un nemico della corsia. |
| Tenshinhan | Attaccante | 3 | 3 | 1 | 6 | **Terzo occhio**: I suoi colpi non guardano la Difesa. | **Kikoho** (1 en.): 5 danni a un nemico della corsia. Perde 2 Vita. |
| Numero 18 | Attaccante | 4 | 5 | 1 | 10 | **Energia infinita**: Fine turno: +1 Vita. | **Raffica di energia** (2 en.): 2 danni a ogni nemico della corsia. |
| Piccolo | Tattico | 4 | 4 | 1 | 9 | **Rigenerazione namecciana**: Fine turno: +2 Vita. | **Makankosappo** (2 en.): 5 danni a un nemico della corsia. |
| Trunks | Attaccante | 4 | 5 | 1 | 7 | **Dal futuro**: Quando entra: peschi una carta. | **Burning Attack** (1 en.): 4 danni a un nemico della corsia. |
| Majin Bu | Lottatore | 5 | 5 | 0 | 15 | **Corpo di gomma**: Fine turno: +3 Vita. | **Diventa caramella** (3 en.): Un nemico della corsia con 5 Vita o meno cade. |
| Son Gohan | Lottatore | 5 | 5 | 1 | 13 | **Potenziale nascosto**: +3 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Masenko** (2 en.): 5 danni a un nemico della corsia. |
| Vegeta | Attaccante | 5 | 6 | 1 | 10 | **Principe dei Saiyan**: +2 Attacco se nella corsia c'è un nemico con più Vita. | **Galick Gun** (2 en.): 5 danni a un nemico della corsia. |
| Whis | Supporto | 5 | 4 | 3 | 12 | **Maestro degli dei**: Le tue altre carte della corsia hanno +1 Difesa. | **Riavvolgere il tempo** (2 en.): Una tua carta della corsia torna a Vita piena. |
| Son Goku | Lottatore | 6 | 7 | 2 | 13 | **Sangue saiyan**: +2 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Kamehameha** (3 en.): 6 danni a un nemico della corsia. |

Trasformazioni di Saiyan:

| Forma | Supplemento | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|
| Vegeta → Super Saiyan Blue | +2 | 8 | 2 | 16 | **Orgoglio del principe**: +2 Attacco se nella corsia c'è un nemico con più Vita. | **Final Flash** (3 en.): 7 danni a un nemico della corsia. |
| Vegeta → Ultra Ego | +3 (dopo 2 turni in campo) | 8 | 1 | 22 | **Ultra Ego**: +1 Attacco ogni 3 Vita persa. | **Hakai** (3 en.): Un nemico della corsia con 8 Vita o meno cade. |
| Son Goku → Super Saiyan | +2 | 8 | 2 | 24 | **Rabbia del Saiyan**: +3 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Kamehameha** (3 en.): 7 danni a un nemico della corsia. |
| Son Goku → Ultra Istinto | +3 (dopo 2 turni in campo) | 9 | 2 | 25 | **Istinto**: Il primo colpo che riceve in ogni turno fa 4 danni in meno. | **Kamehameha divina** (3 en.): 8 danni a un nemico della corsia. |

### Cacciatori di demoni

| Personaggio | Ruolo | Costo | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|---|
| Genya Shinazugawa | Attaccante | 2 | 2 | 0 | 5 | **Mangia demoni**: Recupera metà dei danni che fa con i colpi. | **Fucile** (1 en.): 3 danni a un nemico della corsia. |
| Inosuke Hashibira | Veloce | 3 | 4 | 0 | 9 | **Testardo**: +2 Attacco se la tua base della corsia ha meno vita di quella nemica. | **Zanne della bestia** (1 en.): 3 danni a un nemico della corsia. |
| Nezuko Kamado | Lottatore | 3 | 3 | 1 | 10 | **Demone**: Fine turno: +1 Vita. | **Sangue esplosivo** (2 en.): 2 danni a ogni nemico della corsia. |
| Tanjiro Kamado | Capitano | 3 | 3 | 1 | 8 | **Olfatto**: I suoi colpi non guardano la Difesa. | **Danza del dio del fuoco** (1 en.): 3 danni a un nemico della corsia. |
| Zenitsu Agatsuma | Veloce | 3 | 4 | 0 | 7 | **Colpisce nel sonno**: +2 Attacco nel turno in cui entra. | **Primo fulmine** (1 en.): 4 danni a un nemico della corsia. |
| Giyu Tomioka | Attaccante | 4 | 5 | 2 | 8 | **Pilastro solitario**: +2 Attacco se è la sola tua carta della corsia. | **Calma piatta** (1 en.): In questo turno ogni colpo le fa al massimo 1 danno. |
| Kyojuro Rengoku | Attaccante | 4 | 5 | 1 | 10 | **Cuore ardente**: La prima volta che cadrebbe, resta a 1 Vita. | **Purgatorio** (3 en.): 6 danni a un nemico della corsia. |
| Mitsuri Kanroji | Veloce | 4 | 4 | 1 | 15 | **Lama flessibile**: Il suo colpo fa anche 1 danno agli altri nemici della corsia. | **Danza dell'amore** (2 en.): 2 danni a ogni nemico della corsia. |
| Muichiro Tokito | Veloce | 4 | 5 | 0 | 10 | **Nebbia**: Il primo colpo che riceve in ogni turno fa 2 danni in meno. | **Nuvole fluttuanti** (1 en.): 4 danni a un nemico della corsia. |
| Obanai Iguro | Veloce | 4 | 5 | 0 | 11 | **Lama sinuosa**: I suoi colpi non guardano la Difesa. | **Serpente attorcigliato** (1 en.): 4 danni a un nemico della corsia. |
| Sanemi Shinazugawa | Lottatore | 4 | 5 | 1 | 10 | **Sangue raro**: I nemici della corsia hanno 1 Attacco in meno. | **Respirazione del vento** (2 en.): 2 danni a ogni nemico della corsia. |
| Tengen Uzui | Attaccante | 4 | 5 | 1 | 10 | **Spettacolare**: I suoi colpi alla base fanno +2. | **Esplosivi** (1 en.): 4 danni a un nemico della corsia. |
| Gyomei Himejima | Lottatore | 5 | 5 | 3 | 11 | **Ascia e mazza**: Il suo colpo fa anche 1 danno agli altri nemici della corsia. | **Respirazione della pietra** (2 en.): 3 danni a ogni nemico della corsia. |
| Kokushibo | Lottatore | 6 | 7 | 2 | 15 | **Lame della luna**: Il suo colpo fa anche 2 danni agli altri nemici della corsia. | **Luna crescente** (2 en.): 3 danni a ogni nemico della corsia. |

Trasformazioni di Cacciatori di demoni:

| Forma | Supplemento | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|
| Tanjiro Kamado → Segno del cacciatore | +2 | 5 | 1 | 10 | **Volontà del Segno**: La prima volta che cadrebbe, resta a 1 Vita. | **Hinokami Kagura** (1 en.): 5 danni a un nemico della corsia. |
| Zenitsu Agatsuma → Dio del tuono | +2 | 6 | 0 | 12 | **Velocità del fulmine**: I suoi colpi non guardano la Difesa. | **Honoikazuchi no Kami** (2 en.): 7 danni a un nemico della corsia. |

### Fuori dai mazzi (per un futuro mazzo dei Demoni)

| Personaggio | Ruolo | Costo | Att | Dif | Vita | Passiva | Attiva |
|---|---|---|---|---|---|---|---|
| Akaza | Lottatore | 5 | 6 | 1 | 12 | **Rigenerazione**: Fine turno: +2 Vita. | **Ago della bussola** (1 en.): In questo turno chi la colpisce subisce gli stessi danni. |

## Le misure

3.600 partite tra i quattro mazzi (300 per lato in ogni sfida). Entrambi i giocatori sono la CPU che prova le mosse possibili e tiene la migliore. Le forme dei campioni sono scelte a caso.

| Mazzo | Vittorie |
|---|---|
| Ciurma | 50,6% |
| Shinobi | 51,4% |
| Saiyan | 50,0% |
| Cacciatori di demoni | 48,1% |

| Sfida | Vince il primo |
|---|---|
| Ciurma – Shinobi | 49,2% |
| Ciurma – Saiyan | 50,2% |
| Ciurma – Cacciatori | 52,2% |
| Shinobi – Saiyan | 51,7% |
| Shinobi – Cacciatori | 51,7% |
| Saiyan – Cacciatori | 52,0% |

- **Carte che cadono nel turno in cui entrano: 10%.** Oggi sono il 22%, ed era il caso di Sanji «sparito». Ora quando succede si vede il perché: più nemici della corsia colpiscono la stessa carta, uno dopo l'altro.
- **Come finiscono le partite:** il 65% con due basi distrutte, il resto ai punti al turno 12. Durata media 11 turni.
- **Perché le basi hanno 14 di vita e non 24.** Ora le carte proteggono la base finché sono in piedi. Con 24 di vita il 76% delle partite finiva ai punti; con 14 si torna al 65% di partite chiuse distruggendo le basi.
- **Prova carta per carta:** ho tolto a ogni carta, una alla volta, la passiva o l'attiva, ridandole la Vita del budget. Nessuna abilità sposta il suo mazzo di più di 4–6 punti, e le poche che lo facevano sono state ritoccate di 1–2 Vita (Ace, Muichiro, Katakuri, Trunks, Kokushibo e altri). Questa prova è stata fatta con la regola dei colpi di prima: la ripeto quando approvi le regole.
- **Chi ha l'iniziativa al primo turno** vince il 49,1% delle volte: nessun vantaggio.
- **Limite di queste misure:** la CPU non gioca come una persona. Le cifre dicono che nessun mazzo e nessuna carta stravince, ma la prova vera è una partita tra te e un amico.

## Cosa resta da fare, se dici sì

1. **Prima la tua lettura.** Correggi i personaggi che non ti tornano: ruolo, poteri, nomi delle tecniche. Dopo ogni correzione rimisuro.
2. **Motore nuovo sul sito.** Il prototipo è già scritto e provato (`backend/app/duello/basi2.py`, CPU in `ai_basi2.py`, misure in `scripts/misura_basi2.py`). Va collegato alla partita vera, contro la CPU e contro un amico, al posto delle regole di oggi.
3. **Arena aggiornata.**
   - Su ogni carta: Attacco, Difesa e Vita.
   - Il turno che si scopre a fasi, con il numero del danno che vola sopra la carta colpita.
   - Il segnalino dell'iniziativa.
   - L'icona «Abilità» con il nome della tecnica.
4. **Ritratti nuovi:** quelli di Gear 4 e Re degli Inferi da rifare, come già detto.
