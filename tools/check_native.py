"""Проверка перевода НА малый тюркский язык: чужие буквы и слова соседнего языка.

  python3 tools/check_native.py nog файл.txt
  echo "Олар ҳәр жыл барады" | python3 tools/check_native.py nog
  python3 tools/check_native.py --self-test

  python3 tools/check_native.py nog --fix файл.txt   исправить чужие буквы и слова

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


MAP = {
    "nog": [("ңъ", "нъ"), ("ң", "нъ"), ("қ", "к"), ("ғ", "г"), ("ҳ", ""), ("ә", "аь"), ("ө", "оь"), ("ү", "уь"), ("ў", "в"), ("і", "и"), ("ауы", "авы"), ("p", "п")],
    "kum": [("ң", "нг"), ("қ", "къ"), ("ғ", "гъ"), ("ҳ", "гь"), ("ө", "оь"), ("ү", "уь"), ("ә", "е"), ("ҷ", "ч")],
    "krc": [("ң", "нг"), ("қ", "къ"), ("ғ", "гъ"), ("ҳ", "х"), ("ө", "ё"), ("ү", "ю")],
    "crh": [("ı̇", "i"), ("w", "v")], "gag": [("ğ", ""), ("ñ", "n")],
    "kaa": [("ñ", "ń"), ("ğ", "ǵ"), ("ö", "ó"), ("ü", "ú"), ("y ", "y ")],
}
SWAP = {
    "nog": {"маган": "мага", "саган": "сага", "меган": "мага", "хазир": "аьли", "амма": "ама", "емес": "тувыл", "ушын": "уьшин", "менен": "мен", "эмиш": "экен", "анангъ": "ананъ"},
    "kum": {"соңра": "сонг", "сонгра": "сонг", "неше": "нече", "ыссы": "исси", "сага": "сагъа", "мага": "магъа", "су": "сув", "хазир": "гьали", "онынг": "ону", "атамнынг": "атамны", "сенинг": "сени", "менинг": "мени", "бериңиз": "беригиз", "көрмедик": "гёрмедик", "ишлейман": "ишлеймен", "билмейман": "билмеймен"},
    "krc": {"амма": "алай а", "онынг": "аны", "сенинг": "сени", "менинг": "мени", "олар": "ала", "балалар": "сабийле", "янгы": "джангы", "янгъы": "джангы"},
    "crh": {"her": "er", "sonra": "soñ", "sana": "saña", "bana": "maña", "denizge": "deñizge", "deniz": "deñiz", "su": "suv", "soğuq": "suvuq", "benim": "menim", "meniñ": "menim", "ağrıya": "ağıra", "kapalı": "qapalı", "ister": "istey"},
    "gag": {"yeni": "eni", "baba": "boba", "değil": "diil", "iyi": "islää", "haçan": "açan", "anañ": "anan", "bobanın": "bobamın", "oğlum": "oolum", "ben": "bän", "sen": "sän", "onlar": "onnar", "şimdi": "şindi", "yarın": "yaarın"},
    "kaa": {"kelesen": "keleseń"},
}


def fix(lang, text):
    """Чужие буквы и самые частые чужие слова. Грамматику не трогает."""
    def one(m):
        w = m.group(0); lw = low(w, lang)
        if lw not in SWAP.get(lang, {}):
            for a, b in MAP.get(lang, []):
                lw = lw.replace(a, b)
        new = SWAP.get(lang, {}).get(lw, lw)
        if new == low(w, lang):
            return w
        return new[0].upper() + new[1:] if w[0].isupper() else new
    return re.sub(r"[^\W\d_]+", one, text)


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
    if "--fix" in a:
        sys.stdout.write(fix(lang, text)); sys.exit(0)
    errs = check(lang, text)
    for n, w, m in errs: print(f"ОШИБКА строка {n}: {w}. {m}")
    if "--morph" in a: print("Анализатор не знает:", ", ".join(morph(lang, text)) or "всё узнано")
    print(f"Итог: {len(errs)}"); sys.exit(bool(errs))
