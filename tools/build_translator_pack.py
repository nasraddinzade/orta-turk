"""Собирает пакет переводчика.

translator/lexicon.json     единый словарь для машины
translator/PACK.md          все языки в одном файле
translator/packs/<код>.md   то же для одного языка, короче и точнее

Запуск: python3 tools/build_translator_pack.py
Файлы держим короче 100 000 символов, потому что часть инструментов дальше не читает.
"""
import csv, json, re
from pathlib import Path
from common import ROOT as _ROOT

ROOT = Path(_ROOT)
VERSION = "0.2"
LIMIT = 100_000
ALWAYS = {"degil", "üy", "kece", "dün", "erteñ", "qapa-", "rahmet", "izle-", "tap-"}
TR = ROOT / "translator"
LANGS = {
    "tr": "Турецкий", "az": "Азербайджанский", "tk": "Туркменский", "uz": "Узбекский", "ug": "Уйгурский",
    "kk": "Казахский", "ky": "Киргизский", "tt": "Татарский", "ba": "Башкирский", "crh": "Крымскотатарский",
    "kum": "Кумыкский", "gag": "Гагаузский", "kaa": "Каракалпакский", "nog": "Ногайский",
    "krc": "Карачаево-балкарский",
}
# чьи заметки нужны ещё, потому что раздел ссылается на соседний язык
BASE = {"gag": ["Турецкий"], "kaa": ["Казахский"], "nog": ["Казахский"], "ba": ["Татарский"]}


READ_ONLY = ("Следующий раздел про соседний язык. Он нужен только чтобы понять исходный текст. "
             "При переводе НА нужный язык его буквы, слова и окончания не брать.\n\n")


def rows(name):
    with open(ROOT / "language" / name, encoding="utf8") as f:
        return list(csv.DictReader(f))


def build_lexicon():
    out = []
    for r in rows("lexicon_basic.csv"):
        out.append({"meaning_ru": r["значение"], "meaning_en": r["english"], "word": r["слово"],
                    "spare": r["запасное слово"], "pair": "", "section": "базовый", "note": r["примечание"]})
    for r in rows("lexicon_extra.csv"):
        out.append({"meaning_ru": r["значение"], "meaning_en": "", "word": r["слово"],
                    "spare": r["запасное слово"], "pair": "", "section": r["раздел"], "note": r["примечание"]})
    for e in out:
        if e["spare"]:
            e["pair"] = "always" if e["word"] in ALWAYS else "first"
    return out


def lexicon_lines(lex):
    """Одна строка на слово: значение = слово (запасное). Примечание только там, где оно предостерегает."""
    lines = []
    for e in sorted(lex, key=lambda x: x["meaning_ru"].lower()):
        s = f"{e['meaning_ru']} = {e['word']}"
        if e["spare"]:
            s += f" ({e['spare']})"
        if e["pair"] == "always":
            s += " ВСЕГДА ПАРОЙ"
        if re.fullmatch(r"\d+", e["meaning_ru"]):
            continue  # числа есть в шпаргалке
        n = e["note"]
        if e["section"] != "базовый" and ("НЕ " in n or "«" in n) and "[лов]" not in n.replace("[лов] НЕ", "") and len(n) < 130:
            s += f". {n.replace('[сост] ', '').replace('[лов] ', '')}"
        lines.append(s)
    return "\n".join(lines)


def read(name):
    return (TR / name).read_text(encoding="utf8").strip()


def deeper(text):
    return re.sub(r"^(#+) ", lambda m: "#" + m.group(1) + " ", text, flags=re.M)


def sections(text):
    """Вступление и разделы второго уровня."""
    parts = re.split(r"^## ", text, flags=re.M)
    return parts[0].strip(), {p.split("\n", 1)[0].strip(): "## " + p.strip() for p in parts[1:]}


def short_building():
    """Для общего файла: без таблицы весов и разборов, они есть в файлах по языкам."""
    t = read("02-word-building.md").split("## Три разбора")[0].strip()
    return re.sub(r"## Веса языков\n.*?(?=^## )", "", t, flags=re.S | re.M)


def assemble(title, lead, chunks, lex):
    out = [f"# {title}\n\n{lead}\n"]
    out += [f"\n\n---\n\n{deeper(c)}" for c in chunks]
    ins = read("00-instructions.md")
    m = re.search(r"## Контрольный список перед ответом\n(.*?)\n## ", ins, flags=re.S)
    out.append("\n\n---\n\n## Напоследок. Контрольный список перед ответом\n" + m.group(1).rstrip() + "\n")
    return "".join(out)


def main():
    lex = build_lexicon()
    meta = {"language": "Orta Türk", "version": VERSION, "count": len(lex),
            "pair_rule": {"always": "запасное слово в скобках каждый раз",
                          "first": "запасное слово в скобках при первом появлении в тексте"}}
    (TR / "lexicon.json").write_text(json.dumps({"meta": meta, "entries": lex}, ensure_ascii=False, indent=1), encoding="utf8")
    lexicon = ("# Словарь\n\nЗначение, слово, в скобках запасное. Глаголы даны основой с дефисом. "
               "Запасное пишется в скобках при первом появлении в тексте, а с пометкой ВСЕГДА ПАРОЙ каждый раз.\n\n" + lexicon_lines(lex))
    notes_lead, notes = sections(read("04-language-notes.md"))
    small_lead, small = sections(read("06-small-languages.md"))

    small_only = {"Гагаузский", "Каракалпакский", "Ногайский", "Карачаево-балкарский", "Кумыкский", "Крымскотатарский"}
    big = [notes[n] for n in notes if n not in small_only]
    pointer = ("# Малые языки\n\nДля гагаузского, кумыкского, ногайского, карачаево-балкарского, каракалпакского и крымскотатарского "
               "нужен отдельный файл. `packs/gag.md`, `packs/kum.md`, `packs/nog.md`, `packs/krc.md`, `packs/kaa.md`, `packs/crh.md`. "
               "Адрес https://raw.githubusercontent.com/nasraddinzade/orta-turk/main/translator/packs/nog.md и так далее. "
               "Если его нет под рукой, всё равно переводи по своему знанию языка и предупреди, что перевод ненадёжен.\n\n"
               + small["Татарский"] + "\n\n" + small["Башкирский"])
    full = assemble(f"Orta Türk {VERSION}. Пакет переводчика, большие языки",
                    "Собран скриптом `tools/build_translator_pack.py`, руками не править. "
                    "Если язык известен заранее, лучше взять короткий файл `packs/<код языка>.md`.",
                    [read("00-instructions.md"), read("01-cheatsheet.md"), lexicon, short_building(),
                     "# Заметки по языкам\n\n" + notes_lead.split("\n", 1)[1].strip() + "\n\n" + "\n\n".join(big), pointer], lex)
    (TR / "PACK.md").write_text(full, encoding="utf8")
    sizes = {"PACK": len(full)}

    (TR / "packs").mkdir(exist_ok=True)
    corr = read("03-correspondences.md")
    for code, name in LANGS.items():
        n = [notes[name]] + [notes[b] for b in BASE.get(code, [])]
        chunks = [read("00-instructions.md"), read("01-cheatsheet.md"), lexicon, read("02-word-building.md"), corr,
                  "# Заметки по языку\n\n" + notes_lead.split("\n", 1)[1].strip() + "\n\n" + "\n\n".join([n[0]] + [READ_ONLY + x for x in n[1:]])]
        gl = TR / "glossary" / f"{code}.csv"
        if gl.exists():
            rows_ = list(csv.DictReader(open(gl, encoding="utf8")))
            chunks.append("# Словарик языка\n\nСлова, которые в Orta Türk звучат совсем иначе. Слева слово исходного языка, справа Orta Türk. "
                          "Похожих слов здесь нет, их узнаешь сам.\n\n" + ". ".join(
                              f"{r['слово']} = {r['Orta Türk']}" + (f" ({r['запасное']})" if r["запасное"] else "") for r in rows_) + ".")
        if name in small:
            chunks.append("# Образцы на этом языке\n\n" + small_lead.split("\n", 1)[1].strip() + "\n\n" + small[name])
        chunks.append(read("05-examples.md"))
        t = assemble(f"Orta Türk {VERSION}. Пакет переводчика. {name}",
                     f"Всё для перевода между языком «{name.lower()}» и Orta Türk в обе стороны. "
                     "Собран скриптом `tools/build_translator_pack.py`, руками не править.", chunks, lex)
        (TR / "packs" / f"{code}.md").write_text(t, encoding="utf8")
        sizes[code] = len(t)
    print(f"словарь: {len(lex)} записей, пар {sum(1 for e in lex if e['spare'])}, постоянных {sum(1 for e in lex if e['pair'] == 'always')}")
    print("символов: " + ", ".join(f"{k} {v}" for k, v in sizes.items()))
    over = [k for k, v in sizes.items() if v > LIMIT]
    if over:
        raise SystemExit("ДЛИННЕЕ ПРЕДЕЛА: " + ", ".join(over))


if __name__ == "__main__":
    main()
