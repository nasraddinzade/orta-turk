"""Общие функции загрузки данных. Запускать скрипты из корня репозитория."""
import csv
import collections
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "source", "savelyevturkic")
OUT = os.path.join(ROOT, "data", "out")


def read_csv(path):
    with open(path, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def load_languages():
    langs = {}
    for r in read_csv(os.path.join(ROOT, "data", "languages.csv")):
        r["speakers_mln"] = float(r["speakers_mln"])
        r["anchor"] = r["anchor"] == "1"
        langs[r["id"]] = r
    return langs


def load_forms():
    """Возвращает список записей: язык, понятие, запись, сегменты, группа когнатов, корень, выравнивание."""
    cogs = {c["Form_ID"]: c for c in read_csv(os.path.join(SRC, "cognates.csv"))}
    params = {p["ID"]: p for p in read_csv(os.path.join(SRC, "parameters.csv"))}
    rows = []
    for f in read_csv(os.path.join(SRC, "forms.csv")):
        c = cogs[f["ID"]]
        rows.append(
            {
                "lang": f["Language_ID"],
                "concept": f["Parameter_ID"],
                "gloss": params[f["Parameter_ID"]]["Name"],
                "value": f["Value"],
                "form": f["Form"],
                "segments": f["Segments"].split(),
                "cogset": c["Cognateset_ID"],
                "root": c["Root"],
                "alignment": c["Alignment"].split(),
                "doubt": f["Value"].strip().startswith("?"),
            }
        )
    return rows


def by_concept(rows):
    d = collections.defaultdict(list)
    for r in rows:
        d[r["concept"]].append(r)
    return d


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
