"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import it from "@/i18n/it.json";

/** Il modello «Inkiri · Tre arene» (Studio Duello): una plancia con tre corsie a x = −5, 0, 5. */
export const MODELLO_ARENE = "/modelli/inkiri-tre-arene.glb";

/** `extras.laneId` delle corsie del modello → id del luogo nel gioco. */
export const CORSIA_DEL_MODELLO: Record<string, string> = {
  volcano: "vulcano",
  ice: "ghiaccio",
  mist: "nebbia",
};
export const LUOGHI_3D = new Set(Object.values(CORSIA_DEL_MODELLO));

const PASSO = 5; // distanza fra le corsie nel modello

/**
 * La plancia in 3D: ogni corsia della partita mostra il modello del suo luogo, nella posizione
 * giusta (le corsie della partita possono avere un ordine diverso da quello del modello).
 * I luoghi senza modello restano vuoti. Si carica solo quando la vista viene aperta.
 */
export default function Arene3D({ luoghi }: { luoghi: string[] }) {
  const box = useRef<HTMLDivElement>(null);
  const [stato, setStato] = useState<"carico" | "pronto" | "errore">("carico");
  const chiave = luoghi.join(",");

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    let vivo = true;
    let frame = 0;
    const renderer = new THREE.WebGLRenderer({ antialias: true });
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

    const misura = () => {
      const w = el.clientWidth;
      const h = Math.min(Math.round(w * 0.5), 380); // non spinge troppo in basso la plancia
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };

    new GLTFLoader().load(
      MODELLO_ARENE,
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
          }
        });
        const cam = gltf.cameras[0];
        if (cam instanceof THREE.PerspectiveCamera) {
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
          const a = Math.sin(t * 0.25) * 0.12;
          const r = Math.hypot(base.x, base.z);
          const ang = Math.atan2(base.x, base.z) + a;
          camera.position.set(Math.sin(ang) * r, base.y, Math.cos(ang) * r);
          camera.lookAt(centro);
          renderer.render(scena, camera);
          frame = requestAnimationFrame(giro);
        };
        giro();
      },
      undefined,
      () => vivo && setStato("errore"),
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

  const senza = luoghi.filter((l) => !LUOGHI_3D.has(l));
  return (
    <div className="space-y-1" data-testid="arene-3d">
      <div ref={box} className="relative w-full overflow-hidden rounded border border-white/10">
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
