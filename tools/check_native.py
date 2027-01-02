"""Проверка перевода НА малый тюркский язык: чужие буквы и слова соседнего языка.

  python3 tools/check_native.py nog файл.txt
  echo "Олар ҳәр жыл барады" | python3 tools/check_native.py nog
  python3 tools/check_native.py --self-test

Ловит только подмену соседним языком. Смысл и все окончания не проверяет.
Если рядом собраны анализаторы Apertium (см. tools/README-morph.md), флаг --morph
добавляет список слов, которых не знает морфологический анализатор.
Код выхода 1, если есть ошибки.
"""
import os, re, sys
from pathlib import Path

LETTERS = {
    "nog": "абвгдезийклмнопрстуфхцшщъыьэюяёжч",
    "kum": "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "krc": "абвгдеёжзийклмнопрстуўфхцчшщъыьэюя",
    "gag": "aäbcçdeêfghıijklmnoöprsştţuüvyz",
    "crh": "aâbcçdefgğhıijklmnñoöpqrsştuüvyz",
    "kaa": "aábdefgǵhxıijklmnńoóprqstuúvwyzcş",
    "tt": "аәбвгдеёжҗзийклмнңоөпрстуүфхһцчшщъыьэюя",
    "ba": "аәбвгғдҙеёжзийкҡлмнңоөпрсҫтуүфхһцчшщъыьэюя",
}
# чужое слово -> как надо
WORDS = {
    "nog": [(r"ж\w+", "в начале тюркского слова й, я, е, ю"), (r"(емес|тюгюл|тюйюл|түгел)", "тувыл"), (r"(менен|булан|бла)", "ман, мен"),
            (r"(ушын|учун|ючюн)", "уьшин"), (r"(бирақ|бирак|амма)", "ама"), (r"(хазир|хазыр|азир)", "соьле, аьли"),
            (r"йыла(ган|гъан)\w*", "йылайтаган"), (r"биш[иы]р\w*", "пишир-"), (r"(бахар)", "язлык"), (r"\w+ып атыр|атыр", "-ады, -еди"), (r"эмиш", "экен")],
    "kum": [(r"(келген\w*|келди\w*|келеди)", "гел-"), (r"(хазир|азыр|хәзер|шимди)", "гьали"), (r"(эртенг?|эртең|ярын)", "тангала"),
            (r"(жыл|джыл)\w*", "йыл"), (r"(жай|джай)\w*", "яй"), (r"суу\w*", "сув"), (r"(барадылар|келедилер|ишлейдилер)", "баралар, гелелер"),
            (r"\w+макъда", "-а, -ей"), (r"\w+ынъ\w*", "-ынг"), (r"бахар", "язбаш"), (r"(тугел|емес)", "тюгюл"), (r"сев(емен|е)", "сюемен")],
    "krc": [(r"(келедилер|барадылар|ишлейдилер)", "-дыла, -диле"), (r"\w+(лар|лер)", "множественное -ла, -ле"), (r"амма", "алай а"),
            (r"(тюгюл|тюгюлдю|эмес)", "тюл, тюлдю"), (r"(булан|менен)", "бла"), (r"(хазыр)", "энди, бусагъатда"), (r"(сагъа|магъа)", "санга, манга"),
            (r"ичмеге", "ичерге"), (r"эмиш", "дейдиле")],
    "gag": [(r"(değil|deyil)", "diil"), (r"(iyi)", "islää"), (r"(şimdi)", "şindi"), (r"(onlar|onların)", "onnar"), (r"(ben|sen)", "bän, sän"),
            (r"\w+(iyor|ıyor|uyor|üyor|iyom|ıyom)\w*", "-eer, -êêr"), (r"(misafir|konuk)\w*", "musaafir"), (r"(yarın)", "yaarın"),
            (r"(soğuk)\w*", "suuk"), (r"\w*ağl\w+", "aala-"), (r"(niçin|neden)", "neçin"), (r"baba\w*", "boba"), (r"emiş", "-miş слитно"), (r"satıp", "satın")],
    "crh": [(r"(değil|deyil)", "degil"), (r"\w+(iyor|ıyor|uyor|üyor)\w*", "-a, -e, -y"), (r"\w+(makta|mekte|maqta|maqda|mekde)\w*", "-a, -e, -y"),
            (r"(onlar)", "olar"), (r"\w+(amen|emen)", "-am, -em, -ym"), (r"(her)", "er"), (r"(su)", "suv"), (r"(ben|benim)", "men, menim"),
            (r"(emes)", "degil"), (r"satıp", "satın"), (r"yığla\w*", "ağla-"), (r"denizg?\w*", "deñiz"), (r"(emiş)", "eken"), (r"(seve|sever)men", "sevem")],
    "kaa": [(r"(degil)", "emes"), (r"(men|menen) emes", "emespen"), (r"(mehman|mexman)\w*", "miyman"), (r"\w+dy", "ı без точки, -dı"), (r"gúl", "gúl, можно shashaq")],
    "tt": [(r"(һыу|һин|беҙ)", "башкирское слово"), (r"языячак\w*", "язачак"), (r"эчәр өчен", "эчәргә")],
    "ba": [(r"(син|сиңа|су)", "һин, һиңә, һыу"), (r"\w+(аҙар|әҙәр)", "-алар, -әләр"), (r"ятыр", "ята")],
}
WORDS["kaa"] = [x for x in WORDS["kaa"] if x[0] != "gúl"]


def low(s, lang):
    if lang in ("gag", "crh", "kaa"):
        s = s.replace("I", "ı").replace("İ", "i")
    return s.lower()


def check(lang, text):
    out = []
    ok = set(LETTERS[lang])
    for n, line in enumerate(text.splitlines(), 1):
        for w in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", line):
            lw = low(w, lang)
            bad = sorted(set(lw) - ok - {"-"})
            if bad:
                out.append((n, w, "чужие буквы " + " ".join(bad)))
                continue
            for rx, fix in WORDS[lang]:
                if re.fullmatch(rx, lw):
                    out.append((n, w, "так в этом языке не говорят, надо " + fix))
                    break
    return out


def morph(lang, text):
    d = Path(os.environ.get("TURKIC_MORPH", str(Path.home() / "morph")))
    sys.path.insert(0, str(d))
    import hfst
    s = hfst.HfstInputStream(str(d / f"{lang}.hfst")); t = s.read(); s.close()
    return [w for w in re.findall(r"[^\W\d_]+", text) if not (t.lookup(w) or t.lookup(low(w, lang)))]


TESTS = [("nog", "Олар ҳәр жыл теңизге барады.", 3), ("nog", "Олар йыл сайын язда денъизге барадылар.", 0), ("kum", "Къонакълар тангала гелмежек экен.", 0),
         ("kum", "Мен азыр ишлеймен.", 1), ("crh", "Fiyatlar her ay artmakta.", 2), ("crh", "Men bunı bilem.", 0), ("gag", "Gece soğuktu, onlar değil.", 3),
         ("gag", "Gecä suuktu.", 0), ("krc", "Амма къонакълар келдиле.", 2), ("krc", "Къонакъла келдиле.", 0), ("tt", "Мин хәзер эшлим.", 0), ("ba", "Улар бараҙар.", 1)]

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--self-test" in a:
        bad = 0
        for l, t, want in TESTS:
            got = len(check(l, t)); bad += got != want
            if got != want: print("НЕ ТАК", l, t, got, want, check(l, t))
        print(f"самопроверка: {len(TESTS) - bad} из {len(TESTS)}"); sys.exit(bool(bad))
    lang = a[0]; files = [x for x in a[1:] if not x.startswith("--")]
    text = Path(files[0]).read_text(encoding="utf8") if files else sys.stdin.read()
    errs = check(lang, text)
    for n, w, m in errs: print(f"ОШИБКА строка {n}: {w}. {m}")
    if "--morph" in a: print("Анализатор не знает:", ", ".join(morph(lang, text)) or "всё узнано")
    print(f"Итог: {len(errs)}"); sys.exit(bool(errs))
