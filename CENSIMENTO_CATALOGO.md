# Censimento del catalogo e revisione del roster

Ultimo punto del piano del Duello. Tre documenti:

- **questo**: cosa dicono i numeri e cosa propongo;
- `CENSIMENTO_CATALOGO_DATI.md`: le tabelle complete (valore degli effetti, 42 gruppi di
  doppioni, 32 amicizie, 38 rivalità, le 36 famiglie, i 249 personaggi senza varianti), generate
  da `scripts/censimento_catalogo.py` (dalla cartella backend:
  `uv run python ../scripts/censimento_catalogo.py`, circa 10 minuti con 1000 partite per misura);
- `CENSIMENTO_PROPOSTE.md`: forme candidate (24 per le famiglie esistenti, 49 per i personaggi
  senza varianti) e 15 funzioni di ingegno, sostegno o tecnica. **Serie e arco vengono dalla
  conoscenza delle opere e vanno verificati**: ogni riga indica la voce della wiki da controllare.

**Come sono fatte le misure.** Motore vero del Duello (regole di base), CPU euristica, mazzi di
prova da 8 carte (sei «fanti» senza effetti, un attaccante da 3, le carte in esame), 1000
partite per misura, ogni seme giocato due volte a lati invertiti: due versioni uguali danno
esattamente 50, lo scarto casuale è di circa ±3 punti. I numeri dicono come gioca la CPU, non le
persone: servono a scegliere cosa provare al tavolo, non a decidere da soli.

## Il catalogo in numeri

325 carte: 285 personaggi base e 40 forme, in 36 famiglie; 249 personaggi senza varianti. Le
carte base si ammucchiano in alto: 200 su 285 costano 4 o 5 energia, solo 30 costano 1-2.

## 1. Voto narrativo, costo e potenza sono la stessa cosa

Oggi la potenza viene solo dal voto (`carte.py`: potenza = (voto − 50) / 4,5) e il costo dalla
potenza. Il voto racconta quanto il personaggio conta nella storia, non quanto picchia: L Lawliet
(95), Makima (95), Light Yagami (94), Shoyo Hinata (93), Erwin Smith (91) sono carte da 5 energia
e potenza 9-10, come Goku in Super Saiyan.

**Proposta.** Separare i quattro valori, come già fa il Duello sperimentale con le sue schede:
il voto resta per asta, album e rarità; costo, potenza e abilità diventano una scheda del Duello
per carta. Per i personaggi forti per ingegno o sostegno: potenza bassa e una funzione che
cambia la partita (sezione 3 di `CENSIMENTO_PROPOSTE.md`). Questo libera anche la parte bassa
della curva, oggi quasi vuota.

## 2. Doppioni effettivi: 42 gruppi, 113 carte

Carte con archetipo, costo, potenza, mossa e passiva identici: in partita cambiano solo nome,
legami e rivalità. Da rivedere per primi:

- **il gruppo da 10**: Lottatore 5⚡ 10, strike + rage. Ci sono Escanor, Gon, Ichigo, Meliodas,
  Natsu e, come forme, Super Saiyan di Goku, Bestia di Gohan, Full Cowl 100% di Midoriya,
  Modalità Assalto di Meliodas e Dragon Force di Natsu;
- **forme identiche alla loro base** nel Duello di base: Meliodas, Natsu, Vegeta, Freezer, Erza,
  Denji. Nel Duello sperimentale le forme hanno già schede proprie: quando queste famiglie
  entreranno lì, il doppione sparisce;
- quattro gruppi da 4-5 carte (Tank 4⚡ 8 stun + armor; Lottatore 4⚡ 7 e 4⚡ 8 strike + rage;
  Mago 5⚡ 10 aoe + armor).

**Proposta.** Ogni carta di un gruppo prende un tratto proprio, scelto dall'opera: per esempio
Escanor cresce a metà partita (il «mezzogiorno»), Gon punta tutto su una corsia, Ichigo ha una
forma. Si comincia dal gruppo da 10.

## 3. Le abilità non valgono tutte uguale

Punti % della carta con l'effetto contro la stessa carta senza (tabella 2 dei dati):

| Effetto | Carte | Costo 2 | Costo 4 | Lettura |
| --- | --- | --- | --- | --- |
| lifesteal | 12 | 73 | 60 | il più forte a costo basso |
| healall | 5 | 70 | 65 | molto forte |
| debuff | 11 | 68 | 67 | molto forte, ed è un effetto «di ingegno» |
| strike | 70 | 66 | 64 | forte, e lo usa un quarto del catalogo |
| aura_atk | 26 | 66 | 63 | forte (sostegno) |
| rage | 48 | 54 | 62 | cresce col costo |
| multi, heal, snipe, stun, drain, aoe, buff, regen, firststrike | | 56-65 | 57-63 | solidi |
| pierce, haste, execute, barrier, armor, energy | | 53-55 | 51-58 | utili ma deboli |
| **dodge, crit, laststand, thorns, revive** | **108** | **50** | **50-51** | **nelle prove non cambiano nulla** |

Le ultime cinque sono 108 carte (dodge da sola 55) che nelle prove non hanno inciso. Le difese
(dodge, laststand, thorns) servono solo se il rivale usa effetti su quella carta, e succede poco;
crit (+magnitudo se è sola in corsia) la CPU non la sfrutta. Una parte va attribuita alla prova
(un solo attaccante nel mazzo, la CPU), ma il segnale è forte: **una carta su tre ha un effetto che
di rado si vede**.

**Proposta.** Rivedere prima le passive a valore zero: crit diventa una scelta visibile («gioca
da sola: +2»), dodge e laststand si legano alle nuove minacce del Duello sperimentale (colpo,
tecniche dichiarate), che le rendono utili. Al tavolo, confrontare ogni nuova abilità con una
sostituta allo stesso costo, un alleato e un avversario, come chiede il piano.

## 4. Amicizie: il legame vale poco e unirli spesso non conviene

Per le 32 coppie (tabella 5): il legame, quando i due stanno nella stessa corsia, vale da +1 a +9
punti. Mettere apposta il secondo amico nella corsia del primo rende però **meno** che lasciarlo
dove la CPU lo metterebbe in 24 coppie su 32 (da −1 a −16 punti); in 3 è indifferente, in 5 conviene di poco. Concentrare due carte da 5
energia in una corsia lascia scoperte le altre due, e +2 a testa non basta a compensare.

- La domanda del piano, **«conviene separare Luffy e Zoro?»**: con queste regole sì, −10 punti a
  unirli; la CPU li unisce da sola solo l'8% delle volte.
- Peggiori da unire: Midoriya + All Might (−16), Killua + Gon e Goku + Gohan (−11).
- Dove unire conviene un poco: Isagi + Bachira e Levi + Erwin (+3), Mash + Finn e Hinata + Kageyama (+2): carte più economiche, che non svuotano le altre corsie.
- **Nessuna coppia è diventata obbligatoria**: con la CPU normale tutte restano tra 50 e 55.

**Proposta.** Per far pesare il legame in una decisione concreta: un effetto che premi stare
insieme senza chiedere di svuotare le corsie (per esempio, il legame vale anche tra corsie
vicine, o dà energia invece di potenza). Al tavolo: stesso mazzo con e senza la coppia, e
annotare quando qualcuno decide di unirli.

## 5. Rivalità: oggi non cambiano nessuna decisione

Per le 38 rivalità (tabella 6), la quota di partite in cui i due rivali finiscono faccia a
faccia è **identica** con e senza rivalità (salvo un caso, 50% contro 52%). Il motivo è nella
regola: la rivalità dà +2 a tutti e due, quindi nella corsia si annulla e il confronto non
cambia. La colonna «Cercare lo scontro» varia molto (27 Light contro L, 78 Shanks contro
Barbabianca), ma dipende da chi dei due è più forte, non dalla rivalità.

**Proposta.** Rendere la rivalità asimmetrica o legata a una scelta: per esempio +2 solo a chi
entra nella corsia del rivale (chi sfida), oppure un bonus a chi vince la corsia dello scontro.
Così cercare o evitare il rivale diventa una decisione. Si prova al tavolo, come le amicizie.

## 6. Censimento delle forme

- **36 famiglie** con 40 forme (tabella 7). Il Duello sperimentale ne ha già schede per Luffy,
  Goku, Vegeta e Naruto.
- **24 forme mancanti** proposte per le famiglie esistenti e **49 forme candidate** per i
  personaggi senza varianti (sezioni 1-2 di `CENSIMENTO_PROPOSTE.md`), tutte con serie e arco da
  verificare.
- **15 funzioni** per personaggi che si distinguono per ingegno, sostegno o tecnica (sezione 3),
  scritte in modo da risolvere un problema che una forma forte lascia aperto. Per esempio
  Urahara annulla un preavviso, Shikamaru ferma salto e scambio, L legge le finte.

## Ordine proposto

1. Verificare i riferimenti di `CENSIMENTO_PROPOSTE.md`.
2. Separare voto e scheda del Duello, partendo dal gruppo di doppioni da 10 e dai personaggi di
   ingegno con voto alto.
3. Rivedere le passive a valore zero (dodge, crit, laststand).
4. Rivedere amicizie e rivalità con le proposte sopra, e provarle al tavolo insieme agli upgrade.
5. Aggiungere le forme a piccoli gruppi, partendo dalle famiglie già nel Duello sperimentale
   (Gear 2 e 3, Super Saiyan 3, Sei Sentieri).

---

# Dopo le decisioni del 7 dicembre 2026

Decisioni: voto per l'asta e scheda del Duello propria per ogni carta; via le forme identiche
alla base; risolvere gli effetti che non contano; amicizie a metà tra combo e sostegno a
distanza; rivalità da chiarire; forme mancanti da inserire; le 15 funzioni prima nel Duello
sperimentale.

## Milestone 56: schede proprie e forme doppione ritirate

Vedi `STATO.md`. Le schede stanno in `backend/data/duello.json`.

## Milestone 57: effetti che non contavano

Nuova misura, con mazzi veri: `scripts/misura_effetti.py` (7 carte a caso dal catalogo più la
carta in prova, stesso mazzo per i due lati, uno con l'effetto e uno senza; 2000 partite).
Nei mazzi veri le difese incontrano gli effetti nemici, quindi la misura è più giusta di quella
coi «fanti». Prima delle modifiche erano a zero critico (48-50), ultima difesa (50),
rianimazione (50) ed esecuzione (50-52); spine e schivata valevano poco (51-54).

| Effetto | Prima | Ora | Nuova regola |
| --- | --- | --- | --- |
| crit | 48 · 50 | 52 · 55 | +m sempre; +2m se è la sola tua carta nella corsia |
| dodge | 54 · 52 | 52 · 54 | +m finché ha la schivata pronta; ignora il primo effetto nemico |
| laststand | 50 · 50 | 55 · 55 | dal turno 5: +m; resiste una volta alla distruzione |
| thorns | 53 · 51 | 62 · 54 | chi entra nella sua corsia perde 1; chi la riduce perde 1 |
| revive | 50 · 50 | 57 · 53 | riprende la prima carta distrutta, altrimenti +1 energia |
| execute | 50 · 52 | 53 · 54 | se il più debole è troppo forte per essere distrutto, perde m+1 |

(prima cifra costo 2, seconda costo 4.) Ultra Istinto, nel Duello sperimentale, tiene la sola
schivata (passiva «schivata», senza bonus): la sua scheda era già tarata.

**Da decidere: il furto di vita (lifesteal) è fuori scala**: 73-74 a costo 2, il valore più alto
di tutto il catalogo. Non dipende dal costo (−1 e +1 a ogni fine turno), quindi conviene
soprattutto sulle carte economiche. Proposta: farlo scattare solo se la corsia sta perdendo, o
limitarlo a m volte. Lo stesso, più leggero, per la barriera a costo 2 (65).

## Milestone 58: amicizie e rivalità

Misure: `scripts/misura_legami.py` (stessi mazzi di prova del censimento, 600 partite per
misura). «Valore» = punti su 100 del mazzo con la coppia contro lo stesso mazzo con una copia
senza legame (50 = il legame non conta; sopra ~60 la coppia diventa quasi obbligatoria).

**Amicizie: il mix tra combo e sostegno a distanza.**

| Regola | Valore medio | Massimo | Unirli apposta |
| --- | --- | --- | --- |
| prima: +2 a testa nella stessa corsia | 51 | 54 | −6 |
| +2 stessa corsia, +1 altrove a tutti e due | 58 | 63 | −10 |
| +2 stessa corsia, +1 altrove, sconto 1 | 60 | 67 | −10 |
| solo combo: +2 stessa corsia e sconto 1 | 54 | 60 | −6 |
| **scelta: +2 stessa corsia, sconto 1, +1 altrove solo a chi arriva dopo** | **57** | **61** | **−8** |

Regola scelta: chi entra quando il suo amico è già in campo prende +1, ovunque; nella stessa
corsia +2 a testa, e il secondo costa 1 energia in meno. La coppia ora conta (57 invece di 51)
senza diventare obbligatoria (massimo 61). Unirli apposta resta in media peggio che giocarli dove
servono (−8): con le carte grosse svuotare due corsie costa più del bonus. È la decisione che il
piano chiedeva, per esempio Luffy e Zoro: separati il bonus è piccolo ma sicuro, insieme è più
grande e costa meno, ma lascia scoperte le altre corsie.

**Rivalità: vantaggio allo sfidante.** Come si vince: dopo il turno 6 ogni corsia va a chi ha
più potenza, e chi ne prende 2 su 3 vince la partita. Il bonus della rivalità è potenza in più
nella corsia, quindi aiuta a prenderla. Prima andava a tutti e due i rivali e si annullava. Ora
va solo a chi arriva dopo nella corsia dove il rivale è già in campo: +3, cioè chi lo sfida.
Chi gioca per primo il proprio rivale rischia di regalare il bonus all'altro; chi aspetta può
sfidarlo.

Effetto misurato: la CPU mette i rivali faccia a faccia nel 50% delle partite
contro il 38% senza rivalità (prima: identico con e senza). Esempi: Tanjiro e
Muzan 70% contro 44%, Light e L 64% contro 36%, Itadori e Mahito 72% contro 46%.

| Rivali eterni | 54 | -15 |
| Monkey D. Luffy + Roronoa Zoro | Capitano e vice | 56 | -11 |
| Son Goku + Vegeta | Rivali saiyan | 56 | -7 |
| Tanjiro Kamado + Zenitsu Agatsuma | Compagni di lama | 60 | -18 |
| Satoru Gojo + Megumi Fushiguro | Maestro e allievo | 57 | -4 |
| Son Goku + Son Gohan | Padre e figlio | 52 | -12 |
| Itachi Uchiha + Sasuke Uchiha | Fratelli Uchiha | 53 | -9 |
| Minato Namikaze + Naruto Uzumaki | Padre e figlio | 53 | -2 |
| Monkey D. Luffy + Portgas D. Ace | Fratelli di mare | 60 | -5 |
| Roronoa Zoro + Sanji | Rivali della ciurma | 59 | -6 |
| Vegeta + Trunks | Padre e figlio saiyan | 59 | -15 |
| Kyojuro Rengoku + Tanjiro Kamado | Maestro e allievo | 58 | -12 |
| Nezuko Kamado + Tanjiro Kamado | Fratello e sorella | 57 | -17 |
| Satoru Gojo + Yuji Itadori | Maestro e allievo | 57 | -6 |
| Kento Nanami + Yuji Itadori | Compagni di missione | 57 | -17 |
| Hinata Hyuga + Naruto Uzumaki | Sguardo e promessa | 60 | -8 |
| Monkey D. Luffy + Sabo | Fratelli di mare | 57 | -11 |
| Toji Fushiguro + Megumi Fushiguro | Padre e figlio | 60 | -5 |
| Killua Zoldyck + Gon Freecss | Migliori amici | 55 | -16 |
| Edward Elric + Alphonse Elric | Fratelli Elric | 61 | -1 |
| Natsu Dragneel + Gray Fullbuster | Litigano ma si fidano | 54 | -15 |
| Asta + Yuno | Amici e rivali | 54 | -8 |
| Izuku Midoriya + All Might | Maestro e allievo | 54 | -20 |
| Levi Ackerman + Erwin Smith | Comandante e braccio destro | 61 | -1 |
| Denji + Power | Compagni di caccia | 52 | +0 |
| Meliodas + Elizabeth Liones | Amore eterno | 59 | -8 |
| Ban + King | Amici e compagni | 60 | -3 |
| Shinra Kusakabe + Arthur Boyle | Compagni di squadra | 59 | -3 |
| Mash Burnedead + Finn Ames | Fratelli di cuore | 58 | -2 |
| Sung Jinwoo + Igris | Maestro e soldato | 59 | +1 |
| Shoyo Hinata + Tobio Kageyama | Il duo bizzarro | 61 | +2 |
| Yoichi Isagi + Meguru Bachira | Compagni di gol | 53 | +3 |

Media A 57.0, massimo 61, unirli in media -7.8

| Rivali | Faccia a faccia | Senza rivalità | Cercare lo scontro |
| --- | --- | --- | --- |
| Naruto Uzumaki – Sasuke Uchiha | 49% | 39% | 52 |
| Son Goku – Vegeta | 31% | 26% | 39 |
| Son Goku – Freezer | 48% | 43% | 44 |
| Monkey D. Luffy – Kaido | 49% | 32% | 46 |
| Roronoa Zoro – Dracule Mihawk | 45% | 35% | 55 |
| Itachi Uchiha – Sasuke Uchiha | 46% | 39% | 53 |
| Tanjiro Kamado – Muzan Kibutsuji | 70% | 44% | 51 |
| Kyojuro Rengoku – Akaza | 61% | 48% | 53 |
| Satoru Gojo – Ryomen Sukuna | 47% | 37% | 50 |
| Satoru Gojo – Toji Fushiguro | 49% | 40% | 55 |
| Naruto Uzumaki – Pain | 50% | 40% | 58 |
| Kakashi Hatake – Obito Uchiha | 32% | 26% | 46 |
| Son Gohan – Cell | 50% | 35% | 56 |
| Trunks – Freezer | 65% | 47% | 58 |
| Monkey D. Luffy – Marshall D. Teach | 50% | 32% | 55 |
| Giyu Tomioka – Kokushibo | 46% | 42% | 32 |
| Yuji Itadori – Mahito | 72% | 46% | 60 |
| Minato Namikaze – Obito Uchiha | 45% | 44% | 52 |
| Shanks – Barbabianca | 48% | 41% | 75 |
| Sanji – Portgas D. Ace | 37% | 27% | 50 |
| Vegeta – Broly | 49% | 45% | 35 |
| Megumi Fushiguro – Ryomen Sukuna | 55% | 43% | 43 |
| Rock Lee – Gaara | 69% | 44% | 56 |
| Zenitsu Agatsuma – Kokushibo | 41% | 29% | 32 |
| Light Yagami – L Lawliet | 64% | 36% | 36 |
| Ichigo Kurosaki – Sousuke Aizen | 46% | 34% | 50 |
| Izuku Midoriya – Katsuki Bakugo | 45% | 29% | 49 |
| Saitama – Garou | 47% | 44% | 50 |
| Eren Yeager – Reiner Braun | 52% | 39% | 62 |
| Hisoka Morow – Chrollo Lucilfer | 53% | 36% | 47 |
| Natsu Dragneel – Zeref | 47% | 38% | 48 |
| Meliodas – Zeldris | 47% | 39% | 51 |
| Shinra Kusakabe – Joker | 50% | 44% | 60 |
| Mash Burnedead – Innocent Zero | 54% | 37% | 27 |
| Yoichi Isagi – Rin Itoshi | 44% | 32% | 38 |
| Rin Itoshi – Sae Itoshi | 41% | 32% | 55 |
| Shoyo Hinata – Kei Tsukishima | 48% | 36% | 64 |
| Tooru Oikawa – Tobio Kageyama | 61% | 38% | 62 |
