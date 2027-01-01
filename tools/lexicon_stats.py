"""Шаг 1. Лексика: где тюркский мир един, а где расколот.

Для каждого из 254 базовых понятий считаем, какая группа когнатов (слов общего
происхождения) покрывает сколько языков и сколько носителей. Потом сравниваем
стратегии выбора одного слова на понятие.

Запуск из корня репозитория:  python3 tools/lexicon_stats.py
"""
import collections
import os

from common import OUT, by_concept, load_forms, load_languages, write_csv

langs = load_languages()
rows = load_forms()
concepts = by_concept(rows)

LIVE = [l for l, v in langs.items() if v["speakers_mln"] > 0]
ANCHORS = [l for l, v in langs.items() if v["anchor"]]
REPORT = [l for l, v in langs.items() if v["speakers_mln"] >= 0.1]
POP = {l: langs[l]["speakers_mln"] for l in langs}
TOTAL = sum(POP[l] for l in LIVE)


def cogsets(concept_rows):
    """{группа когнатов: множество живых языков, где она записана как слово для понятия}"""
    d = collections.defaultdict(set)
    for r in concept_rows:
        if POP[r["lang"]] > 0:
            d[r["cogset"]].add(r["lang"])
    return d


def attested(concept_rows):
    return {r["lang"] for r in concept_rows if POP[r["lang"]] > 0}


# ---------- стратегии выбора одного слова ----------

def pick_speakers(cs, att):
    return max(cs, key=lambda k: sum(POP[l] for l in cs[k]))


def pick_languages(cs, att):
    return max(cs, key=lambda k: (len(cs[k]), sum(POP[l] for l in cs[k])))


def pick_double(cs, att):
    """Двойное большинство в духе Ортатюрка: доля языков умножить на долю носителей."""
    npop = sum(POP[l] for l in att) or 1
    nl = len(att) or 1
    return max(cs, key=lambda k: (len(cs[k]) / nl) * (sum(POP[l] for l in cs[k]) / npop))


def pick_maximin(cs, att):
    """Сначала покрыть как можно больше опорных языков, при равенстве больше носителей."""
    return max(cs, key=lambda k: (len(cs[k] & set(ANCHORS)), sum(POP[l] for l in cs[k])))


STRATS = {
    "по носителям": pick_speakers,
    "по числу языков": pick_languages,
    "двойное большинство": pick_double,
    "максимум опорных языков": pick_maximin,
}


def main():
    per_concept = []
    hits = {s: collections.Counter() for s in STRATS}
    hits_pair = collections.Counter()
    denom = collections.Counter()
    split_rows = []
    need_pair = 0
    still_open = 0

    for cid, crows in sorted(concepts.items(), key=lambda kv: int(kv[0].split("_")[0])):
        cs = cogsets(crows)
        att = attested(crows)
        if not cs:
            continue
        gloss = crows[0]["gloss"]
        for l in att:
            denom[l] += 1
        choice = {}
        for s, fn in STRATS.items():
            k = fn(cs, att)
            choice[s] = k
            for l in cs[k]:
                hits[s][l] += 1

        best = choice["максимум опорных языков"]
        anchors_att = att & set(ANCHORS)
        missing = sorted(anchors_att - cs[best])
        # вторая группа когнатов, которая закрывает как можно больше оставшихся опорных языков
        second = None
        if missing:
            rest = {k: v for k, v in cs.items() if k != best}
            if rest:
                second = max(rest, key=lambda k: (len(cs[k] & set(missing)), sum(POP[l] for l in cs[k])))
                if not cs[second] & set(missing):
                    second = None
        covered_pair = set(cs[best]) | (set(cs[second]) if second else set())
        for l in covered_pair:
            hits_pair[l] += 1
        if missing:
            need_pair += 1
            if anchors_att - covered_pair:
                still_open += 1

        def sample(k):
            # показать слово в паре опорных языков
            out = []
            for l in ANCHORS:
                for r in crows:
                    if r["lang"] == l and r["cogset"] == k:
                        out.append(f"{langs[l]['name_ru'][:4]}. {r['value']}")
                        break
            return "; ".join(out[:4])

        reach_pop = sum(POP[l] for l in cs[best]) / sum(POP[l] for l in att)
        per_concept.append(
            [
                cid,
                gloss,
                len(cs),
                crows[[r["cogset"] for r in crows].index(best)]["root"],
                f"{reach_pop:.3f}",
                f"{len(cs[best] & set(ANCHORS))}/{len(anchors_att)}",
                " ".join(missing),
                (crows[[r["cogset"] for r in crows].index(second)]["root"] if second else ""),
                " ".join(sorted(anchors_att - covered_pair)),
            ]
        )
        if missing:
            split_rows.append(
                [
                    gloss,
                    sample(best),
                    ", ".join(langs[l]["name_ru"] for l in missing),
                    sample(second) if second else "",
                    ", ".join(langs[l]["name_ru"] for l in sorted(anchors_att - covered_pair)),
                ]
            )

    write_csv(
        os.path.join(OUT, "concept_coverage.csv"),
        ["concept", "gloss", "n_cognate_sets", "best_root", "share_of_speakers", "anchors_covered", "anchors_missing", "second_root", "anchors_still_missing"],
        per_concept,
    )
    write_csv(
        os.path.join(OUT, "split_concepts.csv"),
        ["понятие", "главное слово (примеры)", "кому не родное", "второе слово (примеры)", "кто остаётся без слова"],
        split_rows,
    )

    # ---------- сводка ----------
    n = len(per_concept)
    unified = sum(1 for r in per_concept if not r[6])
    lines = []
    lines.append(f"понятий с данными: {n}")
    lines.append(f"живых языков: {len(LIVE)}, носителей всего (оценка): {TOTAL:.1f} млн")
    lines.append(f"опорных языков: {len(ANCHORS)} ({', '.join(langs[l]['name_ru'] for l in ANCHORS)})")
    lines.append(f"понятий, где одно слово родное всем опорным языкам: {unified} ({unified / n:.0%})")
    lines.append(f"понятий, где одного слова не хватает: {need_pair} ({need_pair / n:.0%})")
    lines.append(f"  из них не закрываются даже парой слов: {still_open}")
    lines.append("")
    hdr = ["язык", "млн"] + list(STRATS) + ["пара слов"]
    table = []
    for l in sorted(REPORT, key=lambda x: -POP[x]):
        row = [langs[l]["name_ru"], f"{POP[l]:g}"]
        for s in STRATS:
            row.append(f"{hits[s][l] / denom[l]:.0%}")
        row.append(f"{hits_pair[l] / denom[l]:.0%}")
        table.append(row)
    write_csv(os.path.join(OUT, "strategy_coverage.csv"), hdr, table)
    lines.append(" | ".join(hdr))
    for row in table:
        lines.append(" | ".join(row))
    lines.append("")
    for s in STRATS:
        worst = min(ANCHORS, key=lambda l: hits[s][l] / denom[l])
        wavg = sum(POP[l] * hits[s][l] / denom[l] for l in LIVE if denom[l]) / TOTAL
        lines.append(f"{s}: среднее по носителям {wavg:.1%}, худший опорный язык {langs[worst]['name_ru']} {hits[s][worst] / denom[worst]:.0%}")
    worst = min(ANCHORS, key=lambda l: hits_pair[l] / denom[l])
    wavg = sum(POP[l] * hits_pair[l] / denom[l] for l in LIVE if denom[l]) / TOTAL
    lines.append(f"пара слов: среднее по носителям {wavg:.1%}, худший опорный язык {langs[worst]['name_ru']} {hits_pair[worst] / denom[worst]:.0%}")
    text = "\n".join(lines)
    with open(os.path.join(OUT, "lexicon_summary.txt"), "w", encoding="utf8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
