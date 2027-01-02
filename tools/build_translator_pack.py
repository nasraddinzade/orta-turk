"""Собирает пакет переводчика.

translator/lexicon.json  единый словарь для машины
translator/PACK.md       всё в одном файле, чтобы дать любому ИИ без доступа к репозиторию

Запуск: python3 tools/build_translator_pack.py
"""
import csv, json, re
from pathlib import Path
from common import ROOT as _ROOT

ROOT = Path(_ROOT)

VERSION = "0.2"
ALWAYS = {"degil", "üy", "kece", "dün", "erteñ", "qapa-", "rahmet"}
TR = ROOT / "translator"


def rows(name):
    with open(ROOT / "language" / name, encoding="utf8") as f:
        return list(csv.DictReader(f))


def build_lexicon():
    out = []
    for r in rows("lexicon_basic.csv"):
        out.append({
            "meaning_ru": r["значение"], "meaning_en": r["english"],
            "word": r["слово"], "spare": r["запасное слово"],
            "pair": "", "section": "базовый", "note": r["примечание"],
        })
    for r in rows("lexicon_extra.csv"):
        out.append({
            "meaning_ru": r["значение"], "meaning_en": "",
            "word": r["слово"], "spare": r["запасное слово"],
            "pair": "", "section": r["раздел"], "note": r["примечание"],
        })
    for e in out:
        if e["spare"]:
            e["pair"] = "always" if e["word"] in ALWAYS else "first"
    return out


def lexicon_table(lex):
    lines = ["| Значение | Слово | Запасное | Пара | Примечание |", "|---|---|---|---|---|"]
    for e in sorted(lex, key=lambda x: x["meaning_ru"].lower()):
        note = re.sub(r"\s+", " ", e["note"]).replace("|", "/")
        if len(note) > 110:
            note = note[:107] + "..."
        pair = {"always": "постоянная", "first": "обычная", "": ""}[e["pair"]]
        lines.append(f"| {e['meaning_ru']} | {e['word']} | {e['spare']} | {pair} | {note} |")
    return "\n".join(lines)


def main():
    lex = build_lexicon()
    meta = {
        "language": "Orta Türk", "version": VERSION,
        "pair_rule": {"always": "запасное слово в скобках каждый раз",
                      "first": "запасное слово в скобках при первом появлении в тексте"},
        "count": len(lex),
    }
    (TR / "lexicon.json").write_text(
        json.dumps({"meta": meta, "entries": lex}, ensure_ascii=False, indent=1), encoding="utf8")

    parts = [f"# Orta Türk {VERSION}. Пакет переводчика в одном файле\n\n"
             "Этот файл собран скриптом `tools/build_translator_pack.py` из файлов папки `translator/` и словаря. "
             "Руками его не править. Его достаточно дать любому ИИ целиком, чтобы тот переводил "
             "с тюркских языков на Orta Türk и обратно.\n"]
    for name in ["00-instructions.md", "01-cheatsheet.md", "02-word-building.md",
                 "03-correspondences.md", "04-language-notes.md", "05-examples.md"]:
        text = (TR / name).read_text(encoding="utf8").strip()
        text = re.sub(r"^(#+) ", lambda m: "#" + m.group(1) + " ", text, flags=re.M)
        parts.append(f"\n\n---\n\n<!-- {name} -->\n\n{text}")
    parts.append("\n\n---\n\n## Словарь\n\n"
                 "Глаголы даны основой с дефисом. Пара «постоянная» значит запасное слово в скобках каждый раз. "
                 "Пара «обычная» значит только при первом появлении в тексте.\n\n" + lexicon_table(lex) + "\n")
    ins = (TR / "00-instructions.md").read_text(encoding="utf8")
    m = re.search(r"## Контрольный список перед ответом\n(.*?)\n## ", ins, flags=re.S)
    if m:
        parts.append("\n---\n\n## Напоследок. Контрольный список перед ответом\n" + m.group(1).rstrip() + "\n")
    (TR / "PACK.md").write_text("".join(parts), encoding="utf8")
    size = (TR / "PACK.md").stat().st_size
    print(f"словарь: {len(lex)} записей, пар: {sum(1 for e in lex if e['spare'])}, "
          f"постоянных: {sum(1 for e in lex if e['pair']=='always')}")
    print(f"PACK.md: {size//1024} КБ, примерно {size//3//1000} тыс. токенов")


if __name__ == "__main__":
    main()
