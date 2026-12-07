"use client";

import { useState } from "react";
import DuelloCard from "@/components/duello/DuelloCard";
import { fmt } from "@/components/duello/DuelloBoard";
import it from "@/i18n/it.json";
import type { RoomView } from "@/lib/messages";
import type { RoomSocket } from "@/lib/ws";

type Tipo = "singola" | "fissi" | "mercato";
const TIPI: Tipo[] = ["singola", "fissi", "mercato"];
const T = it.prova.serie;

/** Lobby del Duello sperimentale: l'host sceglie partita singola o serie al meglio delle tre. */
export function SceltaSerie({
  room,
  isHost,
  socket,
}: {
  room: RoomView;
  isHost: boolean;
  socket: RoomSocket;
}) {
  const scelta = (room.serie_tipo ?? "singola") as Tipo;
  return (
    <fieldset className="panel space-y-2 p-4" data-testid="scelta-serie">
      <legend className="text-sm font-bold">{T.titolo}</legend>
      {isHost ? (
        <div className="flex flex-wrap gap-2">
          {TIPI.map((tipo) => (
            <button
              key={tipo}
              className={`btn min-h-11 px-3 text-sm ${tipo === scelta ? "btn-primary" : ""}`}
              aria-pressed={tipo === scelta}
              onClick={() => socket.send({ type: "serie_prova", tipo })}
              data-testid={`serie-${tipo}`}
            >
              {T.tipi[tipo]}
            </button>
          ))}
        </div>
      ) : (
        <p className="font-bold" data-testid="serie-scelta">
          {fmt(T.scelta, { tipo: T.tipi[scelta] })}
        </p>
      )}
      <p className="text-sm muted">{T.spiegaTipi[scelta]}</p>
    </fieldset>
  );
}

/** Lobby del Duello sperimentale: l'host attiva o spegne le tecniche dichiarate e finte. */
export function SceltaTecniche({
  room,
  isHost,
  socket,
}: {
  room: RoomView;
  isHost: boolean;
  socket: RoomSocket;
}) {
  const T = it.prova.tecnica;
  const attive = !!room.tecniche;
  return (
    <fieldset className="panel space-y-2 p-4" data-testid="scelta-tecniche">
      <legend className="text-sm font-bold">{T.lobby}</legend>
      {isHost ? (
        <div className="flex gap-2">
          {[true, false].map((v) => (
            <button
              key={String(v)}
              className={`btn min-h-11 px-3 text-sm ${v === attive ? "btn-primary" : ""}`}
              aria-pressed={v === attive}
              onClick={() => socket.send({ type: "tecniche_prova", attive: v })}
              data-testid={`tecniche-${v ? "si" : "no"}`}
            >
              {v ? T.attive : T.spente}
            </button>
          ))}
        </div>
      ) : (
        <p className="font-bold" data-testid="tecniche-stato">
          {fmt(T.statoLobby, { stato: attive ? T.attive : T.spente })}
        </p>
      )}
      <p className="text-sm muted">{T.lobbySpiega}</p>
    </fieldset>
  );
}

/** Fine partita in una serie: punteggio, storico dei cambi e, col mercato, la scelta segreta. */
export function PannelloSerie({
  room,
  me,
  socket,
}: {
  room: RoomView;
  me?: string;
  socket?: RoomSocket;
}) {
  const s = room.serie;
  const [tolta, setTolta] = useState<string | null>(null);
  const [presa, setPresa] = useState<string | null>(null);
  if (!s) return null;
  const nome = (id: string | null | undefined) =>
    room.players.find((p) => p.id === id)?.name ?? "?";
  const [a, b] = Object.keys(s.vittorie);
  const pronto = !!me && s.pronti.includes(me);
  const altro = room.players.find((p) => !p.is_chat && p.id !== me);
  const gioco = !!me && me in s.vittorie && !!socket;
  const prossima = s.partite.length + 1;
  return (
    <div className="panel-vivo mx-auto grid max-w-3xl gap-3 p-4" data-testid="serie">
      <div className="text-center">
        <span className="eyebrow">{T.intestazione}</span>
        <p className="text-2xl font-black" data-testid="serie-punteggio">
          {fmt(T.punteggio, {
            a: nome(a),
            va: s.vittorie[a] ?? 0,
            vb: s.vittorie[b] ?? 0,
            b: nome(b),
          })}
        </p>
      </div>
      <ol className="space-y-1 text-sm" data-testid="serie-storico">
        {s.partite.map((p) => (
          <li key={p.numero}>
            <span className="font-bold">
              {fmt(T.partita, {
                n: p.numero,
                esito: p.vincitore ? fmt(T.vince, { nome: nome(p.vincitore) }) : T.pari,
              })}
            </span>
            {p.numero > 1 && s.tipo === "mercato" && (
              <span className="muted">
                {" "}
                ·{" "}
                {p.cambi.length
                  ? p.cambi
                      .map((c) =>
                        fmt(T.cambio, {
                          nome: nome(c.giocatore),
                          tolta: c.tolta.nome,
                          presa: c.presa.nome,
                        }),
                      )
                      .join(" · ")
                  : T.nessunCambio}
              </span>
            )}
          </li>
        ))}
      </ol>

      {s.finita ? (
        <>
          <p className="text-center text-xl font-black text-[#ffd21f]" data-testid="serie-esito">
            {s.vincitore ? fmt(T.vintaDa, { nome: nome(s.vincitore) }) : T.serieParI}
          </p>
          {s.tipo === "mercato" && s.partite.length > 1 && (
            <p className="text-center text-sm muted">{T.domanda}</p>
          )}
          {gioco && (
            <button
              className="btn btn-primary min-h-12"
              disabled={pronto}
              onClick={() => socket.send({ type: "rivincita" })}
              data-testid="serie-nuova"
            >
              {T.nuova}
            </button>
          )}
        </>
      ) : !gioco ? null : pronto ? (
        <p className="text-center muted" data-testid="serie-attesa">
          {fmt(T.pronto, { nome: altro?.name ?? "" })}
        </p>
      ) : s.mercato ? (
        <div className="space-y-2" data-testid="mercato">
          {altro && s.pronti.includes(altro.id) && (
            <p className="font-bold text-[#ffd21f]">{fmt(T.altroPronto, { nome: altro.name })}</p>
          )}
          <p className="text-sm font-bold">{T.rinforzi}</p>
          <ul className="grid grid-cols-3 gap-2">
            {s.rinforzi.map((c) => (
              <li key={c.id}>
                <button
                  className={`w-full rounded ${presa === c.id ? "ring-4 ring-[#ffd21f]" : ""}`}
                  onClick={() => setPresa(presa === c.id ? null : c.id)}
                  aria-pressed={presa === c.id}
                  data-testid={`rinforzo-${c.id}`}
                >
                  <DuelloCard carta={c} mano />
                </button>
              </li>
            ))}
          </ul>
          <p className="text-sm font-bold">{T.togli}</p>
          <ul className="grid grid-cols-4 gap-2 sm:grid-cols-8">
            {(s.mazzi[me] ?? []).map((c) => (
              <li key={c.id}>
                <button
                  className={`w-full rounded ${tolta === c.id ? "ring-4 ring-red-500" : ""}`}
                  onClick={() => setTolta(tolta === c.id ? null : c.id)}
                  aria-pressed={tolta === c.id}
                  data-testid={`togli-${c.id}`}
                >
                  <DuelloCard carta={c} mano />
                </button>
              </li>
            ))}
          </ul>
          <div className="grid gap-2 sm:grid-cols-2">
            <button
              className="btn btn-primary min-h-12"
              disabled={!tolta || !presa}
              onClick={() => socket.send({ type: "cambio_mercato", tolta, presa })}
              data-testid="fai-cambio"
            >
              {T.faiCambio}
            </button>
            <button
              className="btn min-h-12"
              onClick={() => socket.send({ type: "cambio_mercato", tolta: null, presa: null })}
              data-testid="senza-cambio"
            >
              {T.senzaCambio}
            </button>
          </div>
        </div>
      ) : (
        <button
          className="btn btn-primary min-h-12"
          onClick={() => socket.send({ type: "rivincita" })}
          data-testid="serie-prossima"
        >
          {fmt(T.prossima, { n: prossima })}
        </button>
      )}
    </div>
  );
}
