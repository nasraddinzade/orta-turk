"""Переводит письменный Orta Türk со скобками в устный по language/04-speech.md.

  echo "Men üyge (evge) ketecekmen (baracaqmen)." | python3 tools/to_speech.py
  -> Men üy-evge ketecekmen.
Соединяются только живые пары, окончание один раз в конце. У остальных остаётся главное слово. dün (keçe) -> bir kün evvel.
Список того, что стоит перестроить, идёт в stderr.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from check_text import SOFT, _suffix_chain, load_stems, low, verb_stems
LIVE = {"köp", "üy", "nan", "od", "ad", "yahşı", "degil"}
W = r"[^\W\d_]+"


def stem_of(word, stems, verbs):
    t = low(word)
    for n in range(len(t), 1, -1):
        pre, rest = t[:n], t[n:]
        for c in [pre] + [pre[:-1] + h for h, s in SOFT.items() if s == pre[-1]]:
            if c in stems and _suffix_chain(rest):
                return c, c in verbs and bool(rest)
    return t, False


def speech(text, todo=None):
    stems, verbs = load_stems(), verb_stems()

    def one(m):
        a, b = m[1], m[2]
        if low(a) == "dün":
            return ("Bir" if a[0].isupper() else "bir") + " kün evvel"
        st, is_verb = stem_of(a, stems, verbs)
        if st not in LIVE:
            if todo is not None and st != "bar": todo.append("ЗАМЕНИ ЧИСЛОМ erteñ, азербайджанец услышит «рано»" if st == "erteñ" else f"{a} ({b})")
            return a
        head = a[0] + st[1:]
        return f"{head}-{b}"
    text = re.sub(rf"({W}) \(([^()]+)\)", one, text)
    return re.sub(r"\b([Kk])öp\b(?!-)", r"\1öp-çoq", text)  # köp в речи всегда пара


if __name__ == "__main__":
    a, todo = sys.argv[1:], []
    sys.stdout.write(speech(Path(a[0]).read_text(encoding="utf8") if a else sys.stdin.read(), todo))
    if todo: print("Стоит перестроить общими словами: " + ", ".join(dict.fromkeys(todo)), file=sys.stderr)
