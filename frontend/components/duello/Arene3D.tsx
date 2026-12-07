"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import * as THREE from "three";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import it from "@/i18n/it.json";

/** Il modello «Inkiri · Tre arene» (Studio Duello): una plancia con tre corsie a x = −5, 0, 5. */
export const MODELLO_ARENE = "/modelli/inkiri-tre-arene.glb";
/** Lo stesso modello compresso con gzip (circa 0,7 MB invece di 3): si decomprime nel browser.
 * Entrambi si rigenerano con `scripts/comprimi_modello.py` (quantizzazione) e gzip. */
export const MODELLO_ARENE_GZ = `${MODELLO_ARENE}.gz`;

/** Scarica il modello: la versione gzip se il browser sa decomprimerla, altrimenti il .glb. */
async function caricaModello(): Promise<GLTF> {
  const loader = new GLTFLoader();
  if (typeof DecompressionStream !== "undefined") {
    try {
      const r = await fetch(MODELLO_ARENE_GZ);
      if (!r.ok) throw new Error(String(r.status));
      let dati = new Uint8Array(await r.arrayBuffer());
      // se il server l'ha già decompresso (Content-Encoding) arriva il .glb: inizia con «glTF»
      if (dati[0] === 0x1f && dati[1] === 0x8b) {
        const flusso = new Blob([dati]).stream().pipeThrough(new DecompressionStream("gzip"));
        dati = new Uint8Array(await new Response(flusso).arrayBuffer());
      }
      return await loader.parseAsync(dati.buffer, "");
    } catch {
      // si riprova col file normale
    }
  }
  return loader.loadAsync(MODELLO_ARENE);
}

/** `extras.laneId` delle corsie del modello → id del luogo nel gioco. */
export const CORSIA_DEL_MODELLO: Record<string, string> = {
  volcano: "vulcano",
  ice: "ghiaccio",
  mist: "nebbia",
};
export const LUOGHI_3D = new Set(Object.values(CORSIA_DEL_MODELLO));

const PASSO = 5; // distanza fra le corsie nel modello
/** le corsie del modello vanno da z = −8 (lato del torii, il rivale) a z = +8 (chi guarda) */
export const LUNGHEZZA_CORSIA = 8;

/** Un'etichetta HTML posata sulla plancia: corsia 0-2, `z` lungo la corsia (−8 fondo, +8 davanti). */
export interface Segno3D {
  chiave: string;
  corsia: number;
  z: number;
  /** spostamento laterale dal centro della corsia (la corsia è larga circa 5) */
  x?: number;
  contenuto: ReactNode;
}

/**
 * La plancia in 3D: ogni corsia della partita mostra il modello del suo luogo, nella posizione
 * giusta (le corsie della partita possono avere un ordine diverso da quello del modello).
 * I luoghi senza modello restano vuoti. Si carica solo quando la vista viene aperta.
 */
export default function Arene3D({
  luoghi,
  segni = [],
  proporzione = 0.5,
  altezzaMax = 380,
  inquadratura = "modello",
  tinte,
  onErrore,
}: {
  luoghi: string[];
  segni?: Segno3D[];
  /** altezza / larghezza della vista */
  proporzione?: number;
  altezzaMax?: number;
  /** «modello»: la visuale di gioco del modello; «campo»: dall'alto e di fronte, solo le corsie */
  inquadratura?: "modello" | "campo";
  /** colore della piattaforma semplice per le corsie che non hanno un modello */
  tinte?: string[];
  onErrore?: () => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const etichette = useRef<Record<string, HTMLDivElement | null>>({});
  const posti = useRef<Segno3D[]>(segni);
  posti.current = segni;
  const [stato, setStato] = useState<"carico" | "pronto" | "errore">("carico");
  const chiave = `${luoghi.join(",")}|${tinte?.join(",") ?? ""}`;

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    let vivo = true;
    let frame = 0;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      // niente WebGL su questo dispositivo
      setStato("errore");
      onErrore?.();
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    el.appendChild(renderer.domElement);
    const scena = new THREE.Scene();
    scena.background = new THREE.Color("#0b1620");
    scena.add(new THREE.HemisphereLight("#bcd6ff", "#203038", 0.6));
    let camera = new THREE.PerspectiveCamera(47, 1, 0.1, 320);
    let base = new THREE.Vector3(11, 17, 26);
    const centro = new THREE.Vector3(0, 0, 0);

    // con la visuale ferma («campo») si ridisegna solo quando cambia la misura
    let ridisegna = () => {};
    const misura = () => {
      const w = el.clientWidth;
      const h = Math.min(Math.round(w * proporzione), altezzaMax); // non spinge troppo in basso la plancia
      renderer.setSize(w, h);
      camera.aspect = w / h;
      // «campo»: le tre corsie (x da −8 a 8) devono stare in larghezza, il torii può uscire
      if (inquadratura === "campo")
        camera.fov =
          (2 *
            Math.atan(Math.max(9 / (base.length() * camera.aspect), 9.5 / base.length())) *
            180) /
          Math.PI;
      camera.updateProjectionMatrix();
      if (inquadratura === "campo") ridisegna();
    };

    caricaModello().then(
      (gltf) => {
        if (!vivo) return;
        scena.add(gltf.scene);
        // corsie: ogni luogo della partita al suo posto, le altre nascoste
        const corsie: Record<string, THREE.Object3D> = {};
        gltf.scene.traverse((o) => {
          const id = (o.userData as { laneId?: string }).laneId;
          if (id && CORSIA_DEL_MODELLO[id]) corsie[CORSIA_DEL_MODELLO[id]] = o;
        });
        for (const o of Object.values(corsie)) o.visible = false;
        luoghi.forEach((l, k) => {
          const o = corsie[l];
          if (o) {
            o.visible = true;
            o.position.x = (k - 1) * PASSO;
          } else if (tinte?.[k]) {
            // nessun modello per questa corsia: una piattaforma di pietra nel colore del potere
            const lastra = new THREE.Mesh(
              new THREE.BoxGeometry(4.6, 1.4, 15.4),
              new THREE.MeshStandardMaterial({
                color: tinte[k],
                roughness: 0.85,
                flatShading: true,
              }),
            );
            lastra.position.set((k - 1) * PASSO, 0.2, 0);
            scena.add(lastra);
          }
        });
        const cam = gltf.cameras[0];
        if (inquadratura === "campo") {
          base = new THREE.Vector3(0, 17, 12);
          centro.set(0, 0, 0.5);
        } else if (cam instanceof THREE.PerspectiveCamera) {
          camera = cam;
          camera.updateMatrixWorld();
          base = camera.getWorldPosition(new THREE.Vector3());
        }
        misura();
        setStato("pronto");
        const t0 = performance.now();
        const giro = () => {
          if (!vivo) return;
          // un'oscillazione lenta della visuale, per dare profondità senza confondere le corsie
          const t = (performance.now() - t0) / 1000;
          // sul campo la visuale resta ferma: i posti si toccano
          const a = inquadratura === "campo" ? 0 : Math.sin(t * 0.25) * 0.12;
          const r = Math.hypot(base.x, base.z);
          const ang = Math.atan2(base.x, base.z) + a;
          camera.position.set(Math.sin(ang) * r, base.y, Math.cos(ang) * r);
          camera.lookAt(centro);
          renderer.render(scena, camera);
          // le etichette HTML seguono il punto della corsia a cui appartengono
          const w = renderer.domElement.clientWidth;
          const h = renderer.domElement.clientHeight;
          for (const s of posti.current) {
            const div = etichette.current[s.chiave];
            if (!div) continue;
            const v = new THREE.Vector3((s.corsia - 1) * PASSO + (s.x ?? 0), 1.2, s.z).project(
              camera,
            );
            div.style.transform = `translate(-50%, -50%) translate(${((v.x + 1) / 2) * w}px, ${((1 - v.y) / 2) * h}px)`;
            div.style.visibility = "visible";
          }
          if (inquadratura !== "campo") frame = requestAnimationFrame(giro);
        };
        ridisegna = giro;
        giro();
      },
      () => {
        if (!vivo) return;
        setStato("errore");
        onErrore?.();
      },
    );
    misura();
    window.addEventListener("resize", misura);
    return () => {
      vivo = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", misura);
      scena.traverse((o) => {
        if (o instanceof THREE.Mesh) {
          o.geometry.dispose();
          const m = o.material as THREE.Material | THREE.Material[];
          (Array.isArray(m) ? m : [m]).forEach((x) => x.dispose());
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chiave]);

  const senza = tinte ? [] : luoghi.filter((l) => !LUOGHI_3D.has(l));
  return (
    <div className="space-y-1" data-testid="arene-3d">
      <div ref={box} className="relative w-full overflow-hidden rounded border border-white/10">
        {segni.map((s) => (
          <div
            key={s.chiave}
            ref={(d) => {
              etichette.current[s.chiave] = d;
            }}
            className="pointer-events-none absolute left-0 top-0 z-10"
            style={{ visibility: "hidden" }}
            data-testid={`segno-3d-${s.chiave}`}
          >
            {s.contenuto}
          </div>
        ))}
        {stato !== "pronto" && (
          <p className="absolute inset-0 grid place-items-center text-sm muted">
            {stato === "carico" ? it.prova.arena3d.carico : it.prova.arena3d.errore}
          </p>
        )}
      </div>
      {senza.length > 0 && <p className="text-xs muted">{it.prova.arena3d.senzaModello}</p>}
    </div>
  );
}
