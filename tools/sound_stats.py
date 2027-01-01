"""Шаг 2. Звуки: чем каждый язык систематически отличается от большинства.

Берём группы когнатов, выровненные экспертами по звукам. В каждой позиции
находим звук, который стоит у большинства опорных языков, и считаем, как часто
каждый язык от него отклоняется и на что именно заменяет.

Запуск из корня репозитория:  python3 tools/sound_stats.py
"""
import collections
import os

from common import OUT, load_forms, load_languages, write_csv

langs = load_languages()
rows = load_forms()
ANCHORS = [l for l, v in langs.items() if v["anchor"]]
REPORT = ANCHORS + ["Gagauz", "KaraKalpak", "KarachayBalkar", "Nogai", "Chuvash", "Yakut", "Tuvan"]
POP = {l: langs[l]["speakers_mln"] for l in langs}

VOWELS = set("a e i o u y ø ɯ æ ɛ ɔ ə ɘ ɨ ʉ ɵ ĭ ŭ ɪ ʊ ɒ ɑ".split())


def is_vowel(s):
    return s.rstrip("ː") in VOWELS or s[0] in "aeiouyøɯæɛɔəɘɨʉɵɪʊɒɑ"


def position(i, ali):
    real = [j for j, s in enumerate(ali) if s != "-"]
    if not real:
        return "середина"
    if i == real[0]:
        return "начало"
    if i == real[-1]:
        return "конец"
    return "середина"


def main():
    sets = collections.defaultdict(dict)  # cogset -> lang -> alignment (первая форма)
    for r in rows:
        if r["lang"] in REPORT and r["alignment"] and r["lang"] not in sets[r["cogset"]]:
            sets[r["cogset"]][r["lang"]] = r

    dev = {l: collections.Counter() for l in REPORT}
    total = {l: collections.Counter() for l in REPORT}
    examples = {l: collections.defaultdict(list) for l in REPORT}
    used = 0
    for k, d in sets.items():
        anchors_here = [l for l in ANCHORS if l in d]
        if len(anchors_here) < 7:
            continue
        n = len(d[anchors_here[0]]["alignment"])
        if any(len(d[l]["alignment"]) != n for l in d):
            continue
        used += 1
        for i in range(n):
            col = collections.Counter(d[l]["alignment"][i] for l in anchors_here)
            maj, cnt = col.most_common(1)[0]
            if maj == "-" or cnt < len(anchors_here) / 2:
                continue
            for l in d:
                seg = d[l]["alignment"][i]
                pos = position(i, d[anchors_here[0]]["alignment"])
                kind = "гласный" if is_vowel(maj) else "согласный"
                total[l][(pos, maj)] += 1
                if seg != maj:
                    key = (pos, maj, seg)
                    dev[l][key] += 1
                    if len(examples[l][key]) < 3:
                        ref = next(x for x in anchors_here if d[x]["alignment"][i] == maj)
                        examples[l][key].append(f"{d[l]['value']} ({d[l]['gloss']}; у большинства {d[ref]['value']})")

    out = []
    summary = []
    for l in REPORT:
        alln = sum(total[l].values())
        alld = sum(dev[l].values())
        summary.append([langs[l]["name_ru"], alln, alld, f"{alld / alln:.1%}"])
        for (pos, maj, seg), c in dev[l].most_common(14):
            base = total[l][(pos, maj)]
            if c < 4:
                continue
            out.append([langs[l]["name_ru"], pos, maj, seg, c, base, f"{c / base:.0%}", " / ".join(examples[l][(pos, maj, seg)])])
    write_csv(os.path.join(OUT, "sound_deviations.csv"), ["язык", "позиция", "у большинства", "в языке", "раз", "из", "доля", "примеры"], out)
    write_csv(os.path.join(OUT, "sound_distance_summary.csv"), ["язык", "позиций сравнено", "отклонений", "доля отклонений"], summary)
    print(f"использовано групп когнатов: {used}")
    for s in sorted(summary, key=lambda x: float(x[3].rstrip('%'))):
        print(" | ".join(map(str, s)))
    print()
    for r in out:
        print(" | ".join(map(str, r[:7])), "|", r[7][:110])


if __name__ == "__main__":
    main()
