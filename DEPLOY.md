# Pubblicazione

Questa guida non è stata eseguita: servono account e credenziali dell'autore (Vercel, Fly.io, Neon).

1. **Database (Neon)**: crea un progetto Postgres 16 e copia la stringa di connessione, nel formato
   `postgresql+psycopg://utente:password@host/db?sslmode=require`.
2. **Backend (Fly.io)**, un'istanza sola:
   `fly launch --no-deploy --copy-config`, poi
   `fly secrets set DATABASE_URL=... CORS_ORIGINS=https://<tuo-dominio-vercel>` e `fly deploy`.
   Il container esegue `alembic upgrade head` all'avvio.
3. **Frontend (Vercel)**: importa la cartella `frontend`, imposta `NEXT_PUBLIC_API_URL=https://<app>.fly.dev`
   e `NEXT_PUBLIC_CONTACT_EMAIL` con l'indirizzo reale per le rimozioni.
4. **Verifica**: apri `/health` sul backend, crea una stanza, entra da 2 telefoni e fai una partita.
5. Lascia `DEV_TOOLS=0` in produzione.

## «Tre mondi» (partite in tempo reale)

Il gioco nuovo vive nel repository `carta-realtime` (privato). Il giocatore è il **profilo di Inkiri**: stesso id
(`arena-profile-id`), stesso account. Il server delle partite legge la tabella `profiles` di Neon (sola lettura) e tiene le
sue cose in tabelle `rt_...` dello stesso database.

1. **Server delle partite (Render, servizio Node a parte)**: avvio `npm run server`; variabili `DATABASE_URL`
   (la stessa di Inkiri, in formato `postgresql://...`), `PORT` (la imposta Render), `ATTESA_CPU_MS` (facoltativa, 15000).
   Dopo la partenza `/salute` risponde `{"ok":true}`. Il piano gratuito si addormenta: la prima connessione richiede circa 30 secondi.
2. **Pagina `/live`**: in `carta-realtime` esegui
   `VITE_SERVER_URL=wss://<servizio>.onrender.com npm run live:build`: compila e copia in `frontend/public/live`.
   Poi commit e deploy su Vercel (c'è già la riscrittura `/live` → `/live/index.html` in `next.config.ts`).
3. **Link nel menu**: imposta `NEXT_PUBLIC_LIVE=1` su Vercel. Finché non c'è, il link non compare.
4. Chi apre `/live` senza profilo Inkiri viene rimandato a `/profilo`.

