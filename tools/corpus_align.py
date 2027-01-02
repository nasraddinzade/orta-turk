# Внешние данные (X-WMT из til-mt, NorthEuraLex) в репозиторий не входят, пути ниже поправь под себя.
import re,collections,json,math,sys
import pymorphy3; M=pymorphy3.MorphAnalyzer()
b='/home/claude/ext/til-mt/xwmt/test/'
def rd(a,l): return open(f'{b}{a}/{a}.{l}',encoding='utf8').read().splitlines()
lex=json.load(open('translator/lexicon.json'))['entries']
byru={}
for e in lex:
    for part in re.split(r'[,;]',re.sub(r'\(.*?\)','',e['meaning_ru'].lower())):
        part=part.strip()
        if part and ' ' not in part: byru.setdefault(M.parse(part)[0].normal_form,e)
cache={}
def lem(w):
    if w not in cache: cache[w]=M.parse(w)[0].normal_form
    return cache[w]
def stem(w,n=5): return w[:n]
out={}
for l in ['tr','az','uz','kk','ky','ba']:
    S=rd(f'{l}-ru',l);R=rd(f'{l}-ru','ru')
    cr=collections.Counter();cs=collections.Counter();co=collections.Counter();full=collections.defaultdict(collections.Counter)
    for s,r in zip(S,R):
        rs={lem(w.lower()) for w in re.findall('[а-яёА-ЯЁ]{3,}',r)}
        ws=[w.lower().replace("’","'") for w in re.findall(r"[^\W\d_]{2,}(?:['’ʻ][^\W\d_]+)*",s)]
        ss={stem(w) for w in ws}
        for w in ws: full[stem(w)][w]+=1
        cr.update(rs);cs.update(ss)
        for x in rs:
            for y in ss: co[x,y]+=1
    n=len(S);res={}
    best=collections.defaultdict(list)
    for (x,y),c in co.items():
        if c<4 or x not in byru: continue
        d=2*c/(cr[x]+cs[y])
        if d>=.45: best[x].append((d,c,y))
    for x,v in best.items():
        d,c,y=max(v); res[x]=(full[y].most_common(1)[0][0],byru[x]['word'],round(d,2),c)
    out[l]=res; print(l,n,len(res),'; '.join(f'{k}: {v[0]} → {v[1]} {v[2]}' for k,v in sorted(res.items(),key=lambda t:-t[1][3])[:70]))

# ---- проверка словаря
W={'tr':9.2,'uz':5.9,'az':5.3,'kk':3.7,'ky':2.3,'ba':1.1}
CY=dict(zip('абвгғдеёжзийкқҡлмнңоөпрсҫтуұүфхһцчшщъыіьэюяәҙ',
 ['a','b','v','g','g','d','e','yo','j','z','i','y','k','q','q','l','m','n','n','o','ö','p','r','s','s','t','u','u','ü','f','h','h','ts','c','s','s','','i','i','','e','yu','ya','e','z']))
def norm(w):
    w=w.lower(); w=''.join(CY.get(c,c) for c in w)
    for a,b in [("o'",'ö'),("g'",'g'),('sh','s'),('ch','c'),('ng','n'),('x','h'),('ə','e'),('ä','e'),('ş','s'),('ç','c'),('ñ','n'),('ğ','g'),('ı','i'),('w','v'),('q','k'),('j','y')]: w=w.replace(a,b)
    for a,b in [('ö','o'),('ü','u'),('d','t'),('b','p'),('g','k'),('v','p'),('z','s'),('c','s'),('f','p'),('h','')]: w=w.replace(a,b)
    return re.sub('[aeiou]+','',w) if len(re.sub('[aeiou]+','',w))>=2 else w
def sim(src,ot):
    a=norm(src);best=0
    for p in re.split(r'[ -]',ot):
        b=norm(p)
        if not b: continue
        k=0
        for x,y in zip(a,b):
            if x!=y: break
            k+=1
        best=max(best,k/max(1,min(len(b),4)))
    return best>=.75
sp={e['word']:e['spare'] for e in lex}
con=collections.defaultdict(dict)
for l,res in out.items():
    for x,(src,ot,d,c) in res.items(): con[x][l]=(src,ot,d)
ok=bad=0;B=[]
for x,v in con.items():
    if len(v)<3: continue
    tot=sum(W[l] for l in v); ot=next(iter(v.values()))[1]
    m=sum(W[l] for l,(s,o,d) in v.items() if sim(s,ot)); s2=sum(W[l] for l,(s,o,d) in v.items() if sim(s,ot) or (sp.get(ot) and sim(s,sp[ot])))
    if s2/tot>=.6: ok+=1
    else: bad+=1;B.append((s2/tot,x,ot,sp.get(ot,''),{l:s for l,(s,o,d) in v.items()}))
print('\n=== слов с данными по 3+ языкам',ok+bad,'узнаются у 60%+ по весу',ok)
for b in sorted(B,key=lambda t:t[0]): print(round(b[0],2),b[1],b[2],b[3],b[4])
json.dump({l:{x:[v[0],v[1],v[2],v[3]] for x,v in r.items()} for l,r in out.items()},open('data/out/align.json','w'),ensure_ascii=False)
