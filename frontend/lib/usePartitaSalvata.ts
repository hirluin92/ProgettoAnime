"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ErroreApi, api } from "@/lib/api";
import type { BasiState } from "@/lib/basi";

const chiave = (modo: string) => `inkiri-partita-${modo}`;

export function scordaPartita(modo: string): void {
  try {
    localStorage.removeItem(chiave(modo));
  } catch {
    // archivio non disponibile: niente da togliere
  }
}

/**
 * Una partita del Duello a basi che sopravvive alla ricarica della pagina (milestone 87). I dati
 * di avvio restano nel browser; al ritorno si chiede al server lo stato di adesso. Se il server
 * non ha più la partita (riavviato, scaduta) o è finita, si riparte dalla scelta del mazzo.
 *
 * `partitaDi` e `conPartita` leggono e sostituiscono la partita dentro i dati del modo (da sola
 * nel Duello libero, con l'avversario in Classificata, con la corsa nella Scala).
 */
export function usePartitaSalvata<T>(
  modo: string,
  partitaDi: (d: T) => BasiState | null,
  conPartita: (d: T, p: BasiState) => T,
) {
  const [dati, setNudi] = useState<T | null>(null);
  const [ripresa, setRipresa] = useState(false);
  const [carico, setCarico] = useState(true);
  const leggi = useRef({ partitaDi, conPartita });
  leggi.current = { partitaDi, conPartita };

  useEffect(() => {
    let vivo = true;
    void (async () => {
      let salvata: T | null = null;
      try {
        const testo = localStorage.getItem(chiave(modo));
        salvata = testo ? (JSON.parse(testo) as T) : null;
      } catch {
        salvata = null;
      }
      const p = salvata ? leggi.current.partitaDi(salvata) : null;
      if (!salvata || !p) {
        if (vivo) setCarico(false);
        return;
      }
      try {
        const fresca = await api<BasiState>(`/api/basi/${p.id}`);
        if (!vivo) return;
        if (fresca.stato.finita) scordaPartita(modo);
        else {
          setNudi(leggi.current.conPartita(salvata, { ...p, stato: fresca.stato }));
          setRipresa(true);
        }
      } catch (e) {
        // 404: il server non ha più la partita. Altri errori (rete): si riproverà alla prossima.
        if (e instanceof ErroreApi && e.status === 404) scordaPartita(modo);
      } finally {
        if (vivo) setCarico(false);
      }
    })();
    return () => {
      vivo = false;
    };
  }, [modo]);

  const setDati = useCallback(
    (d: T | null) => {
      setRipresa(false);
      setNudi(d);
      try {
        if (d && leggi.current.partitaDi(d)) localStorage.setItem(chiave(modo), JSON.stringify(d));
        else localStorage.removeItem(chiave(modo));
      } catch {
        // archivio pieno o non disponibile: la partita si gioca lo stesso, senza ripresa
      }
    },
    [modo],
  );

  return { dati, setDati, ripresa, carico };
}
