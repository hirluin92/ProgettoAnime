"""Genera `frontend/lib/quiz-anime.json`: gli anime con una pagina «Quiz <anime>» (milestone 72).

Uso, dalla cartella backend:  uv run python ../scripts/gen_quiz_anime.py
poi, dalla cartella frontend:  npx prettier --write lib/quiz-anime.json

Per ogni serie dell'elenco: il nome con cui la si cerca in Italia, l'indirizzo della pagina, i dati
dell'anime più popolare della serie (anno, studio, generi, episodi) e i personaggi del quiz. Solo
testo: le immagini restano collegate da AniList. La serie entra solo se ha almeno MINIMO personaggi.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "backend"))

from app.quiz import dati as D  # noqa: E402

MINIMO = 5
# serie (id AniList della serie) -> (indirizzo, nome con cui si cerca in Italia)
SERIE: dict[int, tuple[str, str]] = {
    21: ("one-piece", "One Piece"),
    20: ("naruto", "Naruto"),
    223: ("dragon-ball", "Dragon Ball"),
    16498: ("attack-on-titan", "L'attacco dei giganti (Attack on Titan)"),
    101922: ("demon-slayer", "Demon Slayer"),
    113415: ("jujutsu-kaisen", "Jujutsu Kaisen"),
    21459: ("my-hero-academia", "My Hero Academia"),
    11061: ("hunter-x-hunter", "Hunter x Hunter"),
    21087: ("one-punch-man", "One Punch Man"),
    5114: ("fullmetal-alchemist", "Fullmetal Alchemist"),
    127230: ("chainsaw-man", "Chainsaw Man"),
    20755: ("assassination-classroom", "Assassination Classroom"),
    21355: ("re-zero", "Re:Zero"),
    20464: ("haikyuu", "Haikyu!!"),
    101921: ("kaguya-sama", "Kaguya-sama: Love is War"),
    269: ("bleach", "Bleach"),
    30: ("evangelion", "Neon Genesis Evangelion"),
    105310: ("fire-force", "Fire Force"),
    14719: ("jojo", "Le bizzarre avventure di JoJo"),
    21311: ("bungo-stray-dogs", "Bungo Stray Dogs"),
    356: ("fate", "Fate/Zero"),
    5081: ("monogatari", "Monogatari"),
    150672: ("oshi-no-ko", "Oshi no Ko"),
    103572: ("quintuplets", "The Quintessential Quintuplets"),
    5680: ("k-on", "K-On!"),
}
# personaggi collegati alla serie sbagliata nei dati di partenza
ESCLUSI = {("assassination-classroom", "Kusuo Saiki")}


def main() -> None:
    per_id = D.anime_per_id()
    posizione = {a["id"]: i for i, a in enumerate(D.anime())}
    personaggi: dict[int, list[dict]] = defaultdict(list)  # type: ignore[type-arg]
    for p in D.personaggi():
        a = per_id.get(p["anime_id"])
        if a is not None:
            personaggi[a["serie"]].append(p)
    out = []
    for serie, (slug, nome) in SERIE.items():
        ps = [p for p in personaggi[serie] if (slug, p["nome"]) not in ESCLUSI]
        if len(ps) < MINIMO:
            print(f"salto {nome}: {len(ps)} personaggi")
            continue
        a = min((x for x in D.anime() if x["serie"] == serie), key=lambda x: posizione[x["id"]])
        out.append({
            "slug": slug,
            "serie": serie,
            "nome": nome,
            "titolo": a["titolo"],
            "titolo_en": a["titolo_en"],
            "anno": a["anno"],
            "studio": a["studio"],
            "generi": a["generi"],
            "episodi": a["episodi"],
            "personaggi": [{"nome": p["nome"], "ruolo": p["ruolo"]} for p in ps],
            "popolarita": posizione[a["id"]],
        })
    out.sort(key=lambda x: x["popolarita"])
    dest = RADICE / "frontend" / "lib" / "quiz-anime.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"scritte {len(out)} serie in {dest}")


if __name__ == "__main__":
    main()
