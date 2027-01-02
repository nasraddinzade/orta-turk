"""Переводит письменный Orta Türk со скобками в устный по language/04-speech.md.

  echo "Men üyge (evge) ketecekmen (baracaqmen)." | python3 tools/to_speech.py
  -> Men üy-evge ketecekmen-baracaqmen.
Имена: окончание один раз, в конце. Глаголы: оба слова целиком. dün (keçe) -> bir kün evvel.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from check_text import SOFT, _suffix_chain, load_stems, low, verb_stems
W = r"[^\W\d_]+"


def stem_of(word, stems, verbs):
    t = low(word)
    for n in range(len(t), 1, -1):
        pre, rest = t[:n], t[n:]
        for c in [pre] + [pre[:-1] + h for h, s in SOFT.items() if s == pre[-1]]:
            if c in stems and _suffix_chain(rest):
                return c, c in verbs and bool(rest)
    return t, False


def speech(text):
    stems, verbs = load_stems(), verb_stems()

    def one(m):
        a, b = m[1], m[2]
        if low(a) == "dün":
            return ("Bir" if a[0].isupper() else "bir") + " kün evvel"
        st, is_verb = stem_of(a, stems, verbs)
        head = a if is_verb or " " in b else (a[0] + st[1:])
        return f"{head}-{b}"
    text = re.sub(rf"({W}) \(([^()]+)\)", one, text)
    return re.sub(r"\b([Kk])öp\b(?!-)", r"\1öp-çoq", text)  # köp в речи всегда пара


if __name__ == "__main__":
    a = [x for x in sys.argv[1:]]
    sys.stdout.write(speech(Path(a[0]).read_text(encoding="utf8") if a else sys.stdin.read()))
