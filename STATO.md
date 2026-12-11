# STATO DEL PROGETTO

Aggiornato: 2026-11-27. **Leggi questo file all'inizio di ogni sessione.** Regole di lavoro in `CLAUDE.md`, specifica in `PIANO_MVP.md`, piano V2 in `PROPOSTA_V2.md`.

## Cos'è
**Inkiri** (prima «Arena Anime»): gioco web d'asta e draft di personaggi anime reali (18 anime, 244 personaggi). Concorrente da superare: Anime Auction Coliseum. L'utente è italiano, Windows 11, vuole che io faccia tutto da solo senza chiedere; tutto il testo in italiano.

## Dove sta online (nessun segreto qui)
| Parte | Dove | Note |
|---|---|---|
| Frontend | Vercel, https://progetto-anime.vercel.app | Si ridistribuisce da solo a ogni push su `main`. Variabili: `NEXT_PUBLIC_API_URL` (tipo Config), `NEXT_PUBLIC_CONTACT_EMAIL`. Modifiche alle variabili o redeploy manuali chiedono il codice 2FA all'utente. |
| Backend | Render piano free, https://arena-anime-backend.onrender.com | **NON si ridistribuisce da solo** (repo collegato come pubblico): dopo ogni push che tocca `backend/` fare Manual Deploy → Deploy latest commit dal pannello (srv-dc3mrgtg1s2s73c3clt0). Si addormenta dopo ~15 min; il risveglio dura ~1 minuto. Esegue `alembic upgrade head` all'avvio. |
| Database | Neon (progetto `arena-anime`, Francoforte) | La password è comparsa in chat: l'utente deve **resettarla** (Roles → neondb_owner) e aggiornare `DATABASE_URL` su Render → Environment. |
| Codice | https://github.com/hirluin92/ProgettoAnime (pubblico) | CI GitHub Actions: tutta verde finora. `gh` installato in `C:\Program Files\GitHub CLI`, già autenticato come hirluin92. |
| Fly.io | app `arena-anime-backend` | **Abbandonata** (serve una carta). Da cancellare. `flyctl` è installato; il login è fatto. |

Commit con identità `-c user.name=hirluin92 -c user.email=hirluin92@users.noreply.github.com` (git non ha identità configurata). Avvisi CRLF di Git su Windows: innocui.

## Fatto
- M1–M9 del `PIANO_MVP.md` + extra: motore, asta server-autorevole in tempo reale, stanze, torneo, Twitch (chat + overlay OBS), partita veloce vs CPU, sfida del giorno, fase di ban, pagine legali/cookie.
- Deploy completo (Vercel + Render + Neon) e funzionante.
- **Grafica V2:** tema arena neon; carte da collezione con rarità (Comune/Rara/Epica/Leggendaria), inclinazione 3D e riflesso; illustrazioni originali generate (`CardArt.tsx`) come ripiego; rivelazione animata dei lotti; recap squadra nel draft; errori leggibili.
- **Immagini vere:** collegate (hotlink, non copiate) dall'API AniList, 99/100 (manca solo Gotenks: su AniList non esiste; Obito Uchiha su AniList è «Tobi», id 3149, immagine aggiunta a mano), via `scripts/fetch_images.py`. Credito in footer e `/info`. Condizioni: **solo uso non commerciale → pubblicità spenta**; il copyright resta degli studi. Aggiornato `CLAUDE.md`.
- **Motore v2** (`backend/app/engine/`): scontro 7 contro 7 a turni (max 10) fino al K.O.; statistiche da archetipo+rating+ruolo+sinergie; mossa speciale a energia piena; passive; legami (duo); sinergie/tratti; fila (prima linea/centro/retrovia). Dati: `backend/data/schede.json` (archetipo, mossa, passiva, tratti, **costo**) e `tratti.json`, generati da `scripts/gen_schede.py` (+ costi da `scripts/balance_v2.py --scrivi`).
- **Bilanciamento:** `cd backend && uv run python ../scripts/balance_v2.py 6000 [--scrivi]` (prezzi) e `balance_v3.py` (affinità). Ultimo esito: ~5,9 turni, K.O. totale 97%, lato A 52%, dev. standard dei residui oltre il rating 0,04. Prezzi 1–12, media 7,2 (budget 50).
- **Scena di combattimento v2:** `components/battle/{BattleScene,Fighter}.tsx`, `lib/battle/{usePlayer,schedule,commentary,labels}.ts`; taglio di scena per le mosse speciali; riepilogo con sinergie e migliore in campo.
- Test: 179 pytest, 15 Vitest, 16 Playwright. `make lint`/`make test` puliti.

## Milestone 10 — Grafica v3 (unita a `main` con la PR #1 il 2026-11-26, online su Vercel)
Fatto: sistema di stile in `globals.css` (aurora animata, grana, pannelli con bordo luminoso, pulsanti con riflesso, `.reveal`/`.float`), font Barlow Condensed + Plus Jakarta Sans (Big Shoulders faceva fallire la CI: `next/font/google queries have exactly one entry`; provare sempre `npm run build` dopo aver cambiato font), `SiteNav` e footer, home riprogettata (hero con carte vere da `/api/quick/options`), draft con barra dei passi e budget, scheda dettagli della carta (pannello al mouse + finestra con pulsante "i" anche su mobile; mosse/passive in italiano da `lib/battle/effetti.ts`, tratti/gruppi da `lib/battle/tratti.ts`), asta come palcoscenico (`TimerRing`, tabellone giocatori), lobby con copia-link, ingresso, 404, torneo con podio, sfida con classifica a medaglie, scontro con introduzione "VS" (Salta la interrompe), banner "Vittoria", suoni (whoosh e fanfara in `lib/battle/sound.ts`). Controllato a 390 px: nessuno scorrimento orizzontale.
Da fare: provare su un telefono vero; suoni ancora sintetici (Web Audio); vedere l'overlay OBS con il nuovo stile durante un'asta reale.

## Milestone 11 — Draft v3 base (PROPOSTA_V3.md, fase 1) — unita a `main` con la PR #3 il 2026-11-26, online (Vercel + Render ridistribuito a mano)
Fatto: affinità continue per ruolo (`backend/app/engine/affinita.py`: tabella archetipo × ruolo, firma, tratti, scarto; limitata a −28…+35 %), abilità legate al ruolo (aura del Capitano/Vice, rigenerazione del Guaritore), 23 forme alternative (`data/forme.json`, id `<base>--<forma>`), mazzo deterministico + mani da 5 senza ruolo + 2 rilanci + carta misteriosa + scambio finale (`backend/app/draft.py`, `quick.py`), regola anti-blocco (carta ≤ 6 in ogni mano; `lib/draft.ts`), API nuove `GET /api/quick/draft` e `POST /api/quick/play` (picks con `{id, role, hand}` + `swap`), sfida del giorno sulla stessa base (`/api/daily` → campo `draft`), prezzi ricalcolati (media 8,0, **budget 56**), `scripts/balance_v3.py`, interfaccia nuova (`components/QuickGame.tsx`, `components/draft/*`, semaforo di affinità sugli slot). Il vecchio `/api/quick/options` non esiste più.
Ricordare: ogni modifica a `backend/` richiede il Manual Deploy su Render (dashboard.render.com → arena-anime-backend → Manual Deploy → Deploy latest commit; la sessione di Chrome dell'utente è già collegata); il frontend nuovo funziona solo con il backend nuovo, quindi ridistribuire Render subito dopo il merge.
Non fatto di PROPOSTA_V3: tattiche segrete (fase 2), arene/mosse a tempo/combo/stati (3), asta con affinità, missioni, rivalità, formazione (4), draft a specchio, stagioni, XP, PWA (5), Scala e raid (6). L'asta in stanza usa già le nuove affinità nei calcoli, ma non le mostra.

## Milestone 12 — Tattiche segrete (PROPOSTA_V3.md, fase 2)
Fatto: `backend/app/engine/tattiche.py` (assalto > tecnica > guardia > assalto; fasi: turni 1-3, 4-6, 7-10; +15% / −10% di danno; CPU deterministica che legge lo schema), evento `fase` nel replay e campo `tattiche` nel risultato, `simulate(..., tattiche=...)`, API `POST /api/quick/play` e `/api/daily/play` con `tattiche` (3 valori obbligatori), interfaccia "Piano di battaglia" (`components/draft/TacticsPlanner.tsx`), banner e chip di fase nella scena. Le partite vecchie senza tattiche si leggono ancora.

## Milestone 13 — Arene, stati, combo (PROPOSTA_V3.md, fase 3)
Fatto: `engine/arene.py` (6 arene dal seme, mostrate prima del draft e nella scena), stati alterati (bruciatura/veleno/sigillo/corrosione) con eventi `effetti`, evento `respiro` (ultimo respiro), combo dei legami, recupero, hype nello `stato` di ogni evento, scelta *Subito/Trattieni* per la mossa finale (`carica` nell'API), momenti migliori con «Rivedi» (`lib/battle/momenti.ts`, `play(da)`), prezzi ricalcolati (media 7,7). Il simulatore resta equilibrato (6,1 turni, lato A 51%) e ogni arena è tra 40 e 60% per lato (test).
Non fatto: contromossa alle combo; reazioni elementali oltre alla corrosione.

## Milestone 14 — Asta v3 (PROPOSTA_V3.md, fase 4)
Fatto: affinità del lotto in `LotView`/`LotStarted` (stanza), missioni segrete (`engine/missioni.py`, private via messaggio `mission`, svelate nel torneo), rivalità (`data/rivalita.json`, `result.rivalita`), formazioni (`engine/formazioni.py`), fase **piano** delle stanze (`Plan` client→server, `RoomView.plan_deadline`, `RoomSettings.plan_timeout`, `components/auction/PlanView.tsx`), torneo con arena/tattiche/carica/formazione/missioni (`_run_tournament` in `rooms/manager.py`), partita veloce e sfida con missione e formazione. I test che simulano stanze devono mettere `room.settings.plan_timeout = 0` oppure consegnare i piani; gli e2e cliccano `plan-ready`.
Non fatto: voto della chat Twitch per le tattiche (la chat usa un piano predefinito).

## Milestone 15 — Profilo e app installabile (PROPOSTA_V3.md, fase 5a)
Fatto: `backend/app/profilo.py` (tabelle `profiles`, `profile_days`, `season_scores` + migrazione `c9e2f1a07b34`; XP e livelli, 8 obiettivi con 3 al giorno, collezione, stagione = mese; API `/api/profile`, `/api/collection`, `/api/season`; `profile_id` opzionale in `/api/quick/play` e `/api/daily/play` → campo `premio`), pagina `/profilo`, pannello ricompensa a fine scontro (mostrato solo a battaglia finita, per non svelare l'esito), chip del livello nella barra, nome della sfida precompilato, PWA (`app/manifest.ts`, `public/sw.js`, `public/offline.html`, icone generate da `scripts/gen_icons.py`). Il profilo è anonimo: chi cancella i dati del browser lo perde (nessun account). Nessuna notifica push.
Da fare: 5b (draft a specchio, tabellone a eliminazione, voto Twitch per le tattiche), fase 6 (Scala e raid).

## Milestone 16 — Specchio, tabellone, voto Twitch (PROPOSTA_V3.md, fase 5b)
Fatto: `RoomSettings.modalita` (`asta` | `specchio`), `formato` (`girone` | `eliminazione`), `pick_timeout`; fase `draft` con `rooms/specchio.py` (messaggio client `pick`, `RoomView.draft`); `tournament.primo_turno/build_eliminazione` (MatchRef con `bye`, `TournamentView.formato/campione`); `twitch/votes.py` con `ChatPlan` (comandi del piano), `RoomView.chat_plan`; interfaccia `SpecchioView`, tabellone nel `Tournament`, `ChatPlanVotes` (stanza e overlay). `PlayerView.slot_aff` per mostrare la potenza nello slot.
Non fatto: notifiche push; specchio con più di 2 giocatori; fase 6 (Scala e raid).

## Milestone 17 — Scala e raid (PROPOSTA_V3.md, fase 6)
Fatto: `backend/app/scala.py` (`/api/scala/start`, `/{id}/fight`, `/{id}`; corse in memoria con scadenza di 2 ore; `engine/assegnazione.py`; bonus di squadra nel motore: `Team.bonus_atk/hp/dif`, `energia_iniziale`, `scudo_iniziale`, `boss_hp/boss_atk`), colonna `profiles.best_scala` (migrazione `d4a8b6c2e915`), pagina `/scala` (`components/ScalaLadder.tsx`), raid (`RoomSettings.modalita = "raid"`, `boss`, `difficolta`, fase `raid_result`, `RoomView.raid`), `RaidResultView`. Gli e2e ripartono da un database pulito (`playwright.config.ts` cancella `e2e.db`: `create_all` non aggiorna le tabelle esistenti).
Non fatto: boss a fasi con punto debole, ricompense dei raid nel profilo, notifiche push, account veri.

## Milestone 18-19 — Duello a corsie (PROPOSTA_V4.md)
Nuova modalità `/duello` (stile Snap): 8 carte, 3 corsie con luogo, 6 turni, energia = turno, giocata segreta in contemporanea, vince chi prende 2 corsie su 3. Backend: `app/duello/{carte,luoghi,motore,ai}.py` (motore puro, 26 effetti, CPU facile/normale/difficile), `app/duello_api.py` (`/api/duello/draft|start|{id}|{id}/turno`, partite in memoria 2 h, premio XP al profilo via `assegna_premio_duello`). Frontend: `components/duello/*`, `lib/duello.ts`, regole mostrate la prima volta (localStorage). Taratura: `scripts/balance_duello.py` (euristico batte casuale ~77% a mazzo uguale, simulato batte euristico ~73-87%; carte forti vs deboli a pari bravura ~22%, bravura batte carte). Test: `tests/test_duello_motore.py`, `tests/test_duello_api.py`, `e2e/duello.spec.ts`.
Il vecchio 7v7 resta finché non lo si approva da togliere. Prossimi: M20 rompicapo del giorno + ELO, M21 asta -> torneo di duelli, M22 Scala roguelike, M23 raid a corsie, M24 rifinitura (suoni, mobile, rimozione 7v7). Tutorial interattivo vero e animazioni di rivelazione per corsia ancora da fare (ora: didascalia a ogni carta svelata).

## Milestone 20 — Rompicapo del giorno ed ELO (Duello)
`/duello/giorno`: stesso mazzo e stessa CPU (normale) per tutti, un tentativo a nome, stelle 0-3 (sconfitta/pareggio/vittoria/vittoria 3-0) e classifica per stelle poi margine (tabella `duello_giorno`). ELO nel profilo (`profiles.elo`, 1200; avversario CPU 1000/1250/1500, K=24), mostrato nel premio e nel profilo. Migrazione `e1f7a9b3c5d2`. Nel draft compare il costo totale del mazzo contro le 21 energie della partita: la CPU gioca più carte perché il suo mazzo ha una curva bassa (non è un bug del motore).

## Milestone 21 — Veloce migliorato
Tattiche scelte una fase alla volta (`POST /api/quick/fase` simula solo le prime fasi, deterministico, senza rivelare le scelte future della CPU; solo nella Veloce via `fasiLive`), resoconto di fase (`FaseReport`), riga di spiegazione per colpo (`engine/spiega.py`), «perché è andata così» nel risultato (`perche` in `PlayResponse`), scontro a ×2 di default, pulsante Condividi (`ShareButton`, replay `/partita/{id}`). Bonus/malus tattiche alzati a +25%/−15% (misurato con `scripts/balance_veloce_tattiche.py`: la lettura della CPU vale ~+6 punti di vittorie sul caso: l'abilità qui resta moderata, la profondità vera sta nel Duello). Carica, formazione e scambio si bloccano dopo la fase 1.

## Milestone 22 — Torneo a duelli (stanze)
Nelle stanze l'host sceglie «Combattimento: Duello a corsie» (`settings.regole = "duello"`, `turno_duello` 10-90 s). Dopo l'asta/draft il piano di battaglia si salta e parte la fase `duelli`: `app/rooms/duelli.py` (`TorneoDuelli`, puro, senza rete) fa giocare in parallelo tutti i duelli della giornata (girone o eliminazione con bye); il mazzo è fatto dai 7 acquistati; mosse segrete, turno risolto quando entrambi consegnano o allo scadere (gioca la CPU euristica); la chat e i bot giocano con la CPU. Messaggi: client `duello_mosse`, server `duello` (privato: plancia dal proprio punto di vista, mano, eventi). Frontend: `DuelliView`, `DuelloBoard` (estratto da `DuelloGame`, riusato). I duelli non hanno replay (`match_id` vuoto). Non ancora: voto della chat sulle mosse (la chat ora gioca la CPU), missioni nei duelli. Il combattimento «classico» resta il predefinito finché non si toglie il 7v7.

## Milestone 23 — Account
Registrazione con nome utente + password (`app/account.py`, hash scrypt con sale, limite di 5 tentativi falliti per 10 minuti per IP+utente, in memoria) e codice di recupero mostrato una sola volta; colonne `username`, `pw_hash`, `recovery_hash` su `profiles` (migrazione `f2a8c4d6e1b9`). Il profilo anonimo del dispositivo diventa un account (nessuna perdita); da un altro dispositivo si accede e si riceve lo stesso profilo. UI in `/profilo` (`AccountPanel`). Non c'è ancora Google né link via email: servono un client Google e un servizio email creati dall'utente (chiavi solo in `.env`). Limiti noti: il tetto ai tentativi è per processo (si azzera al riavvio); l'id del profilo resta un segreto portatore per le partite.

## Milestone 24 — Album e mazzi personali
`/album`: tutte le 123 carte con filtri (anime, rarità, solo possedute), possedute a colori e le altre in grigio, mazzi personali (fino a 5, 8 carte tue; tetti: max 2 leggendarie, 4 tra epiche e leggendarie, costo totale 30; colonna `profiles.mazzi`, migrazione `a1c3e5b7d9f2`). `app/album.py` (`errori_mazzo` valida lato server). `/duello` ha la scheda «Mazzo personale» (`POST /api/duello/start-personale`): dà XP e collezione ma NON cambia l'ELO (il ranked resta sempre a draft). La collezione si riempie giocando a draft. Strumento solo-sviluppo: `POST /api/dev/regala-carte/{profile_id}` (DEV_TOOLS=1) per i test e2e. Nav: Album aggiunto; sotto 640 px si nascondono Veloce, Sfida e Info.

## Milestone 25 — Crediti e pacchetti
Crediti SOLO guadagnati giocando (metà degli XP di ogni partita; mai acquistabili con denaro: vincolo AniList non commerciale e rischio legale per i minori). `app/pacchetti.py`: Base 100 (3 carte), Argento 250 (4, ≥1 Rara), Oro 600 (5, ≥1 Epica), Leggendario 1500 (5, ≥1 Leggendaria); probabilità per carta pubbliche in `GET /api/pacchetti` e mostrate in `/negozio`; leggendaria garantita ogni 30 pacchetti (`profiles.pity`); doppioni → crediti (10/25/60/150). Colonne `crediti`, `pity`, `pacchetti_aperti` (migrazione `b2d4f6a8c0e1`). Apertura carta per carta con animazione. Test statistici sulle probabilità e sulle garanzie. Il dev-endpoint `regala-carte` dà anche 1000 crediti.

## Milestone 26 — Ranked a leghe
`/ranked`: serve un account. Bronzo→Campione, 5 leghe × 4 divisioni da 50 punti (MMR da 700 a 1700), MMR iniziale 1000, 5 partite di piazzamento (K 48, poi 24), obiettivi settimanali (5/10/15 partite → 100/150/250 crediti, una volta a settimana), classifica degli account dopo il piazzamento. Ogni partita parte da un draft nuovo (stesso seme/mani del server); l'avversario è un «fantasma»: il mazzo draftato da un altro giocatore di MMR vicino (±250, i più recenti, max 6 per profilo), guidato dalla CPU (difficile da 1300 in su), o uno «Sfidante» generato se non ce ne sono. Il flusso usa le stesse API turno del Duello (`Partita.ranked`). Tabelle `ranked_ghosts`, `ranked_settimane` e colonne `profiles.mmr`, `ranked_partite` (migrazione `c3e5a7b9d1f3`). Non ancora: 1 contro 1 dal vivo, ricompense di fine stagione, anti-farming oltre all'obbligo di account. Il vecchio `elo` (contro livelli CPU) resta separato dall'MMR.

## Milestone 27 — La Scala roguelike (duelli)
`/scala` ora è la Scala a duelli (`app/scala_duelli.py`, `DuelloGame scala`): draft di 8 carte, poi fino a 12 gradini; dopo ogni vittoria si sceglie 1 premio su 3 (2 carte nuove, mazzo max 12: a mazzo pieno sostituisce la più debole; 1 rinforzo +1 potenza a una carta, max 13). Avversari: mazzo bilanciato + bonus potenza (+1 ogni 3 gradini, boss ogni 4 con +2), CPU facile→normale→difficile. La corsa è in memoria (2 h); XP, crediti e record `best_scala` si pagano a fine corsa con `assegna_premio_scala`. Il vecchio 7v7 (`app/scala.py`, `ScalaLadder`, `QuickGame` per /veloce e /sfida) resta ma la Scala non lo usa più: da rimuovere nella pulizia.

## Milestone 28 — La chat vota le mosse nei duelli
Nelle stanze streamer con «Duello a corsie» la chat gioca un giocatore: a ogni turno `TorneoDuelli.piani_chat` propone 3 piani validi (A Equilibrato = euristica, B Tutto in una corsia, C Prudente) e la chat vota con `!a`, `!b`, `!c` (un voto per utente, vale l'ultimo; parità: sorteggio dal seme; nessun voto: piano A). Il turno della chat si risolve allo scadere del timer (gli altri giocatori aspettano). `RoomView.chat_duello` mostra opzioni e voti in diretta (`ChatDuelloVoti`, anche nell'overlay OBS). Testato con unit test e `feed_message`; nessun e2e dedicato (il test streamer esistente resta quello dell'asta).

## Grafica, album e pacchetti (PR #25-#27, 2026-11-27)
Bonus di registrazione: 100 crediti una sola volta (`account.BONUS_REGISTRAZIONE`). Bustine disegnate in SVG (`components/negozio/PackArt.tsx`) e apertura con strappo del mouse + carosello 3D delle carte (`PackOpening.tsx`, ispirata a come lo fa Auction Coliseum, nulla copiato). Album a libro (`components/album/Binder.tsx`, `AlbumSlot.tsx`): copertina, un capitolo per anime, tasche 3×3 numerate con sagome sfocate, pagine che si sfogliano in 3D (doppia pagina da lg in su, una sola sotto). Grafica: font-size fluido, corsie del Duello a tema (`lib/luoghiTema.ts`), emblemi di lega, icone SVG al posto delle emoji (`components/Icon.tsx`, `Medaglia`). Prestazioni: sfondo statico, niente `backdrop-filter`/blend-mode/blur a schermo intero (da 190 a 17 ms per frame). Home: hero sul Duello, stanza amici in una sezione a parte.

## Milestone 30 — Sfide a quiz: Animedle
`/sfide` raccoglie le sfide del giorno. Animedle (`app/quiz/animedle.py`, `app/quiz_api.py`, `AnimedleGame.tsx`): si indovina un anime dagli indizi (anno, episodi, voto, studio, generi, formato, origine, stagione), 8 tentativi. Del giorno: bersaglio per data (sha256), tabella `quiz_giorno` (migrazione `d5f7b9c1e3a4`), crediti 45−5 per tentativo (min 10) + bonus serie fino a +25, una volta al giorno per profilo; in allenamento: token firmato (HMAC, `QUIZ_SECRET` o casuale). Dati: `scripts/fetch_quiz_data.py` scarica 600 anime e 500 personaggi da AniList in `app/quiz/data/*.json` (metadati; immagini solo collegate). Per le serie in corso gli episodi vengono dal prossimo episodio in onda.

## Milestone 31 — Scorcio e Chi è?
Giochi a immagine (`app/quiz/zoom.py`, `ZoomGame.tsx`): un dettaglio ingrandito e sfocato del banner di un anime / del ritratto di un personaggio che si scopre a ogni errore, con indizi sbloccati (anno, origine, studio, generi / ruolo, genere, anno, iniziale). 6 tentativi, crediti 40−6 per tentativo. Stessa meccanica delle sfide del giorno (tabella `quiz_giorno`, `gioco` = scorcio|personaggio|sigla).

## Milestone 32 — Quiz tra amici
Modalità «Quiz sugli anime» nelle stanze (`app/rooms/quiz.py`, `QuizRoomView.tsx`): domande a tempo (tipi scorcio, personaggio, indizi, sigla, o misto), l'immagine/gli indizi si svelano col passare del tempo (6 livelli), punti 100 + tempo restante (fino a 100) + bonus 50/25/10 ai primi tre, blocco di 4 s dopo un errore, pausa di 6 s con la soluzione, classifica finale e «Torna alla lobby». Messaggi `quiz_risposta`, `quiz_lobby`, `quiz_esito`; la soluzione non viaggia mai prima della fine della domanda. Endpoint di sviluppo `/api/dev/quiz-soluzione/{code}` (solo `DEV_TOOLS=1`) per l'e2e. Il test WebSocket con il gestore globale si blocca dopo `test_load` (che sostituisce `manager`): i test di stanza usano un `RoomManager` locale. Non fatto: la chat Twitch non risponde al quiz.

## Milestone 33 — Sigle (Songless)
`scripts/fetch_sigle.py` cerca 74 sigle su iTunes/Apple Music (Search API) e le abbina agli anime (`app/quiz/data/sigle.json`: anteprima di 30 s ospitata da Apple, mai copiata; abbinamenti rifiutati a mano in `SCARTA`). Sigla del giorno e domande «sigla» nelle stanze: si ascoltano 1, 2, 4, 8, 16, 30 s dopo 0…5 errori (`Ascolto.tsx`), indizi tipo/anno/artista/studio/generi. DA VERIFICARE con il titolare dei diritti/condizioni Apple: uso delle anteprime in un'app pubblica (oggi uso non commerciale, con credito «Anteprime audio di Apple Music»).

## Milestone 34-36 — Quiz: salta, indizi, stessa serie, quiz musicale, impostazioni
M34: «Salta» (conta come tentativo) in sigla/scorcio/chi è e indizi progressivi in Animedle (iniziale dopo 3 errori, copertina sfocata dopo 5, parole del titolo dopo 6). Risultato in una finestra (`RisultatoPopup`), indizi in alto. «Stessa serie»: `scripts/fetch_quiz_data.py` raggruppa le stagioni (PREQUEL/SEQUEL/PARENT/SIDE_STORY, campo `serie`): una risposta sbagliata ma di un'altra stagione lo dice (`stessa_serie`; nel quiz di stanza blocco 2 s invece di 4). M35: nelle domande «sigla» delle stanze: anime = punteggio pieno, solo titolo del brano 50%, solo artista 40%, una volta ciascuno; serie di domande indovinate di fila +20 per ogni precedente (max +100); `/api/quiz/sigle/elenco` per cercare brani e artisti. M36: finestra «Impostazioni della partita» (`ImpostazioniQuiz.tsx`, si apre scegliendo il quiz): giochi, round 3-30, durata anteprima 5-30 s, loop/una volta (i giocatori lo cambiano durante la partita), tempo per rispondere fino a 10:00 (mm:ss), cosa si indovina (tutto / anime / titolo / artista). Stanze fino a 20 giocatori (`MAX_PLAYERS`). Sigle: 160 brani su 88 anime (`scripts/fetch_sigle.py` + `scripts/sigle_extra.py`; abbinamenti rifiutati a mano elencati in `SCARTA`; per aggiungerne si scrive la tupla in `sigle_extra.py`, si rilancia lo script e si ricontrolla a mano l'elenco: Apple dà i titoli in giapponese e un brano sbagliato passa facilmente). Trappole: Playwright non compila i cursori `range` (usare `impostaCursore` in `e2e/helpers.ts`); i modali devono stare sopra il banner cookie (`z-[60]`).

## Quiz senza ripetizioni e ricerca per serie (2026-12-05)
Segnalazione di un amico del committente: «escono spesso le stesse cose». Causa: tra i 300 anime sorteggiabili le serie sono solo 200 (My Hero Academia e Demon Slayer 7 voci ciascuna) e si risponde con il nome della serie, quindi una serie lunga usciva fino a 7 volte più spesso; in più l'allenamento non ricordava nulla e il bersaglio del giorno era un sorteggio indipendente per data. Ora (`app/quiz/scelta.py`, funzioni pure):
- **Allenamento:** il browser ricorda i token delle ultime 400 partite per gioco (`localStorage` `quiz-visti-<gioco>`, `leggiVisti`/`segnaVisto` in `lib/quiz.ts`) e li manda a `POST .../nuovo` (`visti`); il server sorteggia prima la serie e poi la stagione, escludendo le serie già uscite (per «Chi è?» i personaggi). Uscito tutto, dimentica la metà più vecchia. Senza corpo funziona come prima.
- **Del giorno:** da `GIRO_DA = 2026-12-06` (`animedle.py`) ogni serie esce una volta per giro (giro lungo quanto le serie, ordine mescolato col segreto, stagione diversa a ogni giro). I giorni precedenti non cambiano. Non gestito: a cavallo tra due giri la stessa serie può capitare vicina.
- **Quiz di stanza:** una serie una volta sola per partita, e non torna nelle partite successive della stessa stanza (`room.extras["quiz_visti"]`).
- **Ricerca** (`AnimeSearch.tsx`): `/api/quiz/anime/elenco` porta `serie`; tra i suggerimenti resta una voce per serie (prima chi ha proprio quel titolo, poi la più conosciuta che contiene il testo: «Dragon Ball» mostra Dragon Ball, non Dragon Ball Z) e una serie già provata sparisce del tutto. Con un server vecchio (senza `serie`) la ricerca resta com'era.

## Revisione con due revisori indipendenti (PR #37-#46, 2026-11-27)
Dopo le sigle (177 su 93 anime), il volume funzionante da telefono (Web Audio, `Ascolto.tsx`) e il **conto alla rovescia di 3 s** prima di ogni domanda del quiz tra amici (`PREPARAZIONE` in `rooms/quiz.py`: tutti partono insieme e l'audio ha il tempo di caricare), due revisori (modello più capace, in sola lettura) hanno controllato codice e grafica. Fatto, con test:
- **Crediti:** tetto di 30 partite premiate al giorno per profilo (`TETTO_PREMI_GIORNO`, colonna `profile_days.premiate`, migrazione `a7c9e1b3d5f6`); nessun premio al Duello se non si è giocata una carta; blocco di riga (`with_for_update`) sulle scritture di crediti/collezione.
- **Quiz del giorno:** `arrenditi` senza profilo risponde 422; il bersaglio del giorno dipende da un segreto del server (`app/quiz/segreto.py`: `QUIZ_SECRET` o derivato da `DATABASE_URL`). Endpoint di sviluppo `/api/dev/quiz-giorno/{gioco}` per gli e2e.
- **Quiz di stanza:** domande diverse a ogni partita nella stessa stanza; invio ai client con tempo massimo (3 s); canale streamer validato.
- **Account/Server:** IP reale dietro il proxy (`--proxy-headers`), pulizia dei tentativi falliti; un blocco per partita del Duello.
- **Ranked:** la sconfitta si registra a inizio partita e si corregge a fine (abbandonare costa MMR). **Scala:** la corsa riprende se il duello scade.
- **Grafica:** barra in basso su telefono (+ «Altro»), Album senza scorrimento orizzontale, finestre/tendine opache (`.panel-solido`), pulsante spento grigio, Duello con mano fissa in basso e carte compatte (`DuelloCard mano`), griglia Sfide 3+2, Animedle con caselle neutre e generi in italiano, «Ciao, nome» al posto del solo nome, Lobby con «Avvia» attivo da 2 giocatori, Ranked senza pulsanti spenti, indice in Info.
- **Non fatto (idee dei revisori):** giorno/settimana in ora italiana (serve `tzdata` nell'immagine), limite di richieste per IP, id interno al posto dell'id AniList negli URL dei quiz a immagine (l'id AniList nell'URL rivela la risposta: non mettere premi alti), Veloce a due colonne, nuovo disegno unico delle carte, direzione artistica «copertina di rivista manga notturna» (tre colori con ruolo fisso, retini e tagli diagonali), schermata finale del Duello a tutto schermo, QR per l'invito, rarità dell'Album più rare.

## Redesign «Inchiostro e carta» (ramo `feat/redesign-fable`, 2026-11-27, NON ancora unito né online)
Rifatta tutta la grafica del frontend (nessuna modifica al backend). **Nome deciso dal committente: Inkiri.** Prima di andare online restano da confermare l'aspetto e il nome della moneta («sigilli»), e da fare i controlli fuori dal codice elencati sotto.

### Direzione artistica
- **Idea:** una tavola di manga stampata di notte. Nero d'inchiostro, bianco carta, un solo colore d'azione. Niente bagliori, sfocature o gradienti morbidi: tratto netto, ombre piene e sfalsate, retini e linee cinetiche. Il manga è la grammatica (vignette, didascalie, balloon, onomatopee, fuori registro), non un costume.
- **Personalità:** diretta, sportiva, un po' sfacciata. Parla poco e in grande. Ogni schermata ha una sola azione rossa.
- **Colori con un ruolo fisso** (`app/globals.css`, `:root`): inchiostro `--bg #0e0d10` (fondi), carta `--carta #f3ecdd` (testi, superfici stampate, **selezionato**), vermiglio `--rosso #e0301f` (**solo l'azione principale** e il marchio; come testo su nero si usa `--rosso-chiaro #ff5a45`), giallo `--giallo #ffd21f` (premi, energia, sigilli, leggendarie), ciano `--ciano` (informazione e fuoco della tastiera), verde/rosso (esiti, tu/avversario). Ogni modalità ha il suo colore di dorso in `--accent` (Duello vermiglio, Ranked viola, Sfide ciano, Album verde, Negozio giallo, Veloce arancio, stanze magenta): lo imposta `ModoSfondo` con `data-modo` sul body e colora retino di fondo, occhielli, ombre delle vignette vive.
- **Tipografia** (`app/layout.tsx`, `next/font/local`, file in `app/fonts`): **Anton** per titoli e pulsanti (stretto, alto, corsivo sintetico sui titoli: testata di rivista), **Dela Gothic One** (classe `.num`) per numeri e onomatopee, **Zen Kaku Gothic New** per i testi. Dopo aver toccato i font provare sempre `npm run build`.
- **Forme:** angoli 5 px (i `rounded-*` di Tailwind sono ridefiniti in `@theme`), bordi 2 px, ombre piene (`4px 4px 0`), tagli diagonali (titoli su striscia di carta `.testata h1` / `.striscia`, voce attiva del menu, targhe delle carte). Pulsanti «a targa»: lo spessore sotto si schiaccia al tocco; lo spento è un retino a righe tratteggiato.
- **Texture e motivi (tutti CSS/SVG originali):** `.retino` (puntini), `.cinetiche` ed `.esplosione` (linee dal centro), `.onoma` (onomatopea gialla col fuori registro rosso), `.balloon`, `.vuoto` (stato vuoto), `.scheletro` (caricamento), `.barra` (avanzamento a righe), `.passi` (elenco a caselle), `.riga` (classifiche), `.saldo`.
- **Movimento:** 120 ms ai tocchi, 320 ms alle carte, 700 ms solo a premi e rarità. Solo `transform`/`opacity`. Entrate a scatto (`.reveal`, `.colpo`). Momenti forti: cambio di tavola tra le pagine (fascia d'inchiostro, `CambioTavola` in `SiteNav.tsx`), finale del Duello a esplosione con l'onomatopea, apertura delle bustine (strappo, retro, onomatopea della rarità, linee cinetiche), sigillo che gira quando il saldo cambia. `prefers-reduced-motion` spegne tutto.
- **Stemma** (`components/Logo.tsx`, `lib/stemma.ts`): un timbro vermiglio tagliato in due da una lama di carta (vedi «Stemma di Inkiri» più sotto). Icone e favicon si rigenerano con `node scripts/icone.mjs` (dentro `frontend/`).
- **La carta** (`components/carta/Carta.tsx` + blocco «LA CARTA» in `globals.css`): un solo disegno per tutto il sito, in em legati alla larghezza (container query): misura `piena` (con riquadro di carta per gli effetti), `mano`, `mini` (corsie). Costo in un rombo giallo, potenza su targa nera inclinata (verde/rossa se modificata), nome su striscia di carta, rombi della rarità. Rarità: Comune grigio piatto, Rara ciano con retino, Epica magenta con linee cinetiche e riflesso, Leggendaria lamina d'oro che scorre, raggi e targa gialla. Retro: `CartaRetro`. `DuelloCard`, `DuelloTile`, `CharacterCard`, `AlbumSlot` la usano tutti.
- **Moneta:** il **sigillo** (`components/Moneta.tsx`): gettone giallo con rombo nero e fendente. I «crediti» nei testi sono diventati «sigilli» (solo in `i18n/it.json`: per cambiare nome basta un trova-e-sostituisci lì; le chiavi e l'API si chiamano ancora `crediti`; i messaggi d'errore del backend dicono ancora «crediti»).
- **Navigazione** (`components/SiteNav.tsx`): Duello · Ranked · Sfide · «Altri modi» (Scala, Veloce, Con gli amici) | Album · Negozio; a destra saldo e profilo, sempre visibili. Telefono: barra in basso Duello, Sfide, Album, Negozio, Menu (pannello con il resto). Bollino giallo sulle Sfide finché oggi non le si è aperte (localStorage `sfide-viste`). Info sta nel footer e nel Menu.
- **Impaginazione cambiata:** Duello con le tre corsie sempre affiancate (anche a 390 px: tutta la partita in uno schermo, regola del luogo al tocco); Album con pagine di carta; Profilo a tessera; Lobby a biglietto con una casella per lettera; Info come pagina di carta numerata; Veloce con la scheda sotto le carte su telefono (prima aprirla spostava le carte sotto il dito).

### Nome: Inkiri
Il nome sta in un solo posto: `APP_NAME` in `frontend/lib/constants.ts` (marchio, titoli, metadati, immagini di condivisione, bustine, album, manifest lo leggono da lì; nei testi di `it.json` si scrive `{app}`). **Il gioco si chiama «Inkiri»**, scelto dal committente il 2026-11-27: *ink* + *kiri* (giapponese per «taglio») = «taglio d'inchiostro», cioè lo stemma. È una parola inventata: tre sillabe, si scrive come si pronuncia, e cercandola non si trova nessun altro gioco (le parole vere come Hanko o Ippon sono occupate da città, judo, aziende). Nomi precedenti: «Arena Anime» (generico), poi «Tenzone» per poche ore (scartato: suona antico). Scartati dopo ricerca: Hanko, Ippon, Sanbon, Hajime, Sakuga, Inkarena, Tavola. **Da fare fuori dal codice:** controllo dei marchi (EUIPO/UIBM, classi 9, 28, 41), dominio (`inkiri.it`, `.gg`, `.app` non risolvevano il 2026-11-27, che non garantisce che siano liberi; `inkiri.com` è registrato), nomi utente sui social. Sempre scriverlo con il descrittore: «Inkiri – gioco di carte anime».

### Stemma di Inkiri
`frontend/lib/stemma.ts` + `components/Logo.tsx` (`SegnoStemma`): un timbro vermiglio tagliato di netto in due, le metà sfalsate lungo il taglio e una lama di carta nel mezzo che esce dai bordi. Versione piena, a una tinta (il taglio è il vuoto) e solo simbolo. Lo usano barra, footer, retro della carta, bustine, stemma del Campione, immagini di condivisione; la moneta ha lo stesso taglio nel rombo. I tracciati sono copiati in `scripts/icone.mjs`: dopo una modifica rilanciare `node scripts/icone.mjs` (favicon, icone PWA, `icon.svg`).

### SEO e velocità (2026-11-27)
- **Metadati per pagina** da `lib/seo.ts` (`meta(chiave, path)`), testi in `it.json` → `seo.*` (titolo, descrizione, h1, og, guida). Indirizzo canonico, Open Graph e Twitter su ogni pagina pubblica; `noindex` su profilo, stanze, replay, overlay, vecchia /sfida, /ranked/gioca.
- **Testo reso dal server:** `components/Guida.tsx` aggiunge sotto ogni gioco «Come funziona» (h2 + 3 paragrafi) e, nelle sfide, le briciole con `BreadcrumbList`. Il caricamento (`Caricamento titolo=…`) mette l'H1 nell'HTML del server. Le pagine `page.tsx` sono componenti server; i giochi restano client (`components/Home.tsx`, `components/sfide/SfideHub.tsx`, `components/VelocePartita.tsx`, `components/quiz/PaginaQuiz.tsx`).
- **Dati strutturati** (`components/JsonLd.tsx`): `WebSite` + `VideoGame/WebApplication` in home, `FAQPage` in /info (8 domande in `it.json` → `faq`), `BreadcrumbList` nelle sfide, `Article` in /come-si-gioca.
- **`app/sitemap.ts`, `app/robots.ts`**; indirizzo base da `NEXT_PUBLIC_SITE_URL` (predefinito: l'indirizzo Vercel). **Quando ci sarà un dominio va impostata su Vercel.**
- **Immagine di condivisione per pagina:** `app/og/[chiave]/route.tsx` (stemma, nome, titolo della pagina, colore della modalità), generate alla build.
- **Pagina nuova `/come-si-gioca`** (regole del Duello per esteso) e collegamenti descrittivi verso ogni sfida da home, footer e menu (`components/LinkSfide.tsx`).
- **Font:** i tre caratteri sono in `frontend/app/fonts` (solo latino, 5 file, ~55 kB) con `next/font/local`. TRAPPOLA: Zen Kaku Gothic New e Dela Gothic One sono font giapponesi; con `next/font/google` generavano 607 regole `@font-face` (CSS da 124 kB compresso) e il precaricamento di ~380 file (4,5 MB a pagina). Non rimetterli da Google.

### Profondità e 3D (ramo `feat/profondita`, 2026-11-27, non ancora unito)
Nato dal parere del committente («troppo pieno e piatto»). Tutto in `frontend/app/profondita.css` (caricato dopo `globals.css`): è un secondo strato, la direzione «Inchiostro e carta» resta.
- **Cinque livelli:** 0 fondo (retino e linee attenuati), 1 `.panel` (lastra: filo di luce in alto, costa scura sotto, ombra corta), 2 `.panel-vivo`/`.panel-hover` (tratto carta, costa più spessa; l'ombra colorata compare solo al passaggio), 3 carte e oggetti (spessore vero), 4 `.panel-solido` (finestre: ombra lunga, riflesso in testa). Ombre sempre piene e sfalsate, mai sfocate.
- **Tasti:** `.btn` con faccia illuminata dall'alto, costa di 5-6 px e premuto che affonda di 4 px.
- **Vetro lucido** (`.vetro`, `.vetro-oro`, `.teca`): gradiente chiaro + filo luminoso + riflesso obliquo, **senza `backdrop-filter`**. Usato solo in cinque punti: saldo in barra, barra in basso del telefono, plancia della mano nel Duello, targa del saldo nel negozio, teche delle bustine. Non aggiungerne altri: è un accento.
- **Oggetti 3D (solo CSS, `preserve-3d`, nessuna libreria):** bustine (`components/negozio/Bustina3D.tsx`: fronte, retro, strati di spessore, luce di volume, riflesso che segue il puntatore, ombra a terra, dondolio), sigillo (`Moneta tre`: due facce, costa, lancio quando il saldo cambia), carte (costa nella tinta della rarità, smusso, `tilt` con lamina che segue il puntatore sulle carte grandi), libro dell'album (pagine di taglio), pila del mazzo nel Duello, biglietto della lobby, stemmi di lega con costa e faccetta, onomatopee e titolo estrusi.
- **Lasciato piatto di proposito:** le miniature in corsia e le carte in mano (piccole e tante: il tilt disturberebbe il tocco), i testi e le guide, le icone di linea, il fondo.
- **Meno roba per schermata:** home con una modalità grande, due medie e cinque tessere compatte (prima otto vignette uguali con retino), tre collegamenti di testo al posto di tre pulsanti nell'hero, tolta la striscia «caratteristiche»; via il retino dalle vignette delle Sfide; blocco «Come funziona» a voce bassa; footer a due colonne su telefono.
- **Misure:** fotogrammi a 16,6-16,7 ms (p95 16,8) con CPU rallentata 4× su /negozio, /duello e home. `prefers-reduced-motion` ferma dondolii e inclinazioni. Nessun sensore di movimento usato (solo puntatore).

### Seconda passata «wow» (ramo `feat/wow`, 2026-11-27, non ancora unito)
Nata dal parere del committente («non mi fa dire wow; icone brutte; non vedo il vetro»). Stile in `frontend/app/wow.css` (terzo strato, dopo `profondita.css`).
- **Simboli a pennello** (`lib/pennello.ts`, generato da uno script: contorni pieni a spessore variabile, punta che si assottiglia, schizzi). `Icon` li usa da solo per i nomi principali (swords, crown, trophy, sparkles, ladder, bolt, cards, coin, music, user, shield, clock, moon): cambiano in tutto il sito. `components/Emblema.tsx` li mette dentro un cerchio d'inchiostro (ensō) nel colore della modalità: è l'emblema grande di schede della home e Sfide.
- **Scena d'inchiostro nella home** (`Tavola` in `components/Home.tsx`): ensō vermiglio, lama con la sua pennellata, schizzi, retino; tre carte che arrivano una dopo l'altra; piani in parallasse col puntatore. Il titolo arriva tagliato in due e si ricompone (`.taglio`).
- **Vetro vero:** barra in alto, barra del telefono e plancia della mano usano `backdrop-filter` SOLO se `html[data-vetro]` (script in `app/layout.tsx`: almeno 4 core, niente «riduci movimento», niente risparmio dati); altrimenti restano opache. Teche delle bustine con riflessi davanti all'oggetto; saldo con riflesso che passa.
- **Lamina olografica** sempre visibile su epiche e leggendarie (non sulle miniature); leggendarie con costa più alta.
- **Apertura bustine:** le rarità alte si fanno attendere (la carta trema coperta), lampo a schermo sulla leggendaria. **Finale del Duello:** pennellata dietro il verdetto.
- **Misura:** 16,6 ms a fotogramma (p95 16,8) scorrendo con CPU rallentata 4× e vetro attivo, su home, negozio e Duello (Chromium, non un telefono vero).
- **Limite dichiarato:** figure umane illustrate (guerrieri, mani) non sono state disegnate: in SVG scritto a mano non raggiungono il livello richiesto. Per quel salto servono illustrazioni di un artista (o immagini prodotte dal committente) da inserire nella scena della home, nelle testate e nelle bustine.

### Idee lasciate come proposte
Mascotte originale; onomatopee anche per ogni carta rivelata in corsia; bollino «premi da ritirare» sul Ranked (serve una chiamata in più); mosaico di ritratti AniList nella home; suoni nuovi; QR nel biglietto della lobby; nomi tematici per le bustine (li decide il backend).

## Più carte: 13 anime nuovi (2026-11-27)
Da 100 a **244 personaggi** (281 carte con le 37 forme: 14 nuove, es. Bankai di Ichigo, Dragon Force di Natsu, Forma Magra di All Might) e da 5 a **18 anime**: My Hero Academia, L'attacco dei Giganti, Fullmetal Alchemist, Hunter x Hunter, Bleach, Death Note, Chainsaw Man, One Punch Man, Spy x Family, Fairy Tail, Black Clover, Evangelion, Cowboy Bebop. I dati stanno in `scripts/nuovi_personaggi.py` (personaggi, schede di combattimento, tratti di squadra, duo e rivalità); `scripts/aggiungi_personaggi.py` li aggiunge a `characters.json`/`duos.json`/`rivalita.json` (idempotente) e `scripts/gen_schede.py` rigenera `schede.json`/`tratti.json` **conservando i prezzi** già misurati. Le immagini sono collegamenti AniList (144 controllati: tutte raggiungibili). Il prezzo («costo» del Veloce) di tutte le carte è stato rimisurato con `balance_v2.py 12000 --scrivi` (media 6,9; correlazione voto/vittorie 0,83); `balance_duello.py` resta sano (primo giocatore 50,6%). Rarità ora: 85 leggendarie, 77 epiche, 57 rare, 25 comuni (prima solo 8 comuni): i pacchetti base danno finalmente carte comuni vere. Tokyo Ghoul non è stato aggiunto (la scheda AniList non risponde). Gotenks resta senza immagine (non esiste su AniList). Obito: su AniList è «Tobi» (id 3149), immagine aggiunta a mano.
Trappola: rigenerare `schede.json` con `gen_schede.py` **senza** conservare i prezzi li azzera (tutto a 6): ora li conserva.

## Da fare (in ordine di valore)
Fatto dal 2026-11-26 (V4, vedi M18-M29 sopra): Duello a corsie, rompicapo del giorno, ELO, Veloce migliorato, torneo a duelli nelle stanze, account, album/mazzi, crediti/pacchetti, ranked a leghe, Scala roguelike, voto della chat, home aggiornata. Online: Vercel (frontend) e Render (backend, deploy manuale) alla data di M29.
0. **Quiz:** chat Twitch che risponde alle domande; più sigle (74 oggi) e più anime nel pool (300 bersagli); Animedle dei personaggi; sigle con altre fonti se Apple non basta; classifica delle serie.
1. **L'utente gioca e riporta** (soprattutto: le partite a Duello, il ranked, la Scala, le stanze con duelli). Ritarare con `scripts/balance_duello.py` e correggere gli effetti più forti/deboli.
2. **Raid a corsie** (ogni giocatore comanda una corsia contro un boss): non fatto; il Raid resta quello 7v7 (richiede di estendere il motore a più mani per lato).
3. **Pulizia vecchio 7v7:** si tengono Veloce (richiesta dell'utente) e il Raid; da togliere quando si vorrà: `app/scala.py`, `ScalaLadder`, la vecchia `/sfida` (`app/daily.py`) e i relativi test/e2e. Rimuovere solo con l'ok dell'utente.
4. **Account:** aggiungere Google e link via email (servono un client Google e un servizio email creati dall'utente; chiavi solo in `.env`). Oggi: nome utente + password + codice di recupero.
5. **Ranked:** 1 contro 1 dal vivo (stanze esistenti), ricompense di fine stagione, protezione anti-farming oltre all'account.
6. **Duello:** tutorial interattivo vero (oggi regole in un riquadro), animazioni di rivelazione per corsia, suoni, missioni segrete nei duelli delle stanze, replay dei duelli.
7. **Qualità:** CI su Postgres (i test usano SQLite); il test e2e `streamer.spec.ts` è instabile in CI (lo stesso commit passa o fallisce); la CI a volte ha runner lentissimi (18+ min): rilanciare con `gh run rerun --failed`.
8. **Persistenza:** stanze, partite del Duello, corse della Scala e sessioni ranked vivono in memoria (un riavvio le perde); salvare su Postgres se serve.
9. **Contenuti e legale:** 123 carte (poche per l'album e i pacchetti: servono più forme/personaggi); dati inventati da rivedere; Obito e Gotenks senza immagine. Monetizzare NON è possibile finché si usano personaggi di terzi e immagini AniList (non commerciale): le strade sono permesso/licenza, o un'edizione con personaggi originali o di pubblico dominio (miti, storia) usando lo stesso motore. Crediti solo guadagnati, mai acquistabili.
10. Cancellare l'app Fly.io; resettare la password Neon.

## Trappole già incontrate (non rifarle)
- Le sostituzioni di testo via script Python con indentazione diversa falliscono **in silenzio** dopo Prettier: usare `Edit` o fare `assert` sul testo cercato.
- Gli escape `\n` dentro stringhe Python generate da heredoc si rompono: preferire `Edit`.
- Vercel rifiuta `NEXT_PUBLIC_*` come "Secret": usare "Config". Una variabile Secret già salvata non diventa Config: va cancellata e ricreata.
- Render legge `.env.example` e precompila `DATABASE_URL` con un segnaposto: controllare che il valore sia quello vero.
- Neon chiude le connessioni inattive: già risolto con `pool_pre_ping`. Il seme delle partite supera 2^31: colonna `BigInteger`.
- L'API AniList risponde 403 senza `User-Agent` e 429 se troppo veloce (limite ~30–90 richieste/min).
- Mai uccidere tutti i processi `node`/`python`: fermare solo le porte 3000/8000 (PowerShell `Get-NetTCPConnection`).
- Le password/stringhe di connessione non vanno mai in file o commit.
- Lo script e2e di Playwright avvia da solo backend e frontend: fermare prima i server locali sulle porte 3000/8000.
- I test automatici non vedono i problemi grafici: guardare sempre le schermate nel browser.
- Layout: dentro un `grid` senza colonne esplicite il contenuto largo allarga la colonna e fa traboccare le carte: usare `grid-cols-[minmax(0,1fr)]`. Per provare 360 px la finestra di Chrome non si restringe: incorporare la pagina in un `<iframe>` largo 360 px (`flex:none`); gli screenshot sono ridotti in scala.

## Comandi utili
- Dev: `docker compose up -d db`, poi backend `cd backend && uv run uvicorn app.main:app --port 8000` (con `DEV_TOOLS=1 TWITCH_READER=0`) e frontend `cd frontend && NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm run dev`.
- Controlli: backend `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`; frontend `npx tsc --noEmit && npm run lint && npm test && npm run test:e2e`.
- Dopo modifiche ai modelli Pydantic: `cd backend && uv run python ../scripts/gen_schema.py` poi `cd frontend && npm run gen:types`.
- CI: `"/c/Program Files/GitHub CLI/gh.exe" run list`.

## Piano di battaglia spegnibile (Veloce)
Nel draft della Partita veloce un interruttore «Usa il piano di battaglia» (`piano-interruttore`) disattiva le tattiche: il server riceve `senza_tattiche: true` e simula senza tattiche per entrambi i lati (nessun bonus/malus, nemmeno per la CPU). Carica e formazione restano. Sfida del giorno e Scala non cambiano (il piano resta obbligatorio, per la classifica). Se ne riparlerà: possibile ripensare o rimuovere il piano.

## Meno anime, anime sulle carte
Tolti Spy x Family, Evangelion e Cowboy Bebop (219 personaggi, 15 anime; tolti anche da `scripts/nuovi_personaggi.py`). Ogni carta mostra il nome dell'anime sulla targa e, al passaggio del mouse, un riepilogo (nome, anime, ruolo e mossa, valore, potenza, costo).

## Altri 6 anime
Aggiunti Seven Deadly Sins, Fire Force, Mashle, Solo Leveling, Blue Lock, Haikyu!! (66 personaggi, 4 forme, 12 tratti nuovi; dati in `scripts/nuovi_personaggi_2.py`, unito a `nuovi_personaggi.py`). Ora 285 personaggi, 21 anime, 40 forme. Prezzi rimisurati con `balance_v2.py --scrivi`. Immagini: collegamenti AniList. Test resi meno dipendenti dal mazzo (Scala, arena gravità, regalo carte di prova).

## Rapporto del game master (2026-11-28) — DA DECIDERE
Valutazione completa, top 10 idee, roadmap di 4 settimane e fattibilità «Clash Royale» in `RAPPORTO_GAMEMASTER.md`. Nessuna decisione ancora presa: prossimo passo proposto = settimana 1 (misurare l'imbuto, tagliare la home a 3 porte, risultato condivisibile delle sfide); serve l'ok dell'utente sul taglio della Veloce 7v7. Clash Royale in tempo reale: no; «Assalto a battiti» solo dopo le soglie di ritenzione.
Corretto lo stesso giorno (PR #64, #65): l'asta non assegna più lotti in automatico (né all'ultimo giocatore né dopo 5 saltati; resta solo se nessun umano è collegato). Squadre incomplete a fine asta segnalate dall'utente: causa NON trovata nel codice (500 aste simulate, nessuna incompleta); servono dati dalla partita (giocatori, disconnessioni, impostazioni, stanza streamer o no).

## Nuova direzione (decisa il 2026-11-28, vedi `DECISIONI_APPROVATE.md` e `SINTESI_RIUNIONE3_GIRO3/4/5.md`)
Il committente vuole un gioco di carte **in tempo reale stile Clash Royale** (prima contro CPU e fantasmi dichiarati sul dispositivo, PvP dal vivo solo dopo i numeri), con economia al massimo ricavo legale (gemme comprate, pacchetti casuali a pagamento con probabilità pubbliche, pass, offerte settimanali) e un ciclo di vita lungo (stagioni di 6 settimane, riposo a rotazione, patch di soli numeri). Si costruisce in un **nuovo repo privato in TypeScript** (Cloudflare gratuito); **Inkiri resta laboratorio** (misure, rivincita, contatti) e non incassa finché usa immagini AniList. Piano a cancelli X0-X4 nella sintesi del giro 3. Righe rosse del lavoro: nessuna probabilità nascosta, nessuna scadenza o scorta finta, nessuna esortazione ai minori a comprare, nessuna trappola per chi spende compulsivamente.

## Milestone 37 — Eventi e ritenzione (X0, ramo `milestone/37-eventi-e-ritenzione`)
Fatto: tabella `eventi` anonima (migrazione `b8d0f2a4c6e1`; `pid` casuale del browser, niente nome/IP/email), `POST /api/eventi` (elenco chiuso di sei nomi: apertura, partita_inizio, partita_fine, rivincita, abbandono, condividi; proprietà ≤8 chiavi corte, ≤300 byte), invio dal browser **solo dopo aver accettato il banner dei cookie** (`lib/eventi.ts`, `components/Eventi.tsx`), `scripts/ritenzione.py` (D1/D7/D30, partite per sessione, completamento della prima partita, rivincita dopo sconfitta; `cd backend && uv run python ../scripts/ritenzione.py`), **Rivincita** nel Duello libero (stessa partita: `POST /api/duello/start` con `rivincita: true`, non cambia l'ELO), **home a tre porte** (Duello, Classificata, Sfida del giorno, Con gli amici; il resto in «Altro», un `<details>`), `components/InvitoCommunity.tsx` (Discord/email a fine partita: compare solo se `NEXT_PUBLIC_COMMUNITY_URL`/`_EMAIL` sono impostate; oggi segnaposto, non impostate), `.github/workflows/ping.yml` (chiama `/health` ogni 10 minuti per tenere sveglio Render; si ferma se il repo resta fermo 60 giorni).
Dopo il merge: **Manual Deploy su Render** (c'è una migrazione nuova) e impostare le due variabili su Vercel quando ci sono gli indirizzi veri. Da fare tu: resettare la password Neon e cancellare l'app Fly.io.
Non fatto: pulizia degli eventi vecchi (Neon gratuito ha 0,5 GB; un evento pesa ~150 byte), eventi per le stanze e per la Veloce, cruscotto. Trappola: in `lib/eventi.ts` l'import di `api` è relativo (`./api`) perché Vitest non risolve l'alias `@/`.

## Milestone 38 — «Tre mondi» dentro Inkiri (collegamento)
Il gioco nuovo in tempo reale (repository privato `carta-realtime`, personaggi ORIGINALI) entra in Inkiri come **seconda modalità**, con la stessa identità: l'id profilo del browser (`arena-profile-id`) e quindi lo stesso account (nome utente + password + codice di recupero). Il server delle partite (Node, servizio Render a parte) legge `profiles` di Neon in sola lettura e tiene le sue cose in tabelle `rt_*` nello stesso database; non tocca le tabelle di Inkiri. Qui nel repository: riscrittura `/live` → `/live/index.html` in `next.config.ts`, voce di navigazione «Tre mondi» in `SiteNav` **nascosta** finché `NEXT_PUBLIC_LIVE=1`, testo in `it.json`, istruzioni in `DEPLOY.md`. La pagina compilata (`frontend/public/live`) NON è ancora nel repository: si genera con `npm run live:build` in `carta-realtime` quando il server delle partite è online. Le due modalità restano separate: personaggi veri (AniList, non commerciale) da una parte, originali dall'altra; mai mescolati.

## Milestone 39 — Correzioni e amici (branch `milestone/39-correzioni-e-amici`)
- Le partite danno Kiri, non carte (la collezione si riempie solo coi pacchetti). **Conseguenza:** un giocatore nuovo parte con collezione vuota: valutare un set iniziale.
- «Sigilli» ora si chiama **Kiri** ovunque.
- Stanza con gli amici: scelta Duello a corsie / Classico in vista prima dell'asta (il valore predefinito della stanza resta «classico»).
- Duello: tre corsie sempre con 4 caselle uguali (barrate dove il luogo ne ha 3), righe allineate (subgrid); effetti del luogo visibili su telefono; scheda al passaggio del mouse (`ConScheda`) con ruolo, rarità, costo, potenza, mossa, passiva.
- Album: le forme (es. Naruto Kurama) stanno dopo il personaggio con etichetta «Forma» (erano carte distinte, non doppioni).
- Amici: pagina `/amici` (richiesta per nome utente, accetta/rifiuta, rimuovi), **sfida a duello** = crea stanza + invito; l'amico vede un avviso (controllo ogni 8 s) e entra. Serve un account. Tabelle `amicizie` e `inviti_sfida` (migrazione `a9c1e3f5b7d2`).
- **Da fare a mano:** Render → Manual Deploy (nuove tabelle: la migrazione parte da sola? verificare), poi Vercel parte dal push.
- Non fatto: nella stanza sfidata l'host sceglie a mano «specchio + duello» in lobby; chip degli archetipi tagliati in alcune corsie su telefono stretto.

## Milestone 40 — Set iniziale (branch `milestone/40-set-iniziale`)
- Chi apre un profilo con la **collezione vuota** riceve 12 carte fisse (`backend/app/iniziale.py`): comuni o rare, costo ≤ 3, una per anime, le più forti di quel tipo (Hinata, Inosuke, Nico Robin, Kite, Maki, Jean, Himeno, Momo, Elizabeth, Akitaru, Choi Jong-in, Iwaizumi). Bastano per un mazzo personale valido (le 8 più economiche costano 24 su un massimo di 30). Vale anche per i profili esistenti rimasti vuoti dopo M39: la regola è in `POST /api/profile`, che il browser chiama a ogni caricamento.
- Chi ha già carte non viene toccato. Le partite continuano a dare Kiri, non carte.
- Strumento di sviluppo `/api/dev/regala-carte` ora **imposta** la collezione di prova (12 carte) invece di sommarla, così gli e2e restano coerenti.
- Test: `backend/tests/test_iniziale.py`; aggiornate le verifiche di profilo, duello e scala (la collezione resta uguale al set iniziale).
- Da fare a mano dopo il merge: Render → Manual Deploy (nessuna migrazione nuova). Il frontend non cambia.

## Milestone 43 — Statistiche delle visite (branch `milestone/43-statistiche-visite`)
- Dominio: `https://www.inkiri.it` (`inkiri.it` vi reindirizza; l'indirizzo Vercel lo indica come canonico).
- **Vercel Web Analytics** (`@vercel/analytics`, `components/Visite.tsx` nel layout): senza cookie, ma parte **solo se l'utente ha accettato il banner**, perché banner e /info promettono «analisi solo se accetti». Quindi i numeri sono per difetto. Per contare tutti bisogna prima cambiare quei due testi in `i18n/it.json` e togliere il controllo in `Visite.tsx` (decisione del committente).
- Dove si leggono: Vercel → progetto `progetto-anime` → Analytics. Le ricerche Google si leggono in Search Console (proprietà `inkiri.it` da verificare con record TXT, poi inviare `sitemap.xml`): **da fare a mano**.
- Nota: sul PC Windows `prettier --check app/layout.tsx` segnala il file per i fine riga CRLF della copia locale; in CI è pulito.

## Milestone 44 — Duello 1 contro 1 tra amici (branch `milestone/44-duello-amici`)
- Richiesta del committente: duello tra amici **senza asta**, con draft delle carte. I pezzi c'erano già (draft a specchio M16 + duello a corsie M22) ma andavano scelti a mano in lobby: ora c'è l'ingresso diretto.
- `POST /api/rooms` accetta `modo: "duello"` (`create_room(..., modo)`): la stanza nasce con `modalita = "specchio"` e `regole = "duello"`. Lo usano il pulsante «Duello 1 contro 1» nella home (`crea-duello`) e «Sfida a duello» in `/amici` (chiude il «non fatto» di M39).
- Draft con regole Duello (`SpecchioView`, variante `duello`): la carta si prende con un tocco (niente scelta dello slot: il browser manda il primo ruolo libero, il protocollo non cambia), sotto ogni carta costo in energia e potenza del Duello, in vista il proprio mazzo e quello dell'avversario; niente arena né missioni (in questo caso il server non le assegna).
- Lobby: con lo specchio spariscono budget, timer d'asta, scelta ruolo e ban; con specchio + duello anche piano di battaglia e formato. «Avvia» è spento se i giocatori non sono esattamente 2. Corretto anche il riquadro del combattimento scelto (era scuro su scuro: `.panel-vivo` copriva lo sfondo carta).
- Il mazzo resta di **7 carte** (una per giro del draft), non 8 come nel Duello contro la CPU.
- Test: `test_specchio.py` (2 nuovi), `e2e/duello-amici.spec.ts`.
- Dopo il merge: **Manual Deploy su Render** (nessuna migrazione). Finché il server è quello vecchio, il pulsante nuovo crea una stanza d'asta normale (il campo `modo` viene ignorato).
- Non fatto: rivincita con un tocco a fine duello; draft segreto «ognuno per conto suo» (alternativa scartata dal committente il 2026-12-04).
- **Rivincita** (chiesta dal committente subito dopo): a duello 1 contro 1 finito, nella schermata finale c'è «Rivincita». Messaggio client `rivincita`, campo `RoomView.rivincita` (chi l'ha chiesta); quando la chiedono entrambi il server cambia seme (carte e luoghi nuovi) e riparte il draft, e a ogni rivincita comincia l'altro giocatore (`RoomManager._rivincita`). Solo per specchio + duello. La schermata finale riparte dall'alto e i duelli senza replay non mostrano più «Guarda lo scontro». Il «non fatto» qui sopra sulla rivincita è quindi superato.

## Milestone 45 — Duello sperimentale: Luffy con le forme e quattro comuni cambiate (branch `milestone/45-duello-prova-forme`)
Dalla Revisione 5 di «Inkiri. Abilità e trasformazioni» (docx del committente, 2026-12-06). Solo nella stanza «prova»: il Duello normale, la CPU, il ranked e gli altri modi non cambiano.
- **Schede dedicate** (`backend/app/duello/prova.py`, `carta_prova`): Luffy 3 energia / potenza 4; Gear 4 = +2 energia, potenza 8, dal turno 4, può balzare in una corsia adiacente (se il proprio lato è pieno resta lì, ma si trasforma); Gear 5 = si annuncia al turno 4 o 5 (gratis e pubblico, con eventuali due carte da scambiare), il turno dopo **riserva 3 energie** e si trasforma (potenza 7) e scambia le due carte anche su corsie piene. Le forme non si pescano. Comuni: Usopp → trappola (corsia vicina, −2 alla prima carta rivale il turno dopo), Finral → portale (verso una corsia vicina con un alleato: il primo alleato da 1-3 giocato accanto a Finral il turno dopo ci passa, se c'è posto), Nami → temporale (qualsiasi corsia: a fine turno dopo −1 a ogni nemico se sono almeno 2), Charmy → porzione (+2 al primo altro alleato giocato lì entro il turno dopo). Confronto invariato: Tadashi, Happy, Abel, Lee. Al turno 6 i segnali non si preparano. La Nebbia protegge da trappola e temporale. **Gli id non cambiano**: collezioni e mazzi salvati restano validi.
- **Motore** (`motore.py`, campo `Stato.prova`, `segnali`, `preavvisi`, `forme`): le mosse restano `(id, corsia)`; le opzioni viaggiano nell'id («usopp|1», «!gear4|uid», «!gear5|uid|a|b»), lato client `MossaIn.opzione`. Ordine: ingressi → movimenti (Gear 5 annunciato, poi le mosse del proprietario nell'ordine dato; una carta si muove al massimo una volta) → fine turno (temporali). `energia()` è già al netto della riserva, così anche la CPU la rispetta.
- **Stanza** (`POST /api/rooms` con `modo: "prova"` → `settings.prova`): niente draft, due **mazzi pronti** (`MAZZI_PRONTI`: «Ciurma mobile» all'host, «Presidio» all'ospite; «Inverti i mazzi» in lobby; la rivincita li inverte). Ognuno ha Luffy, due comuni cambiate e le carte di confronto dell'altro. Dopo l'ultimo turno la classifica arriva dopo 15 s (`PAUSA_FINE_PROVA`) per vedere il racconto.
- **Interfaccia**: pulsante «Duello di prova» in home (`crea-prova`), `MazziProva` in lobby, sulla plancia scelta della corsia del segnale, pulsante «Forme» sotto Luffy (Gear 4 resta/salta, con avviso «ora è piena»; Gear 5 solo trasformazione o scambio toccando due carte), segnali e preavvisi visibili a entrambi sotto la regola del luogo, energia «N riservate per Gear 5», etichetta della forma sulla miniatura, racconto degli eventi in ordine (`lib/duelloProva.ts`).
- Verificato nel browser con due finestre (localhost:3000 e 127.0.0.1:3000 per avere due giocatori; il backend locale va avviato con `CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000`): trappola vista dal rivale e scattata, temporale, porzione, portale che riempie la corsia, Gear 5 annunciato visto dall'altro, 3 energie tolte solo nel turno della trasformazione, scambio con corsia piena, salto di Gear 4 bloccato su corsia piena, riconnessione a metà partita, rivincita a mazzi invertiti.
- Test: `backend/tests/test_duello_prova.py` (25), `frontend/e2e/duello-prova.spec.ts`.
- Non fatto: risveglio conquistato (variante B, prossimo passo), le altre otto schede del documento (Goku, Naruto, Zoro…), duello sperimentale contro la CPU. Nel Duello 1 contro 1 normale l'ultimo turno passa ancora subito alla classifica (la pausa vale solo per la prova).
- Dopo il merge: **Manual Deploy su Render** (nessuna migrazione).

### Correzioni dopo la revisione (branch `fix/duello-prova-revisione`, piano «Inkiri. Piano di lavoro per il Duello», punto 1)
- **Timer**: con 10 s per turno il racconto (0,7 s per carta svelata, 1,3 s per evento della prova) poteva mangiarsi tutto il turno dopo. Ora il server fa partire la scadenza del turno dopo a racconto finito (`durata_racconto` in `app/rooms/duelli.py`; vale anche per il Duello normale). Se cambiano i tempi in `DuelliView.tsx` vanno cambiati anche lì.
- **Porzione all'ultimo turno**: Charmy giocata al turno 6 prima di un alleato nella stessa corsia ora dà +2 (gli altri segnali restano nulli al turno 6).
- Test: `test_porzione_vale_anche_all_ultimo_turno`, `test_il_racconto_non_consuma_il_turno_dopo`.
- `PROVA_DUELLO_SCHEDA.md`: la scheda da compilare durante la partita fra amici.
- Prossimo passo del piano: punto 2 (Luffy base evolvibile oppure forma giocata direttamente dalla mano). Va proposto e confermato prima di cominciare.

## Milestone 46 — Le due strade per la forma (branch `milestone/46-forme-due-strade`, piano del Duello punto 2)
Confermato dal committente il 2026-12-07: costi diretti 5 e 6, Gear 5 diretto a potenza 10 (da collaudare), scambio solo per il Gear 5 annunciato.
- **Scheda generica** (`backend/app/duello/prova.py`): `Famiglia(base, costo, potenza, forme)` e `Forma(id, azione, dal_turno, supplemento, preavviso, potenza_evoluta, effetto_evoluzione, costo_diretto, potenza_diretta, effetto_diretto)`. Il motore legge solo da qui (`AZIONI`, `FORME`, `FAMIGLIA_DI`): per Goku, Vegeta e Naruto basta aggiungere una voce a `FAMIGLIE` (e, se serve un effetto nuovo oltre «salto»/«scambio», implementarlo una volta in `_movimenti`).
- Luffy: base 3/4 (evolve: Gear 4 +2 → 8 con salto; Gear 5 annunciato, +3 il turno dopo → 7 con scambio). Gear 4 diretto 5/8 dal turno 4, Gear 5 diretto 6/10 dal turno 5: entrano già trasformati, senza salto, preavviso né scambio; il rivale non vede nulla prima della rivelazione.
- `carta_prova` dà la versione diretta (dalla mano), `carta_evoluta` quella raggiunta sul campo; l'evento «forma» mostra la scheda evoluta. Gli id sono quelli della collezione; `Preavviso.forma` dice quale forma è annunciata.
- **Formato**: una sola versione per famiglia (`conflitti`, con la spiegazione); `adatta(ids, tieni, sostituti)` dà una copia valida da 8 carte senza toccare il mazzo originale. Oggi le stanze di prova usano solo i mazzi pronti: `adatta` serve quando si potranno portare i mazzi salvati.
- **Lobby**: ognuno sceglie il suo Luffy (messaggio `versione_prova`, `Room.versioni_prova`); l'altro lo vede; la scelta resta al giocatore anche quando la rivincita inverte i mazzi.
- Controllati: legami dopo la trasformazione (usano `base_id`), nessun secondo ingresso, possesso/rarità/costo dei mazzi pronti con ogni versione. La riconnessione non è stata riprovata in questa milestone (la scelta sta nella stanza, come i mazzi: dovrebbe reggere, da verificare).
- **Accettazione** (`tests/test_duello_forme.py`): tre posizioni al turno 6, una per strada, verificate anche a lati invertiti. Il Gear 5 diretto è la scelta migliore solo dove conta il posto (Arena di ghiaccio con un solo posto libero): altrove Gear 4 + una comune da 1 fa gli stessi 10 punti con due carte. Da osservare nelle partite vere.
- Verificato nel browser in due finestre: scelta in lobby vista dall'altro, Gear 5 annunciato visto dal rivale, Gear 5 diretto a 6 energie e potenza 10 senza annuncio.
- Online dal 2026-12-07 (vedi la sezione «Online il 2026-12-07» in fondo).

## Milestone 47 — Mazzi salvati nel Duello di prova e riconnessione (branch `milestone/47-mazzi-salvati-prova`, sopra la 46)
Chiude il punto 2 del piano del Duello.
- In lobby «Usa un mio mazzo salvato» (`MazzoSalvato.tsx`): sceglie un mazzo dell'album, mostra l'anteprima (`GET /api/album/{profilo}/mazzi/{i}/prova?tieni=`) con il conflitto spiegato, la versione da tenere, le carte tolte e quelle aggiunte (comuni possedute più economiche, entro i limiti del mazzo); poi messaggio `mazzo_proprio` (indice `null` = torna al mazzo pronto). **L'album non cambia**: si usa una copia (`Room.mazzi_propri`).
- Il server rifà sempre il controllo (possesso, limiti, una versione per famiglia); senza carte per sostituire risponde con la spiegazione.
- Riconnessione verificata: test (`test_duello_mazzi_salvati.py`) e nel browser (ricarica a metà partita: stesso turno, stessa mano).

## Milestone 48 — Goku, Vegeta, Naruto nel Duello di prova (branch `milestone/48-goku-vegeta-naruto`, sopra la 47)
Punto 3 del piano, prima parte. Stesse regole generiche di Luffy: tutto sta nelle schede (`prova.py`, `FAMIGLIE`), nessuna eccezione per personaggio nel motore.
In lobby ognuno sceglie la carta con le forme per il suo mazzo pronto tra le 11 versioni (Luffy, Goku, Vegeta, Naruto: base o forma dalla mano).

| Versione | Base | Evoluta sul campo | Dalla mano | Effetto |
|---|---|---|---|---|
| Goku | 3⚡ 4 | — | — | — |
| Super Saiyan | | +2⚡ → 7, dal turno 3 | 5⚡ 7 | −2 al nemico più forte della corsia (al trasformarsi) |
| Ultra Istinto | | annuncio, poi +3⚡ → 8, turno 4-5 | 6⚡ 9, dal turno 5 | schiva la prima riduzione (passiva, entrambe le strade) |
| Vegeta | 3⚡ 5 | | | |
| Super Saiyan Blue | | +2⚡ → 8, dal turno 4 | 5⚡ 8 | +2 se nella corsia c'è un nemico più forte |
| Naruto | 2⚡ 3 | | | |
| Modalità Eremita | | gratis → 6, dopo **2 turni** in campo, dal turno 3 | 4⚡ 6 | +1 energia al turno dopo |
| Modalità Kurama | | +3⚡ → 8, dal turno 5 | 5⚡ 8 | +1 agli altri alleati della corsia |

**Tutti valori di prova, da collaudare.** Nuovi campi della scheda: `attesa` (turni in campo prima di evolvere), `passiva`, `mossa` della base. Effetti nuovi: colpo, orgoglio, condivisione, energia (eventi raccontati).
Interfaccia: il pannello «Forme» è generico (nome, potenza, effetto letti dall'azione); i racconti di annuncio, scambio e annullamento usano il nome della forma.
Verificato nel browser: Super Saiyan di Goku al turno 4 (10 sulla Luna rossa), Ultra Istinto proposto come annuncio, Eremita di Naruto al turno 4 con 6/6 energia al turno 5. Vegeta solo nei test.
Test: `test_duello_secondo_gruppo.py` (effetti, due strade in entrambi i mazzi pronti, partite intere con la CPU per ogni versione).
**Da fare nel punto 3:** collaudo dei numeri con persone vere; arte delle forme leggibile su mobile; controgioco con le comuni; censimento del catalogo e revisione delle 325 carte (passo 8 dell'ordine).

## Milestone 49 — Upgrade D «Rivincita e mercato» (branch `milestone/49-rivincita-mercato`, sopra la 48)
- In lobby del Duello di prova l'host sceglie: partita singola (come prima), serie al meglio delle tre **a mazzi fissi**, o serie **con mercato**.
- Mercato: dopo ogni partita (se la serie non è decisa) tre rinforzi visibili a entrambi, comuni senza forme scelte a caso fuori dai due mazzi; ognuno fa al massimo un cambio (toglie una sua carta, prende un rinforzo) oppure nessuno. La scelta è segreta fino alla partita dopo; «X ha già scelto» si vede.
- Nella serie i lati restano gli stessi; a serie finita «Nuova serie» inverte i mazzi. I cambi valgono solo nella serie (copia del mazzo).
- Schermata di fine partita: punteggio, storico «Partita N: vince X · fuori A, dentro B», esito della serie.
- Regole pure in `app/duello/serie.py` (`PARTITE`, `RINFORZI`, `CAMBI_PER_PAUSA`); stanza in `manager.py` (`Room.serie`, messaggi `serie_prova`, `cambio_mercato`). Interfaccia `SerieProva.tsx`.
- Verificato nel browser: serie con mercato giocata fino a 2–1, con un cambio di Bruno nello storico. Test `test_duello_serie.py`. Scheda di prova aggiornata con il confronto fissi/mercato.

## Milestone 50 — Upgrade A «Tecniche dichiarate e finte» (branch `milestone/50-tecniche-finte`, sopra la 49)
- In lobby l'host attiva o spegne le tecniche (confronto con/senza). Regole nella scheda `P.TECNICA`: dal turno 2 al 5, su una corsia dove hai già una carta, 1 energia, al massimo 2 a partita e una alla volta.
- Il rivale vede il segnale («Tecnica di Anna: a fine turno N −3 al tuo più forte qui… se è vera») ma non se è vera. Vera: a fine del turno dopo −3 al nemico più forte della corsia. Finta: stesso costo, nessun effetto. Contro: nebbia, schivata, e se chi attacca non ha più carte in quella corsia la tecnica svanisce.
- Motore: azione `!tecnica|1` (vera) / `!tecnica|0` (finta), `Stato.dichiarazioni`, eventi `dichiara`, `tecnica`, `finta`, `tecnica_svanita`. Vista: `tecniche` (con `vera` solo per chi l'ha preparata) e `tecnica` (dove puoi prepararla).
- Verificato nel browser: preparazione al turno 3, Anna vede «la tua tecnica (vera)», Bruno vede solo il segnale. L'effetto a fine turno è verificato con i test e con una stanza simulata (eventi arrivano a entrambi); il racconto con Vitest (`lib/duelloProva.test.ts`, alias `@/` aggiunto a `vitest.config.ts`).

## Milestone 51 — Arena 3D «Inkiri · Tre arene» (branch `milestone/51-arene-3d`, sopra la 50)
- Modello del Founder (`frontend/public/modelli/inkiri-tre-arene.glb`, 5,4 MB, ~57.000 triangoli, colori per vertice, nessuna immagine, luci `KHR_lights_punctual`, camera «Visuale di gioco»). Le tre corsie hanno `extras.laneId` volcano/ice/mist → luoghi `vulcano`, `ghiaccio`, `nebbia`.
- Nel Duello di prova, se in partita c'è almeno uno di quei luoghi, il pulsante «Arena 3D» apre la plancia 3D (`components/duello/Arene3D.tsx`, three.js 0.187, caricata solo all'apertura con `next/dynamic`). Ogni corsia della partita mostra il modello del suo luogo al posto giusto; i luoghi senza modello restano vuoti (con avviso).
- Verificato nel browser (Luna rossa / Ghiaccio / Nebbia: prima corsia vuota, ghiacciaio al centro, guado a destra). Build di produzione ok.
- **Da fare:** modelli per gli altri luoghi; comprimere il file (es. quantizzazione/meshopt) prima di metterlo online su mobile; decidere se la vista 3D diventa la plancia vera (oggi è affiancata a quella 2D).
- Nota: in sviluppo Next segnala un avviso di idratazione già presente in `CardArt` (id dei gradienti SVG), non legato al 3D.

## Milestone 52 — Upgrade B «Risveglio conquistato» (branch `milestone/52-risveglio`, sopra la 51)
- In lobby l'host accende il risveglio. A fine turno (turni 1-5) ognuno prende un punto pubblico per ogni corsia in cui è in svantaggio (`P.RISVEGLIO`: soglia 3, 1 a corsia). Il contatore si vede sulla plancia per entrambi («Risveglio: tu 2/3 · Bruno 1/3»).
- A soglia raggiunta, le forme che di solito si annunciano (Gear 5, Ultra Istinto) si attivano **subito**: niente preavviso né turno minimo, si paga il supplemento nel turno; lo scambio di Gear 5 avviene nello stesso turno. Le altre forme e le forme dalla mano non cambiano.
- Motore: `annunciata()`, `risvegliato()`, `_conta_risveglio()`, scambio estratto in `_scambia()`; evento `risveglio`. Il motore conta anche oltre la soglia (dato per «conviene perdere apposta?»), l'interfaccia mostra al massimo la soglia.
- Verificato nel browser: Anna, in svantaggio, arriva a 3/3 al turno 3; Luffy entra al turno 3 e diventa Gear 5 al turno 4 senza annuncio. Test `test_duello_risveglio.py`, racconti in Vitest.

## Milestone 53 — Upgrade C «Arene trasformabili» (branch `milestone/53-arene-trasformabili`, sopra la 52)
- In lobby l'host accende le arene. A fine turno 3 chi è in vantaggio nella corsia centrale ottiene la scelta; al turno 4 sceglie (azione `!arena|0` ponte, `|1` porto) e il centro cambia luogo per tutti e due, prima delle giocate. Centro pari o nessuna scelta: l'arena resta.
- **Ponte**: ogni turno ognuno può spostare una propria carta (in campo da prima del turno) tra il centro e una corsia laterale, per 1 energia (`!ponte|uid`, corsia = arrivo). Usabile dal turno dopo la scelta, perché le mosse del turno 4 sono già decise.
- **Porto**: a fine turno chi è in vantaggio al centro riceve +1 energia al turno dopo (vale già dal turno 4).
- Regole in `P.ARENA` (turno 3, costo 1, energia 1); luoghi `ponte`/`porto` in `luoghi.py`, esclusi dall'estrazione iniziale. La CPU euristica sceglie porto se è avanti al centro di 3 o più, altrimenti ponte.
- Verificato nel browser: Anna tiene il centro, sceglie il ponte al turno 4, il centro diventa «Ponte», Lee attraversa al turno 5 e torna al turno 6. Test `test_duello_arene.py` (10), racconti in Vitest.
- Da decidere col collaudo: se il ponte debba valere già nel turno della scelta; se 1 energia è il prezzo giusto.

## Milestone 54 — Upgrade E «Staffetta 2 contro 2» (branch `milestone/54-staffetta`, sopra la 53)
- In lobby l'host accende la staffetta: servono 4 giocatori esatti. Squadre in ordine di ingresso: host e terzo contro secondo e quarto. Il mazzo della squadra lo sceglie il primo dei due (i mazzi pronti vanno ai capitani).
- Motore (resta a due lati): ogni lato ha due mani separate (`Lato.mano` di chi è di turno, `Lato.compagno` dell'altro), 3 carte a testa. Ai turni dispari gioca il primo, ai pari il secondo (`membro_attivo`); a ogni cambio entra il compagno con la sua mano e pesca lui.
- Passaggio: `!passa|indice` dà una carta della propria mano al compagno per 1 energia (`P.STAFFETTA`), una per turno, non all'ultimo turno, non insieme alla stessa carta giocata. Il rivale vede solo che c'è stato un passaggio.
- Criterio del piano («ognuno deve poter cambiare l'esito di una corsia»): il motore conta le corsie girate a favore della squadra nel turno di ognuno (`Stato.svolte`, evento `svolta`). Le mostra la plancia durante la partita e il riepilogo finale per ognuno dei quattro.
- Stanza: `Giocatore.membri`, `Duello.membro_di`; chi non è di turno riceve la plancia con la sua mano e niente azioni; le mosse fuori turno sono rifiutate («tocca al tuo compagno»). In classifica e sul podio compare il capitano di ogni squadra; il riepilogo dice chi sta con chi.
- Verificato nel browser con quattro origini (localhost, 127.0.0.1, 127.0.0.2, 127.0.0.3; per la prova servono `next dev -H 0.0.0.0` e i quattro indirizzi in `CORS_ORIGINS`): squadre giuste in lobby, mani separate, Anna passa Nami e al turno 2 Carlo la trova in mano, partita finita con il resoconto. Test `test_duello_staffetta.py` (7), racconti in Vitest.
- Limiti noti: la serie a mercato in staffetta usa il mazzo del capitano (solo lui fa il cambio); il testo della rivincita dice ancora «tutti e due».

## Milestone 55 — Censimento del catalogo e revisione del roster (branch `milestone/55-censimento-catalogo`, sopra la 54)
Ultimo punto del piano del Duello. Solo analisi, nessuna modifica al gioco.
- `scripts/censimento_catalogo.py` (dalla cartella backend, ~10 minuti): motore vero, CPU euristica, mazzi di prova da 8 carte, 1000 partite per misura, semi giocati a lati invertiti (due versioni uguali = 50 esatto). Scrive `CENSIMENTO_CATALOGO_DATI.md`.
- `CENSIMENTO_CATALOGO.md`: la lettura. Voto, costo e potenza oggi coincidono (L Lawliet 95 = 5⚡ 10 come Goku Super Saiyan); 42 gruppi di doppioni (113 carte, il più grande da 10); 108 carte con un effetto che nelle prove non incide (dodge, crit, laststand, thorns, revive); il legame vale da +1 a +9 ma unire la coppia conviene di rado (Luffy + Zoro −10); le rivalità non cambiano nessuna decisione perché il +2 a entrambi si annulla.
- `CENSIMENTO_PROPOSTE.md`: 24 forme mancanti nelle famiglie, 49 forme candidate per i personaggi senza varianti, 15 funzioni di ingegno, sostegno o tecnica. Serie e arco dalla conoscenza delle opere, **da verificare** sulle wiki indicate.
- Trappola: lo script sovrascrive `CENSIMENTO_CATALOGO_DATI.md` anche con `--partite` basso; per le prove veloci copiare prima il file.

## Milestone 56 — Scheda del Duello propria e forme doppione ritirate (branch `milestone/56-schede-duello`, sopra la 55)
- `backend/data/duello.json`: costo, potenza, mossa e passiva di ogni carta nel Duello. Il voto resta per asta, album e rarità; non cambia più la forza nel Duello. `data_loader.load_carte_duello()` è l'unica fonte delle carte del Duello; `validate()` controlla che ogni carta abbia la scheda. Un personaggio nuovo senza scheda usa la vecchia formula dal voto (`carte.scheda_da_voto`).
- Ritirate le forme identiche alla base: Natsu Dragon Force, Meliodas Modalità Assalto, Golden Freezer, Erza Armatura Purgatorio, Denji Chainsaw Man (`app/ritirate.py`). Chi le possedeva riceve la base; nei mazzi salvati la forma diventa la base o sparisce se la base c'era già (il mazzo va completato). La pulizia avviene alla lettura del profilo, dell'album, dei mazzi e all'apertura dei pacchetti. Vegeta Super Saiyan Blue resta (ha la scheda propria nel Duello sperimentale): la base di Vegeta scende a 4⚡8.
- Schede cambiate (valori di prova, da collaudare): personaggi di ingegno e sostegno con poca forza (L, Light, Erwin, Kageyama, Shikamaru 3⚡5; Armin 2⚡4; Kenma 2⚡3; Urahara 4⚡7); il gruppo di doppioni da 10 ha un tratto per carta (Gon ultima difesa, Ichigo assorbimento, Full Cowl colpo per primo, Meliodas spine, Natsu ad area, Gohan Bestia colpo multiplo, Goku Super Saiyan stordimento).

## Milestone 57 — Effetti che non contavano (branch `milestone/57-effetti`, sopra la 56)
- Nuove regole nel Duello (motore e testi): critico +m sempre e +2m da solo; schivata +m finché è pronta; ultima difesa +m dal turno 5; spine: chi entra nella corsia perde 1; rianimazione: senza carte distrutte dà +1 energia; esecuzione: se il bersaglio è troppo forte gli toglie m+1. Ultra Istinto (sperimentale) usa la passiva «schivata», cioè la sola schivata senza bonus.
- `scripts/misura_effetti.py`: valore di ogni effetto in mazzi veri (dalla cartella backend, ~2 minuti). Tabella prima/dopo in `CENSIMENTO_CATALOGO.md`. Da decidere: furto di vita fuori scala (74 a costo 2).

## Milestone 58 — Amicizie e rivalità (branch `milestone/58-amicizie-rivalita`, sopra la 57)
- Amicizie (`motore.py`, costanti in testa): chi entra quando il suo amico è già in campo prende +1 ovunque; stessa corsia +2 a testa; il secondo amico costa 1 energia in meno nella corsia del primo (`costo_in(..., lato)`; la vista manda alla mano `costi` per corsia, il frontend li usa). Valore della coppia 57 su 100 (prima 51), massimo 61.
- Rivalità: +3 solo a chi arriva dopo nella corsia del rivale (lo sfidante). Ora la CPU cerca lo scontro: faccia a faccia molto più spesso che senza rivalità (prima identico).
- Regole del Duello (it.json `duello.regoleLista`) spiegano amicizie e rivalità. `scripts/misura_legami.py` (con `--valori` per provare altre combinazioni). Correzione della 56: asta e Specchio mostrano costo e potenza dalla scheda (`Character.duello_costo/duello_potenza`).

## Milestone 59 — Forme mancanti (branch `milestone/59-forme`, sopra la 58)
- 19 forme nuove in `forme.json` e `duello.json` (elenco in `CENSIMENTO_PROPOSTE.md`, sezione 5): 54 forme in tutto. Immagine della base (hotlink AniList), entrano da sole in album e pacchetti. Serie e archi da verificare. Escluse Freezer forma finale e quattro forme che coincidono con la mossa della base.
- Nel Duello sperimentale non hanno ancora regole di evoluzione: sono carte normali.

## Milestone 60 — Funzioni di ingegno, sostegno e tecnica nel Duello sperimentale (branch `milestone/60-funzioni-ingegno`, sopra la 59)
- 13 funzioni nuove (tabella in `CENSIMENTO_PROPOSTE.md`, sezione 6): `prova.SCHEDE`, motore `_funzione`, `_quaderni`, passive `straordinario`/`comando`/`cura`, segnali `quaderno` (corsia a scelta) e `alzata` (+3), `Istanza.ombra_fino`, `Stato.scudi` e `Stato.svela`. Evento unico «funzione» con `cosa`; testi in it.json `prova.ev.funzioni`.
- Mazzi pronti: Ciurma con Kenma al posto di Winry; Presidio con Orihime e Todo al posto di Broly e Piccolo (L e Urahara sono leggendarie e i mazzi ne ammettono 2).
- Trappola risolta: Urahara può annullare un Gear 5 nel turno in cui scatta (`_movimenti` controlla che il preavviso esista ancora).
- Verifica: 495 pytest, 30 Vitest, e2e del Duello, del torneo, di album, negozio, asta e Specchio verdi. Nel browser a mano non provato (estensione non collegata). Per gli e2e in locale serve un database aggiornato: il vecchio `backend/local.db` non ha le colonne nuove; usare `DATABASE_URL` su un file nuovo e `DEV_TOOLS=1`.

## Milestone 61 — Energia da 2 (branch `milestone/61-energia-da-2`, sopra la 60)
- Al turno N si hanno N+1 energia (`motore.ENERGIA_IN_PIU = 1`): 27 in sei turni invece di 21, il turno 1 non è più vuoto. Vale per Duello normale e sperimentale. Testi delle regole, guida e `ENERGIA_TOTALE` (27) aggiornati.
- Misura (300 partite, mazzi pronti, CPU che usa forme e tecniche quando può): forme per partita da 0,03 a 1,2; tecniche da 1,2 a 1,7; turni senza giocare da 1 a 0; mazzo giocato tutto.
- Test: i test che verificano altre regole con conti esatti di energia usano la fixture `energia_vecchia` (conftest); la regola nuova ha il suo test. 495 pytest, 30 Vitest, e2e del Duello verdi. Da collaudare al tavolo; i bilanciamenti delle milestone 57-60 erano misurati con la regola vecchia.

## Milestone 62 — Duello a basi, parte 1: motore, CPU e misure (branch `milestone/62-duello-basi`, sopra la 61)
- Nuovo motore puro `backend/app/duello/basi.py` (non tocca il Duello attuale): 3 corsie × 3 posti di fronte, una base per corsia per lato (24 di vita), vince chi ne distrugge 2. Potenza = forza e vita; colpo = 75% della potenza; la base si colpisce solo a corsia vuota, ma il colpo che elimina con forza in eccesso sfonda sulla base. Energia 2→6 con riserva di 3; rimonta (+2 energia e una carta quando cade una base); assedio dal turno 10 (danni alle basi ×2), fine al 12 a vita delle basi. 8 poteri di corsia (uguali per le due basi della corsia, 3 a partita). Amici +1 al colpo nella stessa corsia, rivali +2 quando si colpiscono. Effetti delle carte riletti come danni e cure (ora possono eliminare).
- Ordini (2 per turno, sulle carte già in campo): attacca, difendi, schiva (il colpo schivato va alla base; non due turni di fila), sposta (quel turno non attacca), passa il potere (tutta la vita a un amico, metà agli altri), ritirata (+1 energia).
- CPU: `ai_basi.piano_cpu` (euristica) e `piano_pensato` (simula il turno contro due ipotesi sul rivale; batte l'euristica 75 a 25).
- Misure (`scripts/misura_basi.py`, mazzi da 12 a caso, CPU che ragiona): 8,5 turni medi, 9 su 10 entro il 10, 2% al limite; rimonte 38%; 13 carte cadute; 11 carte pescate su 12 (mazzo da 12 confermato). Nessun ordine domina (toglierne uno: 50-53 punti); con gli ordini contro senza: 58. Correzioni fatte dalle misure: base colpibile solo a corsia vuota (prima partite da 4,7 turni), vita 24 (con 14 meno di 6 turni), schiva (dominava: 70), sposta (dominava: 70).
- Da fare: parte 2 (mazzi da 12, mazzi pronti), parte 3 (plancia, API, stanze). Forme in campo, tecniche e funzioni di ingegno del Duello sperimentale non ancora adattate. Il risparmio di energia alla CPU non conviene (46): va giudicato al tavolo.

## Milestone 62 — parti 2 e 3: mazzi, API, stanze e plancia del Duello a basi
- Mazzi pronti da 12 (`backend/app/duello/mazzi_basi.py`): Ciurma, Shinobi, Saiyan, Cacciatori di demoni. Fra loro (CPU che ragiona, 240 partite a mazzo): 51, 55, 50, 43. Limite: tutti i personaggi di Naruto costano almeno 3, quindi con Shinobi il turno 1 (2 energia) resta vuoto e l'energia va in riserva.
- Mazzo personale: il mazzo salvato da 8 completato a 12 con carte possedute (prima quelle da 2-3 energia); servono almeno 12 carte nell'album. Non c'è ancora un editor di mazzi da 12 nell'album.
- API `backend/app/basi_api.py` (`/api/basi`: `mazzi`, `start`, `{id}`, `{id}/turno`; CPU «facile» euristica o «normale» che ragiona). Descrizioni degli effetti riscritte per il formato (`basi.descr_mossa/descr_passiva`).
- Stanze: nel Duello sperimentale l'host attiva «Duello a basi» (`basi_prova`), ognuno sceglie il mazzo (`mazzo_basi`), i piani sono segreti (`basi_piano`), il turno parte quando consegnano tutti e due o allo scadere (`turno_duello` + 30 s, più 6 s per il racconto), rivincita con i mazzi scambiati. Fase stanza `basi`, messaggio privato `basi` (`app/rooms/basi_stanza.py`).
- Frontend: `/duello/basi` (scelta mazzo e CPU, regole), plancia `components/basi/BasiBoard.tsx` (tocca carta → posto; tocca carta in campo → ordine → bersaglio; etichette degli ordini sulle carte; racconto del turno), stanza `BasiStanza.tsx`, scelta in lobby. Link dalla home sotto «Crea una stanza di prova». Testi in `it.json` → `basi`.
- Test: `test_duello_basi.py` (20), `test_basi_api.py` (5), `test_rooms_basi.py`, `lib/basi.test.ts` (5), `e2e/basi.spec.ts` (contro la CPU fino alla fine; due finestre in stanza). Animazioni dei colpi non ancora fatte: c'è il racconto scritto.
- **Si gioca sull'arena 3D** (modello «Inkiri · Tre arene» della milestone 51): è la plancia principale del Duello a basi, contro la CPU e fra amici. Vulcano → ponte di basalto, Fortezza → ghiacciaio, Sorgente → guado nella nebbia; le corsie con gli altri poteri sono piattaforme nel colore del potere. Sopra ogni corsia: 3 posti del rivale in fondo, 3 tuoi davanti (cerchi da toccare, con faccia e vita; bersagli che pulsano; etichetta dell'ordine), basi alle estremità (✕ se caduta), nome del potere al centro; sotto, i testi dei poteri. Visuale ferma, la scena si ridisegna solo quando cambia la misura. «Plancia piatta» resta come alternativa (scelta ricordata) e scatta da sola se manca WebGL o il modello non si carica. `Arene3D` ha `segni` (con `x`), `tinte`, `inquadratura`, `onErrore`. Il racconto ricorda i nomi delle carte uscite dal campo. Da fare: arene vere per tempio, torre, accademia, dojo, santuario.
- **Modello compresso per andare online:** `scripts/comprimi_modello.py` (solo Python standard) quantizza con `KHR_mesh_quantization` (posizioni int16, normali int8, colori uint8; la mesh scende su un nodo figlio con spostamento e scala, il nodo con nome ed `extras` resta) → da 5,47 a 3,01 MB, a vista identico (SSIM 0,9986). In più `inkiri-tre-arene.glb.gz` (0,72 MB) che il browser decomprime con `DecompressionStream`; senza, carica il .glb. Per rigenerarli: `python scripts/comprimi_modello.py originale.glb frontend/public/modelli/inkiri-tre-arene.glb` e poi gzip (`gzip.compress(..., 9, mtime=0)`). Lo strumento `gltf-transform` (compressione meshopt, più spinta) non è stato usato: scaricarlo con npx non è stato permesso.

## Online il 2026-12-07: milestone 46-62
- Su richiesta del committente unite a `main` le PR #78-#94 (milestone 46-62) con un solo merge (#94, commit `16d4e2d`; le altre puntate su `main` e segnate unite da GitHub). Vercel aggiornato; Render ridistribuito a mano sullo stesso commit (verificato `/api/basi/mazzi`). Nessuna migrazione del database, nessuna variabile d'ambiente nuova.
- Provato sul sito online: `/duello/basi` con l'arena 3D, un turno giocato contro la CPU.
- CI della #94: verde tranne `quiz-sigle.spec.ts`, fallito in una delle due esecuzioni sullo stesso commit e passato nell'altra (instabile, come `streamer.spec.ts`).
- Restano aperte e non toccate: #52 (dominio inkiri.it) e #72 (Vercel Web Analytics, aperta dal bot di Vercel).
- 2026-12-07, dopo la prova del committente («fa schifo, non è come quella che ti ho passato»): l'arena del Duello a basi è **sempre** il modello «Tre arene» com'è (basalto a sinistra, ghiacciaio al centro, guado a destra), qualunque sia il potere della corsia, che resta scritto sopra. Tolte le lastre colorate per i poteri senza arena. Cerchi dei posti un po' più distanti e più piccoli su schermo largo (si sovrapponevano).

## Milestone 63 — Arena «Santuario della marea» nel Duello a basi (branch `milestone/63-arena-santuario`)

- Il modello .glb resato con three.js perdeva troppa qualità. Ora la plancia 3D del Duello a basi usa il
  motore WebGL del file del committente `Inkiri-Duello-sulle-piste.html`, copiato com'è in
  `frontend/lib/arena/santuario.js`. Il motore costruisce da codice la geometria, le ombre, l'acqua con
  riflessi, la foschia e le lanterne, senza librerie e senza file da scaricare. Il file è escluso da
  prettier ed eslint; per aggiornarlo si sostituisce il blocco indicato nell'intestazione.
- `components/basi/ArenaSantuario.tsx` usa la vista di gioco del file, dall'alto e ortogonale. Posa
  le carte sui punti proiettati: `--u` vale un'unità dell'arena in pixel, così le carte crescono con lo
  schermo. Le onde si muovono a circa 30 immagini al secondo e si fermano se la pagina è nascosta; il
  tasto «Ferma le onde» le spegne e la scelta resta salvata.
- Trappola: non chiamare `loseContext()` nello smontaggio. In sviluppo React rimonta sulla stessa tela,
  che resterebbe persa: i programmi non compilano più (errore `null`).
- I 12 ritratti incorporati nel file del committente non sono stati copiati: le immagini restano
  collegate da AniList.

## Milestone 64 — Anche il Duello normale sull'arena «Santuario della marea» (branch `milestone/64-duello-santuario`)

- Nel Duello sperimentale il pulsante «Arena 3D» apre `components/duello/ArenaDuello.tsx`. Mostra le
  carte in campo (fino a 4 per lato, due file da due come nel file del committente) e, al centro di ogni
  corsia, il luogo con i totali ◆ rivale e ▲ tu. L'arena è solo da guardare: si gioca dalla plancia sotto.
  Il pulsante c'è sempre, non più solo con vulcano, ghiaccio e nebbia.
- Tolti `Arene3D.tsx`, il modello `public/modelli/inkiri-tre-arene.glb(.gz)`, `scripts/comprimi_modello.py`
  e la dipendenza `three`: nessuna parte del gioco li usava più.
- Nei test e2e con l'arena si usa `reducedMotion: "reduce"`. Senza scheda video le onde animate
  rallentano tanto che scadono i timer dei turni.

## Milestone 65 — Interfaccia del Duello a basi (branch `milestone/65-basi-interfaccia`)

- Nuovo `components/basi/BasiHud.tsx`, nello stile del file del committente: pannelli verde mare,
  testo color carta, tu in verde acqua (▲) e il rivale in corallo (◆).
- Gli effetti delle piste stanno sopra l'arena, in tre schede con icona. Toccandone una la pista si
  illumina sull'arena (`ArenaSantuario` ha la prop `fuoco`, che usa `setFocus` del motore).
- Sull'arena 3D le basi sono costruite dentro la scena (`lib/arena/basi3d.ts`), con la luce, le ombre
  e i riflessi delle piste. Ce n'è una per pista: bastione di basalto con braciere di magma, guglia di
  ghiaccio, lanterna di pietra con la carta accesa. Ognuna ha lo stendardo della squadra e una versione
  in macerie quando cade. Il motore le riceve con il terzo argomento `extra(g)` di
  `createArenaRenderer`, unica modifica al file del committente. Quando una base cade il mondo si
  ricostruisce (`chiaveMondo`). Attenzione ai colori: il motore riconosce magma, carta e ghiaccio dal
  colore dei vertici.
- Sopra le basi 3D restano solo la barra della vita e il danno dell'ultimo turno, che sale e sfuma
  (`danniBasi`, `.basi-danno` in globals.css). Nella plancia piatta la base è una pagoda disegnata.
  Sulle piste c'è solo una targa col nome.
- Ci sono due righe di squadra: Rivale (energia, mano, basi in piedi) e Tu (energia a gettoni, ordini,
  mazzo, basi).
- Il pannello della carta scelta mostra ritratto, vita o potenza e costo, con abilità e passiva per
  intero. Gli ordini sono pulsanti con icona e spiegazione breve; se un ordine è spento, la riga dice
  perché (`motivoOrdine`). «Conferma il turno» resta fisso in fondo sopra la barra del telefono.
- Se confermi senza aver dato ordini, ma almeno una carta in campo poteva riceverne uno, compare
  l'avviso «Sicuro di voler passare il turno senza effettuare azioni?», con «Indietro» e
  «Conferma» (`AvvisoSenzaOrdini`). Al primo turno, senza carte in campo, non compare. Nei
  test e2e si conferma con `confermaTurno(page)`, che chiude l'avviso.
- Il racconto del turno (`raccontoRicco`) ha icone per tipo, il colore di chi agisce e i danni in
  grassetto.

## Milestone 66 — Mazzi pronti equilibrati, da 14 carte (branch `milestone/66-mazzi-equilibrati`)
Primo passo verso le trasformazioni nel Duello a basi: prima l'equilibrio, poi le forme (decisioni dell'utente del 2026-12-07: due campioni con trasformazione per mazzo; i personaggi storici non si tolgono; la forza segue gli anime).
- **Mazzi da 14** (`basi.MAZZO`): i 12 di prima restano tutti, più due carte per mazzo: Ciurma + Barbanera e Katakuri; Shinobi + Itachi e Minato; Saiyan + Majin Bu e Whis; Cacciatori + Kokushibo e Inosuke. Il mazzo personale dell'album si completa a 14.
- **Valori propri del Duello a basi** (`mazzi_basi.VALORI_BASI`, applicati da `in_basi` in `basi_api.carte_di` e nelle viste; il motore resta puro, gli altri modi non cambiano): Luffy 5/8, Naruto 5/8, Vegeta 5/9, Tanjiro 3/6, Zenitsu 3/6, Nezuko 3/6. Goku resta 6/11 (il più forte), Vegeta sopra Luffy e Naruto: l'utente non accetta un Vegeta più debole di loro.
- `CAMPIONI_BASI`: Luffy e Zoro, Naruto e Sasuke, Goku e Vegeta, Tanjiro e Zenitsu.
- **Misura** (`scripts/misura_mazzi_basi.py`, CPU che ragiona, 600 partite a sfida): Ciurma 49,8, Shinobi 49,9, Saiyan 50,0, Cacciatori 50,3; sfide fra 48 e 52 (prima: 63, 43, 54, 39). Con la CPU euristica (`--semplice`) lo Shinobi scende a 44: quella CPU non sfrutta stordimenti e cure; si è dato peso alla CPU che ragiona. Verdetto finale: prova con persone vere.
- Prima, con 12 carte, l'equilibrio richiedeva di togliere Sanji, Robin, Jiraiya, Ace o Sabo: rifiutato dall'utente.
- Prossimo passo: regole e numeri delle trasformazioni dei campioni (una forma per campione scelta col mazzo: proposta, da confermare), da mostrare prima di implementare. Domanda aperta dell'utente: «è giusto che due avversari più scarsi sconfiggano Goku?» — risposto che sì (costano di più, scambio pari), e che la contromossa arriverà con le forme.

## Milestone 67 — Trasformazioni nel Duello a basi (branch `milestone/67-trasformazioni-basi`, sopra la 66)
Regole in `PROPOSTA_TRASFORMAZIONI_BASI.md` (approvate dall'utente il 2026-12-07: i danni restano, una forma per campione scelta in lobby, scelta nascosta al rivale).
- **Motore** (`basi.py`): `Forma` (carta della forma, supplemento, aumento, annuncio, effetto, n, attesa), `Stato.forme`/`usate`, ordini `trasforma` e `annuncia` (`ORDINI_FORMA`), `forma_di`, `motivo_forma`, passo 0 del turno `_trasformazioni` (prima gli annunci del turno prima, poi gli ordini), `_trasforma` con gli effetti (salto, aoe, multi, colpo, colpo_perfora, energia, buff, fronte, debole). Passive nuove: `perfora`, `maledetto`, `orgoglio`, `ego`, `ultra`. Chi cade/si ritira/passa torna come carta di partenza (`originale`); una volta sola anche dopo la ritirata.
- **Dati** (`forme_basi.py`): `FORME_BASI` per gli 8 campioni (Gear 4/5, Asura/Re degli Inferi, Eremita/Kurama, Segno Maledetto/Rinnegan, Super Saiyan/Ultra Istinto, Blue/Ultra Ego, Segno del Cacciatore, Dio del Tuono); `forma_basi` costruisce la carta della forma (stessa immagine AniList della base, collegata).
- **API**: `StartBasiIn.forme`, `MazzoBasiView.campioni`, `IstanzaView.forma` (solo le proprie carte), `annunciata` (visibile a tutti e due), `trasformata`; la CPU sceglie le forme a caso. Stanze: `MazzoBasi.forme` (segrete, `Room.forme_basi`, non in `view()`), `StanzaBasi.forme`.
- **CPU** (`ai_basi`): si trasforma se sopravvive al turno, tiene l'energia del supplemento; quella che ragiona prova anche «forma + un altro ordine»; `valuta` conta la forma annunciata.
- **Interfaccia**: scelta delle forme in lobby (`SceltaForme`, contro la CPU e fra amici), pulsante dorato `PulsanteForma` in cima al menu ordini (`basi-ordine-trasforma`/`annuncia`, `basi-ordine-balza` per Gear 4), segno «Forma» / «X al prossimo turno» sulla carta (`SegnoForma`), lampo dorato `.basi-lampo`, nome della forma sulla scheda, righe del racconto.
- **Misura** (`scripts/misura_mazzi_basi.py`, CPU che ragiona, 600 partite a sfida, forme a caso): Ciurma 49,3, Shinobi 49,8, Saiyan 50,7, Cacciatori 50,2; sfide 47-54. Senza forme: 49,8-50,3. Asura portata a 2 danni (con 1 la Ciurma scendeva a 47,9). Uso: circa 1,4 trasformazioni/annunci a partita per i due giocatori; le forme con annuncio si usano poco (la CPU le valuta male): da guardare con persone vere.
- Da fare: la CPU non usa il balzo di Gear 4; numeri da collaudare al tavolo.

## Milestone 68 — Ritratti delle forme (branch `milestone/68-ritratti-forme`)
AniList ha un'immagine sola per personaggio (niente Gear 4, Super Saiyan…). Decisione dell'utente del 2026-12-07: ritratti delle 14 forme generati con IA in locale (Chroma1-HD in ComfyUI, `C:\AI\forme\tutte.py`, 3 semi per forma, Tanjiro rifatto con `tanjiro.py`), scelti a mano e controllati (mani, simboli, colori). Serviti dal sito in `frontend/public/forme/<id-forma>.webp` (460×672). `basi_api.RITRATTI_FORME` + `immagine_di(c)`: la carta trasformata e `FormaView.immagine_url` usano il ritratto. Lobby: miniatura accanto a ogni forma. Crediti in /info aggiornati; eccezione annotata in CLAUDE.md.
- Da migliorare: Gear 4 (corpo rosso invece che con braccia nere più gonfie), Re degli Inferi (spade un po' strane). Si rifanno con altri semi/prompt.

## Milestone 69 — Partita a tutto schermo (branch `milestone/69-schermo-arena`)
Richiesta dell'utente del 2026-12-07: plancia troppo piccola, comandi sparsi sotto. `BasiBoard` ora è una schermata unica (`data-grande`, `fixed inset-0 z-[55]`) che copre il sito: in alto turno, comandi (ⓘ piste, racconto, 2D/3D, schermo intero vero con la Fullscreen API se c'è, «mostra il sito intorno» salvato in `inkiri-basi-grande`) e la riga del rivale (energia, mano coperta `basi-carte-rivale`, basi); in mezzo l'arena a tutta altezza (`ArenaSantuario` ha la prop `className`); in basso tu (energia, ordini, mazzo, basi), la mano e «Conferma il turno». Finita la partita torna alla pagina normale.
- Ordini come icone (`BasiComandi.tsx`: `IconaOrdine`, `IconaForma`) in fondo all'arena, nella fascia d'acqua che non copre le carte; la forma è una striscia dorata con ritratto, supplemento e vita. Un'icona spenta resta toccabile e dice il perché nella pillola in alto (`basi-istruzione`). Ai lati le icone coprivano la carta della corsia di sinistra: scartato.
- Pannelli sopra l'arena (`PannelloArena`): racconto (NON si apre da solo, l'utente lo trova fastidioso: il tasto 📜 ha un pallino dorato quando c'è un turno nuovo da leggere), effetti delle piste, dettagli della carta (dal nome della carta scelta, `basi-dettagli`).
- e2e nuovo: «partita a tutto schermo, icone degli ordini e pannelli». Playwright non clicca i pulsanti `aria-disabled`: nei test serve `force: true`.

## Milestone 70 — Duello a basi 2 (PR #105, approvata dall'utente il 2026-12-08: «si procedi con la a e poi metti online»)
Richiesta dell'utente del 2026-12-08: il Duello a basi «non si capisce ed è sbilanciato» (Ace batteva Goku, carte che sparivano appena entrate). Accordi presi: tre numeri Attacco/Difesa/Vita (danno = Att − Dif), turno a fasi visibili, passiva + attiva per ogni personaggio, nessuna passiva che annulla un colpo intero, budget per costo, ruoli dall'anime (Zoro e Sanji non sono tank, Jinbe sì; Akaza «lottatore»).
- Pagina da far leggere all'utente: `PROPOSTA_BASI_2.md` (regole, budget, ruoli, schede dei 56, misure).
- Prototipo puro: `backend/app/duello/basi2.py` (motore), `schede_basi2.py` (schede; Vita = budget − resto + `RITOCCHI` misurati), `ai_basi2.py` (CPU che prova le mosse), test `tests/test_basi2.py`, misure `scripts/misura_basi2.py` (3.600 partite in ~1 minuto: mazzi 48,1–51,4%, carte cadute all'ingresso 10% contro il 22% di oggi).
- Pesi misurati: +1 Attacco = 2,8 Vita, +1 Difesa = 3,3, ogni energia di un'attiva 3,4. Regola dei colpi decisa dall'utente: finché nella corsia c'è un nemico in piedi la base non si tocca; i colpi arrivano uno alla volta, l'avanzo di chi abbatte il difensore passa alla base e chi colpisce dopo trova la corsia vuota. Per non bloccare le partite le basi hanno 14 di vita (65% delle partite finisce con due basi distrutte).
- Collegato al sito: `basi_api.py` e `rooms/basi_stanza.py` usano `basi2`/`ai_basi2`; le carte senza scheda passano da `carta2_da_catalogo`. Arena: Attacco/Difesa in basso a sinistra su ogni carta (rosso/azzurro, `AttDif`), Vita come numero grande, tasto Abilità col nome della tecnica (`IconaAbilita`), segno dell'iniziativa in alto («1° tu/lui» sul telefono), racconto con turno/abilità/sfonda/cure. Tolti schiva, passa, annuncia e il balzo di Gear 4 come ordine di forma.
- Restano nel repo il vecchio motore `duello/basi.py` e `ai_basi.py` con i loro test: non più usati dal sito, da togliere in una pulizia.
- Da fare: ricontrollare carta per carta con la regola dei colpi in sequenza (fatto nella milestone 75); racconto del turno «a fasi» animato sull'arena (fatto nella milestone 76).

## Milestone 71 — Registro delle partite del Duello a basi e «Segnala un problema»
Richiesta dell'utente del 2026-12-08: «a volte succede qualcosa di sbagliato», servono log per controllare.
- Ogni partita (CPU e fra amici) salva in `registri_basi` (migrazione `c4e6a8b0d2f4`) seme, mazzi, forme e i piani dei due lati a ogni turno: il motore è deterministico, quindi la partita si rigioca identica (`app/duello/registro_basi.py`, `app/basi_registro.py`). Se il salvataggio fallisce il gioco continua. I registri non segnalati si cancellano dopo 7 giorni.
- Nel gioco: «Segnala un problema» nei pannelli «i» e racconto e a fine partita; chiede una nota e mostra un codice di 6 caratteri.
- Per controllare: `cd backend && uv run python ../scripts/rigioca_basi.py CODICE [--turno N]` (scarica da Render solo i registri segnalati; se la partita è in corso aspetta 10 minuti, perché il registro mostra le mani di tutti e due). Stampa plancia con Att/Dif/Vita, piani e ogni evento.

## Milestone 72 — «Quiz anime» e titoli su «giochi anime» per le ricerche su Google
Richiesta dell'utente del 2026-12-08 («non ho pagine su cose che potrebbero portare persone dalle ricerche»). Search Console era già attiva (proprietà `inkiri.it`, sitemap letta il 7/12, 3 pagine indicizzate).
- Google Trends, Italia, ultimo anno (interesse relativo): «giochi anime» 52, «giochi one piece» 40 (soprattutto console), «quiz anime» 5–9, «quiz one piece» 4, «quiz naruto», «indovina l'anime», «quiz sigle anime» ~0. Per questo una prima versione con 24 pagine «Quiz <anime>» è stata scartata dall'utente (pagine senza ricerche, rischio contenuto sottile).
- `/quiz`: il quiz «Chi è?» su tutti gli anime con menu «Anime» per sceglierne uno (`serie` in `/api/quiz/zoom/personaggio/nuovo`); `/quiz/one-piece`: l'unica serie con ricerche proprie. Entrambe nella sitemap, link da /sfide e dal footer.
- Titoli di home e Duello riscritti su «giochi anime online gratis» / «gioco di carte anime online».
- Serie del menu in `frontend/lib/quiz-anime.json` da `scripts/gen_quiz_anime.py` (serie con almeno 5 personaggi; Assassination Classroom escluso per un personaggio sbagliato nei dati).
- Idea dopo: modalità «difficile» per One Piece (la variante più cercata è «quiz one piece difficile»); nomi dei personaggi nell'ordine italiano (oggi «Luffy Monkey»).

## Milestone 73 — Google Analytics
Richiesta dell'utente del 2026-12-08 (ha creato la proprietà, stream «inkiri.it», ID `G-9WXZ4R1EN1`).
- `components/GoogleAnalytics.tsx` + `lib/googleAnalytics.ts`: GA4 parte solo con il consenso del banner e solo su inkiri.it (non su anteprime, sviluppo, test); senza segnali pubblicitari. Se il consenso viene ritirato si disattiva e cancella i cookie `_ga`.
- Gli eventi di `lib/eventi.ts` (apertura, partita_inizio, partita_fine, rivincita, abbandono, condividi) vanno anche a GA, oltre che al nostro server.
- /info: testo aggiornato (GA con cookie, Vercel senza cookie, conteggio anonimo) e pulsante «Cambia la scelta sui cookie» (`cambiaScelta` in CookieBanner); testo del banner con i nomi degli strumenti.
- Da fare dall'utente: collegare Search Console ad Analytics (Amministrazione → Collegamenti di prodotti → Search Console). Per i canali (TikTok, Reddit, Discord…) usare link con `?utm_source=...`.

## Milestone 74 — Fabbrica di video per i social
Richiesta dell'utente del 2026-12-08 («non so come far crescere il pubblico, come montare video brevi»).
- `scripts/fabbrica_video.py`: video verticali 1080x1920 (~33 s) in tre formati come i giochi del sito: «chi» (Chi è?, personaggi), «scorcio» (Che anime è?, dettaglio della copertina), «indizi» (Indovina l'anime, 4 indizi in 10 s). Uso dalla cartella backend: `uv run --with pillow --with fonttools --with brotli python ../scripts/fabbrica_video.py --settimana` (7 video, formati alternati), oppure `--serie famosi one-piece ...` / `--formato scorcio --quanti 2`.
- Scelte dell'utente: sfocatura (non quadretti) che si scopre a 5 tappe in 7 s; niente rumore alle tappe (solo tic, ronzio a tempo scaduto, campanello); scritte in stile copertina (sfumatura, bordo nero, rilievo); il video NON dice le risposte: sfida all'inizio («Solo i veri fan li indovinano tutti»), «Tempo scaduto! Scrivi il n°X nei commenti» dopo ognuno, finale con le 3 carte coperte e «Gioca gratis su inkiri.it» (niente «soluzioni nel commento fissato», tolto dall'utente); sfida iniziale di 5 s, righe che entrano una alla volta.
- `testi.txt` per ogni video: didascalia con hashtag e le soluzioni (solo per chi pubblica).
- Uscita in `video_social/<data>/` (in .gitignore); `video_social/usati.json` evita di ripetere personaggi («p…») e anime («a…»). I ritratti e le copertine AniList vengono scaricati solo in una cache locale per comporre i video, non sono serviti dal sito.
- Le sigle non sono un formato: la musica ha i diritti e TikTok toglierebbe l'audio.

## Milestone 75 — Nomi all'italiana, ritratti nuovi, equilibrio ricontrollato (branch `milestone/75-nomi-ritratti-equilibrio`)
Richiesta dell'utente del 2026-12-09.
- **Nomi**: `backend/app/quiz/nomi.py` (`nome_it`) mette i nomi nell'ordine e nella grafia italiani («Monkey D. Luffy», «Roronoa Zoro», «Satoru Gojo»: niente vocali lunghe «ou/uu», con eccezioni come Lelouch, Inoue, Makunouchi, Garou). Lo applica `dati.personaggi()` al caricamento; il nome di AniList resta in `alt`, quindi chi lo scrive indovina lo stesso. `frontend/lib/quiz-anime.json` rigenerato; la fabbrica di video usa la stessa funzione.
- **Ritratti**: rifatti Gear 4 (braccia nere di haki, tatuaggi, vapore, cappello sulla schiena) e Re degli Inferi (cicatrice e bagliore rosso sull'occhio sinistro, spada in bocca e una per mano) con Chroma, prompt in `C:\AI\forme\rifai.py`, 6 semi ciascuno.
- **Equilibrio carta per carta** con la regola dei colpi in sequenza: `scripts/equilibrio_carte_basi2.py` sostituisce una carta per volta con una carta «liscia» dello stesso costo e confronta le vittorie del mazzo sugli stessi semi (300 partite per lato contro ogni altro mazzo). Più forti della media del loro mazzo: Franky, Goku, Luffy, Zoro, Kokushibo, Sanemi; più deboli: Bulma, Whis, Majin Bu, Gohan, Jinbe, Kakashi. Ma i mazzi con i ritocchi di oggi sono già pari (2.400 partite: 48,8–50,6%) e ogni correzione provata, anche solo −1 Vita a Franky, Goku e Kokushibo, li allarga a 46,7–53%: **ritocchi lasciati come sono**. Le carte forti lo sono soprattutto per le forme (Goku, Luffy, Zoro) e il mazzo lo compensa. Da rivedere solo con partite vere o se un mazzo personale con quelle carte domina.

## Milestone 76 — Turno a fasi e segno KO (branch `milestone/76-turno-animato-ko`)
Richiesta dell'utente del 2026-12-09: vedere i colpi uno alla volta e il «KO» di chi cade.
- Dopo «Conferma il turno» la plancia (3D e piatta) rivede il turno colpo per colpo, 750 ms a passo: chi colpisce ha un bagliore giallo (`.basi-attacca`), chi è colpito un lampo rosso (`.basi-colpito`, verde per le cure) e un numero «−4» su fondo rosso (`.basi-segno`); la vita delle carte e delle basi scende passo per passo; la base che cade si vede al suo colpo. In alto «Il turno si gioca: colpo N di M» con «Salta» (`basi-fase`, `basi-salta`) al posto dell'istruzione. Con «riduci movimento» non c'è il rivedere (anche nei test e2e normali).
- `passiTurno(prima, dopo, eventi)` in `lib/basi.ts` (pura, test in `basi.test.ts`): parte dallo stato del turno prima (ricordato dalla plancia; si ricalcola solo quando cambia il turno, perché nelle stanze lo stesso stato arriva più volte) e apre un passo a ogni `colpo`/`abilita`. Senza lo stato di prima (partita ripresa) niente passi.
- KO: l'evento `cade` del motore ora ha `posto` e `carta` (e l'API aggiunge `carta_view`); la carta caduta resta al suo posto grigia e inclinata con il timbro rosso «KO» (`data-ko`, `basi-ko`) fino al turno dopo. Il posto resta libero e si tocca come un posto vuoto.
- e2e «turno a fasi» (con movimento, plancia piatta, si schierano più carte per far cadere qualcuno).

## Milestone 77 — Cornice del santuario intorno alla mappa (branch `milestone/77-cornice-santuario`)
Richiesta dell'utente del 2026-12-09: barre sopra e sotto la mappa più belle, più spazio alle piste. **La mappa 3D con le piste non si toglie mai** (proposta una plancia piatta: bocciata). Bocciati anche: tre posti in fila lungo la pista, barre «a riquadri», stili A/B; scelto lo stile C (mappa grande, mano a ventaglio) con la veste «Santuario».
- `components/basi/BasiCornice.tsx`: `Trave` (SVG laccato), `TargaTurno` (`basi-turno`, testo intero in sr-only), `Medaglione` (ritratto: prima carta vista di ciascuno), `Gemma` (SVG sfaccettata), `Pagode` (basi), `Lanterne` (ordini), `CartaMano` (cornice d'oro, costo nella gemma e vita nel cuore in alto a sinistra), `PulsanteConferma` («CONFERMA» / «IL TURNO»; aria-label «Conferma il turno»).
- Tasti in alto a moneta (`TastoBarra`): piste, ultimo turno e menu ☰ (`basi-menu`) con 2D/3D (`basi-vista`), schermo intero e «mostra il sito intorno» (`basi-grande`): i test aprono prima il menu.
- Arena: `render(..., frame)` in `santuario.js` accetta la mezza altezza/larghezza minime; `PISTE = [7.6, 8.1]` inquadra solo le piste (dentro lo schermo anche sul telefono). `senzaCornice` toglie bordo e angoli; la plancia sfuma con una maschera.
- Carte in campo sull'arena un po' più grandi (vita in alto a destra, attacco/difesa in basso).

## Milestone 78 — Pagina «Duello» e mazzi personali del Duello a basi (branch `milestone/78-duello-scelta-mazzi-basi`)
Richiesta dell'utente del 2026-12-09: «Duello» resta la modalità principale e apre una pagina di scelta; il Duello a basi è il principale (più grande); poi Draft e Asta (combattimento 7v7). Il Duello a basi si gioca col proprio mazzo; chi non ce l'ha va portato a crearlo. Decisioni: primo mazzo = uno dei 4 mazzi pronti in regalo (una volta sola); i mazzi si fanno solo con carte possedute.
- `/duello` = `components/duello/DuelloScelta.tsx` (`scelta-basi`, `scelta-draft`, `scelta-asta`: crea la stanza d'asta come «Crea stanza» della home). Il draft di prima è a `/duello/draft` (e2e aggiornati).
- Backend `app/mazzi_basi_api.py`: `GET/PUT /api/basi/miei/{pid}` (carte possedute con i numeri a basi, mazzi con `errori` e `campioni`), `POST /api/basi/miei/{pid}/regalo` (409 la seconda volta). Regole: 14 carte diverse, possedute, niente forme (`--`). Colonne `profiles.mazzi_basi` (JSON) e `regalo_basi` (migrazione `b7d9f1a3c5e8`). `/api/basi/start` con `mazzo:"personale"` usa questi mazzi (il vecchio riempimento dei mazzi da 8 dell'album è tolto); se il mazzo è ancora uguale a un mazzo pronto la CPU ne sceglie un altro. I mazzi pronti restano nell'API per le stanze fra amici e la CPU.
- `/duello/basi`: senza profilo si scrive il nome (`basi-nome`), senza mazzi il regalo (`basi-regalo-{id}`), poi la scelta del mazzo (`basi-mio-{k}`) con le forme dei campioni. Editor a `/duello/basi/mazzi` (`MazziBasiEditor.tsx`: `editor-*`, curva dei costi, filtro per ruolo, fino a 5 mazzi).
- Prossime parti (approvate): 2) via il piano di battaglia da tutto il 7v7; 3) Classificata e Scala sul Duello a basi col proprio mazzo (prima chiedere le scelte). Le stanze fra amici a basi restano con i mazzi pronti. Equilibrio: solo i 56 personaggi dei mazzi pronti hanno numeri ritoccati, gli altri sono calcolati.

## Milestone 79 — Via il piano di battaglia dal 7 contro 7 (branch `milestone/79-via-piano-battaglia`)
Richiesta dell'utente del 2026-12-09 (parte 2 di 3): togliere da tutto il 7v7 il piano di battaglia (tattiche Assalto/Tecnica/Guardia per fase, mossa finale «subito/carica», formazione).
- Partita veloce, sfida del giorno, asta, specchio, raid: lo scontro parte subito dopo la squadra; nessuna tattica né per i giocatori né per la CPU (`simulate` senza `tattiche`/`carica`/`formazione`). Tolti la fase `plan` delle stanze, il messaggio `plan`, `plan_timeout`, `plan_deadline`, `chat_plan`, i voti della chat `!f1`/`!carica`/`!form`, l'anteprima `/api/quick/fase`, gli obiettivi «Stratega» e «Sangue freddo».
- Tolta anche la vecchia Scala 7v7 (`app/scala.py`, `ScalaLadder.tsx`): `/scala` usa già la Scala a duelli.
- Il motore conserva le tattiche (`engine/tattiche.py`, evento `fase`): servono a rivedere le partite vecchie salvate.
- Prossima parte: Classificata e Scala sul Duello a basi col proprio mazzo (prima chiedere le scelte all'utente).

## Milestone 80 — Classificata e Scala sul Duello a basi (branch `milestone/80-ranked-scala-basi`)
Parte 3 di 3 della richiesta del 2026-12-09. Scelte dell'utente: punti e classifica da zero; avversario = mazzo a basi di un giocatore vero del suo livello mosso dalla CPU (mazzi pronti se non ce n'è); nella Scala dopo ogni vittoria 1 potenziamento su 3 per la corsa.
- Classificata (`app/ranked.py`): `POST /api/ranked/{pid}/start {indice, forme}` crea subito la partita a basi col proprio mazzo (sconfitta provvisoria come prima) e risponde `{avversario, partita}`; i turni passano da `/api/basi/{id}/turno`, che a fine partita mette `ranked` (RankedEsito) nella risposta. I fantasmi ora sono mazzi a basi da 14 carte. Migrazione `c8e0a2b4d6f8`: MMR 1000 e partite 0 per tutti, fantasmi vecchi cancellati. CPU «normale» (pensata), «facile» sotto 800 punti.
- Scala (`app/scala_basi.py`, `/api/scala-basi`): corsa col proprio mazzo, 12 gradini; rivali = i 4 mazzi pronti a rotazione con +1 Vita ogni 2 gradini, boss ogni 4 con +1 Attacco; CPU facile ai gradini 1-2. Vittoria → 3 potenziamenti (+3 Vita, +1 Attacco, +1 Difesa) su tre carte diverse, valgono solo nella corsa e non sulle forme. Premio a fine corsa con `assegna_premio_scala`. Tolta la Scala a duelli (`scala_duelli.py`) e le parti ranked/scala del Duello a draft.
- Esiti in `app/esiti_basi.py` (usati da `basi_api.py` senza import circolari). Frontend: `SceltaMazzoBasi.tsx` (profilo, regalo, mazzo, forme) e `PartitaBasi.tsx` riusati da `BasiGame`, `RankedBasi` (`/ranked/gioca`) e `ScalaBasi` (`/scala`).
- Da misurare con persone vere: la difficoltà della Scala (numeri dei bonus scelti a occhio). Equilibrio: i personaggi fuori dai mazzi pronti hanno numeri calcolati e una prova a simulazione mostra che un mazzo costruito con loro batte i mazzi pronti più dell'80% delle volte: va ribilanciato.

## Milestone 81 — Equilibrio delle carte a basi fuori dai mazzi pronti (branch `milestone/81-equilibrio-carte-basi`)
Richiesta dell'utente del 2026-12-09, dopo che la Classificata e la Scala si giocano col proprio mazzo.
- Misura (`scripts/bilancia_carte_basi.py`): 1.500 mazzi casuali da 14 contro i 4 mazzi pronti (~24.000 partite, CPU pensata). Voto di una carta = media dei mazzi che la contengono meno la media; riferimento = carte ritoccate dello stesso costo.
- Scoperta: in media le carte calcolate NON sono più forti (scarto medio −0,4%); erano però sparse ±5%. Correzione: `CORREZIONI_VITA` in `duello/schede_basi2.py` (89 carte, 39 giù e 50 su, 75% dello scarto, solo oltre il 2%, massimo ±4 Vita).
- Verifica con semi nuovi: per le carte corrette la correlazione fra le due misure è scesa da ~0,6 (quella delle carte non toccate) a 0: resta solo rumore.
- Ancora aperto: alcune carte dei mazzi pronti sono sopra la media (Luffy, Zoro, Goku, Minato, Inosuke, Akaza, Zenitsu) e Jinbe/Kokushibo sotto; non toccate perché l'equilibrio fra i mazzi pronti è già misurato (`scripts/misura_mazzi_basi.py`). Un mazzo «tutte stelle» batte i mazzi pronti ~85% delle volte: è il vantaggio del costruire il mazzo.

## Milestone 82 — Chi cade non colpisce (branch `milestone/82-chi-cade-non-colpisce`)
Richiesta dell'utente del 2026-12-10: non era intuitivo che una carta caduta colpisse ancora nello stesso turno.
- `basi2.gioca_turno`, fase dei colpi: una carta a 0 Vita salta il suo colpo. L'ordine è ora coppia per coppia (corsia, posto) e in ogni coppia colpisce prima chi ha l'iniziativa (che si alterna); prima era sempre il lato 0, cosa che con la regola nuova avrebbe dato un vantaggio fisso.
- Equilibrio rimisurato (`misura_basi2.py --partite 150`): i Cacciatori scendevano al 46% → +1 Vita a Giyu, Tanjiro, Zenitsu, Muichiro (`RITOCCHI`); ora i mazzi stanno fra 48% e 53%, lato 0 al 48,6%. Le carte calcolate (`bilancia_carte_basi.py`) hanno la stessa dispersione di prima: nessuna nuova correzione.
- Testi delle regole e dell'iniziativa aggiornati in `it.json`; test `test_chi_cade_prima_del_suo_colpo_non_colpisce` e `test_l_iniziativa_decide_chi_colpisce_prima_e_si_alterna`.

## Milestone 83 — Energia che si accumula (branch `milestone/83-energia-a-banca`)
Richiesta dell'utente del 2026-12-10: con 6 energia a turno (+3 di riserva) si poteva schierare un big quasi sempre.
- `basi2`: 3 energia al primo turno, poi +2 a turno; quella non spesa resta tutta (via `ENERGIA_MAX`/`RISERVA_MAX` e il campo `riserva_max` della vista). La CPU risparmia per una carta grossa quanto basta per giocarla al turno dopo.
- Effetto (800 partite, mazzi pronti): carte in campo a partita 12,9 → 5,5 per giocatore, big 4,5 → 1,7, trasformazioni 0,9 → 0,3, durata e basi cadute invariate. Un mazzo di sole carte da 1-2 vince ~59% contro i pronti, come uno pieno di big (~60%): il mazzo tutto big non domina più.
- Equilibrio: Ciurma al 45% → Nami da -1 a 0, +1 Usopp/Nico Robin/Chopper/Sabo, +2 Jinbe; Shinobi → Gaara da -1 a 0, +1 Shikamaru. Mazzi pronti fra 47,6% e 52,1%, lato 0 50,1%. Carte calcolate: dispersione 2,1% (rumore), nessuna nuova correzione.
- Da guardare: le trasformazioni ora si usano poco (costano energia che serve alle carte).

## Milestone 84 — Dati strutturati per il nome «Inkiri» (branch `milestone/84-dati-strutturati`)
Cercando solo «inkiri» il sito usciva in basso: il nome è usato anche da altri (Inkiri Piracanga, un vecchio servizio finanziario).
- Home (`app/page.tsx`): nuovo nodo `Organization` (nome, url, logo `icons/icon-512.png`); `WebSite` con `alternateName` (`seo.nomiAlternativi` in `it.json`: «Inkiri.it», «Inkiri giochi anime») e `publisher`; anche il nodo `VideoGame` punta all'organizzazione. Test `e2e/dati-strutturati.spec.ts`.
- Aperto: quando i profili TikTok/Instagram/YouTube esistono, aggiungere i loro indirizzi in `sameAs` dell'organizzazione.

## Milestone 85 — Editor dei mazzi a basi più comodo (branch `milestone/85-editor-mazzi`)
Richiesta dell'utente del 2026-12-10: migliorare la costruzione dei mazzi, con filtro per anime.
- `MazziBasiEditor`: filtri combinabili per anime (con quante carte), costo (6+), ruolo e nome, ordine per costo/nome/anime, «Azzera filtri»; logica pura in `lib/filtriMazzo.ts` (test Vitest).
- Tasto «i» su ogni carta: scheda con numeri, abilità, passiva e forme (le forme arrivano da `/api/basi/mazzi` e dai mazzi salvati), «Metti nel mazzo»/«Togli»; Esc o tocco fuori la chiude.
- Carte già nel mazzo: «✓ Nel mazzo» e più spente. Mazzo su due righe da 7, curva con i numeri, anime nel mazzo.
- Telefono: barra fissa con «n/14» e «Salva» sopra la navigazione del sito. Test `e2e/mazzi-editor.spec.ts` a 390 px.

## Milestone 86 — Home rifatta (branch `milestone/86-nuova-home`)
Richiesta dell'utente del 2026-12-10: la home raccontava ancora il Duello vecchio (corsie, otto carte) e non aiutava la SEO.
- `components/Home.tsx`: marchio Inkiri + H1 «Giochi anime online gratis»; tasti «Gioca il Duello a basi» (`/duello/basi`) e «Indovina il personaggio» (`/quiz`, il quiz dei video); carte vere del Duello a basi nella scena (`CartaMano` senza onClick = solo disegno).
- «Bentornato» (solo con profilo): livello, lega in Classificata, Kiri, carte; «I tuoi mazzi» e «Sfide di oggi» (nuove se non viste, chiave `sfide-viste`).
- «Scegli a cosa giocare»: Duello a basi (tre passi, link a Classificata, Scala, regole, altri modi) + Quiz anime, Sfide del giorno, Con gli amici. Poi «Le sfide di oggi», «La tua collezione» (mazzi, album, bustine), guida per Google riscritta sulle regole attuali.
- Il modulo delle stanze (asta/torneo, quiz musicale, duello 1v1, prova, streamer, codice) è in `components/StanzeAmici.tsx` sulla nuova pagina pubblica `/con-gli-amici` (sitemap, menu, footer, guida e briciole). I test e2e che creavano stanze ora partono da lì.
- Test `e2e/home.spec.ts`. Motto del footer aggiornato.

## Revisione completa del 2026-12-10 — milestone 87 fatta, le altre in attesa della scelta dell'utente
Richiesta dell'utente: revisione da cima a fondo (codice, grafica, logica, SEO) e capire perché il Duello a basi è «confusionario, poco comprensibile e non entusiasmante». Solo analisi: nessun file del gioco modificato.
- Il rapporto è in `REVISIONE_COMPLETA.md` (radice del repo, **escluso da git** con `.git/info/exclude` perché descrive imbrogli possibili: non pubblicarlo finché non sono corretti). Script e dati delle misure in `revisione_misure/` (anch'essa esclusa): `motore/harness.py` prova varianti di regole con `VARIANTE=nome,nome`, si lancia da `backend` con `uv run python`.
- Diagnosi del Duello a basi (partita giocata dal vivo + circa 30.000 partite simulate): non si può prevedere un turno (carte rivali non leggibili, 26% dei colpi diverso da Attacco − Difesa, racconto col numero sbagliato nel 10% dei colpi), si fa poco (1,3 azioni a turno, 5-6 carte giocate su 14, nessuna trasformazione nel 40% delle partite), manca il finale (46% delle partite decise ai punti al turno 12, nessun suono, schermata finale di una parola).
- Tre regole provate e misurate, da far giocare a persone vere prima di decidere: pista conquistata (spostarsi non fa perdere il colpo), abilità gratis una volta, campione sempre in mano con forma a −1.
- La CPU del Duello a basi ha tre difetti (guarda la mano del giocatore, spreca energia in abilità, sceglie le carte in ordine alfabetico): l'equilibrio dei mazzi va rimisurato dopo la correzione.
- Ordine proposto (sezione 9 del rapporto), ogni milestone con il via dell'utente («Procedi» del 2026-12-10 valeva solo per la 87): 87 capire il Duello + partita che sopravvive alla ricarica; 88 imbrogli e tenuta; 89 CPU; 90 regole nuove dietro un interruttore; 91 suoni ed effetti; 92 SEO; 93 pulizia delle modalità vecchie.
- Correzioni a questo file: il giorno delle sfide È in ora italiana e il limite di richieste c'è già (i punti più sopra che dicono il contrario sono vecchi).
- Domande aperte all'utente: provare le tre regole in stanza di prova? poteri delle piste tre o uno solo? quali modalità vecchie nascondere? rifare le rarità (oggi 142 leggendarie su 339)?

## Milestone 87 — Capire il Duello (branch `milestone/87-capire-il-duello`)
Via dell'utente il 2026-12-10 («Procedi»). Nessuna regola di gioco cambiata: si vede meglio cosa succede.
- **Anteprima del turno**: `B.anteprima(s, lato, piano)` in `basi2.py` gioca il turno su una copia col piano del rivale vuoto (non usa niente di nascosto). `POST /api/basi/{id}/anteprima` contro la CPU, messaggio `basi_anteprima` (risposta privata con `rid`) nelle stanze. Sulla plancia: «−n» tratteggiato sulle carte e sulle basi, ✕ se la carta cadrebbe, e toccando una carta la frase «Se il rivale non cambia nulla, X colpisce Y: n danni» con freccia tratteggiata. Tutto in `components/basi/BasiAnteprima.tsx` (anche le frecce degli ordini e la guida).
- **Carte del rivale leggibili**: un tocco apre la scheda («Carta del rivale»). «Attacca» è spento se nella pista c'è un solo nemico (non cambierebbe nulla).
- **Racconto coi danni veri**: l'evento `colpo` porta i danni fatti davvero (`n`), più `pieno` e `motivi` quando sono meno di Attacco − Difesa; nuovo evento `abilita_persa` (carta stordita o caduta: l'energia torna).
- **Correzioni del motore**: abilità non partita → energia restituita; Sacrificio solo su un nemico della stessa pista; il Riparatore non supera la Vita iniziale della base (`Base.massimo`); colpi alla base in assedio col numero giusto; i poteri Vulcano e Sorgente stanno sulla pista col disegno giusto (`secondo_il_disegno`, registro `VERSIONE = 2`: i registri vecchi si rigiocano col vecchio ordine); nelle stanze il piano di un turno già passato è rifiutato (`turno_passato`); alla rivincita le forme seguono lo scambio dei lati.
- **Parole**: ovunque «pista» (prima «corsia» e «pista» mescolate); regole riscritte (9 punti, chiuse di default sotto la partita); targa di ogni pista con l'effetto del potere in breve; «✦» accanto ad Attacco o Difesa se la passiva li cambia (`segno_passiva`).
- **Guida in tre passi** alla prima partita (`inkiri-basi-guida`; «Rivedi la guida» nel menu). L'avviso sul turno vuoto esce una volta sola (`inkiri-basi-avviso`) e solo se si poteva schierare.
- **La partita sopravvive alla ricarica**: `lib/usePartitaSalvata.ts` tiene nel browser i dati di avvio (`inkiri-partita-libera|ranked|scala`) e al ritorno chiede lo stato a `GET /api/basi/{id}`; se il server non ha più la partita (404) o è finita, si riparte dalla scelta del mazzo. Trappola: le partite stanno in memoria sul server, un riavvio di Render le perde comunque.
- **Errori visibili**: `lib/api.ts` ha un tempo massimo (70 s) e la classe `ErroreApi` (`status` 0 = rete); niente più «Failed to fetch». L'errore compare sopra la plancia (si chiude con un tocco) e il piano resta. La scelta del mazzo ha «Riprova» invece di «Carico…» senza fine.
- **Telefono**: Attacco e Difesa della mano in colonna a sinistra (sempre scoperti), la mano si stringe fino a 7 carte.
- Test: 10 nuovi in pytest (545 in tutto), Vitest aggiornati (49), `e2e/basi.spec.ts` con il test «guida, anteprima, carta del rivale, ripresa».
- NON fatto qui (resta per le milestone dopo): CPU (89), regole nuove (90), suoni e finale (91), testi SEO `comeSiGioca`/`seo.duello` ancora sul gioco vecchio (92), imbrogli e cambio nome del profilo (88). L'anteprima non sa cosa farà il rivale: può sbagliare, e lo dice («se il rivale non cambia nulla»).

## Milestone 88 — Imbrogli e tenuta (unita con la PR #123, online su Render e Vercel dal 2026-12-10)
Via dell'utente il 2026-12-10 («parti con le milestone»). Nessuna regola di gioco cambiata.
- **Limiti di richieste**: l'indirizzo di chi chiama si legge con `ip_cliente()` in `app/limite.py` (intestazione `cf-connecting-ip` scritta dal proxy di Render, poi `true-client-ip`, poi l'indirizzo del collegamento; si cambia con la variabile `IP_HEADERS`). Prima valeva la prima voce di `X-Forwarded-For`, che la sceglie il visitatore: provato sul server vero, 330 richieste passavano senza blocco. **Verificato sul server vero il 2026-12-10** dopo il deploy (PR #123, commit `792adf9`): con `X-Forwarded-For` o `True-Client-IP` falsificati passano 300 richieste e poi arriva il 429; con `CF-Connecting-IP` falsificato il proxy di Render rifiuta subito (403).
- **Accesso**: oltre al blocco per indirizzo+nome (5 errori in 10 minuti) c'è un blocco per solo nome (25 errori in 10 minuti da qualunque indirizzo).
- **Classificata**: una partita alla volta per profilo. `POST /api/ranked/{id}/start` con una partita ancora in corso restituisce quella (stesso rivale), senza toccare i punti.
- **Scala**: il gradino si apre sotto un lucchetto e `chiudi` conta solo la partita in corso della corsa (`partita_id`); una partita vecchia o doppia non fa salire.
- **Registro delle partite**: quello di una partita non finita si legge solo quando la partita non si può più giocare (`RUN_TTL`, 2 ore), non dopo 10 minuti. Una partita più vecchia di `RUN_TTL` non accetta più turni.
- **Memoria**: tetto di 2000 partite a basi e 2000 corse della Scala in memoria; oltre, escono le più vecchie (per ultime le Classificate e le Scale in corso).
- **Stanze**: chi non riceve più i messaggi risulta assente (`Room.stacca`) e il suo collegamento viene chiuso, così il browser si ricollega: prima restava «collegato» per sempre e l'asta lo aspettava. Una stanza con qualcuno collegato non scade dopo 30 minuti di silenzio (tetto 6 ore). Un errore in un passo del ciclo della stanza (database giù a fine asta) viene annotato e si riprova dopo 5 secondi, invece di fermare la stanza.
- **Profilo**: `useProfile()` distingue «il profilo non esiste» (404) da «il server non risponde» (`errore`). Nel secondo caso `/duello/basi` e `/profilo` mostrano «Riprova» (`components/ProfiloNonCaricato.tsx`) e non il modulo «crea profilo», che rinominava il profilo vero. Chi ricarica il profilo avvisa le altre parti della pagina: il saldo in alto si aggiorna dopo premi e bustine.
- Test: 10 nuovi in pytest (555), un test e2e nuovo; il test e2e della partita fra amici non dipende più dalla mano pescata (falliva circa una volta su quattro).
- **Lasciato com'è, decide l'utente** (dettagli nel rapporto, sezione 5.3): le sfide del giorno hanno la stessa soluzione per tutti e i profili sono gratis, quindi chi vuole la soluzione la trova comunque (come in Wordle); chiuderla davvero vuol dire cambiare i premi o togliere la soluzione a chi gioca senza profilo. I premi delle modalità vecchie hanno già il tetto di 30 partite premiate al giorno.
- NON fatto: seconda scheda sulla stessa stanza, resa nei duelli in stanza, pulizia delle Partite veloci vecchie nel database.

## Milestone 89 — CPU onesta e sveglia (unita con la PR #124, online su Render e Vercel dal 2026-12-10)
Via dell'utente il 2026-12-10 («parti con le milestone»). Cambia solo `backend/app/duello/ai_basi2.py`; nessuna regola e nessuna carta toccata.
- **Onesta**: per immaginare le mosse del rivale la CPU usa `cio_che_vede()`, una copia della partita senza la mano del rivale e senza le forme che non ha ancora mostrato. Prima usava la partita vera. Costo misurato dell'onestà: circa 5 punti (la stessa CPU che sbircia vince 55 a 45).
- **Energia**: `valuta()` conta l'energia rimasta (`PESO_ENERGIA = 3`; fra 2 e 5 il risultato non cambia, a 0 perde 40 a 60). Non spreca più energia in abilità che rendono meno di una carta.
- **Carte**: a pari costo schiera quella col posto migliore (più un po' di caso), non la prima in ordine alfabetico.
- **Misure** (banco in `revisione_misure/motore/m89.py`, fuori da git; la CPU di prima è salvata lì come `ai_sito_87.py`): la CPU nuova batte quella di prima 62 a 38 (1.440 partite) e batte il «pilota automatico» 83 a 17 (prima 60 a 40). Mazzi con la CPU nuova da entrambi i lati (720 partite): Ciurma 52,6% · Saiyan 50,6% · Shinobi 49,6% · Cacciatori 47,2%; chi ha l'iniziativa al primo turno 47%. Equilibrio buono: nessuna carta ritoccata.
- Conseguenza per chi gioca: il livello «normale» (Duello libero, Classificata sopra gli 800 punti, Scala dal gradino 3) è più difficile di prima. Il livello «facile» usa ancora gli ordini semplici e cambia solo nella scelta delle carte.
- Test: `backend/tests/test_ai_basi2.py` (4 test: non sbircia, non tocca la partita vera, energia, scelta a pari costo). 559 test in tutto.

## Milestone 90 — Regole di prova «nuove» accanto alle classiche (branch `milestone/90-regole-di-prova`, SOLO IN LOCALE)
Via dell'utente il 2026-12-10 («Sì» a: pubblicare la 89 e costruire la 90 in locale). **Non è stata spinta su GitHub né messa online**: serve un nuovo sì. Nasce dal riesame del combattimento (`RIESAME_COMBATTIMENTO.md`, fuori da git).
- **Cosa sono**: un secondo insieme di regole, `B.NUOVE`, scelto con un interruttore «Regole nuove (di prova) / Regole classiche» nel Duello libero contro la CPU (`/duello/basi`, la scelta resta sul dispositivo) e nella lobby delle stanze fra amici (lo sceglie chi ospita). Classificata e Scala restano classiche. Senza dire niente, tutto resta come prima.
- **Le regole nuove** (`Regole` in `backend/app/duello/basi2.py`): energia a crescendo (2, 3, 4… fino a 9) con riserva massima di 2; partita di 9 turni, assedio dal 7; Vita delle carte al 60% e danno delle mosse al 60% (`adatta`, `MOSSE_A_DANNO`); mossa speciale gratis ma una volta per carta (`Istanza.mossa_usata`, il Risveglio la ricarica); pista conquistata (dalla pista dove hai abbattuto la base ci si sposta e si colpisce); Risveglio (la forma non costa energia e non ha attesa: si prende con un ordine quando la carta ha perso metà della Vita, `motivo_forma`); l'iniziativa del primo turno la decide il seme.
- **Dove passano**: `B.nuovo(..., regole=)` adatta da solo mazzi e forme; `basi_api.crea_partita(..., regole=)` e `StartBasiIn.regole`; `StatoBasiView` dice `regole`, `mossa_una`, `risveglio`, `energia_prossima`, `riserva`; `IstanzaView` dice `forma_motivo` e `mossa_usata`; messaggio di lobby `basi_regole` (solo host), `Room.regole_basi`, `StanzaBasi.regole`; il registro salva `"regole"` e chi non ce l'ha si rigioca con le classiche.
- **CPU**: non tiene energia da parte quando c'è la riserva, non propone la mossa già usata, e l'energia rimasta vale poco (`PESO_RISERVA = 0.5`).
- **Interfaccia**: contesto `RegoleNuove` (`frontend/components/basi/regole.tsx`); pulsante della mossa «Gratis · 1 volta» / «Già usata»; pulsante dorato «Risvegliati · Gratis» o spento con «A metà Vita»; cartellino «Regole nuove di prova» in partita; guida, avviso, regole complete e testi degli ordini in versione nuova (`it.basi.regoleNuove`, `sceltaRegole`, `ordiniNuove`, `spiegaOrdiniNuove`, `ui.breveNuove`, `ui.guida.passiNuove`).
- **Misure** (motore vero, 4.800 partite fra i quattro mazzi pronti, `revisione_misure/motore/m90_vero.py`, fuori da git): 8 turni in media (classiche 11), 2,3 azioni a turno (1,2), 14 carte cadute a partita (6), 73% di partite chiuse abbattendo due basi (55%), chi comincia vince il 50,5%.
- **Difetti noti, da dire a chi prova**: i mazzi pronti non sono pari con le regole nuove (Ciurma vince il 62%, Cacciatori il 42%, Saiyan 47%, Shinobi 49%): il ritocco carta per carta si fa solo se le regole nuove piacciono. Nella scelta del mazzo i numeri delle carte e delle forme sono ancora quelli classici (c'è scritto). Con 2 di energia al primo turno capita una mano senza carte da schierare. Chi è avanti a metà partita di solito vince.
- **Test**: `backend/tests/test_regole_basi.py` (12 test: classiche invariate, crescendo e riserva, Vita e mosse, mossa una volta, pista conquistata, Risveglio, 9 turni, iniziativa, CPU, registro, API, stanza); `frontend/e2e/basi-regole.spec.ts` (2 test). 571 test del server, 49 Vitest, 69 Playwright, tutti verdi; ruff, mypy, eslint, tsc e prettier puliti. Provata nel browser: mossa gratis, Risveglio di Goku a metà Vita, telefono a 390 px.
- **Trappola in locale**: `backend/local.db` ha uno schema vecchio (manca `profiles.best_scala`) e il server parte ma non trova i profili. Per provare: `cd backend && DATABASE_URL=sqlite:///./prova90.db uv run uvicorn app.main:app --port 8000`.
- **Dopo la prova dell'utente**: se vincono le nuove → ritocco carta per carta e diventano le regole di tutti; poi milestone 91 (suoni, colpi, Risveglio a tutto schermo, schermata finale). Ogni passo chiede un nuovo sì.

## Milestone 91 — Base semplice dentro le «regole nuove» (unita con la PR #125, online su Render e Vercel dal 2026-12-11)
Via dell'utente il 2026-12-10 («Sì» a: costruire in locale la «base semplice») e l'11 («procedi a fare tutto e poi pusha»: sistemati i tre punti deboli, poi il ramo è stato spinto su GitHub). Il ramo parte dalla 90 e la contiene. **Unita a `main` con la PR #125 e messa online l'11 dicembre** («eh porta tutto sul sito poi procedi con i lavori»): Vercel da solo, Render a mano sul commit `1552002`; verificato sul server vero (una partita con le regole nuove risponde con ruoli e numeri nuovi) e sul sito (interruttore «Regole nuove (di prova)»). Idea: una base chiara come nei giochi di carte famosi, una cosa alla volta. Scelte dell'utente: niente tipi a triangolo, niente «un solo scontro per pista», resta Attacco − Difesa ma con numeri che funzionano, passive solo ai campioni.
- **Cosa cambia** (solo con le regole nuove, `Regole.base_semplice`; le classiche sono intatte):
  - **Ruoli dagli anime** per tutti i 285 personaggi (`backend/app/duello/ruoli_basi.py`, dati puri; una forma ha il ruolo del suo personaggio). Cinque ruoli: attaccante, tank, lottatore, veloce, supporto, mostrati come Attaccante, Difensore, Equilibrato, Veloce, Sostegno. Su 339 carte: lottatore 109, attaccante 88, supporto 66, tank 43, veloce 33 (prima 250 erano «lottatore»). **I ruoli li ho assegnati io: l'utente deve ancora correggerli.**
  - **Numeri del ruolo**: a pari costo e pari ruolo i numeri sono uguali (`FORMA_RUOLO` in `basi2.py`, Attacco/Difesa/Vita per costo 1-6). A costo 4: attaccante 6/0/7, tank 4/2/6, lottatore 4/1/9, veloce 5/0/8, supporto 3/1/11. Il tank ha l'Attacco dell'equilibrato, più Difesa e meno Vita; il supporto ha meno Attacco e più Vita. La Difesa va davvero da 0 a 3.
  - **Passive solo ai campioni** e alle loro forme. Le carte normali non ne hanno (`semplice`); unica regola di ruolo: il veloce si sposta e colpisce nello stesso turno (`PASSIVA_RUOLO`, scelta mia, si toglie in una riga).
  - **Campioni**: numeri del loro ruolo + la loro passiva. **Con le regole nuove ogni campione ha una sola forma, la sua trasformazione più forte** (`forme_forti` in `basi_api.py`: quella che con le classiche costa di più; vale per la partita contro la CPU e per le stanze, anche se chi gioca ne chiede un'altra). I numeri sono scritti a mano sul personaggio (`RISVEGLIO_FORMA` in `basi2.py`): Ultra Istinto 10/2/14, Ultra Ego 10/0/10, Re degli Inferi 9/1/9, Rinnegan 9/0/12, Gear 5 8/1/14, Kurama 8/2/11, Dio del tuono 7/1/13, Segno del cacciatore 6/2/15, più la passiva e la mossa della forma. L'Attacco segue la scala degli anime; la Vita di una forma non è mai sotto quella del campione; una forma non in tabella prende `RISVEGLIO_RUOLO`. Tre correzioni dell'utente l'11: «il risveglio non può essere uguale per tutti… ci deve essere una caratterizzazione dei personaggi»; «come fa Zenitsu ad avere l'attacco più forte?»; «non è possibile che Ultra Istinto e Ultra Ego abbiano meno attacco delle forme inferiori: levale, lascia solo la trasformazione più forte». Con le classiche restano tutte e 14 le forme, coi loro costi. Con i numeri classici delle forme i campioni cari valevano troppo, perché il Risveglio non si paga (Saiyan 62%, Cacciatori 34%). La schermata prima della partita mostra la forma e i numeri che si giocano (`att_nuove`, `dif_nuove`, `vita_nuove`, `testo_attiva_nuove` in `FormaView`).
  - **Il conto del colpo**: l'evento `colpo` porta `att` e `dif`; nel turno rivisto compare «5 − 2 = 3» nella barra in alto e sopra la carta colpita (sul telefono solo nella barra: le carte sono strette), e nel racconto. Se la Difesa supera l'Attacco: «1 − 2: almeno 1».
  - **CPU**: col Risveglio schiera prima i campioni (`PESO_CAMPIONE` in `ai_basi2.py`); prima metteva sempre davanti le carte più care e i campioni da costo 3 restavano in mano. Con le classiche si comporta come prima.
- **Misure** (CPU contro CPU, banco fuori da git in `revisione_misure/motore/m91*.py`):
  - Mazzi di un solo ruolo, senza mosse, 1.800 partite: attaccante 52%, tank 56%, lottatore 56%, veloce 56%; supporto 22% (senza mosse è una misura ingiusta per lui). Nessuno dei quattro ruoli da combattimento batte tutti gli altri.
  - Il supporto vale il suo posto: ogni mazzo pronto contro se stesso con i sostegni sostituiti da equilibrati veri di pari costo, 1.800 partite: 50,2% (prima del ritocco 45,8%).
  - Mazzi pronti, 1.200 partite, con una sola forma per campione: Ciurma 48%, Saiyan 55%, Shinobi 51%, **Cacciatori 46%** (prima 34%).
  - Colpi per abbattere una carta di pari costo: tank contro tank 3-4 (prima 9); il caso più lento è supporto contro supporto a costo 3 (8 colpi).
  - Colpi da 1 danno: 11,5% (classiche 17,6%); danno medio 4,2. Partite 7,6 turni.
  - Campioni: entrano in 0,6-0,9 partite su 1, si risvegliano nel 31-47% dei casi; gli attaccanti (Zoro, Zenitsu) cadono prima di risvegliarsi quasi una volta su due.
  - Ordini (la CPU che può usarlo contro quella che non può, 600 partite): mossa 69%, sposta 62%, risveglio 58%, attacca 54%, **difendi 52%, ritirata 50%** (per la CPU questi due non contano quasi niente).
- **Difetti noti**: Cacciatori al 46% e Saiyan al 55%; l'editor dei mazzi mostra ancora i numeri classici delle carte; i numeri sono sensibili (1 Vita cambia molto); supporto contro supporto è lento ai costi bassi.
- **Test**: `backend/tests/test_base_semplice.py` (10), `test_regole_basi.py` aggiornato; Vitest 50; Playwright `e2e/basi-regole.spec.ts` (3, con il conto del colpo). Ruff, mypy, eslint, tsc, prettier puliti.
- **Prossimi passi, uno alla volta e ognuno con un nuovo sì**: piste come nel vecchio Duello (fatte in locale: milestone 92), fusione (durata da scegliere), trappole coperte (se ancora volute).

## Milestone 92 — Piste come nel primo Duello, dentro le «regole nuove» (branch `milestone/92-piste-vecchio-stile`, SOLO IN LOCALE)
Via dell'utente l'11 dicembre («…poi procedi con i lavori»): è il primo dei «prossimi passi» della 91, chiesto così: «tipo la prima carta da +1 ecc, e che vengono favoriti alcuni ruoli random in base alla pista». **Non è stata spinta su GitHub né messa online: serve un nuovo sì.** Il ramo parte da `main` dopo la PR #125.
- **Cosa cambia** (solo con le regole nuove, `Regole.piste`; le classiche e i loro otto poteri delle basi sono intatti):
  - **Una regola per pista**, uguale per i due lati e valida per tutta la partita, anche se la base cade (`PISTE` in `backend/app/duello/basi2.py`). Ne escono tre su cinque, dal seme: **Torneo** (la prima carta che schieri lì ti dà +1 energia al turno dopo, una volta per lato: `Stato.torneo`), **Lava** (fine turno: ogni carta lì perde 1 Vita, mai sotto 1), **Luna rossa** (la tua carta con più Attacco scritto lì ha +2; a parità quella più a sinistra), **Fonte** (fine turno: ogni carta lì recupera 1 Vita), **Palestra** (chi entra ha +2 Vita). La Lava va sempre sulla pista di lava e la Fonte sul guado (`PISTA_DEL_POTERE`). Dal primo Duello vengono Torneo, Lava e Luna; non ho portato Gravità (costi diversi per pista), Ghiaccio (qui ci sono già 3 posti) e Nebbia (toglierebbe bersagli alle mosse): **scelte mie, da correggere**.
  - **Ruolo favorito**: ogni pista ha un ruolo tirato a sorte fra i cinque, diverso per pista (`Stato.favoriti`, da un seme a parte). Le carte di quel ruolo lì hanno **+1 Attacco** (`bonus_pista`, dentro `attacco`: vale per colpi, conto del colpo e numeri in anteprima). Le forme hanno il ruolo del loro campione.
  - **CPU**: nel valutare dove schierare vede la carta com'è in quella pista (favorito, Luna, Palestra) e dà valore all'energia del Torneo (`PESO_TORNEO`).
  - **Registro**: le partite con le piste salvano `"piste": true`; una partita «nuove» di prima si rigioca con i poteri delle basi (`registro_basi.stato_iniziale`).
- **Interfaccia**: la targa di ogni pista dice nome, regola in breve e «★ Veloce +1 Att» (`TargaPista`, `data-testid="basi-favorito-N"`); il pannello delle piste spiega anche il ruolo favorito; il racconto dice «Torneo, pista 1: Tu +1 energia al prossimo turno.» e i danni «(lava)». Vista: `CorsiaView.favorito`. Testi in `it.basi.poteri`, `ui.poteriBreve`, `ui.favoritoBreve/Lungo`, `ev.potereTorneo`, `regoleNuove`.
- **Misure** (CPU contro CPU, banco fuori da git; `PISTE=0` rifà le regole di prima, `POTERI='[…]'` fissa le piste):
  - Mazzi pronti, 2.400 partite: **Cacciatori 39,7%**, Ciurma 52,5%, Saiyan 57,0%, Shinobi 50,8% (prima delle piste: 45,6 / 48,2 / 55,0 / 51,2). Partite 7,1 turni (prima 7,5).
  - **Perché i Cacciatori scendono**: senza nessuna regola di pista sono al 37%. Erano i poteri vecchi delle basi a tenerli su. Il mazzo è fragile: 7 attaccanti, nessun sostegno, Vita totale 97 (gli altri 109-114), e i due campioni costano 3 (gli altri 5-6), quindi cadono prima del Risveglio. Forme più resistenti a Tanjiro e Zenitsu (+1 Difesa, +2/3 Vita) valgono solo +1,3 punti. Una pista sola alla volta: con la Lava 50%, con la Palestra 43%, con le altre 37-40%.
  - Ruolo contro ruolo (poche partite, ±5): attaccante 48%, difensore 40% (prima 55%), equilibrato 61%, veloce 59%, sostegno 36% (prima 22%). L'Attacco in più delle piste pesa sulla Difesa.
- **Difetti noti**: Cacciatori al 40%; difensore sceso; la CPU non pensa al ruolo favorito quando sposta una carta; sul telefono la targa ha una riga in più (da guardare).
- **Test**: `backend/tests/test_piste_nuove.py` (7), `test_regole_basi.py` aggiornato (registro con e senza piste); in tutto 588 pytest, 51 Vitest; `e2e/basi-regole.spec.ts` controlla targhe e ruolo favorito.
- **Per provarla a mano**: backend e frontend in locale, `http://localhost:3000/duello/basi`, interruttore «Regole nuove (di prova)», Gioca.
- **Prossimi passi, ognuno con un nuovo sì**: spingere e mettere online la 92; sistemare i Cacciatori (cambiare due carte del mazzo pronto, oppure dare ai campioni un corpo «da asso»: da decidere con l'utente); fusione; trappole.
