"""Шаг 3. Автоматический черновик словаря из базы когнатов.

Для каждого понятия:
1. выбираем корень (группу когнатов) с наибольшим взвешенным покрытием опорных языков;
2. если заметная часть опорных языков остаётся без родного слова, добавляем второй корень;
3. для каждого выбранного корня берём реально существующую форму одного из опорных
   языков, которая в среднем ближе всего к формам остальных (медоид).

Веса языков здесь дегрессивные: квадратный корень из числа носителей. Так большие
языки весят больше малых, но ни одна ветвь не получает большинства.

Результат это сырьё для ручной правки, а не готовый словарь.

Запуск из корня репозитория:  python3 tools/build_lexicon.py
"""
import collections
import math
import os

from common import OUT, by_concept, load_forms, load_languages, write_csv

langs = load_languages()
rows = load_forms()
concepts = by_concept(rows)
ANCHORS = [l for l, v in langs.items() if v["anchor"]]
POP = {l: langs[l]["speakers_mln"] for l in langs}
W_SQRT = {l: math.sqrt(POP[l]) for l in ANCHORS}
W_POP = {l: POP[l] for l in ANCHORS}
W_ONE = {l: 1.0 for l in ANCHORS}

# ---------- запись звука буквами черновика ----------
ORTH = {
    "a": "a", "ɔ": "a", "ɯ": "ı", "ɨ": "ı", "i": "i", "ĭ": "i", "e": "e", "æ": "e", "ɛ": "e",
    "o": "o", "u": "u", "ŭ": "u", "y": "ü", "ø": "ö",
    "j": "y", "ʃ": "ş", "tɕ": "ç", "ʨ": "ç", "tʃ": "ç", "ʥ": "c", "ʒ": "j", "ŋ": "ñ",
    "q": "q", "ɢ": "q", "ɣ": "ğ", "χ": "x", "h": "h", "ð": "z", "θ": "s",
    "w": "v", "v": "v", "gʲ": "g", "lʲ": "l", "+": " ",
}


def spell(segments):
    out = []
    for s in segments:
        s = s.replace("ː", "")
        out.append(ORTH.get(s, s))
    return "".join(out)


# ---------- расстояние между формами ----------
VOW = set("a ɔ ɯ ɨ i ĭ e æ ɛ o u ŭ y ø".split())
NEAR = [
    {"t", "d"}, {"k", "g", "gʲ"}, {"q", "ɢ", "k"}, {"ɢ", "ɣ", "g"}, {"q", "χ"}, {"χ", "h"},
    {"p", "b"}, {"s", "z"}, {"ʃ", "s"}, {"tɕ", "ʨ", "tʃ", "ʃ"}, {"ʥ", "j", "ʒ"}, {"n", "ŋ"},
    {"b", "m"}, {"v", "w", "b"}, {"ð", "z", "d"}, {"θ", "s"}, {"h", "s"}, {"ɣ", "w", "v", "j"},
]
VNEAR = [
    {"a", "ɔ"}, {"e", "æ", "ɛ", "i"}, {"ɯ", "i", "ĭ", "ɨ"}, {"o", "u", "ŭ"}, {"ø", "y"},
    {"ɯ", "u", "ŭ"}, {"i", "y"}, {"a", "ɯ"}, {"o", "ø"}, {"u", "y"}, {"a", "e", "æ"},
]


def norm(s):
    return s.replace("ː", "")


def sub_cost(a, b):
    a, b = norm(a), norm(b)
    if a == b:
        return 0.0
    av, bv = a in VOW, b in VOW
    if av != bv:
        return 1.0
    if av:
        return 0.3 if any(a in g and b in g for g in VNEAR) else 0.6
    return 0.35 if any(a in g and b in g for g in NEAR) else 1.0


def dist(x, y):
    """Взвешенное расстояние Левенштейна, делённое на длину более длинной формы."""
    x = [s for s in x if s != "+"]
    y = [s for s in y if s != "+"]
    n, m = len(x), len(y)
    if not n or not m:
        return 1.0
    d = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][0] = i
    for j in range(1, m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + sub_cost(x[i - 1], y[j - 1]))
    return d[n][m] / max(n, m)


OGHUZ = {"Turkish", "Azeri", "Turkmen"}
BACK = set("a ɯ o u ɔ".split())
EQ = {"ɢ": "q", "æ": "e", "ɛ": "e", "ĭ": "i", "ŭ": "u", "ɔ": "a", "ɨ": "ɯ", "gʲ": "g", "ʨ": "tɕ", "tʃ": "tɕ", "lʲ": "l", "w": "v"}


def eq(s):
    s = s.replace("ː", "")
    return EQ.get(s, s)


def column_form(forms):
    """Поколоночное голосование по выравниванию с дегрессивными весами.

    Возвращает список звуков или None, если выравнивания разной длины.
    """
    alis = {l: r["alignment"] for l, r in forms.items() if r["alignment"]}
    if len(alis) < 2:
        return None
    n = len(next(iter(alis.values())))
    if any(len(a) != n for a in alis.values()):
        return None
    out = []
    for i in range(n):
        votes = collections.Counter()
        for l, a in alis.items():
            votes[eq(a[i])] += W_SQRT[l]
        seg = votes.most_common(1)[0][0]
        if seg not in ("-", "(", ")"):
            out.append(seg)
    # в выравниваниях аффриката записана двумя знаками
    merged = []
    for seg in out:
        if seg == "ʃ" and merged and merged[-1] == "t":
            merged[-1] = "tɕ"
        else:
            merged.append(seg)
    return merged


def apply_rules(segs, forms):
    """Правила черновика 0.1 поверх результата голосования."""
    segs = list(segs)
    if not segs:
        return segs
    # Правило начального согласного: огузское озвончение не принимается,
    # если хотя бы один неогузский опорный язык сохраняет глухой.
    firsts = {l: eq(next((x for x in r["segments"] if x != "+"), "")) for l, r in forms.items()}
    votes = collections.Counter()
    for l, v in firsts.items():
        if l not in OGHUZ:
            votes[v] += W_SQRT[l]
    top = votes.most_common(1)[0][0] if votes else None
    if segs[0] == "d" and top == "t":
        segs[0] = "t"
    if segs[0] == "g" and top in ("k", "q"):
        segs[0] = "k"
    # k и q: в словах с задними гласными пишется q
    if any(x in BACK for x in segs):
        segs = ["q" if x == "k" else x for x in segs]
    else:
        segs = ["k" if x == "q" else x for x in segs]
    return segs


def first_forms(crows, cogset):
    """{язык: запись} только опорные языки, первая форма в группе когнатов."""
    out = {}
    for r in crows:
        if r["cogset"] == cogset and r["lang"] in ANCHORS and r["lang"] not in out and r["segments"]:
            out[r["lang"]] = r
    return out


def medoid(forms, weights):
    best, best_score = None, 1e9
    for l, r in forms.items():
        score = sum(weights[m] * dist(r["segments"], q["segments"]) for m, q in forms.items()) / sum(weights[m] for m in forms)
        # при равенстве предпочитаем форму языка с большим весом
        if score < best_score - 1e-9 or (abs(score - best_score) < 1e-9 and weights[l] > weights[best]):
            best, best_score = l, score
    return best, best_score


def main():
    out = []
    per_lang_dist = {name: collections.defaultdict(list) for name in ("sqrt", "pop", "one")}
    n_pairs = 0
    for cid, crows in sorted(concepts.items(), key=lambda kv: int(kv[0].split("_")[0])):
        gloss = crows[0]["gloss"]
        att = {r["lang"] for r in crows if r["lang"] in ANCHORS}
        if not att:
            continue
        sets = collections.defaultdict(set)
        for r in crows:
            if r["lang"] in ANCHORS:
                sets[r["cogset"]].add(r["lang"])
        wtot = sum(W_SQRT[l] for l in att)
        ranked = sorted(sets, key=lambda k: -sum(W_SQRT[l] for l in sets[k]))
        first = ranked[0]
        cov1 = sum(W_SQRT[l] for l in sets[first]) / wtot
        second, cov2 = None, 0.0
        if cov1 < 0.85:
            rest = [(sum(W_SQRT[l] for l in sets[k] - sets[first]) / wtot, k) for k in ranked[1:]]
            if rest:
                gain, k = max(rest)
                if gain >= 0.12:
                    second, cov2 = k, gain
        if second:
            n_pairs += 1

        def describe(k):
            forms = first_forms(crows, k)
            lang, score = medoid(forms, W_SQRT)
            col = column_form(forms)
            base = col if col else [eq(x) for x in forms[lang]["segments"]]
            word = spell(apply_rules(base, forms))
            if not col:
                word += "*"
            # для сравнения: что выбрал бы расчёт по носителям и по числу языков
            for name, w in (("sqrt", W_SQRT), ("pop", W_POP), ("one", W_ONE)):
                ml, _ = medoid(forms, w)
                for m, q in forms.items():
                    per_lang_dist[name][m].append(dist(forms[ml]["segments"], q["segments"]))
            others = "; ".join(f"{l}:{forms[l]['value']}" for l in ANCHORS if l in forms)
            return word, lang, score, others, forms[lang]["root"]

        w1, l1, s1, o1, r1 = describe(first)
        row = [cid, gloss, w1, langs[l1]["name_ru"], f"{cov1:.0%}", " ".join(sorted(att - sets[first])), r1, o1]
        if second:
            w2, l2, s2, o2, r2 = describe(second)
            row += [w2, langs[l2]["name_ru"], f"{cov2:.0%}", " ".join(sorted(att - sets[first] - sets[second])), o2]
        else:
            row += ["", "", "", "", ""]
        out.append(row)

    write_csv(
        os.path.join(OUT, "lexicon_auto.csv"),
        ["concept", "gloss", "word1", "form_from", "weighted_coverage", "anchors_without", "root", "forms1", "word2", "form2_from", "extra_coverage", "anchors_still_without", "forms2"],
        out,
    )
    print(f"понятий: {len(out)}, из них с парой слов: {n_pairs}")
    print("\nСреднее звуковое расстояние от выбранной формы до формы языка (меньше значит ближе)")
    print("язык | дегрессивные веса | по носителям | все языки поровну")
    table = []
    for l in ANCHORS:
        r = [langs[l]["name_ru"]] + [f"{sum(per_lang_dist[n][l]) / len(per_lang_dist[n][l]):.3f}" for n in ("sqrt", "pop", "one")]
        table.append(r)
        print(" | ".join(r))
    write_csv(os.path.join(OUT, "form_distance_by_weighting.csv"), ["язык", "дегрессивные веса", "по носителям", "все языки поровну"], table)


if __name__ == "__main__":
    main()
