"""Comprime un modello .glb con la quantizzazione standard di glTF (KHR_mesh_quantization).

Uso: python scripts/comprimi_modello.py ingresso.glb uscita.glb

- posizioni: da float32 a int16 normalizzati (lo spostamento e la scala per riportarle alla misura
  vera vanno su un nodo figlio che porta la mesh, così il nodo originale con nome ed `extras`
  resta dov'era e si può ancora spostare);
- normali: da float32 a int8 normalizzati;
- colori dei vertici: a uint8 normalizzati;
- indici, camere, luci, materiali ed `extras` restano uguali.

Solo libreria standard, nessun programma esterno. three.js legge il risultato senza decoder.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from array import array
from typing import Any

FLOAT, BYTE, UBYTE, SHORT, USHORT, UINT = 5126, 5120, 5121, 5122, 5123, 5125
SIZE = {BYTE: 1, UBYTE: 1, SHORT: 2, USHORT: 2, UINT: 4, FLOAT: 4}
CODE = {BYTE: "b", UBYTE: "B", SHORT: "h", USHORT: "H", UINT: "I", FLOAT: "f"}
COMPONENTI = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def leggi_glb(percorso: str) -> tuple[dict[str, Any], bytes]:
    dati = open(percorso, "rb").read()
    magic, _, _ = struct.unpack("<4sII", dati[:12])
    assert magic == b"glTF", "non è un .glb"
    lj, _ = struct.unpack("<II", dati[12:20])
    gltf = json.loads(dati[20 : 20 + lj])
    lb, _ = struct.unpack("<II", dati[20 + lj : 28 + lj])
    return gltf, dati[28 + lj : 28 + lj + lb]


def valori(gltf: dict[str, Any], binario: bytes, i: int) -> list[float]:
    """I valori di un accessor, appiattiti (anche se la bufferView è interlacciata)."""
    acc = gltf["accessors"][i]
    vista = gltf["bufferViews"][acc["bufferView"]]
    n = COMPONENTI[acc["type"]]
    ct = acc["componentType"]
    passo = vista.get("byteStride") or n * SIZE[ct]
    inizio = vista.get("byteOffset", 0) + acc.get("byteOffset", 0)
    out: list[float] = []
    for k in range(acc["count"]):
        pos = inizio + k * passo
        out.extend(struct.unpack_from(f"<{n}{CODE[ct]}", binario, pos))
    return out


class Scrittore:
    """Il nuovo buffer: ogni accessor ha la sua bufferView, allineata a 4 byte."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.viste: list[dict[str, Any]] = []
        self.accessor: list[dict[str, Any]] = []

    def aggiungi(
        self,
        dati: bytes,
        tipo: str,
        ct: int,
        count: int,
        *,
        passo: int | None = None,
        target: int | None = None,
        normalizzato: bool = False,
        minimo: list[float] | None = None,
        massimo: list[float] | None = None,
    ) -> int:
        while len(self.buf) % 4:
            self.buf.append(0)
        vista: dict[str, Any] = {"buffer": 0, "byteOffset": len(self.buf), "byteLength": len(dati)}
        if passo:
            vista["byteStride"] = passo
        if target:
            vista["target"] = target
        self.buf.extend(dati)
        self.viste.append(vista)
        acc: dict[str, Any] = {
            "bufferView": len(self.viste) - 1,
            "componentType": ct,
            "count": count,
            "type": tipo,
        }
        if normalizzato:
            acc["normalized"] = True
        if minimo is not None:
            acc["min"] = minimo
            acc["max"] = massimo
        self.accessor.append(acc)
        return len(self.accessor) - 1


def a_passo(vals: list[int], n: int, code: str, passo_elementi: int) -> bytes:
    """Scrive `n` componenti per vertice, riempiendo fino a `passo_elementi` (allineamento a 4)."""
    out = array(code)
    for k in range(0, len(vals), n):
        out.extend(vals[k : k + n])
        out.extend([0] * (passo_elementi - n))
    return out.tobytes()


def comprimi(gltf: dict[str, Any], binario: bytes) -> tuple[dict[str, Any], bytes]:
    s = Scrittore()
    nuovi_nodi: list[dict[str, Any]] = []
    # trasformazione di dequantizzazione per mesh: (centro, scala)
    dequant: dict[int, tuple[list[float], float]] = {}

    for mi, mesh in enumerate(gltf["meshes"]):
        # una scala uniforme per tutta la mesh: le normali non si deformano
        pos_all = [valori(gltf, binario, p["attributes"]["POSITION"]) for p in mesh["primitives"]]
        lo = [min(v[a::3]) for v in pos_all for a in range(3)]
        hi = [max(v[a::3]) for v in pos_all for a in range(3)]
        lo3 = [min(lo[a::3]) for a in range(3)]
        hi3 = [max(hi[a::3]) for a in range(3)]
        centro = [(lo3[a] + hi3[a]) / 2 for a in range(3)]
        scala = max((hi3[a] - lo3[a]) / 2 for a in range(3)) or 1.0
        dequant[mi] = (centro, scala)

        for prim, pos in zip(mesh["primitives"], pos_all, strict=True):
            attr = prim["attributes"]
            nuovi: dict[str, int] = {}
            n = len(pos) // 3
            q = [round((pos[k] - centro[k % 3]) / scala * 32767) for k in range(len(pos))]
            q = [max(-32767, min(32767, x)) for x in q]
            nuovi["POSITION"] = s.aggiungi(
                a_passo(q, 3, "h", 4),
                "VEC3",
                SHORT,
                n,
                passo=8,
                target=34962,
                normalizzato=True,
                minimo=[min(q[a::3]) for a in range(3)],
                massimo=[max(q[a::3]) for a in range(3)],
            )
            for nome, i in attr.items():
                if nome == "POSITION":
                    continue
                acc = gltf["accessors"][i]
                v = valori(gltf, binario, i)
                if nome == "NORMAL" and acc["componentType"] == FLOAT:
                    qn: list[int] = []
                    for k in range(0, len(v), 3):
                        x, y, z = v[k : k + 3]
                        lung = math.sqrt(x * x + y * y + z * z) or 1.0
                        qn.extend(max(-127, min(127, round(c / lung * 127))) for c in (x, y, z))
                    nuovi[nome] = s.aggiungi(
                        a_passo(qn, 3, "b", 4),
                        "VEC3",
                        BYTE,
                        n,
                        passo=4,
                        target=34962,
                        normalizzato=True,
                    )
                elif nome.startswith("COLOR_") and acc["componentType"] in (FLOAT, USHORT):
                    m = COMPONENTI[acc["type"]]
                    if acc["componentType"] == USHORT:
                        qc = [round(c / 65535 * 255) for c in v]
                    else:
                        qc = [max(0, min(255, round(c * 255))) for c in v]
                    nuovi[nome] = s.aggiungi(
                        a_passo(qc, m, "B", 4),
                        acc["type"],
                        UBYTE,
                        n,
                        passo=4,
                        target=34962,
                        normalizzato=True,
                    )
                else:  # altri attributi: copiati come sono
                    ct = acc["componentType"]
                    nuovi[nome] = s.aggiungi(
                        array(CODE[ct], [int(x) if ct != FLOAT else x for x in v]).tobytes(),
                        acc["type"],
                        ct,
                        acc["count"],
                        target=34962,
                        normalizzato=acc.get("normalized", False),
                        minimo=acc.get("min"),
                        massimo=acc.get("max"),
                    )
            prim["attributes"] = nuovi
            if "indices" in prim:
                acc = gltf["accessors"][prim["indices"]]
                v = valori(gltf, binario, prim["indices"])
                ct = USHORT if max(v) < 65535 else UINT
                prim["indices"] = s.aggiungi(
                    array(CODE[ct], [int(x) for x in v]).tobytes(),
                    "SCALAR",
                    ct,
                    len(v),
                    target=34963,
                )

    # il nodo che porta la mesh resta (nome, extras, posizione); la mesh scende su un figlio
    nodi = gltf["nodes"]
    for nodo in list(nodi):
        if "mesh" not in nodo:
            continue
        centro, scala = dequant[nodo["mesh"]]
        figlio = {
            "name": f"{nodo.get('name', 'mesh')} (dati)",
            "mesh": nodo.pop("mesh"),
            "translation": centro,
            "scale": [scala, scala, scala],
        }
        nuovi_nodi.append(figlio)
        nodo.setdefault("children", []).append(len(nodi) + len(nuovi_nodi) - 1)
    nodi.extend(nuovi_nodi)

    gltf["accessors"] = s.accessor
    gltf["bufferViews"] = s.viste
    gltf["buffers"] = [{"byteLength": len(s.buf)}]
    for chiave in ("extensionsUsed", "extensionsRequired"):
        ext = gltf.setdefault(chiave, [])
        if "KHR_mesh_quantization" not in ext:
            ext.append("KHR_mesh_quantization")
    return gltf, bytes(s.buf)


def scrivi_glb(percorso: str, gltf: dict[str, Any], binario: bytes) -> None:
    js = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode()
    js += b" " * (-len(js) % 4)
    binario += b"\0" * (-len(binario) % 4)
    totale = 12 + 8 + len(js) + 8 + len(binario)
    with open(percorso, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, totale))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binario), b"BIN\0") + binario)


if __name__ == "__main__":
    ingresso, uscita = sys.argv[1], sys.argv[2]
    g, b = leggi_glb(ingresso)
    g, b = comprimi(g, b)
    scrivi_glb(uscita, g, b)
    import os

    print(f"{os.path.getsize(ingresso) / 1e6:.2f} MB -> {os.path.getsize(uscita) / 1e6:.2f} MB")
