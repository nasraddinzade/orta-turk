"""Проверка текста на Orta Türk 0.2.

Ловит то, что можно поймать без понимания смысла: чужие буквы, запрещённые формы,
пропущенные постоянные пары, слова вне словаря. Смысл и выбор времени скрипт не проверяет.

Запуск:
  python3 tools/check_text.py файл.txt
  echo "Men kitap oquymen" | python3 tools/check_text.py
  python3 tools/check_text.py --fix файл.txt     исправить гармонию и апострофы, результат на экран
  python3 tools/check_text.py --self-test

Код выхода 1, если есть ошибки. Предупреждения на код выхода не влияют.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALPHABET = set("abcçdefgğhıijkqlmnñoöprsştuüvyz")
BACK, FRONT = set("aıou"), set("eiöü")
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.U)


def low(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


# постоянные пары: (как узнать главное слово, с чего должно начинаться слово в скобках, подпись)
ALWAYS = [
    (re.compile(r"^degil"), "emes", "degil (emes)"),
    (re.compile(r"^üy(?!ren|ret)"), "ev", "üy (ev)"),
    (re.compile(r"^kece"), "tün", "kece (tün)"),
    (re.compile(r"^dün(ki|den|ge)?$"), "keçe", "dün (keçe)"),
    (re.compile(r"^erteñ"), "yarın", "erteñ (yarın)"),
    (re.compile(r"^qapa(?!q|l)"), "yap", "qapa- (yap-)"),
    (re.compile(r"^rahmet"), "teşekkür", "rahmet (teşekkür)"),
    (re.compile(r"^izle(?!v)"), "ara", "izle- (ara-)"),
    (re.compile(r"^tap(?!ş|s)"), "bul", "tap- (bul-)"),
]

# запрещено вне скобок: (шаблон, что писать, почему)
FORBIDDEN = [
    (r"^(emes|emas|tügil|tüvil|tuvıl|däl|deyil|değil)\w*$", "degil (emes)", "слово «не» пишется только парой"),
    (r"^(bile|bilen|birlen|bilan|menen|minen|bulan)$", "ile", "турок читает как «даже» или «знающий»"),
    (r"^(dep|dip|tip|deb|diye|deye)$", "deyip", "огузы не узнают dep, остальные не узнают diye"),
    (r"^eken\w*$", "emiş или ничего", "турок читает как «когда»"),
    (r"^qayda(n|ğa)?$", "ne yerde", "азербайджанец читает как «правило»"),
    (r"^qaçan$", "ne vaqıt", "турок читает как «убегающий»"),
    (r"^(ben|bana|benim|beni|bende|benden)$", "men, maña, meniñ", "огузская форма"),
    (r"^(var|vardı|varmı)$", "bar", "огузская форма"),
    (r"^yok\w*$", "yoq", "k рядом с o пишется q"),
    (r"^ol(du|dı|maq|acaq|ğan|sa|ma|up|ıp|ur)\w*$", "bol-", "карлуки читают ol- как «умер» или «взял»"),
    (r"^yap(dı|tı|ar|maq|acaq|ıp|ğan|maqda|ma)\w*$", "et- (qıl-)", "у большинства yap- значит «закрывать»"),
    (r"^(çünki|çünkü)$", "sebebi (çünki)", "казахи и киргизы не знают"),
    (r"^(şimdi|indi|häzir|hozir|qazir|azır|hezir)$", "endi", "местное слово"),
    (r"^(nerede|nereye|nereden|harada|nirede|qayerda)$", "ne yerde, ne yerge, ne yerden", "местное слово"),
    (r"^(için|uchun|üşin|öçen|içün)$", "üçün", "местный облик"),
    (r"^(gibi|kimi|kebek|sıyaqtı|yimik)$", "kibi", "местный облик"),
    (r"^(ama|lakin|biraq|biroq|emma)$", "amma", "местный облик"),
    (r"^(evet|hayır|beli|iye|äye|ooba)$", "he, yoq", "местное слово"),
    (r"^(ol|ul|u|al)$", "o", "местоимение «он» пишется o"),
    (r"^(ular\w*|alar(nı|ğa|da|dan)\w*|onlar\w*)$", "olar", "местоимение «они» пишется olar"),
    (r"^(dil|dağ|diş|dört|göz|gel\w*|gün|gör\w*|git\w*|gece)$", "til, tağ, tiş, tört, köz, kel-, kün, kör-, ket-, kece",
     "огузское озвончение начала слова"),
    (r"^(jol|jıl|jer|jaqsı|joq|jaña|bas|tas|bes|üş)$", "yol, yıl, yer, yahşı, yoq, yeñi, baş, taş, beş, üç", "казахский облик"),
    (r"^(kil\w*|min|sin|biş|ike|tel|bul\w+)$", "kel-, men, sen, beş, iki, til, bol-", "татарский облик"),
    (r"^(bola|ota|ona|yomon|bosh|tosh|non|kitob)$", "bala, ata, ana, yaman, baş, taş, nan, kitap", "узбекский облик"),
]
FORBIDDEN += [
    (r"^\w{2,}[ıiuü]ñ[ıiuü]$", "-ıñnı", "«твой» в винительном это kitabıñnı, формы kitabıñı нет"),
    (r"^\w{2,}[ıiuü][mñ][ıiuü]z[ıiuü]$", "-ımıznı, -ıñıznı", "«наш, ваш» в винительном с -nı"),
    (r"^(bile|kele|kete|ala|bara|qala|oquy|yaza|işley|söyley|yaşay)(sen|men|miz|siz)$", "-ersen, -armen", "bilesen вместо bilersen, пропущено -r"),
    (r"^(bizim|sizim)$", "bizniñ, sizniñ", "огузская форма"),
    (r"^dava(nı|nıñ|ğa|da|dan|sı|lar\w*)?$", "derman (darı)", "турок читает «судебный иск»"),
    (r"^\w*[tkpqçş]t[ıiuü](m|ñ|q|k|lar|ler|ñız|ñiz)?$", "-dı", "первый согласный окончания не меняется, ketdi"),
]
FORBIDDEN = [(re.compile(p), fix, why) for p, fix, why in FORBIDDEN]
FORBIDDEN_OK = {"alt", "astı", "üstü", "artı", "altı"}

# предупреждения: может быть верно, но чаще ошибка
WARN = [
    (re.compile(r"^hazır\w*$"), "если смысл «сейчас», писать endi. В смысле «готов» можно"),
    (re.compile(r"^burun$"), "если смысл «раньше», писать evvel. В смысле «нос» можно"),
    (re.compile(r"^erte$"), "«завтра» пишется erteñ (yarın). erte читают как «рано»"),
    (re.compile(r"^ot$"), "ot это «трава». «Огонь» пишется od"),
    (re.compile(r"^at(ı|ım|ıñ)$"), "at это «лошадь». «Имя» пишется ad"),
    (re.compile(r"^\w{2,}(?<!d)(adı|edi|aydı|eydi|ydı|ydi|aydu|edu)$"),
     "похоже на настоящее время на -adı. Писать -maqda, -ar или -acaq"),
    (re.compile(r"^\w{3,}(?<!e)(mış|miş|muş|müş)\w*$"),
     "похоже на время на -mış. Писать -ğan, для пересказа emiş"),
    (re.compile(r"^\w+(yor|yur|yör|yür)\w*$"), "похоже на турецкое настоящее на -yor. Писать -maqda"),
    (re.compile(r"^\w+(yap|yatır|watidu|yär|ýar)\w*$"), "похоже на местное настоящее время. Писать -maqda"),
    (re.compile(r"^(?!\w+(?:maqda|mekde)(?:men|sen|miz|siz)$)\w{2,}(aman|emen|ymen|ymın|ymin|amın|emin|aymız|eymiz|amız|emiz|asıñ|esiñ|ysıñ|ysiñ)$"),
     "похоже на местное настоящее время (keleman, kelemin, oquymın). Писать -maqdamen, -armen или -acaqmen"),
    (re.compile(r"^j\w+$"), "j бывает только в заимствованиях. В тюркском корне в начале пишется y или c"),
]
WARN_OK = {"altmış", "yetmiş", "yemiş", "qamış", "kümüş", "tanış", "emiş", "yumuş", "edi", "qadı", "adı", "yedi"}

FUNCTION = set("""men sen o biz siz olar bu şu öz kim ne meniñ seniñ onıñ bizniñ sizniñ olarnıñ meni seni onı bizni
sizni olarnı maña saña oña bizge sizge olarğa mende sende onda bizde sizde olarda menden senden ondan bizden sizden
olardan bular bunıñ bunı buña bunda bundan şunı şunda mı mi mu mü da de edi edim ediñ edik ediñiz ediler emiş bar yoq
degil ve hem ya amma eger ki ile üçün kibi qadar soñ evvel endi bek tek bütün her hiç eñ he kerek birge haqqında
yerde yerge yerden vaqıt neçe neçik qaysı sağ selam""".split())


def load_stems():
    stems = set()
    path = ROOT / "translator" / "lexicon.json"
    if not path.exists():
        return stems
    stems |= {"resm", "oğl", "burn", "ağz", "boyn", "köñl"}  # основы с выпавшим гласным
    for e in json.loads(path.read_text(encoding="utf8"))["entries"]:
        for field in (e["word"], e["spare"]):
            for part in re.split(r"[,\s]+", field):
                part = low(part.strip("-?"))
                if len(part) >= 2 and set(part) <= ALPHABET | {"-"}:
                    stems.add(part)
    return stems


SOFT = {"p": "b", "q": "ğ", "k": "g", "t": "d"}

SUFFIXES = set("""lar ler nıñ niñ nuñ nüñ nı ni nu nü ğa ge da de dan den nda nde ndan nden na ne
ım im um üm ıñ iñ uñ üñ sı si su sü ımız imiz umuz ümüz mız miz muz müz ıñız iñiz uñuz üñüz ñız ñiz ñuz ñüz
ları leri men sen siz lıq lik luq lük lığ lig luğ lüg lı li lu lü sız suz süz çı çi çu çü daş deş ki ça çe hana
ınçı inçi unçu ünçü nçı nçi nçu nçü maq mek maqda mekde mağ meg ar er ır ir ur ür maz mez ma me dı di du dü
dım dim dum düm dıñ diñ duñ düñ dıq dik duq dük ğan gen acaq ecek acağ eceg yacaq yecek yacağ yeceg sa se sam sem
sañ señ saq sek sın sin sun sün ayıq eyik yıq yik ayın eyin yın yin ıp ip up üp ğanda gende ğandan genden
mazdan mezden ıl il ul ül ın in un ün dır dir dur dür ış iş uş üş la le lan len laş leş""".split())
ONE = set("mñqkrnltpşyaeıiuü")


def _suffix_chain(rest, many=5, single=2):
    """Можно ли разобрать остаток слова на цепочку известных окончаний."""
    if not rest:
        return True
    if many == 0:
        return False
    for n in range(min(6, len(rest)), 1, -1):
        if rest[:n] in SUFFIXES and _suffix_chain(rest[n:], many - 1, single):
            return True
    return single > 0 and rest[0] in ONE and _suffix_chain(rest[1:], many - 1, single - 1)


def known(tok, stems):
    """Грубая проверка: слово есть в словаре или это основа из словаря с цепочкой окончаний."""
    if tok in FUNCTION or tok in stems:
        return True
    for part in tok.split("-"):
        if part != tok and not known(part, stems):
            return False
    if "-" in tok:
        return True
    for n in range(len(tok) - 1, 1, -1):
        pre, rest = tok[:n], tok[n:]
        cands = [pre] + [pre[:-1] + h for h, soft in SOFT.items() if soft == pre[-1]]
        if any(c in stems for c in cands) and _suffix_chain(rest):
            return True
    return False


INVARIANT = ("men", "sen", "miz", "siz")
HIGH = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}


def harmony_break(tok, stems):
    """Окончание не того ряда: bolmez, bolseñ, oynamaqdaler. Возвращает плохое окончание или None."""
    for n in range(len(tok) - 1, 1, -1):
        pre, rest = tok[:n], tok[n:]
        cands = [pre] + [pre[:-1] + h for h, soft in SOFT.items() if soft == pre[-1]]
        if not any(c in stems for c in cands) or not _suffix_chain(rest):
            continue
        for inv in INVARIANT:
            if rest.endswith(inv) and len(rest) >= len(inv) and not (inv == "siz" and rest == "siz"):
                rest = rest[:-len(inv)]
                break
        vs = [c for c in pre if c in BACK | FRONT]
        if not vs or not rest:
            return None
        row = BACK if vs[-1] in BACK else FRONT
        if any(c in BACK | FRONT and c not in row for c in rest):
            return tok[n:]
        prev = vs[-1]
        for c in rest:
            if c in "ıiuü" and c != HIGH[prev]:
                return tok[n:]
            if c in BACK | FRONT:
                prev = c
        return None
    return None


def reharmonize(tok, stems, single=2):
    """Переписывает гласные окончаний по гармонии, если основа есть в словаре. Иначе возвращает слово как есть."""
    if tok in FUNCTION or tok in stems:
        return tok
    verbs = verb_stems()
    for n in range(len(tok) - 1, 1, -1):
        pre, rest = tok[:n], tok[n:]
        cands = [pre] + [pre[:-1] + h for h, soft in SOFT.items() if soft == pre[-1]]
        if not any(c in stems for c in cands) or not _suffix_chain(rest, single=single):
            continue
        if not any(c in verbs for c in cands):  # имя: короткие основы и глагольные суффиксы не подходят
            if len(pre) < 3 or not _suffix_chain(rest, single=0) and not re.fullmatch(r"\w*[mñıiuüae]", rest):
                continue
        tail = ""
        for inv in INVARIANT:
            if rest.endswith(inv) and not (inv == "siz" and rest == "siz"):
                rest, tail = rest[:-len(inv)], inv
                break
        vs = [c for c in pre if c in BACK | FRONT]
        if not vs:
            return tok
        prev, out = vs[-1], ""
        for c in rest:
            if c in "ıiuü":
                c = HIGH[prev]
            elif c in "ae":
                c = "a" if prev in BACK else "e"
            elif c in "qk":
                c = "q" if prev in BACK else "k"
            if c in BACK | FRONT:
                prev = c
            out += c
        return pre + out + tail
    return tok


def attach(stem, suf):
    """Присоединяет окончание: гармония, стечение гласных, озвончение q и k."""
    st, suf = low(stem), low(suf)
    V = BACK | FRONT
    if st[-1] in V and suf[0] in V:
        suf = suf[1:] if re.fullmatch(r"[ae]r\w*|[ıiuü]p|[ıiuü]n?\w{0,2}", suf) else "y" + suf
    elif suf[0] in V and st[-1] in "qk" and len(st) > 2:
        st = st[:-1] + SOFT[st[-1]]
    prev = [c for c in st if c in V][-1]
    out, inv = "", next((i for i in INVARIANT if suf.endswith(i) and suf != "siz"), "")
    body = suf[:len(suf) - len(inv)] if inv else suf
    for c in body:
        if c in "ıiuü":
            c = HIGH[prev]
        elif c in "ae":
            c = "a" if prev in BACK else "e"
        elif c in "qk":
            c = "q" if prev in BACK else "k"
        elif c in "ğg":
            c = "ğ" if prev in BACK else "g"
        if c in V:
            prev = c
        out += c
    res = st + out + inv
    return res[0].upper() + res[1:] if stem[0].isupper() else res


FIXED_WORDS = {"künki", "dünki", "ruhi", "ruhiy"}  # -ki и -i прилагательного не меняются


def fix(text, stems=None):
    """Безопасные исправления: апостроф перед окончанием, гармония, кетти -> кетди. Смысл не трогает."""
    stems = load_stems() if stems is None else stems
    text = re.sub(r"(?<=[^\W\d_])['’ʼ](?=[^\W\d_])", "", text)
    text = re.sub(r"(acaq|ecek|maqda|mekde|ğan|gen)(m|s)[ıuü]z\b", r"\1\2iz", text)
    text = re.sub(r"(acaq|ecek|maqda|mekde|ğan|gen)(m|s)an\b", r"\1\2en", text)

    # ket- (bar-)ar -> keter (barar). avul (köy)da -> avulda (köyde)
    L = r"[^\W\d_]"
    text = re.sub(rf"({L}+)-? \(({L}+)-?\)-?({L}+)", lambda m: f"{attach(m[1], m[3])} ({attach(m[2], m[3])})", text)
    text = re.sub(rf"({L}+)-({L}+) \(({L}+)-\2\)", lambda m: f"{attach(m[1], m[2])} ({attach(m[3], m[2])})", text)

    def one(m):
        w = m.group(0)
        t = low(w)
        if t in FIXED_WORDS:
            return w
        if set(t) - ALPHABET - {"-"} or (len(w) > 1 and w[:2].isupper()):
            return w
        m2 = re.fullmatch(r"(\w*[tkpqçş])t([ıiuü](?:m|ñ|q|k|lar|ler|ñız|ñiz)?)", t)
        if m2 and m2.group(1) in verb_stems():
            t = m2.group(1) + "d" + m2.group(2)
        new = "-".join(reharmonize(x, stems, 0 if w[0].isupper() else 2) for x in t.split("-")) if "-" not in t or t not in stems else t
        if new == low(w):
            return w
        return {"i": "İ", "ı": "I"}.get(new[0], new[0].upper()) + new[1:] if w[0].isupper() else new

    return WORD.sub(one, text)


_VERBS = None


def verb_stems():
    global _VERBS
    if _VERBS is None:
        _VERBS = _verb_stems()
    return _VERBS


def _verb_stems():
    path = ROOT / "translator" / "lexicon.json"
    out = set()
    if path.exists():
        for e in json.loads(path.read_text(encoding="utf8"))["entries"]:
            for field in (e["word"], e["spare"]):
                for part in field.split():
                    if part.endswith("-"):
                        out.add(low(part[:-1]))
    return out


def tokens(text):
    """Слова с пометкой, стоит ли слово в скобках, и номером строки."""
    out = []
    for ln, line in enumerate(text.splitlines(), 1):
        depth, pos = 0, 0
        for m in re.finditer(r"[()]|" + WORD.pattern, line):
            s = m.group(0)
            if s == "(":
                depth += 1
            elif s == ")":
                depth = max(0, depth - 1)
            else:
                out.append({"raw": s, "tok": low(s), "paren": depth > 0, "line": ln,
                            "cap": s[0].isupper() and m.start() > 0 and line[:m.start()].rstrip()[-1:] not in ".!?«\"|"})
    return out


TORN = re.compile(r"\([^()]*\)[a-zçğışöüñ]+", re.I)


def first_mentions(text):
    """Обычные пары, которые при первом появлении стоят без запасного слова."""
    path = ROOT / "translator" / "lexicon.json"
    lex = {}
    for e in json.loads(path.read_text(encoding="utf8"))["entries"]:
        w = low(e["word"].strip("-"))
        if " " not in w and len(w) > 2:
            lex.setdefault(w, []).append(low(e["spare"].strip("-")) if e["spare"] else "")
    out, seen, toks = [], set(), tokens(text)
    for i, t in enumerate(toks):
        if t["paren"] or t["cap"]:
            continue
        for n in range(len(t["tok"]), 2, -1):
            pre, rest = t["tok"][:n], t["tok"][n:]
            hit = next((c for c in [pre] + [pre[:-1] + h for h, soft in SOFT.items() if soft == pre[-1]] if c in lex), None)
            if hit and _suffix_chain(rest):
                if hit not in seen and all(lex[hit]):  # у слова нет значения без пары
                    nxt = toks[i + 1] if i + 1 < len(toks) else None
                    if not (nxt and nxt["paren"]):
                        out.append((t["line"], t["raw"], lex[hit][0]))
                seen.add(hit)
                break
    return out


def check(text, stems=None):
    stems = load_stems() if stems is None else stems
    verbs = verb_stems()
    errors, warns, unknown = [], [], []
    toks = tokens(text)
    for ln, line in enumerate(text.splitlines(), 1):
        for m in TORN.finditer(line):
            errors.append((ln, m.group(0), "окончание оторвано скобкой. Писать avulda (köyde)"))
    for i, t in enumerate(toks):
        tok, ln = t["tok"], t["line"]
        bad = sorted(set(tok) - ALPHABET - {"-"})
        if bad:
            errors.append((ln, t["raw"], f"буквы вне алфавита: {' '.join(bad)}"))
            continue
        if t["paren"]:
            continue
        for rx, fix, why in FORBIDDEN:
            if rx.match(tok) and tok not in FORBIDDEN_OK:
                errors.append((ln, t["raw"], f"писать {fix}. Причина: {why}"))
                break
        else:
            for rx, spare, label in ALWAYS:
                if rx.match(tok):
                    nxt = toks[i + 1] if i + 1 < len(toks) else None
                    if not (nxt and nxt["paren"] and nxt["tok"].startswith(spare)):
                        errors.append((ln, t["raw"], f"постоянная пара {label}: после слова нужно запасное в скобках"))
                    break
            past_of_known_verb = tok[-2:] in ("dı", "di", "du", "dü") and tok[:-2] in verbs
            if tok not in WARN_OK and not past_of_known_verb:
                for rx, msg in WARN:
                    if rx.match(tok):
                        warns.append((ln, t["raw"], msg))
                        break
            v = set(tok) & (BACK | FRONT)
            if "k" in tok and v and v <= BACK and not t["cap"] and not known(tok, stems):
                warns.append((ln, t["raw"], "k в слове с задними гласными. В тюркском корне здесь q"))
            if re.search(r"[eiöü][^aeıioöuü]*ı", tok):
                warns.append((ln, t["raw"], "ı после переднего гласного. По гармонии здесь i или ü"))
            hb = harmony_break(tok, stems) if tok not in FUNCTION and tok not in stems and tok not in FIXED_WORDS else None
            if hb and not t["cap"]:
                warns.append((ln, t["raw"], f"окончание -{hb} не по гармонии с последним гласным основы"))
            if "q" in tok and v and v <= FRONT:
                warns.append((ln, t["raw"], "q в слове с передними гласными. В тюркском корне здесь k"))
            if not t["cap"] and not known(tok, stems):
                unknown.append(t["raw"])
    return errors, warns, sorted(set(unknown), key=low)


def report(text):
    errors, warns, unknown = check(text)
    for ln, w, msg in errors:
        print(f"ОШИБКА  строка {ln}: {w}. {msg}")
    for ln, w, msg in warns:
        print(f"ВНИМАНИЕ строка {ln}: {w}. {msg}")
    if unknown:
        print("Слова вне словаря (проверь, что построены по правилам): " + ", ".join(unknown))
    print(f"Итог: ошибок {len(errors)}, предупреждений {len(warns)}, слов вне словаря {len(unknown)}")
    return len(errors)


SELF_TEST = [
    ("Men kitap oqumaqdamen.", 0),
    ("Bu meniñ üyüm (evim) degil (emes).", 0),
    ("Bu meniñ üyüm degil.", 2),
    ("Men dostum bilen keldim.", 1),
    ("Ol kitap emes.", 2),
    ("Män wätän xalq.", 3),
    ("Erteñ biz ketecekmiz.", 1),
    ("Sen qayda yaşamaqdasen?", 1),
    ("O muallim oldu.", 1),
    ("Ben geldim.", 2),
    ("Dün (keçe) kece (tün) yağmur yağdı.", 0),
    ("Dünya büyük.", 0),
    ("Adresiñi yaz.", 1),
    ("Adresiñni yaz.", 0),
    ("O dava keltirdi.", 1),
    ("Davam et, davalan.", 0),
    ("Bizim avul (köy)da mektep bar.", 2),
    ("O ketti.", 1),
    ("Sen yaza bilesen mi?", 1),
    ("Sen yaza bilersen mi? Men hastamen.", 0),
    ("Altı at keldi.", 0),
    ("Yapıq qapalı qapı.", 0),
]
SELF_TEST_WARN = [("Sözüñni kördim.", 2), ("Sözüñnü kördüm, üyüñ (eviñ) güzel.", 0), ("Bu yerde çekmek bolmez.", 1), ("Balalar oynamaqdaler.", 1), ("Eger bolseñ, kel.", 1),
                  ("Balalar oynamaqdalar, biz baqacaqmiz, olar keterler, sen hastasen.", 0)]
SELF_TEST_UNKNOWN = ("Anam laboratoriyada işlemekde, prezident kitaphanağa keldi.", ["laboratoriyada"])


def self_test():
    stems = load_stems()
    bad = 0
    for text, want in SELF_TEST:
        got = len(check(text, stems)[0])
        ok = got == want
        bad += not ok
        print(("верно " if ok else "НЕ ТАК") + f"  ошибок {got}, ожидалось {want}: {text}")
    for text, want in SELF_TEST_WARN:
        got = len(check(text, stems)[1])
        bad += got != want
        print(("верно " if got == want else "НЕ ТАК") + f"  предупреждений {got}, ожидалось {want}: {text}")
    for text, want in SELF_TEST_FIX:
        got = fix(text, stems)
        bad += got != want
        print(("верно " if got == want else "НЕ ТАК") + f"  исправлено: {got}")
    text, want = SELF_TEST_UNKNOWN
    got = check(text, stems)[2]
    ok = got == want
    bad += not ok
    print(("верно " if ok else "НЕ ТАК") + f"  слова вне словаря {got}, ожидалось {want}")
    print(f"самопроверка: {len(SELF_TEST) + len(SELF_TEST_WARN) + len(SELF_TEST_FIX) + 1 - bad} из {len(SELF_TEST) + len(SELF_TEST_WARN) + len(SELF_TEST_FIX) + 1}")
    return bad


SELF_TEST_FIX = [
    ("Biz baracaqmız, media devlete mensüp, olar konsert beracaq.", "Biz baracaqmiz, media devlete mensüp, olar konsert berecek."),
    ("O her kün işge ket- (bar-)ar.", "O her kün işge keter (barar)."),
    ("O maña hiç ne söyle- (ayt-)medi.", "O maña hiç ne söylemedi (aytmadı)."),
    ("Biz olarnı küt- (bekle-)dik.", "Biz olarnı kütdük (bekledik)."),
    ("Anam dükan (magazin)dan süt aldı.", "Anam dükandan (magazinden) süt aldı."),
    ("Biz erteñ (yarın) qayt- (dön-)acaqmiz.", "Biz erteñ (yarın) qaytacaqmiz (dönecekmiz)."),
    ("Men onı kördim, o ketti.", "Men onı kördüm, o ketdi."),
    ("Bu yerde çekmek bolmez, resmiñnı, oyunı.", "Bu yerde çekmek bolmaz, resmiñni, oyunu."),
    ("Balalar oynamaqdaler, biz baqacaqmiz.", "Balalar oynamaqdalar, biz baqacaqmiz."),
    ("Evropa'da yarış bolacaq.", "Evropada yarış bolacaq."),
    ("Men hastamen, kitabıñnı oqudum, üyümüzge keliñiz.", "Men hastamen, kitabıñnı oqudum, üyümüzge keliñiz."),
]

if __name__ == "__main__":
    if "--fix" in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        sys.stdout.write(fix(Path(args[0]).read_text(encoding="utf8") if args else sys.stdin.read()))
        sys.exit(0)
    if "--self-test" in sys.argv:
        sys.exit(1 if self_test() else 0)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    text = Path(args[0]).read_text(encoding="utf8") if args else sys.stdin.read()
    if "--pairs" in sys.argv:
        for ln, w, sp in first_mentions(text):
            print(f"строка {ln}: {w} впервые без запасного слова ({sp})")
    sys.exit(1 if report(text) else 0)
