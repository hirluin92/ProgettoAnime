"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Interruttore } from "@/components/auction/SerieProva";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { AnteprimaBasi, EventoBasi, MazzoBasi, PianoBasi, StatoBasi } from "@/lib/basi";
import type { RoomView } from "@/lib/messages";
import { useRoom } from "@/lib/store";
import type { RoomSocket } from "@/lib/ws";
import BasiBoard, { fmt } from "./BasiBoard";
import SegnalaProblema from "./SegnalaProblema";
import { RegoleBasi } from "./BasiGame";
import SceltaForme from "./SceltaForme";
import { EtichettaRegoleClassiche, RegoleNuove } from "./regole";

const B = it.basi;

/** Lobby del Duello sperimentale: Duello a basi sì o no (host) e il mazzo pronto di ognuno. */
export function SceltaBasi({
  room,
  me,
  isHost,
  socket,
}: {
  room: RoomView;
  me: string;
  isHost: boolean;
  socket: RoomSocket;
}) {
  const scelti = (room.mazzi_basi ?? {}) as Record<string, string>;
  const nomi = Object.fromEntries((room.mazzi_basi_nomi ?? []).map(([id, nome]) => [id, nome]));
  const ordine = (room.mazzi_basi_nomi ?? []).map(([id]) => id);
  const umani = room.players.filter((p) => !p.is_chat);
  const mazzoDi = (pid: string, k: number) => scelti[pid] ?? ordine[k] ?? "";
  // le forme dei campioni: scelta segreta, resta qui e parte col mazzo
  const [pronti, setPronti] = useState<MazzoBasi[]>([]);
  const [forme, setForme] = useState<Record<string, string>>({});
  useEffect(() => {
    if (!room.basi) return;
    api<MazzoBasi[]>("/api/basi/mazzi")
      .then(setPronti)
      .catch(() => undefined);
  }, [room.basi]);
  const mio = mazzoDi(
    me,
    umani.findIndex((p) => p.id === me),
  );
  const campioni = pronti.find((m) => m.id === mio)?.campioni ?? [];
  const nuove = room.regole_basi === "nuove";
  const R = B.sceltaRegole;
  return (
    <div className="space-y-1" data-testid="basi-lobby">
      <Interruttore
        nome="basi"
        titolo={B.lobby}
        spiega={B.lobbySpiega}
        si={B.attivo}
        no={B.spento}
        stato={B.statoLobby}
        attivo={!!room.basi}
        isHost={isHost}
        onCambia={(attivo) => socket.send({ type: "basi_prova", attivo })}
      />
      {room.basi && (
        <div className="panel space-y-2 p-3">
          <label className="flex flex-wrap items-center gap-2 text-sm font-bold">
            {B.tuoMazzo}
            <select
              className="field"
              data-testid="basi-mazzo-lobby"
              value={mio}
              onChange={(e) => socket.send({ type: "mazzo_basi", mazzo: e.target.value, forme })}
            >
              {ordine.map((id) => (
                <option key={id} value={id}>
                  {nomi[id]}
                </option>
              ))}
            </select>
          </label>
          <Interruttore
            nome="regole-basi"
            titolo={R.titolo}
            spiega={R.spiega}
            si={R.nuove}
            no={R.classiche}
            stato={R.stato}
            attivo={nuove}
            isHost={isHost}
            onCambia={(v) =>
              socket.send({ type: "basi_regole", regole: v ? "nuove" : "classiche" })
            }
          />
          <RegoleNuove.Provider value={nuove}>
            <SceltaForme
              campioni={campioni}
              scelte={forme}
              onScegli={(c, f) => {
                const scelte = { ...forme, [c]: f };
                setForme(scelte);
                socket.send({ type: "mazzo_basi", mazzo: mio, forme: scelte });
              }}
            />
          </RegoleNuove.Provider>
          <ul className="text-xs muted">
            {umani.map((p, k) => (
              <li key={p.id} data-testid={`basi-mazzo-di-${k}`}>
                {fmt(B.mazzoDi, { nome: p.name, mazzo: nomi[mazzoDi(p.id, k)] ?? "" })}
              </li>
            ))}
          </ul>
          <RegoleBasi nuove={nuove} />
        </div>
      )}
    </div>
  );
}

/** Il Duello a basi fra amici, in corso. */
export default function BasiStanza({ socket }: { room: RoomView; socket: RoomSocket }) {
  const basi = useRoom((s) => s.basi);
  const offset = useRoom((s) => s.offset);
  const [adesso, setAdesso] = useState(() => Date.now() / 1000);
  useEffect(() => {
    const t = setInterval(() => setAdesso(Date.now() / 1000), 500);
    return () => clearInterval(t);
  }, []);
  // anteprima del turno: la risposta arriva dal canale della stanza, col numero della richiesta
  const errore = useRoom((s) => s.error);
  const risposta = useRoom((s) => s.basiAnteprima);
  const attese = useRef(new Map<number, (a: AnteprimaBasi | null) => void>());
  const richiesta = useRef(0);
  useEffect(() => {
    if (!risposta) return;
    attese.current.get(risposta.rid)?.(risposta.anteprima as AnteprimaBasi | null);
    attese.current.delete(risposta.rid);
  }, [risposta]);
  const anteprima = useCallback(
    (piano: PianoBasi) =>
      new Promise<AnteprimaBasi | null>((fatto) => {
        const rid = ++richiesta.current;
        attese.current.clear(); // conta solo l'ultima richiesta
        attese.current.set(rid, fatto);
        socket.send({ type: "basi_anteprima", ...piano, rid });
      }),
    [socket],
  );
  if (!basi) return <p>{it.stanza.inAttesa}</p>;
  const stato = basi.vista as unknown as StatoBasi;
  const vinto = stato.vincitore;
  const nuove = stato.regole === "nuove";
  return (
    <div className="mx-auto max-w-5xl space-y-3">
      <p className="text-sm font-bold" data-testid="basi-mazzi">
        {fmt(B.mazzoDi, { nome: B.tu, mazzo: basi.mazzi[0] })} ·{" "}
        {fmt(B.mazzoDi, { nome: basi.avversario, mazzo: basi.mazzi[1] })}
        {!nuove && <EtichettaRegoleClassiche />}
      </p>
      {stato.finita && (
        <div className="panel space-y-3 p-5 text-center" data-testid="basi-esito">
          <p className="display text-4xl">
            {vinto === null ? B.esito.pareggio : vinto === 0 ? B.esito.vittoria : B.esito.sconfitta}
          </p>
          <button
            className="btn btn-primary"
            data-testid="basi-rivincita"
            onClick={() => socket.send({ type: "rivincita" })}
          >
            {B.rivincita}
          </button>
          {basi.rivincita.length > 0 && (
            <p className="text-sm muted">
              {fmt(B.rivincitaChiesta, { chi: basi.rivincita.join(", ") })}
            </p>
          )}
          <SegnalaProblema codice={basi.codice} />
        </div>
      )}
      <RegoleNuove.Provider value={nuove}>
        <BasiBoard
          key={basi.partita}
          stato={stato}
          eventi={basi.eventi as EventoBasi[]}
          inviato={basi.inviato}
          rivalePronto={basi.avversario_pronto}
          nomeRivale={basi.avversario}
          codice={basi.codice}
          secondi={basi.scadenza - (adesso + offset)}
          anteprima={anteprima}
          errore={errore}
          onConferma={(piano) => {
            useRoom.getState().clearError(); // un errore vecchio non resta sopra la plancia
            socket.send({ type: "basi_piano", ...piano, turno: stato.turno });
          }}
        />
      </RegoleNuove.Provider>
    </div>
  );
}
