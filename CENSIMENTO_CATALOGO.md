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
