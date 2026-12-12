import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


WIKI = "https://wikiwiki.jp"
WIKI_PATH = "/poke_sleep/"
LIST_PATH = WIKI_PATH + quote("ポケモンの一覧")
EXPERIENCE_TYPES = {"600タイプ": 0, "900タイプ": 1, "1080タイプ": 2, "1320タイプ": 3}
JSON_BLOCK = re.compile(r'(<script id="game-data" type="application/json">)(.*?)(</script>)', re.S)
NAME = re.compile(r"[\u3040-\u30ff\u3400-\u9fffA-Za-z0-9♀♂()（）・ー：: -]{1,48}")
MAX_BYTES = 5_000_000


class TableRows(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.cell = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = [[], []]
        elif tag == "a" and self.cell is not None:
            link = dict(attrs).get("href", "")
            if link.startswith(WIKI_PATH):
                self.cell[1].append(link)

    def handle_data(self, text):
        if self.cell is not None:
            self.cell[0].append(text)

    def handle_endtag(self, tag):
        if tag in {"td", "th"} and self.cell is not None:
            self.row.append(("".join(self.cell[0]).strip(), self.cell[1]))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def listed_species(html):
    species = {}
    for row in TableRows(html).rows:
        if len(row) >= 10 and re.fullmatch(r"[0-9]{4}", row[1][0]):
            name, links = row[2]
            if NAME.fullmatch(name) and links:
                species.setdefault(name, (urlsplit(links[0]).path, int(row[1][0])))
    return species


def experience_type(html):
    rows = TableRows(html).rows
    for header, body in zip(rows, rows[1:]):
        for column, (text, _) in enumerate(header):
            if text == "経験値タイプ" and len(header) == len(body):
                return EXPERIENCE_TYPES.get(body[column][0].replace(" ", ""))
    return None


def wiki_page(path):
    if not path.startswith(WIKI_PATH):
        raise ValueError("Expected a Pokémon Sleep Wiki path")
    request = Request(WIKI + path, headers={"User-Agent": "Mozilla/5.0 (compatible; SleepCandyPlanner/1.0; https://github.com/ozupc/sleep-candy-planner)"})
    with urlopen(request, timeout=20) as response:
        destination = urlsplit(response.url)
        if destination.hostname != "wikiwiki.jp" or not destination.path.startswith(WIKI_PATH):
            raise ValueError("Wiki redirected outside the Pokémon Sleep section")
        html = response.read(MAX_BYTES + 1)
    if len(html) > MAX_BYTES:
        raise ValueError("Wiki response exceeds the expected size")
    return html.decode("utf-8")


def refresh(page, fetch, pause):
    block = JSON_BLOCK.search(page)
    if not block:
        raise ValueError("The embedded calculator data is missing")
    data = json.loads(block[2])
    published = data["species"]
    listed = listed_species(fetch(LIST_PATH))
    if len(listed.keys() & published.keys()) < len(published) * 0.9:
        raise ValueError("The Wiki list no longer matches the published species list")

    added = {}
    pending = []
    for name in sorted(listed.keys() - published.keys())[:20]:
        pause()
        try:
            growth = experience_type(fetch(listed[name][0]))
        except HTTPError as error:
            if error.code != 404:
                raise
            growth = None
        if growth is None:
            pending.append(name)
        else:
            added[name] = growth
    catalog = published | added
    dex = data.get("speciesDex", {}) | {name: listed[name][1] for name in catalog.keys() & listed.keys()}
    ordered = dict(sorted(catalog.items(), key=lambda entry: (dex.get(entry[0], 10000), entry[0])))
    if not added and list(ordered) == list(published) and dex == data.get("speciesDex"):
        return page, added, pending

    data["species"] = ordered
    data["speciesDex"] = dict(sorted(dex.items()))
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return page[:block.start(2)] + "\n" + encoded + "\n" + page[block.end(2):], added, pending


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", type=Path, default=Path("index.html"))
    parser.add_argument("--export", type=Path, help="Export the embedded species list as JSON")
    args = parser.parse_args()
    original = args.file.read_text(encoding="utf-8")
    if args.export:
        data = json.loads(JSON_BLOCK.search(original)[2])
        args.export.write_text(json.dumps(data["species"], ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        return
    try:
        updated, added, pending = refresh(original, wiki_page, lambda: time.sleep(2))
    except (ValueError, URLError, TimeoutError) as error:
        parser.exit(1, f"Species refresh failed. The published list was preserved. {error}\n")
    for name in pending:
        print(f"Pending EXP type: {name}")
    if updated != original:
        args.file.write_text(updated, encoding="utf-8")
        print("Added: " + "、".join(added) if added else "Updated Pokédex order.")
    else:
        print("No verified new species.")


if __name__ == "__main__":
    main()
