"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Caricamento from "@/components/Caricamento";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import {
  chiediAmicizia,
  elencoAmici,
  invitaAmico,
  rimuoviAmico,
  rispondiAmicizia,
  type Amici,
  type Amico,
} from "@/lib/amici";
import { useProfile } from "@/lib/profile";
import { saveToken } from "@/lib/ws";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k) => String(v[k] ?? ""));

export default function AmiciPage() {
  const { profile, loading } = useProfile();
  const router = useRouter();
  const [dati, setDati] = useState<Amici | null>(null);
  const [nome, setNome] = useState("");
  const [errore, setErrore] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [occupato, setOccupato] = useState<string | null>(null);

  const carica = useCallback(() => {
    elencoAmici()
      .then(setDati)
      .catch((e: Error) => setErrore(e.message));
  }, []);

  useEffect(() => {
    if (profile?.username) carica();
  }, [profile?.username, carica]);

  const esegui = async (chiave: string, f: () => Promise<Amici>) => {
    setErrore(null);
    setInfo(null);
    setOccupato(chiave);
    try {
      setDati(await f());
    } catch (e) {
      setErrore((e as Error).message);
    } finally {
      setOccupato(null);
    }
  };

  const aggiungi = async (ev: React.FormEvent) => {
    ev.preventDefault();
    const n = nome.trim();
    if (!n) return;
    await esegui("aggiungi", () => chiediAmicizia(n));
    setNome("");
    setInfo(fmt(it.amici.richiestaInviata, { nome: n }));
  };

  const sfida = async (a: Amico) => {
    setErrore(null);
    setOccupato(`sfida-${a.username}`);
    try {
      const r = await api<{ code: string; token: string }>("/api/rooms", {
        method: "POST",
        body: JSON.stringify({ name: profile?.name ?? "Giocatore", modo: "duello" }),
      });
      saveToken(r.code, r.token);
      await invitaAmico(a.username, r.code);
      router.push(`/stanza/${r.code}`);
    } catch (e) {
      setErrore((e as Error).message);
      setOccupato(null);
    }
  };

  if (loading) return <Caricamento />;

  return (
    <main className="mx-auto max-w-2xl px-4 pb-24 pt-8 sm:px-5">
      <h1 className="taglio text-4xl">{it.amici.titolo}</h1>
      <p className="mt-2 text-white/70">{it.amici.sottotitolo}</p>

      {!profile?.username ? (
        <div className="panel-solido mt-6 p-4" data-testid="amici-serve-account">
          <p>{it.amici.serveAccount}</p>
          <Link href="/profilo" className="btn btn-primary mt-3 inline-flex min-h-11 items-center">
            {it.amici.creaAccount}
          </Link>
        </div>
      ) : (
        <>
          <form onSubmit={aggiungi} className="mt-6 flex gap-2">
            <label className="sr-only" htmlFor="amico-nome">
              {it.amici.cercaEtichetta}
            </label>
            <input
              id="amico-nome"
              data-testid="amico-nome"
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder={it.amici.cercaSegnaposto}
              maxLength={20}
              autoCapitalize="none"
              autoCorrect="off"
              className="min-h-11 min-w-0 flex-1 rounded border-2 border-white/30 bg-black/40 px-3"
            />
            <button
              type="submit"
              data-testid="amico-aggiungi"
              disabled={!nome.trim() || occupato === "aggiungi"}
              className="btn btn-primary min-h-11 px-4"
            >
              {it.amici.aggiungi}
            </button>
          </form>
          {errore && (
            <p role="alert" className="mt-2 text-sm text-red-300">
              {errore}
            </p>
          )}
          {info && (
            <p role="status" className="mt-2 text-sm text-emerald-300">
              {info}
            </p>
          )}

          {dati && dati.ricevute.length > 0 && (
            <Sezione titolo={it.amici.riceveteTitolo} testid="amici-ricevute">
              {dati.ricevute.map((a) => (
                <Riga key={a.username} a={a}>
                  <button
                    className="btn btn-primary min-h-11 px-3 text-sm"
                    data-testid={`accetta-${a.username}`}
                    disabled={!!occupato}
                    onClick={() =>
                      esegui(`r-${a.username}`, () => rispondiAmicizia(a.username, true))
                    }
                  >
                    {it.amici.accetta}
                  </button>
                  <button
                    className="btn min-h-11 px-3 text-sm"
                    disabled={!!occupato}
                    onClick={() =>
                      esegui(`r-${a.username}`, () => rispondiAmicizia(a.username, false))
                    }
                  >
                    {it.amici.rifiuta}
                  </button>
                </Riga>
              ))}
            </Sezione>
          )}

          <Sezione titolo={it.amici.amiciTitolo} testid="amici-elenco">
            {!dati ? (
              <Caricamento />
            ) : dati.amici.length === 0 ? (
              <p className="text-white/60">{it.amici.nessunAmico}</p>
            ) : (
              dati.amici.map((a) => (
                <Riga key={a.username} a={a}>
                  <button
                    className="btn btn-primary min-h-11 px-3 text-sm"
                    data-testid={`sfida-${a.username}`}
                    disabled={!!occupato}
                    onClick={() => sfida(a)}
                  >
                    {occupato === `sfida-${a.username}` ? it.amici.sfidaInCorso : it.amici.sfida}
                  </button>
                  <button
                    className="btn min-h-11 px-3 text-sm"
                    disabled={!!occupato}
                    onClick={() => esegui(`x-${a.username}`, () => rimuoviAmico(a.username))}
                  >
                    {it.amici.rimuovi}
                  </button>
                </Riga>
              ))
            )}
          </Sezione>

          {dati && dati.inviate.length > 0 && (
            <Sezione titolo={it.amici.inviateTitolo} testid="amici-inviate">
              {dati.inviate.map((a) => (
                <Riga key={a.username} a={a}>
                  <button
                    className="btn min-h-11 px-3 text-sm"
                    disabled={!!occupato}
                    onClick={() => esegui(`x-${a.username}`, () => rimuoviAmico(a.username))}
                  >
                    {it.amici.annulla}
                  </button>
                </Riga>
              ))}
            </Sezione>
          )}
        </>
      )}
    </main>
  );
}

function Sezione({
  titolo,
  testid,
  children,
}: {
  titolo: string;
  testid: string;
  children: React.ReactNode;
}) {
  return (
    <section className="mt-8" data-testid={testid}>
      <h2 className="mb-2 text-sm font-black uppercase tracking-wider text-white/60">{titolo}</h2>
      <ul className="space-y-2">{children}</ul>
    </section>
  );
}

function Riga({ a, children }: { a: Amico; children: React.ReactNode }) {
  return (
    <li className="panel-solido flex flex-wrap items-center gap-2 p-3">
      <div className="min-w-0 flex-1">
        <p className="truncate font-bold">{a.nome}</p>
        <p className="truncate text-xs text-white/60">
          @{a.username} · {fmt(it.amici.livello, { n: a.livello })} · ELO {a.elo}
        </p>
      </div>
      <div className="flex gap-2">{children}</div>
    </li>
  );
}
