"""Fabbrica di video brevi per i social (TikTok, Reels, Shorts): «Chi è?» in verticale.

Ogni video: 3 personaggi. Per ognuno un dettaglio del volto sfocato che si scopre a tappe in
7 secondi, con il conto alla rovescia e la barra del tempo, poi il nome con un colpo di scena;
in fondo il riepilogo e «Gioca gratis su inkiri.it». MP4 1080x1920, 30 fps, suoni sintetizzati
(niente musica con diritti: la musica si aggiunge nell'app).

Tre formati, come i giochi del sito: «chi» (Chi è?, personaggi), «scorcio» (Che anime è?, un
dettaglio della copertina) e «indizi» (Indovina l'anime, 4 indizi come Animedle).

Uso, dalla cartella backend:
    uv run --with pillow --with fonttools --with brotli python ../scripts/fabbrica_video.py
    ... --settimana                       # 7 video, i tre formati alternati
    ... --serie famosi one-piece naruto   # «chi» su queste serie (slug di quiz-anime.json)
    ... --formato scorcio --quanti 2      # 2 video «Che anime è?»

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
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.quiz.dati import personaggi, personaggi_della_serie, pool_anime  # noqa: E402

USCITA = RADICE / "video_social"
CACHE = USCITA / ".cache"
FONT = RADICE / "frontend" / "app" / "fonts"

W, H, FPS = 1080, 1920, 30
# le tappe dello scorcio: (ingrandimento, raggio della sfocatura); ognuna dura TAPPA secondi
TAPPE = [(3.4, 30.0), (2.8, 21.0), (2.2, 14.0), (1.7, 8.5), (1.3, 4.5)]
TAPPA = 1.4
SCOPRI = TAPPA * len(TAPPE)  # 7 secondi per indovinare
SCOPRI_INDIZI = 10.0  # 4 indizi: 2,5 secondi l'uno
INTRO = 2.6  # la sfida all'inizio
SCADUTO = 1.3  # «tempo scaduto!» dopo ogni personaggio (la risposta NON si mostra)
FINE = 5.0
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
    f = CACHE / re.sub(
        r"[^A-Za-z0-9._-]", "_", url.rsplit("/", 2)[-2] + "_" + url.rsplit("/", 1)[-1]
    )
    if not f.exists():
        # le copertine grandi non esistono per tutti gli anime: si ripiega su quelle più piccole
        tentativi = [url] + [url.replace("/extraLarge/", m) for m in ("/large/", "/medium/")]
        for i, u in enumerate(dict.fromkeys(tentativi)):
            req = urllib.request.Request(u, headers={"User-Agent": "inkiri-video/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    f.write_bytes(r.read())
                break
            except urllib.error.HTTPError:
                if i == len(dict.fromkeys(tentativi)) - 1:
                    raise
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
    x = max(0.0, min(cx - vw / 2, img.width - vw))
    y = max(0.0, min(cy - vh / 2, img.height - vh))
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


def testata(im: Image.Image, titolo: str, sotto: str, n: int, t_video: float) -> None:
    """In alto: il titolo che entra con un rimbalzo, la targhetta, i tre pallini."""
    scala = 0.55 + 0.45 * facile(t_video / 0.35) if t_video < 0.35 else 1.0
    respiro = 1 + 0.015 * math.sin(t_video * 3)
    pezzo = logo(titolo, ANTON, 210, ORO, 14, 14, inclina=3)
    scala *= min(1.0, (W - 90) / pezzo.width)
    incolla(im, pezzo, W / 2, 300, scala * respiro)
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


def fotogramma_scopri(sc: Scena, titolo: str, sotto: str, n: int, t: float, k: int, tv: float,
                      fuoco: tuple[float, float]) -> Image.Image:  # fmt: skip
    i = min(len(TAPPE) - 1, int(t / TAPPA))
    zoom, raggio = TAPPE[i]
    # ogni tappa: un piccolo scatto indietro dell'inquadratura, poi ferma (si ha tempo di guardare)
    dentro = (t - i * TAPPA) / 0.25
    if i > 0 and dentro < 1:
        zp, rp = TAPPE[i - 1]
        zoom = zp + (zoom - zp) * facile(dentro)
        raggio = rp + (raggio - rp) * facile(dentro)
    foto = sfoca(inquadra(sc.img, zoom, fuoco), raggio)
    im = sc.base(k)
    metti_carta(im, foto, 1.0 + (0.03 * (1 - facile(dentro)) if i > 0 and dentro < 1 else 0))
    firma(im)
    testata(im, titolo, sotto, n, tv)
    tempo(im, t)
    return im


def tempo(im: Image.Image, t: float, durata: float = SCOPRI) -> None:
    """Conto alla rovescia sull'angolo della carta, barra del tempo e nuvoletta dei commenti."""
    d = ImageDraw.Draw(im)
    # conto alla rovescia: numero grande che rimbalza a ogni secondo
    resto = max(1, math.ceil(durata - t))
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
    resta = max(0.0, 1 - t / durata)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=15, fill=(40, 38, 44), outline=NERO,
                        width=4)  # fmt: skip
    if resta > 0:
        colore = GIALLO if resta > 0.4 else ROSSO
        d.rounded_rectangle([bx + 4, by + 4, bx + 4 + (bw - 8) * resta, by + bh - 4], radius=11,
                            fill=colore)  # fmt: skip
    incolla(im, fumetto(), W / 2, by + 112)


def fotogramma_indizi(sc: Scena, titolo: str, sotto: str, n: int, t: float, k: int, tv: float,
                      indizi: list[tuple[str, str]]) -> Image.Image:  # fmt: skip
    """Al posto della foto, una lavagna con gli indizi che compaiono uno alla volta."""
    im = sc.base(k)
    d = ImageDraw.Draw(im)
    x, y = CARTA_X, CARTA_Y
    d.rounded_rectangle([x - 10, y - 10, x + CARTA_W + 10, y + CARTA_H + 10], radius=RAGGIO + 10,
                        fill=CREMA)  # fmt: skip
    d.rounded_rectangle([x, y, x + CARTA_W, y + CARTA_H], radius=RAGGIO, fill=(26, 24, 32))
    incolla(im, punto_domanda(), W / 2, y + CARTA_H / 2 + 20)
    passo = SCOPRI_INDIZI / len(indizi)
    for i, (etich, valore) in enumerate(indizi):
        e = facile((t - i * passo) / 0.3)
        if e <= 0:
            continue
        cy = y + 140 + i * 205
        incolla(im, etichetta(f"INDIZIO {i + 1} · {etich}", 34, GIALLO, NERO, inclina=2),
                W / 2, cy - 40, 0.6 + 0.4 * e)  # fmt: skip
        size = 76
        while size > 34 and logo(valore.upper(), ANTON, size, NEVE).width > CARTA_W - 50:
            size -= 4
        incolla(im, logo(valore.upper(), ANTON, size, NEVE), W / 2, cy + 45, 0.5 + 0.5 * e)
    testata(im, titolo, sotto, n, tv)
    tempo(im, t, SCOPRI_INDIZI)
    return im


def punto_domanda() -> Image.Image:
    chiave = ("domanda",)
    if chiave not in _LOGHI:
        q = logo("?", ANTON, 700, ((60, 56, 70), (40, 38, 48)), 1, 1)
        _LOGHI[chiave] = q
    return _LOGHI[chiave]


def fumetto(testo: str = "SCRIVILO NEI COMMENTI!") -> Image.Image:
    """Nuvoletta bianca con la punta verso l'alto."""
    chiave = ("fumetto", testo)
    if chiave in _LOGHI:
        return _LOGHI[chiave]
    f = font(ANTON, 58)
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


def fotogramma_intro(sc: Scena, sotto: str, secondi: int, t: float, k: int) -> Image.Image:
    """La sfida all'inizio del video: si capisce subito cosa fare e che bisogna commentare."""
    im = sc.fondo.copy()
    rg = sc.raggi[k % len(sc.raggi)]
    im.paste(rg, (0, 0), rg)
    e = facile(t / 0.35)
    incolla(im, logo("SFIDA!", ANTON, 280, FUOCO, 16, 16, inclina=4), W / 2, 420,
            (0.5 + 0.5 * e) * (1 + 0.02 * math.sin(t * 5)))  # fmt: skip
    if t > 0.25:
        e2 = facile((t - 0.25) / 0.3)
        incolla(im, etichetta(sotto.upper(), 56, ROSSO, BIANCO, inclina=3), W / 2, 640,
                0.6 + 0.4 * e2)  # fmt: skip
    if t > 0.55:
        e3 = facile((t - 0.55) / 0.3)
        incolla(im, logo("SOLO I VERI FAN", ANTON, 118, NEVE, 10, 10, inclina=3), W / 2, 830,
                0.6 + 0.4 * e3)  # fmt: skip
        incolla(im, logo("LI INDOVINANO TUTTI", ANTON, 118, ORO, 10, 10, inclina=3), W / 2, 970,
                0.6 + 0.4 * e3)  # fmt: skip
    if t > 0.9:
        e4 = facile((t - 0.9) / 0.3)
        incolla(im, etichetta(f"{secondi} SECONDI A TESTA", 50, GIALLO, NERO, inclina=3),
                W / 2, 1140, 0.6 + 0.4 * e4)  # fmt: skip
        incolla(im, fumetto("SCRIVI LE RISPOSTE NEI COMMENTI!"), W / 2, 1290, 0.6 + 0.4 * e4)
    return im


def timbro() -> Image.Image:
    chiave = ("timbro",)
    if chiave not in _LOGHI:
        _LOGHI[chiave] = logo("TEMPO SCADUTO!", ANTON, 120, NEVE, 10, 10,
                              col_rilievo=ROSSO_SCURO, inclina=-8)  # fmt: skip
    return _LOGHI[chiave]


def fotogramma_scaduto(ultimo: Image.Image, n: int, t: float) -> Image.Image:
    """Dopo il tempo: l'ultimo fotogramma scurito e il timbro, senza dire la risposta."""
    im = ImageEnhance.Brightness(ultimo).enhance(0.55)
    e = facile(t / 0.2)
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, CARTA_Y + CARTA_H / 2 - 130, W, CARTA_Y + CARTA_H / 2 + 130],
                fill=(*ROSSO, round(200 * e)))  # fmt: skip
    incolla(im, timbro(), W / 2, CARTA_Y + CARTA_H / 2 - 20, 1.8 - 0.8 * e)
    if t > 0.25:
        incolla(im, etichetta(f"SCRIVI IL N°{n} NEI COMMENTI", 46, GIALLO, NERO, inclina=-3),
                W / 2, CARTA_Y + CARTA_H / 2 + 95)  # fmt: skip
    return im


def fotogramma_fine(fondo: Image.Image, mini: list[Image.Image], t: float, k: int,
                    raggi_: list[Image.Image]) -> Image.Image:  # fmt: skip
    im = fondo.copy()
    rg = raggi_[k % len(raggi_)]
    im.paste(rg, (0, 0), rg)
    entra = facile(t / 0.35)
    incolla(im, logo("QUANTI NE HAI", ANTON, 140, NEVE, 12, 12, inclina=3), W / 2, 290,
            0.6 + 0.4 * entra)  # fmt: skip
    incolla(im, logo("INDOVINATI?", ANTON, 175, ORO, 14, 14, inclina=3), W / 2, 455,
            0.6 + 0.4 * entra)  # fmt: skip
    # le tre carte ancora coperte, con il loro numero
    mw, mh, gap = 290, 400, 30
    x0 = (W - 3 * mw - 2 * gap) / 2
    for i, foto in enumerate(mini):
        e = facile((t - 0.2 - i * 0.12) / 0.35)
        if e <= 0:
            continue
        x = round(x0 + i * (mw + gap))
        y = round(610 + 120 * (1 - e))
        m = maschera_tonda(mw, mh, 24)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([x + 3, y + 10, x + mw + 13, y + mh + 17], radius=30, fill=NERO)
        d.rounded_rectangle([x - 7, y - 7, x + mw + 7, y + mh + 7], radius=30, fill=CREMA)
        im.paste(foto, (x, y), m)
        cx, cy, r = x + mw / 2, y + mh / 2, 62
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GIALLO, outline=NERO, width=7)
        incolla(im, logo(str(i + 1), DELA, 86, FUOCO, 6, 5), cx, cy - 4)
    if t > 0.7:
        incolla(im, fumetto("SCRIVI LE TUE 3 RISPOSTE!"), W / 2, 1110)
        incolla(im, etichetta("SOLUZIONI NEL COMMENTO FISSATO", 38, BIANCO, NERO, inclina=3),
                W / 2, 1222)  # fmt: skip
    if t > 1.2:
        pulsa = 1 + 0.05 * math.sin(t * 7)
        incolla(im, pulsante(), W / 2, 1350, pulsa)
        incolla(im, logo("INKIRI.IT", ANTON, 110, FUOCO, 10, 10, inclina=3), W / 2, 1505)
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
        "buzz": ("sine=frequency=180:duration=0.45", 0.55, 0.30),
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


def crea_video(voci: list[dict[str, Any]], titolo: str, sotto: str, out: Path) -> None:
    """`voci`: {img, nome, fuoco, indizi?}. Con gli indizi niente foto sfocata.

    Il video non dice mai le risposte: sfida all'inizio, «tempo scaduto» dopo ognuno, invito a
    scriverle nei commenti alla fine (le soluzioni vanno nel commento fissato)."""
    gioco = SCOPRI_INDIZI if voci[0].get("indizi") else SCOPRI
    durata = INTRO + PER_VIDEO * (gioco + SCADUTO) + FINE
    eventi: list[tuple[float, str]] = [(0.0, "ding")]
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
        scene = [Scena(ritratto(v["img"]), colori[i % len(colori)]) for i, v in enumerate(voci)]
        k = 0
        for j in range(int(INTRO * FPS)):
            enc.stdin.write(fotogramma_intro(scene[0], sotto, int(gioco), j / FPS, k).tobytes())
            k += 1
        mini: list[Image.Image] = []
        for n, (v, sc) in enumerate(zip(voci, scene, strict=True), 1):
            t0 = k / FPS
            fr = sc.fondo
            for j in range(int(gioco * FPS)):
                if v.get("indizi"):
                    fr = fotogramma_indizi(sc, titolo, sotto, n, j / FPS, k, k / FPS, v["indizi"])
                else:
                    fr = fotogramma_scopri(sc, titolo, sotto, n, j / FPS, k, k / FPS, v["fuoco"])
                enc.stdin.write(fr.tobytes())
                k += 1
            for s in range(int(gioco)):
                eventi.append((t0 + s, "tac" if gioco - s <= 3 else "tic"))
            eventi.append((t0 + gioco, "buzz"))
            for j in range(int(SCADUTO * FPS)):
                enc.stdin.write(fotogramma_scaduto(fr, n, j / FPS).tobytes())
                k += 1
            if v.get("indizi"):
                coperta = Image.new("RGB", (290, 400), (26, 24, 32))
            else:  # la carta ancora sfocata, a metà dello scorcio
                zoom, raggio = TAPPE[2]
                coperta = sfoca(inquadra(sc.img, zoom, v["fuoco"]), raggio).resize((290, 400))
            mini.append(coperta)
        for j in range(int(FINE * FPS)):
            ultima = scene[-1]
            enc.stdin.write(fotogramma_fine(ultima.fondo, mini, j / FPS, k, ultima.raggi).tobytes())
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


def carica_usati() -> set[str]:
    f = USCITA / "usati.json"
    if not f.exists():
        return set()
    # «p123» personaggio, «a123» anime (le prime versioni salvavano solo numeri di personaggi)
    return {x if isinstance(x, str) else f"p{x}" for x in json.loads(f.read_text("utf-8"))}


def salva_usati(usati: set[str]) -> None:
    (USCITA / "usati.json").write_text(json.dumps(sorted(usati)), encoding="utf-8")


def pesca(pool: list[dict[str, Any]], chiave: str, usati: set[str], rng: random.Random,
          primi: int = 8) -> list[dict[str, Any]]:  # fmt: skip
    """I primi `primi` del pool (già in ordine di popolarità) non ancora usati, un po' a caso."""
    liberi = [x for x in pool if f"{chiave}{x['id']}" not in usati]
    if len(liberi) < PER_VIDEO:
        liberi = pool
    scelti = rng.sample(liberi[:primi], PER_VIDEO)
    usati |= {f"{chiave}{x['id']}" for x in scelti}
    return scelti


GENERI = {
    "Action": "Azione", "Adventure": "Avventura", "Comedy": "Commedia", "Drama": "Dramma",
    "Fantasy": "Fantasy", "Horror": "Horror", "Mecha": "Mecha", "Music": "Musica",
    "Mystery": "Mistero", "Psychological": "Psicologico", "Romance": "Romantico",
    "Sci-Fi": "Fantascienza", "Slice of Life": "Vita quotidiana", "Sports": "Sport",
    "Supernatural": "Sovrannaturale", "Thriller": "Thriller", "Ecchi": "Ecchi",
    "Mahou Shoujo": "Maho shojo",
}  # fmt: skip


def anime_famosi(nomi_it: dict[int, str]) -> list[dict[str, Any]]:
    """Un anime per serie (la prima stagione), in ordine di popolarità, con il nome italiano."""
    visti: set[int] = set()
    out = []
    for a in pool_anime():
        if a["serie"] in visti:
            continue
        visti.add(a["serie"])
        nome = nomi_it.get(a["serie"]) or re.sub(
            r"\s*\(\d{4}\)$", "", a["titolo_en"] or a["titolo"]
        )
        out.append({**a, "nome_it": nome})
    return out


def copertina(a: dict[str, Any]) -> str:
    return str(a["cover"]).replace("/cover/medium/", "/cover/extraLarge/")


def voce_anime(a: dict[str, Any], rng: random.Random, con_indizi: bool) -> dict[str, Any]:
    studio = (a.get("studio") or ["?"])[0]
    voce: dict[str, Any] = {
        "img": copertina(a),
        "nome": a["nome_it"],
        "sotto": f"{a['anno']} · {studio}",
        # un punto a caso nella metà alta-centrale: il titolo stampato sulla copertina di solito
        # sta ai bordi, e il dettaglio non deve mostrarlo
        "fuoco": (rng.uniform(0.35, 0.65), rng.uniform(0.3, 0.55)),
    }
    if con_indizi:
        generi = ", ".join(GENERI.get(g, g) for g in a["generi"][:2])
        protagonisti = sorted(
            (p for p in personaggi() if p["anime_id"] == a["id"] and p["ruolo"] == "MAIN"),
            key=lambda p: -p["fav"],
        )
        ultimo = (
            ("PROTAGONISTA", nome_it(protagonisti[0]["nome"]))
            if protagonisti
            else ("EPISODI", str(a["episodi"]))
        )
        voce["indizi"] = [("GENERI", generi), ("ANNO", str(a["anno"])), ("STUDIO", studio), ultimo]
    return voce


def hashtag(serie: str | None, formato: str) -> str:
    extra = {"chi": "#indovinailpersonaggio", "scorcio": "#indovinalanime", "indizi": "#animedle"}
    base = f"#anime #quizanime #animeitalia {extra[formato]} #otaku"
    if serie:
        base = f"#{re.sub(r'[^a-z0-9]', '', serie.lower())} " + base
    return base


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser()
    ap.add_argument("--formato", choices=["chi", "scorcio", "indizi"], default="chi")
    ap.add_argument("--serie", nargs="*", default=None, help="per «chi»: slug o «famosi»")
    ap.add_argument("--quanti", type=int, default=1, help="per «scorcio» e «indizi»")
    ap.add_argument("--settimana", action="store_true", help="7 video, i tre formati alternati")
    ap.add_argument("--seme", type=int, default=None)
    a = ap.parse_args()

    elenco = json.loads((RADICE / "frontend/lib/quiz-anime.json").read_text("utf-8"))
    serie = {q["slug"]: q for q in elenco}
    nomi_it = {q["serie"]: q["nome"] for q in elenco}
    rng = random.Random(a.seme)
    piano: list[tuple[str, str | None]]
    if a.settimana:
        preferite = [
            "one-piece", "naruto", "demon-slayer", "jujutsu-kaisen", "dragon-ball",
            "attack-on-titan", "my-hero-academia", "hunter-x-hunter", "bleach", "chainsaw-man",
        ]  # fmt: skip
        s1, s2 = rng.sample(preferite, 2)
        piano = [("chi", None), ("scorcio", None), ("chi", s1), ("indizi", None),
                 ("chi", s2), ("scorcio", None), ("indizi", None)]  # fmt: skip
    elif a.formato == "chi":
        piano = [("chi", None if x == "famosi" else x) for x in (a.serie or ["famosi"])]
    else:
        piano = [(a.formato, None)] * a.quanti

    cartella = USCITA / dt.date.today().isoformat()
    cartella.mkdir(parents=True, exist_ok=True)
    usati = carica_usati()
    famosi = anime_famosi(nomi_it)
    testi: list[str] = []
    for i, (formato, slug) in enumerate(piano, 1):
        nome_serie = None
        if formato == "chi":
            if slug is None:
                pool, sotto = personaggi()[:60], "3 personaggi famosissimi"
            else:
                nome_serie = serie[slug]["nome"]
                pool = sorted(personaggi_della_serie(serie[slug]["serie"]), key=lambda p: -p["fav"])
                sotto = f"3 personaggi di {nome_serie}"
            voci = [
                {"img": p["img"], "nome": nome_it(p["nome"]), "sotto": p["anime"],
                 "fuoco": (0.5, 0.3)}
                for p in pesca(pool, "p", usati, rng)
            ]  # fmt: skip
            titolo = "CHI È?"
            domanda = (
                f"Riconosci questi 3 personaggi {f'di {nome_serie}' if nome_serie else 'anime'}?"
            )
        elif formato == "scorcio":
            voci = [voce_anime(x, rng, False) for x in pesca(famosi, "a", usati, rng, 30)]
            titolo, sotto = "CHE ANIME È?", "3 anime da un dettaglio"
            domanda = "Riconosci questi 3 anime da un dettaglio della copertina?"
        else:
            voci = [voce_anime(x, rng, True) for x in pesca(famosi, "a", usati, rng, 30)]
            titolo, sotto = "INDOVINA L'ANIME", "4 indizi · 10 secondi"
            domanda = "Bastano 4 indizi per indovinare questi 3 anime?"
        nome_file = f"{i:02d}-{formato}-{slug or ('famosi' if formato == 'chi' else 'misto')}.mp4"
        risposte = ", ".join(v["nome"] for v in voci)
        print(f"{nome_file}: {risposte}", flush=True)
        crea_video(voci, titolo, sotto, cartella / nome_file)
        soluzioni = "  ".join(f"{i}) {v['nome']}" for i, v in enumerate(voci, 1))
        testi.append(
            f"=== {nome_file} ===\nDIDASCALIA:\n{domanda} Scrivi le tue risposte nei commenti "
            f"(1, 2, 3) 👇 Soluzioni nel commento fissato. Il quiz completo è gratis su inkiri.it "
            f"(link nella bio)\n{hashtag(nome_serie, formato)}\n"
            f"COMMENTO DA FISSARE (dopo 3-4 ore): Soluzioni: {soluzioni}. Quante ne avevi "
            f"indovinate? Altri quiz gratis su inkiri.it\n"
        )
    salva_usati(usati)
    (cartella / "testi.txt").write_text("\n".join(testi), encoding="utf-8")
    print(f"\nFatto: {cartella}")


if __name__ == "__main__":
    main()
