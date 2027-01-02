"""Рецензент перевода НА Orta Türk. Сравнивает исходную фразу и перевод и пишет замечания.

  python3 tools/review.py kk "Мен бұл кітапты оқыған жоқпын." "Men bu kitapnı oqudum."
  python3 tools/review.py --file пары.tsv        строки «код<TAB>язык<TAB>исходное<TAB>перевод»

Проверяет: форму (check_text), потерю «не», числа, ловушки исходного языка, слова из словарика языка.
Строку без пункта ИСПРАВИТЬ оставляют как есть. В проверке модель, которой дали верную строку «на всякий случай»,
портила её чаще, чем улучшала. Строки с конкретным замечанием она исправила в 7 случаях из 8.
"""
import csv, difflib, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from check_text import check, fix, load_stems, low
ROOT = Path(__file__).resolve().parent.parent

NEG = {  # отрицание в исходном языке
    "tr": r"\w+(m[ae]|m[ıiuü])(yor\w*|dı\w*|di\w*|dü\w*|du\w*|y[ae]c\w*|mış\w*|miş\w*|z|zlar|zler|y[ae]n|dan|den)\b|\bdeğil\w*|\byok\b",
    "az": r"\w+m(ır|ir|ur|ür)\w*|\w+m[aə](dı|di|yı|yi|z|yac|yəc|mış|miş|yan|yən|dan|dən)\w*|\bdeyil\w*|\byox\b",
    "tk": r"\w+m(aý|eý|ad|ed|an|än|ez|az)\w*|\bdäl\b|\býok\b|\w+ok\b", "uz": r"\w+ma(y|d|g|s|ng|yd)\w*|\bemas\w*|\byoʻq\b|\byo['’‘]q\b",
    "kk": r"\w+[мбп][ае](й|д|ст|с\b|ған|ген|у)\w*|\bемес\w*|\bжоқ\w*", "ky": r"\w+[бп][аеоө](й|д|ст|с\b|ган|ген|гон|гөн)\w*|\bэмес\w*|\bжок\w*",
    "tt": r"\w+м[аәы](д|й|с|г|м)\w*|\w+ми\b|\bтүгел\w*|\bюк\b", "ba": r"\w+м[аә](н|й|ҫ|ғ|г|ҙ)\w*|\bтүгел\w*|\bюҡ\b",
    "ug": r"\S+(مى|ماي|مەي|مە|ما)(د|ۋ|غ|گ|ي|س)\S*|ئەمەس|يوق"}
NEG_OT = r"\bdegil\w*|\byoq\b|\bhiç\b"
NEG_VERB = re.compile(r"^(\w+?)m[ae](dı|di|du|dü|y|z|ğan|gen|maqda|mekde|$)")
WITHOUT = {"tr": r"s[ıiuü]z", "az": r"s[ıiuü]z", "tk": r"s[yiuü]z", "uz": r"\w{3}siz", "kk": r"с[ыі]з", "ky": r"с[ыиуү]з", "tt": r"с[ыe]з", "ba": r"һ[ыеоө]ҙ"}


def negated(t, stems):
    """Отрицание видно по отдельному слову или по -ma у глагола из словаря."""
    return bool(re.search(NEG_OT, t)) or any((m := NEG_VERB.match(w)) and m.group(1) in stems for w in re.findall(r"\w+", t) if w not in ("amma", "hemme", "alma", "kime", "yeme"))
TRAPS = {
    "ky": [(r"эртең менен", "tañda", "эртең менен это «утром», tañda (sabahda), а не «завтра»"), (r"\bапа\w*", "ana", "апа это мать"), (r"\bжаз(да|ында|ы)?\b", "bahar", "жаз это весна"), (r"\bжай(да|ында)\b", "yaz", "жай это лето")],
    "kk": [(r"таңертең", "tañ", "это «утром»"), (r"\bата(м|сы|ң|лар)?\b", "büyük ata", "ата это дед"), (r"далада|сыртта", "tışarı", "это «на улице»"), (r"жартас\w*", "taş", "жартас это скала, камень")],
    "tk": [(r"\bata(m|sy|ň)?\b", "büyük ata", "ata это дед"), (r"\bkaka\w*", "ata", "kaka это отец")],
    "az": [(r"\byaz(da|ın)?\b", "bahar", "yaz это весна"), (r"\byayda\b", "yaz", "yay это лето"), (r"\bbaba(m|sı)?\b", "büyük ata", "baba это дед"), (r"\bsabah\b", "erteñ", "sabah это «завтра»"), (r"hava gəmi", "uçaq", "воздушное судно, не корабль")],
    "tt": [(r"соңга кал", "keç qal", "это «опоздать»"), (r"\bэне(м|се|ң)?\w*\b|\bэнем\w*", "qardaş", "эне это младший брат, не мама"), (r"\bапа\w*", "apa", "апа это сестра или тётя, не мать"), (r"\bяз\b(?! ?ы)", "bahar", "яз это весна"), (r"\bҗәй\w*", "yaz", "җәй это лето")],
    "ba": [(r"балдар\w*", "ball", "балдар здесь баллы, а дети это балалар"), (r"мохтаж", "muhtaç", "«А Б-ға мохтаж» значит «А нуждается в Б»"), (r"\bяр(ы|ында|ҙар\w*)?\b", "yaqa", "яр это берег"), (r"ялыу\w*", "şikayet", "ялыу это жалоба"), (r"\bапай\w*", "apa", "апай это сестра или тётя"), (r"ғәҙәттә", "adette", "это «обычно»")],
    "uz": [(r"shuning uchun", "onıñ üçün", "это «поэтому», а не «потому что»"), (r"\bkecha\b", "dün", "kecha это «вчера»"), (r"hechqisi yo", "zararı yoq", "это «ничего страшного»")],
    "tr": [(r"başta olmak üzere", "evvel", "«X başta olmak üzere» это «прежде всего X», eñ evvel X"), (r"bu yüzden", "onıñ üçün", "это «поэтому»"), (r"\bbaba\w*", "ata", "baba это отец")], "ug": [(r"مېھمان", "mihman", "гостю нужна пара qonaq (mihman)")]}


ONES = ["", "bir", "iki", "üç", "tört", "beş", "altı", "yedi", "sekiz", "toquz"]
TENS = ["", "on", "yigirmi", "otuz", "qırq", "elli", "altmış", "yetmiş", "seksen", "toqsan"]
WORDS = {str(n): (TENS[n // 10] + " " + ONES[n % 10]).strip() for n in range(1, 100)} | {"100": "yüz", "1000": "miñ"}
STYLE = [(r"[a-zçğşüöıñ]{3,} (ministrlik|mekeme|teşkilat|departament)\b(?! et)", "после названия нужна принадлежность: ministrligi, mekemesi, teşkilatı, departamenti"), (r"\w+l[ae]r[ıi]ñ\b", "-larıñ значит «твои». Родительный падеж множественного числа это -larnıñ, -lerniñ"), (r"\bolaraq\b", "olaraq понятно только огузам. «В качестве» это sıfatında"), (r"\bsebebiyle\b", "sebebiyle турецкая форма. Писать üçün или sebebinden"),
         (r"\bdeyip ayt(dı|maqda|ar)", "«deyip aytdı» можно короче, dedi"), (r"(?<!degil )\bbar (?!edi|bol|ma\b|mı\b|mi\b)[a-zçğşüöıñ]{3,}", "bar перед существительным не ставят. «Имеющий» это -lı или bolğan"),
         (r"\w+m[ae]s[ıi](nı|ni|na|ne)?\b(?<!meselesi)", "имя на -ması, -mesi турецкое. Писать -ğanı или -maq")]


def gloss(lang):
    p = ROOT / "translator" / "glossary" / f"{lang}.csv"
    return list(csv.DictReader(open(p, encoding="utf8"))) if p.exists() else []


INF = re.compile(r"(mak|mek|maq|mək|moq|ыу|еү|әү|ау|у|ү|ю)$")


def review(lang, src, ot, stems=None, levels=False):
    stems = stems or load_stems(); out = []; soft = []
    s, t = src.lower().replace("’", "'").replace("ʻ", "'"), low(ot)
    e, w, u = check(ot, stems)
    names = {x for x in re.findall(r"(?<=\s)[A-ZÇĞŞÜÖİIÑ]\w+", ot) if not any(low(x).startswith(z) for z in stems if len(z) > 3)}
    skip = lambda x: x[1] in names and "алфавита" not in x[2]
    out += [f"{x[1]}: {x[2]}" for x in e if not skip(x)] + [f"{x[1]}: {x[2]}" for x in w if not skip(x)]
    for rx, msg in STYLE:
        if re.search(rx, t): out.append(msg)
    if lang in NEG:
        a, b = bool(re.search(NEG[lang], s.replace("әңгәмә", "")) or re.search(WITHOUT[lang], s) if lang in WITHOUT else re.search(NEG[lang], s)), negated(t, stems)
        if a and not b and not re.search(r"s[ıiuü]z", t): out.append("в исходной фразе есть отрицание, в переводе его нет. Проверь -ma, degil (emes), yoq")
        if b and not a and not re.search(r"s[ıiuü]z", t): out.append("в переводе есть отрицание, которого не видно в исходной фразе. Проверь")
    na, nb = re.findall(r"\d+", src), re.findall(r"\d+", ot)
    na = [n for n in na if not (n not in nb and n in WORDS and WORDS[n] in t)]
    nb = [n for n in nb if n in na or n not in "1 2 3 4 5 6 7 8 9".split()]
    if sorted(na) != sorted(nb): out.append(f"числа не совпадают: {' '.join(na) or 'нет'} и {' '.join(nb) or 'нет'}")
    for rx, need, msg in TRAPS.get(lang, []):
        if re.search(rx, s) and need not in t: out.append(msg + f". Жду в переводе {need}")
    toks = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", s); seen = set()
    for g in gloss(lang):
        verb = g["Orta Türk"].endswith("-"); key = INF.sub("", g["слово"]) if verb else g["слово"]
        if len(key) < 4: continue
        for tok in toks:
            if tok == key or tok.startswith(key) and len(tok) - len(key) <= 6:
                if not verb and re.search(r"(m[ae]k?|m[ae]s[ıi]|maq|mək|ma|moq)$", tok): continue
                if g["Orta Türk"].startswith("-ma"): break
                alts = [low(x.strip("-?")) for x in (g["Orta Türk"], g["запасное"]) if x]
                alts = [a[:-1] if a[-1] in "pqkt" and len(a) > 3 else a for a in alts]
                if alts and not any(a in t for a in alts) and g["значение"] not in seen:
                    seen.add(g["значение"]); out.append(f"{tok} это «{g['значение']}», в словаре {g['Orta Türk']}" + (f" ({g['запасное']})" if g["запасное"] else ""))
                break
    if len(re.findall(r"\w{3,}", s)) >= 6 and len(re.findall(r"\w{3,}", re.sub(r"\([^)]*\)", "", t))) < 0.6 * len(re.findall(r"\w{3,}", s)):
        soft.append("перевод заметно короче исходной фразы. Проверь, не пропущены ли слова")
    u = [x for x in u if not (x[0].isupper() and x[:4].lower() in s)]
    for x in list(u):  # birinci -> birinçi, toñquz -> toñuz
        near = difflib.get_close_matches(low(x), [z for z in stems if len(z) > 4], 1, 0.84)
        if near and not x[0].isupper() and abs(len(near[0]) - len(x)) <= 1:
            out.append(f"{x} похоже на описку, в словаре {near[0]}"); u.remove(x)
    if u: soft.append("слова не из словаря, заменять только если есть слово в словаре: " + ", ".join(u))
    return (list(dict.fromkeys(out)), soft) if levels else list(dict.fromkeys(out + soft))


if __name__ == "__main__":
    a = sys.argv[1:]; st = load_stems()
    if a and a[0] == "--file":
        for l in Path(a[1]).read_text(encoding="utf8").splitlines():
            if l.strip():
                c, lang, src, ot = l.split("\t"); ot = fix(ot, st); r, soft = review(lang, src, ot, st, True)
                print(f"{c} ({lang}): {src}\n  ЧЕРНОВИК: {ot}\n  " + ("ИСПРАВИТЬ: " + "; ".join(r) if r else "НЕ ТРОГАТЬ, замечаний нет") + ("\n  К СВЕДЕНИЮ: " + "; ".join(soft) if soft else ""))
    else:
        t = fix(a[2], st); r, soft = review(a[0], a[1], t, st, True)
        print(t); print("\n".join("ИСПРАВИТЬ. " + x for x in r) or "НЕ ТРОГАТЬ. Замечаний нет, оставь перевод как есть.")
        for x in soft: print("К сведению.", x)
