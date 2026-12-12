import argparse
import json
from pathlib import Path
import re
import unicodedata
from urllib.request import urlopen


SOURCE = "https://raw.githubusercontent.com/nitoyon/pokesleep-tool/"
TYPES = dict(zip(
    "normal fire water electric grass ice fighting poison ground flying psychic bug rock ghost dragon dark steel fairy".split(),
    "ノーマル ほのお みず でんき くさ こおり かくとう どく じめん ひこう エスパー むし いわ ゴースト ドラゴン あく はがね フェアリー".split(),
))
# In Sleep these candies are named after the later member of the family.
CANDY_NAMES = {172: "ピカチュウ", 173: "ピッピ", 174: "プリン", 360: "ソーナンス",
               438: "ウソッキー", 439: "バリヤード", 440: "ラッキー"}


def key(name):
    return re.sub(r"\s+|のすがた|しゅ(?=\))", "", unicodedata.normalize("NFKC", name)).strip()


def generate(rows, localized):
    roots = {}
    for row in rows:
        name = localized.get(row["name"])
        if not name:
            continue
        base = key(name).split("(")[0]
        if row["id"] not in roots or "(" not in key(name):
            roots[row["id"]] = (base, row["ancestor"])
    result = {}
    for row in rows:
        name = localized.get(row["name"])
        if not name or row["type"] not in TYPES:
            continue
        base, base_ancestor = roots[row["id"]]
        family_id = row["ancestor"] or base_ancestor or row["id"]
        family = CANDY_NAMES.get(family_id) or roots.get(family_id, (base, None))[0]
        result[key(name)] = {"name": key(name), "element": TYPES[row["type"]], "family": family}
    return result


def load(ref, filename):
    with urlopen(SOURCE + ref + "/" + filename, timeout=20) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default="main")
    parser.add_argument("--output", type=Path, default=Path("species-meta.json"))
    args = parser.parse_args()
    previous = json.loads(args.output.read_text(encoding="utf-8")) if args.output.exists() else {}
    rows = load(args.ref, "src/data/pokemon.json")
    localized = load(args.ref, "src/i18n/ja/pokemons.json")["pokemons"]
    current = generate(rows, localized)
    if len(current) < 200 or (previous and len(current.keys() & previous.keys()) < len(previous) * 0.9):
        raise ValueError("Incomplete species metadata")
    combined = previous | current
    if combined != previous:
        args.output.write_text(json.dumps(combined, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                               encoding="utf-8")
    print(f"{len(combined)} species and forms")


if __name__ == "__main__":
    main()
