/** Tipi del motore di resa `santuario.js` (vedi l'intestazione di quel file). */
export interface VistaArena {
  /** matrice proiezione × vista, 16 valori in colonna */
  camera: Float32Array;
}

export interface RendererArena {
  render(
    az: number,
    el: number,
    d: number,
    look: [number, number, number],
    time: number,
    tactical?: boolean,
    /** inquadratura ortogonale: [mezza altezza minima, mezza larghezza minima] */
    frame?: [number, number] | null,
  ): VistaArena;
  setFocus(x: number, time: number, animate: boolean): void;
  triangles: number;
}

export function createArenaRenderer(
  canvas: HTMLCanvasElement,
  gl: WebGLRenderingContext,
  /** aggiunge oggetti al mondo prima che venga cotto (ombre e riflessi compresi) */
  extra?: (g: import("./basi3d").Geometria) => void,
): RendererArena;
