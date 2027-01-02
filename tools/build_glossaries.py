"""Словарики «слово языка -> Orta Türk».

Источники: NorthEuraLex (tr az uz kk tt ba) и соответствия из параллельных текстов X-WMT (tr az uz kk ky ba).
Вход: data/source/glossary_raw.csv (язык, слово, значение по-русски, источник, сила связи).
Выход: translator/glossary/<код>.csv, только слова, чей облик далёк от Orta Türk, похожие модель узнаёт сама.
"""
import csv, json, re, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CY = dict(zip("абвгғдеёжзийкқҡлмнңоөпрсҫтуұүфхһцчшщъыіьэюяәҙ", ["a","b","v","g","g","d","e","yo","j","z","i","y","k","q","q","l","m","n","n","o","ö","p","r","s","s","t","u","u","ü","f","h","h","ts","c","s","s","","i","i","","e","yu","ya","e","z"]))
def skel(w):
    w = "".join(CY.get(c, c) for c in w.lower())
    for a, b in [("sh","s"),("ch","c"),("ng","n"),("x","h"),("ə","e"),("ä","e"),("ş","s"),("ç","c"),("ñ","n"),("ğ","g"),("ı","i"),("w","v"),("q","k"),("j","y"),
                 ("d","t"),("b","p"),("g","k"),("v","p"),("z","s"),("c","s"),("f","p"),("h",""),("'","")]: w = w.replace(a, b)
    return re.sub("[aeiouöü]+", "", w)
INF = re.compile(r"(mak|mek|maq|mək|moq|ыу|еү|әү|ау|у|ү|ю)$")
DIRECT = {"горе": ("qayğı", ""), "дорогой (о цене)": ("qımmat", "pahalı"), "свет": ("yarıq", "ışıq"), "только один": ("yalñız", ""), "как?": ("neçik", "qanday"),
          "как": ("kibi", "-dey"), "что?": ("ne", ""), "сон": ("tüş", "rüya"), "лоб": ("alın", ""), "счастье": ("baht", ""), "болезнь": ("hastalıq", "ağrıq")}
DROP = {"tr": "adam adamı beğenmek ateşlemek bakanı hala yer söylemek başbakan hoca ilkbahar sokaklara solunmak olunmak sürmek halk haber iri".split(),
        "az": "sabah xoşlamaq yandırmaq enerji savaş axmaq günü axşamı çay çox qatarında düşərgələrinin maktub neçə söymek xalq xəbər tamaşa saxlamaq yaz_".split(),
        "uz": "endi ana el barobar ardoqlamoq yondirmoq qalb orada boshida gana ostida ustida surmoq emoq son er o'zicha yolg'iz xabar hakim".split(),
        "kk": "жол таңдай жарату ол та тату талпыну қайнар ақы артқы ауыз май артқы жұмыс түге".split(), "ky": "талап тик социалдык беттеште тутумундагы нече".split(),
        "ba": "ара брексит сибәр һағау элек ау бит да яцаҡтар ифат шуға тине уйнай яратыу химик оҙаҡ".split(), "tt": "кабызу өнәү бару бер бугаз алу инде тамак йөрү янә халык сулыш".split()}
def near(a, b):
    if b.endswith("-"): a = INF.sub("", a)
    x, y = skel(a), skel(b); n = min(len(x), len(y), 3)
    return n > 0 and x[:n] == y[:n] or x == y
def main():
    lex = json.loads((ROOT/"translator/lexicon.json").read_text(encoding="utf8"))["entries"]
    by = {}
    for e in lex:
        for p in re.split(r"[,;]", re.sub(r"\(.*?\)", "", e["meaning_ru"].lower())):
            if p.strip(): by.setdefault(p.strip(), e)
    out = collections.defaultdict(dict)
    for r in csv.DictReader(open(ROOT/"data/source/glossary_raw.csv", encoding="utf8")):
        e = by.get(r["значение"])
        if r["значение"] in DIRECT:
            d = DIRECT[r["значение"]]; e = {"word": d[0], "spare": d[1]}
        if r["слово"] in DROP.get(r["язык"], ()): continue
        if e and not near(r["слово"], e["word"]): out[r["язык"]].setdefault(r["слово"], (r["значение"], e["word"], e["spare"], r["источник"]))
    d = ROOT/"translator/glossary"; d.mkdir(exist_ok=True)
    for l, g in out.items():
        w = csv.writer(open(d/f"{l}.csv", "w", encoding="utf8", newline=""), lineterminator="\n"); w.writerow(["слово", "значение", "Orta Türk", "запасное", "источник"])
        for k, v in sorted(g.items()): w.writerow([k, *v])
    print({l: len(g) for l, g in out.items()})
if __name__ == "__main__": main()
