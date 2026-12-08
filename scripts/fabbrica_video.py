"""Fabbrica di video brevi per i social (TikTok, Reels, Shorts): «Chi è?» in verticale.

Ogni video: 3 personaggi. Per ognuno un dettaglio del volto sfocato che si scopre a tappe in
7 secondi, con il conto alla rovescia e la barra del tempo, poi il nome con un colpo di scena;
in fondo il riepilogo e «Gioca gratis su inkiri.it». MP4 1080x1920, 30 fps, suoni sintetizzati
(niente musica con diritti: la musica si aggiunge nell'app).

Uso, dalla cartella backend:
    uv run --with pillow --with fonttools --with brotli python ../scripts/fabbrica_video.py
    ... --serie famosi one-piece naruto   # queste serie (slug di frontend/lib/quiz-anime.json)
    ... --settimana                       # 7 video: un misto «famosi» e 6 serie

I video e i testi da incollare finiscono in video_social/<data>/ (fuori da git). I ritratti
vengono scaricati da AniList solo per comporre il video, in una cache fuori da git: non sono
serviti dal sito. video_social/usati.json ricorda i personaggi già usati, per non ripeterli.
"""

import argparse
import datetime as dt
import io
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.quiz.dati import personaggi, personaggi_della_serie  # noqa: E402

USCITA = RADICE / "video_social"
CACHE = USCITA / ".cache"
FONT = RADICE / "frontend" / "app" / "fonts"

W, H, FPS = 1080, 1920, 30
# le tappe dello scorcio: (ingrandimento, raggio della sfocatura); ognuna dura TAPPA secondi
TAPPE = [(3.4, 30.0), (2.8, 21.0), (2.2, 14.0), (1.7, 8.5), (1.3, 4.5)]
TAPPA = 1.4
SCOPRI = TAPPA * len(TAPPE)  # 7 secondi per indovinare
RIVELA = 2.6
FINE = 4.0
PER_VIDEO = 3

ROSSO = (233, 69, 49)
GIALLO = (255, 210, 63)
CREMA = (250, 243, 230)
NERO = (12, 11, 14)

ANTON = "anton-400-latin"
DELA = "dela-gothic-one-400-latin"

# nomi nell'ordine e nella grafia usati in Italia (AniList: cognome dopo, vocali lunghe)
NOMI = {
    "Luffy Monkey": "Monkey D. Luffy",
    "Zoro Roronoa": "Roronoa Zoro",
    "Robin Nico": "Nico Robin",
    "Law Trafalgar": "Trafalgar Law",
    "Ace Portgas": "Portgas D. Ace",
    "Chopper Tony Tony": "Tony Tony Chopper",
    "Hancock Boa": "Boa Hancock",
    "Doflamingo Donquixote": "Donquixote Doflamingo",
    "Newgate Edward": "Edward Newgate",
    "Gokuu Son": "Goku",
    "Gohan Son": "Gohan",
    "Asuka Langley Souryuu": "Asuka Langley Soryu",
    "Hange Zoe": "Hange Zoë",
}


def nome_it(nome: str) -> str:
    if nome in NOMI:
        return NOMI[nome]
    return re.sub(r"ou", "o", re.sub(r"uu", "u", nome))


# ---------------------------------------------------------------- risorse

_FONT: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(nome: str, size: int) -> ImageFont.FreeTypeFont:
    if (nome, size) not in _FONT:
        ttf = CACHE / (nome + ".ttf")
        if not ttf.exists():
            from fontTools.ttLib import TTFont

            f = TTFont(str(FONT / (nome + ".woff2")))
            f.flavor = None
            CACHE.mkdir(parents=True, exist_ok=True)
            f.save(str(ttf))
        _FONT[(nome, size)] = ImageFont.truetype(str(ttf), size)
    return _FONT[(nome, size)]


def ritratto(url: str) -> Image.Image:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / re.sub(r"[^A-Za-z0-9._-]", "_", url.rsplit("/", 1)[-1])
    if not f.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "inkiri-video/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            f.write_bytes(r.read())
    img = Image.open(io.BytesIO(f.read_bytes())).convert("RGB")
    # i ritratti AniList sono piccoli (230x345): ingranditi una volta, con un po' di nitidezza
    s = 1200 / img.height
    img = img.resize((round(img.width * s), 1200), Image.Resampling.LANCZOS)
    return img.filter(ImageFilter.UnsharpMask(radius=3, percent=80, threshold=2))


# ---------------------------------------------------------------- strumenti di disegno

CARTA_W, CARTA_H = 640, 868
CARTA_X, CARTA_Y = (W - CARTA_W) // 2, 520
RAGGIO = 40


def facile(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def larghezza(d: ImageDraw.ImageDraw, s: str, f: Any) -> float:
    return d.textlength(s, font=f)


def maschera_tonda(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m


MASCHERA = maschera_tonda(CARTA_W, CARTA_H, RAGGIO)

ARANCIO = (255, 140, 30)
BIANCO = (255, 255, 255)
ROSSO_SCURO = (120, 14, 20)
# sfumature dall'alto in basso per il riempimento delle scritte
ORO = (BIANCO, GIALLO, ARANCIO)
NEVE = (BIANCO, BIANCO, (222, 214, 200))
FUOCO = ((255, 226, 120), ARANCIO, ROSSO)


def sfumatura(w: int, h: int, colori: tuple[tuple[int, int, int], ...]) -> Image.Image:
    col = Image.new("RGB", (1, h))
    for y in range(h):
        p = y / max(1, h - 1) * (len(colori) - 1)
        i = min(len(colori) - 2, int(p))
        f = p - i
        a, b = colori[i], colori[i + 1]
        col.putpixel((0, y), tuple(round(a[c] + (b[c] - a[c]) * f) for c in range(3)))
    return col.resize((w, h))


_LOGHI: dict[tuple[Any, ...], Image.Image] = {}


def logo(s: str, nome: str, size: int, colori: tuple[tuple[int, int, int], ...] = ORO,
         bordo: int = 0, rilievo: int = 0, col_rilievo: tuple[int, int, int] = ROSSO_SCURO,
         inclina: float = 0.0) -> Image.Image:  # fmt: skip
    """Scritta da copertina: riempimento a sfumatura, bordo nero spesso, rilievo colorato in
    basso a destra, luce sottile sopra; eventualmente inclinata. Trasparente attorno."""
    chiave = (s, nome, size, colori, bordo, rilievo, col_rilievo, inclina)
    if chiave in _LOGHI:
        return _LOGHI[chiave]
    f = font(nome, size)
    bordo = bordo or max(4, size // 14)
    rilievo = rilievo or max(3, size // 16)
    x0, y0, x1, y1 = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox(
        (0, 0), s, font=f, stroke_width=bordo
    )
    w, h = x1 - x0 + rilievo + 8, y1 - y0 + rilievo + 8
    pos = (4 - x0, 4 - y0)
    pieno = Image.new("L", (w, h), 0)
    ImageDraw.Draw(pieno).text(pos, s, font=f, fill=255)
    contorno = Image.new("L", (w, h), 0)
    ImageDraw.Draw(contorno).text(pos, s, font=f, fill=255, stroke_width=bordo, stroke_fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for k in range(rilievo, 0, -1):  # rilievo: copie scure spostate
        tinta = Image.new("RGBA", (w, h), (*(col_rilievo if k > 2 else NERO), 255))
        out.paste(tinta, (k, k), contorno)
    out.paste(Image.new("RGBA", (w, h), (*NERO, 255)), (0, 0), contorno)
    out.paste(sfumatura(w, h, colori).convert("RGBA"), (0, 0), pieno)
    # luce: una riga chiara nella metà alta delle lettere
    luce = pieno.crop((0, 0, w, h)).point(lambda v: 70 if v > 128 else 0)
    alto = Image.new("L", (w, h), 0)
    ImageDraw.Draw(alto).rectangle([0, 0, w, 4 + bordo + (y1 - y0 - 2 * bordo) * 0.3], fill=255)
    luce = Image.composite(luce, Image.new("L", (w, h), 0), alto)
    out.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), luce)
    if inclina:
        out = out.rotate(inclina, expand=True, resample=Image.Resampling.BICUBIC)
    _LOGHI[chiave] = out
    return out


def incolla(im: Image.Image, pezzo: Image.Image, cx: float, cy: float, scala: float = 1.0) -> None:
    """Incolla `pezzo` centrato in (cx, cy)."""
    if scala != 1.0:
        pezzo = pezzo.resize(
            (max(1, round(pezzo.width * scala)), max(1, round(pezzo.height * scala)))
        )
    im.paste(pezzo, (round(cx - pezzo.width / 2), round(cy - pezzo.height / 2)), pezzo)


def etichetta(s: str, size: int, fondo: tuple[int, int, int], testo: tuple[int, int, int],
              inclina: float = 0.0, larga: int = 0) -> Image.Image:  # fmt: skip
    """Targhetta a parallelogramma con bordo nero e ombra, testo in Anton."""
    chiave = ("etichetta", s, size, fondo, testo, inclina, larga)
    if chiave in _LOGHI:
        return _LOGHI[chiave]
    f = font(ANTON, size)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    x0, y0, x1, y1 = d0.textbbox((0, 0), s, font=f)
    tw, th = x1 - x0, y1 - y0
    pad, obl = size // 2, size // 3
    w, h = max(larga, tw + 2 * pad + obl), th + pad
    out = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    forma = [(obl, 0), (w, 0), (w - obl, h), (0, h)]
    d.polygon([(x + 10, y + 12) for x, y in forma], fill=(*NERO, 255))
    d.polygon(forma, fill=(*fondo, 255), outline=(*NERO, 255), width=max(4, size // 12))
    d.text(((w - tw) / 2 - x0, (h - th) / 2 - y0), s, font=f, fill=(*testo, 255))
    if inclina:
        out = out.rotate(inclina, expand=True, resample=Image.Resampling.BICUBIC)
    _LOGHI[chiave] = out
    return out


def raggi(colore: tuple[int, int, int]) -> list[Image.Image]:
    """Linee di velocità che girano piano attorno alla carta: 12 fotogrammi che si ripetono."""
    n, lato = 64, 2400
    out = []
    for k in range(12):
        im = Image.new("RGBA", (lato, lato), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = lato / 2
        for i in range(n):
            a = (i + k / 12) * 2 * math.pi / n
            b = a + math.pi / n * 0.45
            d.polygon([(c, c), (c + lato * math.cos(a), c + lato * math.sin(a)),
                       (c + lato * math.cos(b), c + lato * math.sin(b))],
                      fill=(*colore, 26))  # fmt: skip
        cy = CARTA_Y + CARTA_H / 2
        out.append(im.crop((c - W / 2, c - cy, c + W / 2, c - cy + H)))
    return out


def fondale(img: Image.Image) -> Image.Image:
    """Lo sfondo di ogni personaggio: il suo ritratto enorme, sfocatissimo e scuro, con vignetta."""
    s = max(W / img.width, H / img.height)
    f = img.resize((round(img.width * s), round(img.height * s)))
    f = f.crop(((f.width - W) // 2, (f.height - H) // 2, (f.width - W) // 2 + W,
                (f.height - H) // 2 + H))  # fmt: skip
    f = f.filter(ImageFilter.GaussianBlur(70))
    f = ImageEnhance.Brightness(f).enhance(0.42)
    f = ImageEnhance.Color(f).enhance(1.4)
    vignetta = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vignetta).ellipse([-300, -200, W + 300, H + 200], fill=255)
    vignetta = vignetta.filter(ImageFilter.GaussianBlur(220))
    return Image.composite(f, Image.new("RGB", (W, H), NERO), vignetta)


def ombra_carta(colore: tuple[int, int, int]) -> Image.Image:
    m = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    alone = [CARTA_X - 26, CARTA_Y - 26, CARTA_X + CARTA_W + 26, CARTA_Y + CARTA_H + 26]
    d.rounded_rectangle(alone, radius=RAGGIO + 20, fill=(*colore, 150))
    m = m.filter(ImageFilter.GaussianBlur(40))
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([CARTA_X + 18, CARTA_Y + 24, CARTA_X + CARTA_W + 18,
                         CARTA_Y + CARTA_H + 24], radius=RAGGIO, fill=(0, 0, 0, 200))  # fmt: skip
    return m


def inquadra(img: Image.Image, zoom: float, fuoco: tuple[float, float]) -> Image.Image:
    """Il ritratto nella carta, ingrandito `zoom` volte attorno al punto `fuoco` (0-1)."""
    s = max(CARTA_W / img.width, CARTA_H / img.height) * zoom
    vw, vh = CARTA_W / s, CARTA_H / s  # la finestra nel ritratto originale
    cx, cy = fuoco[0] * img.width, fuoco[1] * img.height
    x = min(max(0, cx - vw / 2), img.width - vw)
    y = min(max(0, cy - vh / 2), img.height - vh)
    return img.resize((CARTA_W, CARTA_H), Image.Resampling.LANCZOS, box=(x, y, x + vw, y + vh))


def sfoca(foto: Image.Image, raggio: float) -> Image.Image:
    return foto.filter(ImageFilter.GaussianBlur(raggio))


def metti_carta(im: Image.Image, foto: Image.Image, scala: float = 1.0) -> None:
    d = ImageDraw.Draw(im)
    if scala != 1.0:
        w, h = round(CARTA_W * scala), round(CARTA_H * scala)
        foto = foto.resize((w, h))
        m = maschera_tonda(w, h, round(RAGGIO * scala))
    else:
        w, h, m = CARTA_W, CARTA_H, MASCHERA
    x, y = round(W / 2 - w / 2), round(CARTA_Y + CARTA_H / 2 - h / 2)
    d.rounded_rectangle([x - 10, y - 10, x + w + 10, y + h + 10], radius=RAGGIO + 10, fill=CREMA)
    im.paste(foto, (x, y), m)


# ---------------------------------------------------------------- le parti del video


class Scena:
    """Quello che non cambia per un personaggio: sfondo, alone, raggi."""

    def __init__(self, img: Image.Image, colore: tuple[int, int, int]) -> None:
        self.img = img
        self.fondo = fondale(img)
        self.ombra = ombra_carta(colore)
        self.raggi = raggi(colore)

    def base(self, k: int) -> Image.Image:
        im = self.fondo.copy()
        im.paste(self.raggi[k % len(self.raggi)], (0, 0), self.raggi[k % len(self.raggi)])
        im.paste(self.ombra, (0, 0), self.ombra)
        return im


def testata(im: Image.Image, sotto: str, n: int, t_video: float) -> None:
    """In alto: «CHI È?» che entra con un rimbalzo, la serie, i tre pallini dei personaggi."""
    scala = 0.55 + 0.45 * facile(t_video / 0.35) if t_video < 0.35 else 1.0
    respiro = 1 + 0.015 * math.sin(t_video * 3)
    incolla(im, logo("CHI È?", ANTON, 210, ORO, 14, 14, inclina=3), W / 2, 300, scala * respiro)
    incolla(im, etichetta(sotto.upper(), 46, ROSSO, BIANCO, inclina=3), W / 2, 452)
    d = ImageDraw.Draw(im)
    # pallini 1-2-3 a sinistra della carta, in verticale
    for i in range(1, PER_VIDEO + 1):
        cx, cy, r = 80, CARTA_Y + 120 + (i - 1) * 120, 40 if i == n else 30
        colore = GIALLO if i == n else ((90, 90, 96) if i > n else ROSSO)
        d.ellipse([cx - r + 4, cy - r + 6, cx + r + 4, cy + r + 6], fill=NERO)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colore, outline=NERO, width=5)
        fn = font(DELA, 40 if i == n else 30)
        s = str(i)
        d.text((cx - larghezza(d, s, fn) / 2, cy - (30 if i == n else 23)), s, font=fn, fill=NERO)


def firma(im: Image.Image) -> None:
    pezzo = logo("inkiri.it", ANTON, 50, FUOCO, 5, 4)
    incolla(im, pezzo, CARTA_X + CARTA_W - pezzo.width / 2 - 24, CARTA_Y + CARTA_H - 50)


def fotogramma_scopri(sc: Scena, sotto: str, n: int, t: float, k: int, tv: float) -> Image.Image:
    i = min(len(TAPPE) - 1, int(t / TAPPA))
    zoom, raggio = TAPPE[i]
    # ogni tappa: un piccolo scatto indietro dell'inquadratura, poi ferma (si ha tempo di guardare)
    dentro = (t - i * TAPPA) / 0.25
    if i > 0 and dentro < 1:
        zp, rp = TAPPE[i - 1]
        zoom = zp + (zoom - zp) * facile(dentro)
        raggio = rp + (raggio - rp) * facile(dentro)
    foto = sfoca(inquadra(sc.img, zoom, (0.5, 0.3)), raggio)
    im = sc.base(k)
    metti_carta(im, foto, 1.0 + (0.03 * (1 - facile(dentro)) if i > 0 and dentro < 1 else 0))
    firma(im)
    testata(im, sotto, n, tv)
    d = ImageDraw.Draw(im)
    # conto alla rovescia: numero grande che rimbalza a ogni secondo
    resto = max(1, math.ceil(SCOPRI - t))
    frazione = t - math.floor(t)
    r = 92 * (1.18 - 0.18 * facile(frazione / 0.2))
    cx, cy = CARTA_X + CARTA_W - 30, CARTA_Y + 80
    urgente = resto <= 3
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ROSSO if urgente else GIALLO,
              outline=NERO, width=8)  # fmt: skip
    numero = logo(str(resto), DELA, 120, NEVE if urgente else FUOCO, 8, 6)
    incolla(im, numero, cx + 2, cy - 4, r / 92)
    # barra del tempo sotto la carta
    bx, by, bw, bh = CARTA_X, CARTA_Y + CARTA_H + 46, CARTA_W, 30
    resta = max(0.0, 1 - t / SCOPRI)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=15, fill=(40, 38, 44), outline=NERO,
                        width=4)  # fmt: skip
    if resta > 0:
        colore = GIALLO if resta > 0.4 else ROSSO
        d.rounded_rectangle([bx + 4, by + 4, bx + 4 + (bw - 8) * resta, by + bh - 4], radius=11,
                            fill=colore)  # fmt: skip
    incolla(im, fumetto(), W / 2, by + 112)
    return im


def fumetto() -> Image.Image:
    """Nuvoletta bianca «Scrivilo nei commenti!» con la punta verso l'alto."""
    chiave = ("fumetto",)
    if chiave in _LOGHI:
        return _LOGHI[chiave]
    f = font(ANTON, 58)
    testo = "SCRIVILO NEI COMMENTI!"
    x0, y0, x1, y1 = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), testo, font=f)
    w, h = x1 - x0 + 90, y1 - y0 + 46
    out = Image.new("RGBA", (w + 14, h + 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    for dx, dy, c in ((10, 12, NERO), (0, 0, BIANCO)):
        d.rounded_rectangle([dx, 28 + dy, w + dx, 28 + h + dy], radius=h // 2, fill=(*c, 255),
                            outline=(*NERO, 255), width=6)  # fmt: skip
        d.polygon([(w / 2 - 30 + dx, 34 + dy), (w / 2 + dx, dy), (w / 2 + 30 + dx, 34 + dy)],
                  fill=(*c, 255))  # fmt: skip
    d.line([(w / 2 - 32, 31), (w / 2, 0), (w / 2 + 32, 31)], fill=(*NERO, 255), width=6)
    d.text((45 - x0, 28 + 23 - y0), testo, font=f, fill=(*NERO, 255))
    _LOGHI[chiave] = out
    return out


SCINTILLE = [(random.Random(i).uniform(0, 2 * math.pi), random.Random(i * 7).uniform(500, 1300),
              random.Random(i * 13).choice([GIALLO, ROSSO, CREMA]),
              random.Random(i * 17).randint(10, 22)) for i in range(48)]  # fmt: skip


def fotogramma_rivela(sc: Scena, sotto: str, n: int, nome: str, anime: str, t: float, k: int,
                      tv: float) -> Image.Image:  # fmt: skip
    foto = inquadra(sc.img, 1.0, (0.5, 0.4))
    im = sc.base(k)
    colpo = 1.10 - 0.10 * facile(t / 0.3)  # la carta «salta» verso chi guarda
    metti_carta(im, foto, colpo)
    if t < 0.15:  # lampo
        lampo = Image.new("RGB", (W, H), (255, 255, 255))
        im = Image.blend(im, lampo, 0.7 * (1 - t / 0.15))
    testata(im, sotto, n, tv)
    d = ImageDraw.Draw(im)
    # scintille che esplodono dalla carta
    if t < 0.9:
        cx, cy = W / 2, CARTA_Y + CARTA_H / 2
        for a, v, c, s in SCINTILLE:
            dist = v * facile(t / 0.9) * 0.6
            x, y = cx + math.cos(a) * dist, cy + math.sin(a) * dist + 300 * t * t
            r = s * (1 - t / 0.9)
            d.rectangle([x - r, y - r, x + r, y + r], fill=c)
    # il nome: scritta d'oro grande che entra con uno scatto, sopra il bordo basso della carta
    entra = facile((t - 0.1) / 0.3)
    if entra > 0:
        size = 150
        while size > 60 and logo(nome.upper(), ANTON, size, ORO, 0, 0, inclina=3).width > W - 60:
            size -= 10
        pezzo = logo(nome.upper(), ANTON, size, ORO, 0, 0, inclina=3)
        incolla(im, pezzo, W / 2, CARTA_Y + CARTA_H - 40, 1.7 - 0.7 * entra)
    if t > 0.45:
        incolla(im, etichetta(anime.upper(), 44, GIALLO, NERO, inclina=3), W / 2,
                CARTA_Y + CARTA_H + 105)  # fmt: skip
    return im


def fotogramma_fine(fondo: Image.Image, mini: list[tuple[Image.Image, str]], t: float,
                    k: int, raggi_: list[Image.Image]) -> Image.Image:  # fmt: skip
    im = fondo.copy()
    rg = raggi_[k % len(raggi_)]
    im.paste(rg, (0, 0), rg)
    entra = facile(t / 0.35)
    incolla(im, logo("QUANTI NE HAI", ANTON, 140, NEVE, 12, 12, inclina=3), W / 2, 300,
            0.6 + 0.4 * entra)  # fmt: skip
    incolla(im, logo("INDOVINATI?", ANTON, 175, ORO, 14, 14, inclina=3), W / 2, 470,
            0.6 + 0.4 * entra)  # fmt: skip
    # le tre carte del riepilogo, che entrano una dopo l'altra
    mw, mh, gap = 290, 400, 30
    x0 = (W - 3 * mw - 2 * gap) / 2
    for i, (foto, nome) in enumerate(mini):
        e = facile((t - 0.2 - i * 0.12) / 0.35)
        if e <= 0:
            continue
        x = round(x0 + i * (mw + gap))
        y = round(640 + 120 * (1 - e))
        m = maschera_tonda(mw, mh, 24)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([x + 3, y + 10, x + mw + 13, y + mh + 17], radius=30, fill=NERO)
        d.rounded_rectangle([x - 7, y - 7, x + mw + 7, y + mh + 7], radius=30, fill=CREMA)
        im.paste(foto, (x, y), m)
        size = 46
        while size > 24 and logo(nome.upper(), ANTON, size, NEVE).width > mw + 20:
            size -= 2
        incolla(im, logo(nome.upper(), ANTON, size, NEVE), x + mw / 2, y + mh + 4)
    pulsa = 1 + 0.05 * math.sin(t * 7)
    incolla(im, pulsante(), W / 2, 1260, pulsa)
    incolla(im, logo("INKIRI.IT", ANTON, 120, FUOCO, 10, 10, inclina=3), W / 2, 1450)
    incolla(im, etichetta("LINK NELLA BIO", 40, BIANCO, NERO, inclina=3), W / 2, 1570)
    return im


def pulsante() -> Image.Image:
    chiave = ("pulsante",)
    if chiave in _LOGHI:
        return _LOGHI[chiave]
    testo = logo("GIOCA GRATIS", ANTON, 104, NEVE, 8, 6)
    w, h = testo.width + 140, testo.height + 60
    out = Image.new("RGBA", (w + 16, h + 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([12, 16, w + 12, h + 16], radius=h // 2, fill=(*NERO, 255))
    d.rounded_rectangle([0, 0, w, h], radius=h // 2, fill=(*ROSSO, 255), outline=(*NERO, 255),
                        width=8)  # fmt: skip
    d.rounded_rectangle([24, 12, w - 24, h // 2 - 4], radius=h // 4, fill=(255, 120, 100, 255))
    out.paste(testo, (70, 30), testo)
    _LOGHI[chiave] = out
    return out


# ---------------------------------------------------------------- suoni


def suoni(eventi: list[tuple[float, str]], durata: float, out: Path) -> None:
    """Tic del conto alla rovescia (più acuto negli ultimi 3 secondi) e campanello."""
    voci = {
        "tic": ("sine=frequency=1100:duration=0.05", 0.30, 0.02),
        "tac": ("sine=frequency=1600:duration=0.06", 0.40, 0.03),
        "ding": ("sine=frequency=1320:duration=0.9", 0.40, 0.10),
        "ding2": ("sine=frequency=880:duration=0.9", 0.35, 0.10),
    }
    ingressi: list[str] = []
    rami: list[str] = []
    for i, (t, tipo) in enumerate(eventi):
        sorgente, vol, st = voci[tipo]
        ms = int(t * 1000)
        ingressi += ["-f", "lavfi", "-i", sorgente]
        rami.append(f"[{i}]volume={vol},afade=t=out:st={st}:d=0.5,adelay={ms}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(eventi)))
    coda = f"amix=inputs={len(eventi)}:normalize=0,apad,atrim=0:{durata}[out]"
    filtro = ";".join(rami) + f";{mix}{coda}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ingressi, "-filter_complex", filtro,
                    "-map", "[out]", "-ar", "44100", "-ac", "2", str(out)], check=True)  # fmt: skip


# ---------------------------------------------------------------- video


def crea_video(scelti: list[dict[str, Any]], sotto: str, out: Path) -> None:
    durata = PER_VIDEO * (SCOPRI + RIVELA) + FINE
    eventi: list[tuple[float, str]] = []
    colori = [ROSSO, GIALLO, (90, 170, 255)]
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "v.mp4"
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
             "-crf", "17", "-pix_fmt", "yuv420p", str(video)],
            stdin=subprocess.PIPE,
        )  # fmt: skip
        assert enc.stdin is not None
        k = 0
        mini: list[tuple[Image.Image, str]] = []
        for n, p in enumerate(scelti, 1):
            t0 = k / FPS
            img = ritratto(p["img"])
            sc = Scena(img, colori[(n - 1) % len(colori)])
            nome = nome_it(p["nome"])
            for j in range(int(SCOPRI * FPS)):
                enc.stdin.write(fotogramma_scopri(sc, sotto, n, j / FPS, k, k / FPS).tobytes())
                k += 1
            for s in range(int(SCOPRI)):
                eventi.append((t0 + s, "tac" if SCOPRI - s <= 3 else "tic"))
            eventi += [(t0 + SCOPRI, "ding"), (t0 + SCOPRI + 0.12, "ding2")]
            for j in range(int(RIVELA * FPS)):
                fr = fotogramma_rivela(sc, sotto, n, nome, p["anime"], j / FPS, k, k / FPS)
                enc.stdin.write(fr.tobytes())
                k += 1
            mini.append((inquadra(img, 1.0, (0.5, 0.4)).resize((290, 400)), nome))
            ultima = sc
        fondo = ultima.fondo
        for j in range(int(FINE * FPS)):
            enc.stdin.write(fotogramma_fine(fondo, mini, j / FPS, k, ultima.raggi).tobytes())
            k += 1
        eventi.append(((k - FINE * FPS) / FPS, "ding"))
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError("ffmpeg (video) non è riuscito")
        audio = Path(tmp) / "a.wav"
        suoni(eventi, durata, audio)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(audio),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                        "-movflags", "+faststart", str(out)], check=True)  # fmt: skip


# ---------------------------------------------------------------- scelta e testi


def carica_usati() -> set[int]:
    f = USCITA / "usati.json"
    return set(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else set()


def salva_usati(usati: set[int]) -> None:
    (USCITA / "usati.json").write_text(json.dumps(sorted(usati)), encoding="utf-8")


def scegli(pool: list[dict[str, Any]], usati: set[int], rng: random.Random) -> list[dict[str, Any]]:
    """I più amati non ancora usati (fra i primi 8, un po' a caso); se finiscono si ricomincia."""
    liberi = [p for p in sorted(pool, key=lambda p: -p["fav"]) if p["id"] not in usati]
    if len(liberi) < PER_VIDEO:
        liberi = sorted(pool, key=lambda p: -p["fav"])
    return rng.sample(liberi[:8], PER_VIDEO)


def hashtag(serie: str | None) -> str:
    base = "#anime #quizanime #animeitalia #indovinailpersonaggio #otaku"
    if serie:
        base = f"#{re.sub(r'[^a-z0-9]', '', serie.lower())} " + base
    return base


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser()
    ap.add_argument("--serie", nargs="*", default=None, help="slug delle serie, o «famosi»")
    ap.add_argument("--settimana", action="store_true", help="7 video: misto + 6 serie")
    ap.add_argument("--seme", type=int, default=None)
    a = ap.parse_args()

    elenco = json.loads((RADICE / "frontend/lib/quiz-anime.json").read_text("utf-8"))
    serie = {q["slug"]: q for q in elenco}
    rng = random.Random(a.seme)
    if a.settimana:
        preferite = [
            "one-piece", "naruto", "demon-slayer", "jujutsu-kaisen", "dragon-ball",
            "attack-on-titan", "my-hero-academia", "hunter-x-hunter", "bleach", "chainsaw-man",
        ]  # fmt: skip
        piano: list[str | None] = [None, *rng.sample(preferite, 6)]
    else:
        piano = [None if x == "famosi" else x for x in a.serie] if a.serie else [None]

    cartella = USCITA / dt.date.today().isoformat()
    cartella.mkdir(parents=True, exist_ok=True)
    usati = carica_usati()
    testi: list[str] = []
    for i, slug in enumerate(piano, 1):
        if slug is None:
            pool = personaggi()[:60]
            nome_serie, sotto = None, "3 personaggi famosissimi"
        else:
            q = serie[slug]
            pool = personaggi_della_serie(q["serie"])
            nome_serie = q["nome"]
            sotto = f"3 personaggi di {nome_serie}"
        scelti = scegli(pool, usati, rng)
        usati |= {p["id"] for p in scelti}
        nome_file = f"{i:02d}-{slug or 'famosi'}.mp4"
        risposte = ", ".join(nome_it(p["nome"]) for p in scelti)
        print(f"{nome_file}: {risposte}", flush=True)
        crea_video(scelti, sotto, cartella / nome_file)
        chi = f"di {nome_serie}" if nome_serie else "anime"
        testi.append(
            f"=== {nome_file} ===\nRiconosci questi 3 personaggi {chi}? Scrivi nei commenti "
            f"quanti ne hai indovinati 👇 Il quiz completo è gratis su inkiri.it (link nella bio)"
            f"\n{hashtag(nome_serie)}\n(Risposte: {risposte})\n"
        )
    salva_usati(usati)
    (cartella / "testi.txt").write_text("\n".join(testi), encoding="utf-8")
    print(f"\nFatto: {cartella}")


if __name__ == "__main__":
    main()
