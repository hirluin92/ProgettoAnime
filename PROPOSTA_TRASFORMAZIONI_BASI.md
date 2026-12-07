# Trasformazioni nel Duello a basi — proposta (2026-12-07)

Da confermare prima di implementare. Tutti i numeri sono di partenza: dopo l'implementazione si
misurano con `scripts/misura_mazzi_basi.py` e si aggiustano (obiettivi più sotto).

## 1. Chi si trasforma

Due campioni per mazzo (decisione dell'utente), con i valori della milestone 66:

| Mazzo | Campioni (costo ⚡ / potenza) |
|---|---|
| Ciurma | Luffy 5/8, Zoro 5/9 |
| Shinobi | Naruto 5/8, Sasuke 5/9 |
| Saiyan | Goku 6/11, Vegeta 5/9 |
| Cacciatori | Tanjiro 3/6, Zenitsu 3/6 |

Ogni campione ha **una forma per partita**, scelta prima di iniziare (in lobby, accanto al mazzo):
quasi tutti ne hanno due fra cui scegliere. Il rivale non sa quale hai scelto finché non la usi.

## 2. Regole generali

1. **Nuovo ordine «Trasformati»**: è uno dei 2 ordini del turno. La carta che si trasforma quel
   turno non riceve altri ordini, ma colpisce normalmente il suo bersaglio.
2. **Requisiti**: il campione è in campo almeno dal turno prima (Eremita: da due turni) e paghi il
   **supplemento** di energia della forma.
3. **Quando**: la trasformazione avviene all'inizio della risoluzione, **prima dei colpi**: la nuova
   vita conta già in quel turno.
4. **Vita**: la vita sale dell'**aumento** della forma, i danni già presi restano. Un Goku ferito a 5
   che diventa Super Saiyan (+4) sale a 9, non a 15. Il colpo segue la vita, come sempre (75%).
5. **Una volta sola**: non si torna indietro; se la forma cade, è persa.
6. **Forme potenti con annuncio** (Gear 5, Re degli Inferi, Rinnegan, Ultra Istinto, Ultra Ego):
   - turno N: ordine «Annuncia» (uno dei 2 ordini), paghi subito il supplemento; sulla carta
     compare un segno visibile anche al rivale;
   - turno N+1: si trasforma da sola all'inizio della risoluzione, senza spendere un ordine;
   - se nel frattempo la carta cade, l'annuncio è perso con l'energia: **è la contromossa del
     rivale** (concentrare i colpi su chi sta per trasformarsi).
7. **Effetto al trasformarsi** e **passiva nuova**: ogni forma ne ha uno o due (tabella sotto). La
   passiva della forma sostituisce quella della base.
8. **Sull'arena**: lampo di luce del colore della forma sulla carta, nome della forma sul ritratto
   (stessa immagine AniList della base, collegata), riga nel racconto del turno.

## 3. Le forme

| Campione | Forma | Supplemento | Annuncio | Vita | Al trasformarsi | Passiva |
|---|---|---|---|---|---|---|
| Luffy 5/8 | **Gear 4** | +2⚡ | no | +4 → 12 | può balzare in una corsia adiacente con un posto libero | rabbia (+2 se la tua base della corsia è più bassa) |
| | **Gear 5** | +3⚡ | sì | +5 → 13 | 2 danni a ogni nemico della corsia | schivata (il primo colpo va a vuoto) |
| Zoro 5/9 | **Asura** | +2⚡ | no | +3 → 12 | 1 danno alle 3 carte nemiche più forti | colpo critico (+2, +4 se è solo nella corsia) |
| | **Re degli Inferi** | +3⚡ | sì | +4 → 13 | 4 danni al nemico più forte della corsia | perfora (passa difese e armature) |
| Naruto 5/8 | **Modalità Eremita** | gratis | no (2 turni in campo) | +3 → 11 | +1 energia al turno dopo | rigenera (+1 a fine turno, max +3) |
| | **Modalità Kurama** | +3⚡ | no | +4 → 12 | +2 agli altri alleati della corsia | aura (alleati della corsia colpiscono +1) |
| Sasuke 5/9 | **Segno Maledetto** | +1⚡ | no | +3 → 12 | — | colpisce +2, ma perde 1 vita a fine turno |
| | **Rinnegan** | +3⚡ | sì | +4 → 13 | 4 danni perforanti al nemico più forte della corsia | perfora |
| Goku 6/11 | **Super Saiyan** | +2⚡ | no | +3 → 14 | 2 danni al nemico più forte della corsia | rabbia |
| | **Ultra Istinto** | +3⚡ | sì | +3 → 14 | — | schiva il primo colpo **di ogni turno** |
| Vegeta 5/9 | **Super Saiyan Blue** | +2⚡ | no | +3 → 12 | — | orgoglio (+2 se nella corsia c'è un nemico più forte) |
| | **Ultra Ego** | +3⚡ | sì | +4 → 13 | — | più è ferito più colpisce: +1 ogni 3 vita persa |
| Tanjiro 3/6 | **Segno del Cacciatore** | +2⚡ | no | +4 → 10 | 3 danni al nemico di fronte | ultima resistenza (la prima volta che cadrebbe resta a 1) |
| Zenitsu 3/6 | **Dio del Tuono** | +2⚡ | no | +4 → 10 | 3 danni al nemico più debole della corsia | colpisce per primo |

Tanjiro e Zenitsu hanno una sola forma nel catalogo: per loro la scelta in lobby non c'è.

Logica dei numeri: le forme senza annuncio costano +2 e danno circa +3/+4 di vita; quelle con
annuncio costano +3, rischiano di andare perse ma danno di più. Tanjiro e Zenitsu partono bassi e
salgono di più (+4): diventano forti come un campione normale, ma restano sotto Goku e Vegeta.

## 4. Cosa resta fuori (per ora)

- Forme giocate direttamente dalla mano (come nel Duello sperimentale): no, solo evoluzione sul
  campo. Più semplice da capire e da equilibrare.
- Più forme per lo stesso campione nella stessa partita (es. Gear 4 poi Gear 5): no.
- Forme per personaggi che non sono campioni dei mazzi pronti (Gohan, Ichigo, Gojo…): dopo, con i
  mazzi personali.
- Risveglio (chi è in svantaggio sblocca prima l'annuncio): non in questa prima versione.

## 5. Come si verifica

- Misura (CPU che ragiona, che deve saper trasformare e annunciare):
  - i mazzi restano fra **48 e 52** punti, le sfide fra 45 e 55;
  - con le trasformazioni contro senza, ogni mazzo non guadagna più di circa **3 punti** (le forme
    devono essere una scelta, non un obbligo);
  - ogni forma viene usata in almeno 1 partita su 3 in cui il campione è in campo, e nessuna
    forma vince più di 3 punti sopra l'altra dello stesso campione.
- Test: regole (requisiti, annuncio perso se la carta cade, vita con i danni), API, e2e del pulsante
  «Trasformati» e dell'annuncio visto dal rivale.
- Poi prova con persone vere.

## 6. Domande aperte per l'utente

1. Vita alla trasformazione: **i danni restano** (proposta) oppure la forma riparte piena?
2. Scelta della forma: **in lobby, una per campione** (proposta) oppure entrambe disponibili in
   partita?
3. La scelta della forma resta **nascosta al rivale** fino all'uso (proposta)?
