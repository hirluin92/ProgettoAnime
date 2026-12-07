/**
 * Le basi del Duello a basi costruite dentro l'arena «Santuario della marea», con le primitive del
 * motore (`ArenaGeometry`): stesse luci, ombre e riflessi delle piste. Una per pista:
 * - Vulcano: bastione di colonne di basalto con braciere di magma;
 * - Ghiaccio: guglia di cristalli su un piedistallo gelato;
 * - Nebbia: lanterna di pietra (tōrō) con la carta accesa.
 * Ognuna porta lo stendardo della squadra; quando cade resta in macerie.
 *
 * Colori: il motore riconosce i materiali dal colore dei vertici. Il magma (rosso acceso, verde
 * medio, poco blu) brilla solo nella pista del vulcano; la carta (#ffb050) brilla ovunque fuori dal
 * vulcano; i colori freddi nella pista di ghiaccio diventano ghiaccio lucido. Gli stendardi usano
 * toni che non rientrano in queste regole.
 */

type P = [number, number, number];
export interface Geometria {
  tri(a: P, b: P, c: P, col: string): void;
  quad(a: P, b: P, c: P, d: P, col: string): void;
  box(
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    col: string,
    ry?: number,
  ): void;
  tube(a: P, b: P, bot: number, top: number, sides: number, col: string): void;
  line(a: P, b: P, r: number, col: string, sides?: number): void;
  cylinder(
    x: number,
    y: number,
    z: number,
    rb: number,
    rt: number,
    h: number,
    n: number,
    col: string,
  ): void;
  sphere(
    x: number,
    y: number,
    z: number,
    rx: number,
    ry: number,
    rz: number,
    col: string,
    n?: number,
    r?: number,
  ): void;
}

const CENTRI = [-5, 0, 5];
const SUOLO = 0.97;
/** z delle basi: [mia, del rivale] */
export const Z_BASI_3D = [6.35, -6.35];
/** stendardi: tu verde acqua, il rivale corallo (toni fuori dalle regole dei materiali) */
const STENDARDO = ["#7fd6bd", "#d9848c"];

/** stendardo su un'asta, con le due facce */
function stendardo(g: Geometria, x: number, z: number, lato: number, alto: number) {
  const y = SUOLO;
  g.line([x, y, z], [x, y + alto, z], 0.035, "#2e231d");
  g.sphere(x, y + alto + 0.05, z, 0.06, 0.06, 0.06, "#c9a447", 6, 4);
  const col = STENDARDO[lato];
  const t = y + alto - 0.06;
  // un drappo verticale che scende dall'asta, con la punta a coda di rondine
  const a: P = [x, t, z];
  const b: P = [x + 0.6, t - 0.05, z];
  const c: P = [x + 0.6, t - 0.9, z];
  const m: P = [x + 0.34, t - 0.68, z];
  const d: P = [x, t - 0.95, z];
  for (const [p, q, r, s] of [
    [a, b, m, d],
    [b, c, m, m],
  ] as P[][]) {
    g.quad(p, q, r, s, col);
    g.quad(s, r, q, p, col);
  }
}

function vulcano(g: Geometria, x: number, z: number, lato: number, caduta: boolean) {
  const y = SUOLO;
  const basalto = ["#38302f", "#2f2828", "#443a38"];
  // basamento a gradoni
  g.cylinder(x, y + 0.12, z, 0.98, 0.92, 0.24, 6, "#2b2425");
  if (caduta) {
    // colonne spezzate e blocchi a terra, il braciere spento
    const monconi: [number, number, number][] = [
      [0, 0, 0.55],
      [0.5, 0.25, 0.35],
      [-0.45, -0.2, 0.42],
      [0.1, -0.5, 0.25],
    ];
    for (const [dx, dz, h] of monconi)
      g.cylinder(
        x + dx,
        y + 0.24 + h / 2,
        z + dz,
        0.26,
        0.24,
        h,
        6,
        basalto[Math.abs(Math.round(dx * 10)) % 3],
      );
    g.box(x + 0.75, y + 0.15, z + 0.55, 0.9, 0.22, 0.28, "#342c2c", 0.7);
    g.box(x - 0.8, y + 0.12, z + 0.45, 0.6, 0.2, 0.24, "#3b3232", -0.4);
    g.cylinder(x - 0.2, y + 0.3, z + 0.7, 0.32, 0.4, 0.14, 6, "#2a2222");
    g.line([x + 0.55, y, z - 0.7], [x + 0.6, y + 0.5, z - 0.72], 0.03, "#2e231d");
    return;
  }
  // colonne esagonali di basalto, quella centrale più alta
  const colonne: [number, number, number, number][] = [
    [0, 0, 0.42, 1.75],
    [0.5, 0.18, 0.26, 1.15],
    [-0.48, 0.12, 0.27, 1.3],
    [0.22, -0.48, 0.24, 0.95],
    [-0.28, -0.45, 0.25, 1.05],
    [0.05, 0.52, 0.22, 0.75],
  ];
  colonne.forEach(([dx, dz, r, h], k) => {
    g.cylinder(x + dx, y + 0.24 + h / 2, z + dz, r, r * 0.94, h, 6, basalto[k % 3]);
    // cappello più chiaro, come la pietra levigata delle piste
    g.cylinder(x + dx, y + 0.24 + h + 0.02, z + dz, r * 0.94, r * 0.8, 0.05, 6, "#5a4f4b");
  });
  // vene di magma lungo la colonna maggiore
  const top = y + 0.24 + 1.75;
  g.line([x + 0.38, y + 0.3, z + 0.12], [x + 0.33, y + 1.1, z + 0.2], 0.035, "#ff9a3a");
  g.line([x + 0.33, y + 1.1, z + 0.2], [x + 0.4, top - 0.2, z + 0.08], 0.03, "#ff9a3a");
  g.line([x - 0.36, y + 0.5, z + 0.2], [x - 0.3, y + 1.3, z + 0.28], 0.03, "#ff9a3a");
  // braciere in cima, pieno di magma
  g.cylinder(x, top + 0.12, z, 0.3, 0.42, 0.24, 8, "#2c2424");
  g.cylinder(x, top + 0.25, z, 0.32, 0.3, 0.04, 8, "#ff9a3a");
  g.sphere(x, top + 0.29, z, 0.2, 0.1, 0.2, "#ffb14a", 8, 4);
  stendardo(g, x + 0.86, z + 0.15, lato, 2.05);
}

function ghiaccio(g: Geometria, x: number, z: number, lato: number, caduta: boolean) {
  const y = SUOLO;
  // piedistallo gelato
  g.cylinder(x, y + 0.14, z, 0.98, 0.9, 0.28, 6, "#2f3a44");
  g.cylinder(x, y + 0.3, z, 0.86, 0.74, 0.06, 6, "#45535e");
  const cristallo = (
    dx: number,
    dz: number,
    r: number,
    h: number,
    ix: number,
    iz: number,
    col: string,
  ) => g.tube([x + dx, y + 0.3, z + dz], [x + dx + ix, y + 0.3 + h, z + dz + iz], r, 0.02, 6, col);
  if (caduta) {
    // monconi e schegge sparse
    cristallo(0, 0, 0.36, 0.45, 0.05, 0, "#a9daec");
    cristallo(0.4, 0.2, 0.2, 0.3, 0.08, 0.05, "#cdeefa");
    cristallo(-0.38, -0.1, 0.22, 0.35, -0.06, 0, "#93cfe6");
    g.tube([x + 0.5, y + 0.12, z + 0.6], [x + 1.4, y + 0.08, z + 0.35], 0.16, 0.02, 6, "#bde8f7");
    g.tube([x - 0.4, y + 0.1, z + 0.7], [x - 1.2, y + 0.06, z + 0.95], 0.13, 0.02, 6, "#9fd4ea");
    g.line([x + 0.75, y, z - 0.6], [x + 0.8, y + 0.45, z - 0.62], 0.03, "#2e231d");
    return;
  }
  // la guglia: un cristallo alto al centro, altri inclinati attorno
  cristallo(0, 0, 0.42, 2.35, 0.04, -0.06, "#e4fbff");
  cristallo(0.42, 0.18, 0.24, 1.45, 0.28, 0.08, "#f0fdff");
  cristallo(-0.44, 0.1, 0.27, 1.6, -0.3, 0.05, "#b5e8f8");
  cristallo(0.15, -0.45, 0.22, 1.2, 0.1, -0.28, "#dcf7ff");
  cristallo(-0.25, -0.42, 0.2, 1.05, -0.18, -0.22, "#a8e2f5");
  cristallo(0.05, 0.5, 0.2, 0.9, 0.04, 0.25, "#d9f5fd");
  // anello di brina alla base
  for (let k = 0; k < 7; k++) {
    const a = (k / 7) * Math.PI * 2 + 0.3;
    g.tube(
      [x + Math.cos(a) * 0.72, y + 0.3, z + Math.sin(a) * 0.72],
      [x + Math.cos(a) * 0.9, y + 0.62, z + Math.sin(a) * 0.9],
      0.09,
      0.01,
      5,
      "#d9f5fd",
    );
  }
  stendardo(g, x + 0.92, z + 0.2, lato, 2.1);
}

function nebbia(g: Geometria, x: number, z: number, lato: number, caduta: boolean) {
  const y = SUOLO;
  const pietra = "#b4b8ad";
  const scura = "#454b45";
  const muschio = "#5f7a55";
  // basamento ottagonale con muschio
  g.cylinder(x, y + 0.11, z, 0.85, 0.8, 0.22, 8, scura);
  g.cylinder(x, y + 0.24, z, 0.62, 0.55, 0.06, 8, muschio);
  if (caduta) {
    // la lanterna è rovesciata: fusto a terra, tetto di lato, carta spenta
    g.tube([x - 0.2, y + 0.42, z + 0.1], [x + 1.0, y + 0.26, z + 0.5], 0.2, 0.18, 8, pietra);
    g.box(x - 0.55, y + 0.5, z - 0.1, 0.55, 0.42, 0.55, scura, 0.5);
    g.tube([x + 0.2, y + 0.2, z - 0.7], [x + 0.55, y + 0.55, z - 0.55], 0.55, 0.05, 6, "#5d635d");
    g.line([x + 0.7, y, z - 0.2], [x + 0.72, y + 0.48, z - 0.22], 0.03, "#2e231d");
    return;
  }
  // fusto, mensola, cella della luce, tetto a falde, pinnacolo
  g.cylinder(x, y + 0.27 + 0.4, z, 0.22, 0.18, 0.8, 8, pietra);
  g.cylinder(x, y + 1.13, z, 0.55, 0.42, 0.14, 6, scura);
  const yc = y + 1.5;
  // la cella della luce: carta accesa fra quattro montanti di pietra, ben visibile dall'alto
  g.box(x, yc, z, 0.6, 0.56, 0.6, "#ffb050");
  for (const [dx, dz] of [
    [-0.3, -0.3],
    [0.3, -0.3],
    [0.3, 0.3],
    [-0.3, 0.3],
  ])
    g.box(x + dx, yc, z + dz, 0.12, 0.6, 0.12, pietra);
  g.box(x, yc - 0.3, z, 0.7, 0.08, 0.7, pietra);
  // tetto a falde più stretto, così la luce si vede sotto le gronde
  g.tube([x, yc + 0.3, z], [x, yc + 0.66, z], 0.44, 0.05, 6, "#3e4540");
  g.cylinder(x, yc + 0.31, z, 0.45, 0.42, 0.05, 6, muschio);
  g.sphere(x, yc + 0.77, z, 0.1, 0.13, 0.1, scura, 8, 4);
  // ciuffi di muschio e un sasso ai piedi
  g.sphere(x + 0.55, y + 0.24, z + 0.35, 0.2, 0.1, 0.16, muschio, 8, 4);
  g.sphere(x - 0.6, y + 0.22, z - 0.25, 0.16, 0.08, 0.14, muschio, 8, 4);
  stendardo(g, x + 0.86, z + 0.25, lato, 2.0);
}

const FORME = [vulcano, ghiaccio, nebbia];
/** dall'alto l'altezza si legge poco: le basi sono più grandi del vero */
const SCALA = 1.3;

/** la stessa geometria, ingrandita di `s` attorno al punto (cx, SUOLO, cz) */
function ingrandita(g: Geometria, cx: number, cz: number, s: number): Geometria {
  const p = (q: P): P => [cx + (q[0] - cx) * s, SUOLO + (q[1] - SUOLO) * s, cz + (q[2] - cz) * s];
  return {
    tri: (a, b, c, col) => g.tri(p(a), p(b), p(c), col),
    quad: (a, b, c, d, col) => g.quad(p(a), p(b), p(c), p(d), col),
    box: (x, y, z, w, h, d, col, ry) => {
      const [X, Y, Z] = p([x, y, z]);
      g.box(X, Y, Z, w * s, h * s, d * s, col, ry);
    },
    tube: (a, b, bot, top, sides, col) => g.tube(p(a), p(b), bot * s, top * s, sides, col),
    line: (a, b, rr, col, sides) => g.line(p(a), p(b), rr * s, col, sides),
    cylinder: (x, y, z, rb, rt, h, n, col) => {
      const [X, Y, Z] = p([x, y, z]);
      g.cylinder(X, Y, Z, rb * s, rt * s, h * s, n, col);
    },
    sphere: (x, y, z, rx, ry, rz, col, n, rr) => {
      const [X, Y, Z] = p([x, y, z]);
      g.sphere(X, Y, Z, rx * s, ry * s, rz * s, col, n, rr);
    },
  };
}

/** Aggiunge al mondo le sei basi; `cadute[corsia][lato]` (lato 0 = tua, vicina a chi guarda). */
export function costruisciBasi(g: Geometria, cadute: boolean[][]) {
  for (let c = 0; c < 3; c++)
    for (const lato of [0, 1]) {
      const x = CENTRI[c];
      const z = Z_BASI_3D[lato];
      FORME[c](ingrandita(g, x, z, SCALA), x, z, lato, !!cadute[c]?.[lato]);
    }
}
