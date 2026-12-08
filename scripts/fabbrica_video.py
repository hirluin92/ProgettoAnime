"""Fabbrica di video brevi per i social (TikTok, Reels, Shorts): «Chi è?» in verticale.

Ogni video: 3 personaggi, per ognuno un dettaglio del volto sfocato che si scopre in 4 secondi
con il conto alla rovescia, poi il nome; in fondo «Gioca gratis su inkiri.it». MP4 1080x1920,
30 fps, con suoni sintetizzati (tic e campanello, niente musica con diritti: la musica si
aggiunge nell'app).

Uso, dalla cartella backend:
    uv run --with pillow --with fonttools --with brotli python ../scripts/fabbrica_video.py
    ... --serie famosi one-piece naruto   # queste serie (slug di frontend/lib/quiz-anime.json)
    ... --settimana                       # 7 video: un misto «famosi» e 6 serie

I video e i testi da incollare finiscono in video_social/<data>/ (fuori da git). I ritratti
vengono scaricati da AniList solo per comporre il video, in una cache fuori da git: non sono
serviti dal sito.
video_social/usati.json ricorda i personaggi già usati, per non ripeterli.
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

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.quiz.dati import personaggi, personaggi_della_serie  # noqa: E402

USCITA = RADICE / "video_social"
CACHE = USCITA / ".cache"
FONT = RADICE / "frontend" / "app" / "fonts"

W, H, FPS = 1080, 1920, 30
SCOPRI = 4.0  # secondi in cui il ritratto si scopre
RIVELA = 2.2  # secondi con il nome
FINE = 3.0  # cartello finale
PER_VIDEO = 3

ROSSO = (233, 69, 49)
CREMA = (245, 236, 220)
NERO = (14, 13, 16)
GRIGIO = (150, 146, 140)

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


def font(nome: str, size: int) -> ImageFont.FreeTypeFont:
    ttf = CACHE / (nome + ".ttf")
    if not ttf.exists():
        from fontTools.ttLib import TTFont

        f = TTFont(str(FONT / (nome + ".woff2")))
        f.flavor = None
        CACHE.mkdir(parents=True, exist_ok=True)
        f.save(str(ttf))
    return ImageFont.truetype(str(ttf), size)


def ritratto(url: str) -> Image.Image:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / re.sub(r"[^A-Za-z0-9._-]", "_", url.rsplit("/", 1)[-1])
    if not f.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "inkiri-video/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            f.write_bytes(r.read())
    return Image.open(io.BytesIO(f.read_bytes())).convert("RGB")


# ---------------------------------------------------------------- grafica

BOX_W, BOX_H = 640, 960
BOX_X, BOX_Y = (W - BOX_W) // 2, 520


def testo_centrato(d: ImageDraw.ImageDraw, y: int, s: str, f: Any, fill: Any) -> None:
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill)


def adatta(d: ImageDraw.ImageDraw, s: str, nome: str, size: int, larghezza: int) -> Any:
    while size > 30 and d.textlength(s, font=font(nome, size)) > larghezza:
        size -= 4
    return font(nome, size)


def sfondo(titolo: str, sotto: str) -> Image.Image:
    im = Image.new("RGB", (W, H), NERO)
    d = ImageDraw.Draw(im)
    # raggi diagonali leggeri, come lo sfondo del sito
    for i in range(-H, W, 46):
        d.line([(i, H), (i + H, 0)], fill=(24, 22, 26), width=14)
    # testata: fascia crema inclinata con il titolo
    d.polygon([(90, 200), (W - 70, 190), (W - 100, 370), (60, 380)], fill=CREMA)
    d.polygon([(60, 380), (W - 100, 370), (W - 104, 392), (56, 402)], fill=ROSSO)
    f = adatta(d, titolo, "anton-400-latin", 150, W - 260)
    testo_centrato(d, 204, titolo, f, NERO)
    testo_centrato(d, 424, sotto, adatta(d, sotto, "zen-kaku-gothic-new-900-latin", 46, W - 120),
                   CREMA)  # fmt: skip
    return im


def ritaglio(img: Image.Image, zoom: float, fuoco: tuple[float, float]) -> Image.Image:
    """Il ritratto adattato al riquadro, ingrandito `zoom` volte attorno al punto `fuoco`."""
    scala = max(BOX_W / img.width, BOX_H / img.height) * zoom
    big = img.resize((max(1, round(img.width * scala)), max(1, round(img.height * scala))),
                     Image.Resampling.LANCZOS)  # fmt: skip
    cx, cy = fuoco[0] * big.width, fuoco[1] * big.height
    x = min(max(0, cx - BOX_W / 2), big.width - BOX_W)
    y = min(max(0, cy - BOX_H / 2), big.height - BOX_H)
    return big.crop((round(x), round(y), round(x) + BOX_W, round(y) + BOX_H))


def cornice(im: Image.Image, foto: Image.Image) -> None:
    d = ImageDraw.Draw(im)
    d.rectangle([BOX_X + 18, BOX_Y + 18, BOX_X + BOX_W + 18, BOX_Y + BOX_H + 18], fill=ROSSO)
    im.paste(foto, (BOX_X, BOX_Y))
    d.rectangle([BOX_X, BOX_Y, BOX_X + BOX_W, BOX_Y + BOX_H], outline=CREMA, width=6)
    f = font("anton-400-latin", 44)
    w = d.textlength("inkiri.it", font=f)
    x, y = BOX_X + BOX_W - w - 30, BOX_Y + BOX_H - 74
    d.rectangle([x - 14, y - 4, x + w + 14, y + 58], fill=NERO)
    d.text((x, y), "inkiri.it", font=f, fill=ROSSO)


def fotogramma_scopri(base: Image.Image, img: Image.Image, t: float, n: int) -> Image.Image:
    p = min(1.0, t / SCOPRI)
    e = p * p * (3 - 2 * p)  # dolce all'inizio e alla fine
    zoom = 3.2 - 1.7 * e
    foto = ritaglio(img, zoom, (0.5, 0.28))
    foto = foto.filter(ImageFilter.GaussianBlur(26 * (1 - e) + 5))
    im = base.copy()
    cornice(im, foto)
    d = ImageDraw.Draw(im)
    # conto alla rovescia in un cerchio
    resto = max(1, math.ceil(SCOPRI - t))
    cx, cy, r = BOX_X + BOX_W - 100, BOX_Y + 100, 78
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ROSSO, outline=CREMA, width=6)
    f = font("dela-gothic-one-400-latin", 92)
    s = str(resto)
    d.text((cx - d.textlength(s, font=f) / 2, cy - 64), s, font=f, fill=CREMA)
    s = f"PERSONAGGIO {n} DI {PER_VIDEO}"
    testo_centrato(d, BOX_Y + BOX_H + 50, s, font("anton-400-latin", 72), CREMA)
    return im


def fotogramma_rivela(base: Image.Image, img: Image.Image, nome: str, anime: str, t: float,
                      n: int) -> Image.Image:  # fmt: skip
    foto = ritaglio(img, 1.0, (0.5, 0.4))
    im = base.copy()
    cornice(im, foto)
    d = ImageDraw.Draw(im)
    if t < 0.12:  # lampo bianco breve
        lampo = Image.new("RGB", (BOX_W, BOX_H), (255, 255, 255))
        im.paste(Image.blend(foto, lampo, 0.6), (BOX_X, BOX_Y))
    # nome su una fascia rossa che entra da sinistra
    entra = min(1.0, t / 0.25)
    f = adatta(d, nome.upper(), "anton-400-latin", 104, W - 140)
    y = BOX_Y + BOX_H + 36
    x0 = -W + entra * W
    d.polygon([(x0 + 40, y), (x0 + W - 30, y - 8), (x0 + W - 50, y + 140), (x0 + 30, y + 148)],
              fill=ROSSO)  # fmt: skip
    w = d.textlength(nome.upper(), font=f)
    d.text((x0 + (W - w) / 2, y + 12), nome.upper(), font=f, fill=CREMA)
    if entra >= 1:
        fa = adatta(d, anime, "zen-kaku-gothic-new-900-latin", 50, W - 160)
        testo_centrato(d, y + 166, anime, fa, CREMA)
    return im


def fotogramma_fine(base: Image.Image, t: float) -> Image.Image:
    im = base.copy()
    d = ImageDraw.Draw(im)
    testo_centrato(d, 620, "QUANTI NE HAI", font("anton-400-latin", 140), CREMA)
    testo_centrato(d, 780, "INDOVINATI?", font("anton-400-latin", 140), ROSSO)
    corpo = "zen-kaku-gothic-new-900-latin"
    testo_centrato(d, 980, "Scrivilo nei commenti", font(corpo, 58), CREMA)
    pulsa = 1 + 0.04 * math.sin(t * 6)
    bw, bh = 820 * pulsa, 190 * pulsa
    x, y = (W - bw) / 2, 1200
    d.rounded_rectangle([x, y, x + bw, y + bh], radius=26, fill=ROSSO, outline=CREMA, width=6)
    fg = font("anton-400-latin", round(90 * pulsa))
    testo_centrato(d, round(y + 18 * pulsa), "GIOCA GRATIS", fg, CREMA)
    testo_centrato(d, 1440, "su inkiri.it · link nella bio", font(corpo, 56), CREMA)
    return im


# ---------------------------------------------------------------- suoni


def suoni(eventi: list[tuple[float, str]], durata: float, out: Path) -> None:
    """Tic (conto alla rovescia) e campanello (risposta) sintetizzati con ffmpeg."""
    ingressi: list[str] = []
    rami: list[str] = []
    for i, (t, tipo) in enumerate(eventi):
        if tipo == "tic":
            ingressi += ["-f", "lavfi", "-i", "sine=frequency=1200:duration=0.06"]
            rami.append(
                f"[{i}]volume=0.35,afade=t=out:st=0.03:d=0.03,adelay={int(t * 1000)}:all=1[a{i}]"
            )
        else:
            ingressi += ["-f", "lavfi", "-i", "sine=frequency=880:duration=0.7"]
            rami.append(
                f"[{i}]volume=0.45,afade=t=out:st=0.05:d=0.65,adelay={int(t * 1000)}:all=1[a{i}]"
            )
    mix = "".join(f"[a{i}]" for i in range(len(eventi)))
    filtro = (
        ";".join(rami) + f";{mix}amix=inputs={len(eventi)}:normalize=0,apad,atrim=0:{durata}[out]"
    )
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ingressi, "-filter_complex", filtro,
                    "-map", "[out]", "-ar", "44100", "-ac", "2", str(out)], check=True)  # fmt: skip


# ---------------------------------------------------------------- video


def crea_video(scelti: list[dict[str, Any]], titolo: str, sotto: str, out: Path) -> None:
    base = sfondo(titolo, sotto)
    durata = PER_VIDEO * (SCOPRI + RIVELA) + FINE
    eventi: list[tuple[float, str]] = []
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "v.mp4"
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
             "-crf", "18", "-pix_fmt", "yuv420p", str(video)],
            stdin=subprocess.PIPE,
        )  # fmt: skip
        assert enc.stdin is not None
        t0 = 0.0
        for n, p in enumerate(scelti, 1):
            img = ritratto(p["img"])
            for k in range(int(SCOPRI * FPS)):
                enc.stdin.write(fotogramma_scopri(base, img, k / FPS, n).tobytes())
            eventi += [(t0 + s, "tic") for s in range(int(SCOPRI))]
            eventi.append((t0 + SCOPRI, "ding"))
            for k in range(int(RIVELA * FPS)):
                fr = fotogramma_rivela(base, img, nome_it(p["nome"]), p["anime"], k / FPS, n)
                enc.stdin.write(fr.tobytes())
            t0 += SCOPRI + RIVELA
        fine = sfondo(titolo, sotto)
        for k in range(int(FINE * FPS)):
            enc.stdin.write(fotogramma_fine(fine, k / FPS).tobytes())
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError("ffmpeg (video) non è riuscito")
        audio = Path(tmp) / "a.wav"
        suoni(eventi, durata, audio)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(audio),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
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
    ap.add_argument(
        "--serie", nargs="*", default=None, help="slug delle serie, o «famosi» per un misto"
    )
    ap.add_argument("--settimana", action="store_true", help="7 video: misto + 6 serie")
    ap.add_argument("--seme", type=int, default=None)
    a = ap.parse_args()

    serie = {
        q["slug"]: q
        for q in json.loads((RADICE / "frontend/lib/quiz-anime.json").read_text("utf-8"))
    }
    rng = random.Random(a.seme)
    if a.settimana:
        preferite = [
            "one-piece", "naruto", "demon-slayer", "jujutsu-kaisen", "dragon-ball",
            "attack-on-titan", "my-hero-academia", "hunter-x-hunter", "bleach", "chainsaw-man",
        ]  # fmt: skip
        piano: list[str | None] = [None, *rng.sample(preferite, 6)]
    else:
        piano = [None if x == "famosi" else x for x in a.serie] if a.serie else [None]

    giorno = dt.date.today().isoformat()
    cartella = USCITA / giorno
    cartella.mkdir(parents=True, exist_ok=True)
    usati = carica_usati()
    testi: list[str] = []
    for i, slug in enumerate(piano, 1):
        if slug is None:
            pool = personaggi()[:60]
            nome_serie, titolo, sotto = (
                None,
                "CHI È?",
                "3 personaggi famosissimi: quanti ne indovini?",
            )
        else:
            q = serie[slug]
            pool = personaggi_della_serie(q["serie"])
            nome_serie = q["nome"]
            titolo, sotto = "CHI È?", f"3 personaggi di {nome_serie}: quanti ne indovini?"
        scelti = scegli(pool, usati, rng)
        usati |= {p["id"] for p in scelti}
        nome_file = f"{i:02d}-{slug or 'famosi'}.mp4"
        print(f"{nome_file}: " + ", ".join(nome_it(p["nome"]) for p in scelti), flush=True)
        crea_video(scelti, titolo, sotto, cartella / nome_file)
        risposte = ", ".join(nome_it(p["nome"]) for p in scelti)
        didascalia = (
            f"Riconosci questi 3 personaggi di {nome_serie}? Scrivi nei commenti quanti ne hai "
            if nome_serie
            else "Riconosci questi 3 personaggi anime? Scrivi nei commenti quanti ne hai "
        )
        testi.append(
            f"=== {nome_file} ===\n{didascalia}indovinati 👇 Il quiz completo è gratis su "
            f"inkiri.it (link nella bio)\n{hashtag(nome_serie)}\n(Risposte: {risposte})\n"
        )
    salva_usati(usati)
    (cartella / "testi.txt").write_text("\n".join(testi), encoding="utf-8")
    print(f"\nFatto: {cartella}")


if __name__ == "__main__":
    main()
