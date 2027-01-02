# Внешние данные (X-WMT из til-mt, NorthEuraLex) в репозиторий не входят, пути ниже поправь под себя.
import csv,re,json,collections
import pymorphy3; M=pymorphy3.MorphAnalyzer()
lex=json.load(open('translator/lexicon.json'))['entries']
part={}
for e in lex:
    for p in re.split(r'[,;]',re.sub(r'\(.*?\)','',e['meaning_ru'].lower())):
        p=p.strip()
        if p: part.setdefault(M.parse(p)[0].normal_form if ' ' not in p else p,p)
rows=[];seen=set()
A=json.load(open('data/out/align.json'))
BAD=set('ответственность преступление крушение запись институт начало концерт терроризм книга экзамен цвет добавить миллион миллиард что провести пройти являться быть дать сделать весь этот свобода общественный проблемный'.split())
for l,r in A.items():
    for x,(src,ot,d,c) in r.items():
        if x in BAD or x not in part or len(src)<3 or re.search('[a-z]',src) and l in('kk','ky','ba') : continue
        if (d>=.62 and c>=5): rows.append([l,src,part[x],'X-WMT',d]); seen.add((l,src))
NE={'tur':'tr','azj':'az','uzn':'uz','kaz':'kk','tat':'tt','bak':'ba'}
ru=collections.defaultdict(list);F=[]
for f in csv.DictReader(open('/home/claude/ext/northeuralex/cldf/forms.csv',encoding='utf8')):
    if f['Language_ID']=='rus': ru[f['Parameter_ID']].append(f['Value'].lower())
    elif f['Language_ID'] in NE: F.append(f)
PN={p['ID']:p['Name'] for p in csv.DictReader(open('/home/claude/ext/northeuralex/cldf/parameters.csv',encoding='utf8'))}
SKIP={'bow','sinew','vein','sing','palate','sky, heaven','sort','wish','shine','sole','lay','get','back','behind','at once','soon','bread grain','corn','match','point','place','ground','floor','home','thing','matter','boil','earth'}
OV={'grief':'горе','expensive':'дорогой (о цене)','precious':'дорогой (о цене)','light':'свет','alone':'только один','pain':'болезнь','happiness':'счастье','how':'как?','like':'как','what':'что?','dear':None,'sleep':None,'dream':'сон','forehead':'лоб','sister':None,'brother':None}
for f in F:
    nm=PN[f['Parameter_ID']]
    if nm in SKIP or nm in OV and OV[nm] is None: continue
    l=NE[f['Language_ID']]; v=f['Value'].lower().replace('ä','a' if l!='uz' else 'e')
    if ' ' in v or '-' in v or '_' in v or len(v)<2: continue
    w=ru[f['Parameter_ID']][0] if ru[f['Parameter_ID']] else ''
    k=M.parse(w)[0].normal_form if ' ' not in w else w
    if nm in OV:
        rows.append([l,v,OV[nm],'NorthEuraLex','']); seen.add((l,v)); continue
    if k in part and k not in ('гора','дорога','один','что','лук','сестра','брат','дорогой','жить','дым','ки') and (l,v) not in seen: rows.append([l,v,part[k],'NorthEuraLex','']); seen.add((l,v))
with open('data/source/glossary_raw.csv','w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['язык','слово','значение','источник','сила связи']);w.writerows(rows)
print(len(rows))
