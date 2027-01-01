"""Оценка ответов агентов-читателей.

Читает сырые ответы из validation/simulation/raw/*.json и считает:
- понимание связного текста по смысловым единицам;
- долю слов по пометкам R, U, G, X;
- понимание отдельных фраз по чертам и вариантам (A и B) в разрезе ветвей.

Запуск из корня репозитория:  python3 tools/sim_score.py
"""
import collections
import glob
import json
import os
import re

from common import ROOT, write_csv
from sim_materials import FEATURES, SPEAKERS, TEXT, WORDKEY

SIM = os.path.join(ROOT, "validation", "simulation")
RAW = os.path.join(SIM, "raw")
ORDER = json.load(open(os.path.join(SIM, "item_order.json"), encoding="utf8"))

GROUPS = [
    ("огузские", ["tr", "az", "tk", "gag"]),
    ("карлукские", ["uz", "ug"]),
    ("кыпчакские", ["kk", "ky", "kaa", "nog", "tt", "ba", "crh", "kum", "krc"]),
    ("контроль", ["cv", "sah", "tyv"]),
]
NAME = {s[0]: s[1] for s in SPEAKERS}
FEAT = {f[0]: f for f in FEATURES}


def clean(ru):
    """Убираем то, что агент оставил непонятым в квадратных скобках."""
    return re.sub(r"\[[^\]]*\]", " ", (ru or "").lower().replace("ё", "е"))


def units_score(ru, units):
    t = clean(ru)
    hit = []
    for u in units:
        u = u.replace("ё", "е")
        if u.startswith("!"):
            # запретная единица: ни одно из слов не должно встретиться
            bad = [x.lstrip("!") for x in u.split("|")]
            hit.append(not any(re.search(x, t) for x in bad))
        else:
            hit.append(bool(re.search(u, t)))
    return sum(hit) / len(hit), [u for u, h in zip(units, hit) if not h]


def load():
    data = {}
    for p in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        code = os.path.basename(p)[:-5]
        data[code] = json.load(open(p, encoding="utf8"))
    return data


def main():
    data = load()
    if not data:
        print("нет ответов в", RAW)
        return
    text_key = {c: (s, u) for c, s, u in TEXT}
    item_key = {}
    for o in ORDER:
        f = FEAT[o["feature"]]
        sent, units, time, kind = f[5] if o["variant"] == "A" else f[6]
        item_key[o["id"]] = (o["feature"], o["variant"], sent, units, time, kind)

    # ---------- часть 1 ----------
    rows1, detail1, low = [], [], []
    for code, _, _ in [(s[0], s[1], s[2]) for s in SPEAKERS]:
        if code not in data:
            continue
        d = data[code]
        scores, cats, conf = {}, collections.Counter(), []
        for e in d.get("part1", []):
            if e.get("id") not in text_key:
                continue
            sc, miss = units_score(e.get("ru", ""), text_key[e["id"]][1])
            scores[e["id"]] = sc
            conf.append(float(e.get("confidence", 0) or 0))
            for w in e.get("words", []):
                cats[str(w.get("cat", "")).strip().upper()[:1]] += 1
            detail1.append([NAME[code], e["id"], f"{sc:.2f}", e.get("confidence", ""), e.get("ru", ""), "; ".join(miss)])
            if sc < 0.7:
                low.append((NAME[code], e["id"], sc, e.get("ru", ""), miss))
        g = [v for k, v in scores.items() if k.startswith("G")]
        u = [v for k, v in scores.items() if k.startswith("U")]
        n = sum(cats[c] for c in "RUGX") or 1
        rows1.append([
            NAME[code],
            f"{sum(g) / len(g):.0%}" if g else "",
            f"{sum(u) / len(u):.0%}" if u else "",
            f"{sum(conf) / len(conf):.0f}" if conf else "",
            f"{cats['R'] / n:.0%}", f"{cats['U'] / n:.0%}", f"{cats['G'] / n:.0%}", f"{cats['X'] / n:.0%}",
            d.get("overall", {}).get("ease_1_to_5", ""),
        ])
    write_csv(os.path.join(SIM, "results_text.csv"),
              ["язык", "рассказ, смысл", "декларация, смысл", "уверенность", "слова родные", "слова узнанные", "слова по догадке", "слова непонятые", "лёгкость 1-5"], rows1)
    write_csv(os.path.join(SIM, "results_text_sentences.csv"),
              ["язык", "фраза", "балл", "уверенность", "пересказ агента", "не найдено"], detail1)

    # ---------- часть 2 ----------
    ok = collections.defaultdict(dict)  # (feature, variant) -> code -> (full, parts)
    detail2 = []
    for code in data:
        for e in data[code].get("part2", []):
            if e.get("id") not in item_key:
                continue
            fid, var, sent, units, time, kind = item_key[e["id"]]
            sc, miss = units_score(e.get("ru", ""), units)
            t = str(e.get("time", "")).strip().lower()
            k = str(e.get("kind", "")).strip().lower()
            t_ok = True if time is None else t in time
            k_ok = True if kind is None else k == kind
            full = sc == 1.0 and t_ok and k_ok
            ok[(fid, var)][code] = full
            why = []
            if miss:
                why.append("нет: " + ", ".join(miss))
            if not t_ok:
                why.append(f"время {t}")
            if not k_ok:
                why.append(f"вид {k}")
            detail2.append([NAME[code], fid, var, sent, "да" if full else "нет", e.get("confidence", ""), e.get("ru", ""), "; ".join(why)])
    write_csv(os.path.join(SIM, "results_items.csv"),
              ["язык", "черта", "вариант", "фраза", "понято", "уверенность", "пересказ агента", "что не так"], detail2)

    rows2 = []
    for f in FEATURES:
        fid, title, a_lab, b_lab, orta = f[0], f[1], f[2], f[3], f[4]
        for var, lab in (("A", a_lab), ("B", b_lab)):
            row = [fid, title, lab, "да" if var == orta else ""]
            for gname, codes in GROUPS:
                got = [ok[(fid, var)].get(c) for c in codes if c in data and c in ok[(fid, var)]]
                row.append(f"{sum(got)}/{len(got)}" if got else "")
            miss = [NAME[c] for g, codes in GROUPS[:3] for c in codes if c in ok[(fid, var)] and not ok[(fid, var)][c]]
            row.append(", ".join(miss))
            rows2.append(row)
    write_csv(os.path.join(SIM, "results_features.csv"),
              ["черта", "что проверяется", "вариант", "выбран в 0.1"] + [g for g, _ in GROUPS] + ["кто не понял (без контроля)"], rows2)

    # ---------- слова первой части: ложные друзья и непонятые ----------
    wrows, mis = [], collections.defaultdict(list)
    unk = collections.defaultdict(list)
    for code in [x[0] for x in SPEAKERS]:
        if code not in data:
            continue
        for e in data[code].get("part1", []):
            for w in e.get("words", []):
                word = re.sub(r"[().,«»!?:;]", "", str(w.get("w", ""))).strip().lower().replace("i̇", "i")
                key = WORDKEY.get(word)
                if not key:
                    continue
                cat = str(w.get("cat", "")).strip().upper()[:1]
                ru = str(w.get("ru", "") or "")
                good = bool(re.search(key.replace("ё", "е"), clean(ru)))
                if cat == "X" or (not ru.strip()):
                    status = "не понял"
                    unk[word].append(NAME[code])
                elif good:
                    status = "верно"
                else:
                    status = "ложно" if cat in ("R", "U") else "неверная догадка"
                    mis[word].append(f"{NAME[code]}: {ru.strip()[:40]}")
                wrows.append([NAME[code], e["id"], word, cat, w.get("native_word", ""), ru, status])
    write_csv(os.path.join(SIM, "results_words.csv"), ["язык", "фраза", "слово", "пометка агента", "родное слово", "как понял", "оценка"], wrows)
    agg = []
    main_langs = [NAME[c] for g, codes in GROUPS[:3] for c in codes]
    for word in WORDKEY:
        m = [x for x in mis[word] if x.split(":")[0] in main_langs]
        u = [x for x in unk[word] if x in main_langs]
        if m or u:
            agg.append([word, len(m), "; ".join(m), len(u), ", ".join(u)])
    agg.sort(key=lambda r: -(r[1] * 2 + r[3]))
    write_csv(os.path.join(SIM, "results_problem_words.csv"), ["слово", "понято неверно, языков", "кто и как понял", "не понято, языков", "кто не понял"], agg)
    print("\nПРОБЛЕМНЫЕ СЛОВА ТЕКСТА (15 основных языков)")
    for r in agg:
        print(f"{r[0]} | неверно {r[1]}: {r[2][:230]} | не понято {r[3]}: {r[4]}")

    # ---------- вывод ----------
    print(f"ответов: {len(data)} из {len(SPEAKERS)}")
    print("\nЧАСТЬ 1")
    for r in rows1:
        print(" | ".join(map(str, r)))
    print("\nЧАСТЬ 2")
    for r in rows2:
        print(" | ".join(map(str, r)))
    print(f"\nФраз части 1 с баллом ниже 0.7: {len(low)}")
    for name, sid, sc, ru, miss in low:
        print(f"  {name} {sid} {sc:.2f}: {ru[:150]} || нет: {', '.join(miss)}")


if __name__ == "__main__":
    main()
