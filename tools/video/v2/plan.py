# общий план монтажа: куски оригинала, тайминги, сцены
FPS, DUR = 30, 81.74
S = [
 (0.29,1.96,"Selam, dostlar!"),(2.22,4.36,"Siz meni añlarsiz mı?"),(4.84,6.96,"Bu saatda men ortaq"),
 (7.31,8.86,"türk tilinde söylemekdemen."),(9.52,10.72,"Bu eski bir fikir."),(11.07,13.10,"Taşkentli alimler"),
 (13.10,15.31,"Bahtiyar Karimov ve Şoahmad Mutalov"),(15.73,16.85,"«Ortatürk» tilini qurdular."),
 (17.95,18.95,"Birinçi variantı"),(19.45,21.95,"1992-nçi yılda çıqdı."),(23.26,24.62,"Men bu fikirni aldım"),
 (24.94,27.40,"ve onıñ üstünde süniy intellekt,"),(28.01,30.14,"AI yardımı ile işlemekdemen."),(30.71,31.40,"Maqsadım bir."),
 (32.33,35.00,"Türk, azerbaycanlı, özbek, qazaq,"),(35.86,37.57,"qırğız, türkmen, tatar"),(38.26,41.00,"ve uyğur bir-birini añlasın."),
 (43.14,45.77,"Men bu yerde yeñi videolar qoyacaqmen."),(46.57,49.05,"Her videoda başqa bir metin oquyacaqmen."),
 (50.49,53.03,"Bu tilde köp-çoq hata bar."),(54.68,56.35,"AI her tilni bilmez,"),(56.72,58.65,"men de bilmezmen."),
 (59.50,61.70,"Onıñ üçün sizniñ yardımıñız kerek."),(64.76,65.99,"Ne añlamadıñız?"),(67.40,69.10,"Sizniñ tiliñizde bu söz ne?"),
 (70.27,72.20,"Videonıñ astında yazıñız"),(72.20,73.80,"ya maña yazıñız."),(75.71,76.18,"Keliñiz,"),
 (76.75,77.60,"birge işleyeyik!"),(78.47,79.93,"Bu tilni her türk añlasın!"),(80.54,81.72,"Sağ boluñuz!"),
]
cuts=[]
for a,b,_ in S:
    a2,b2=max(0,a-0.14),min(DUR,b+0.22)
    if cuts and a2-cuts[-1][1]<0.30: cuts[-1][1]=max(cuts[-1][1],b2)
    else: cuts.append([a2,b2])
for c in cuts:
    c[0]=round(c[0]*FPS)/FPS; c[1]=c[0]+round((c[1]-c[0])*FPS)/FPS
starts,t=[],0
for a,b in cuts: starts.append(t); t+=b-a
TOTAL=t
def new(x):
    for (a,b),s in zip(cuts,starts):
        if x<=b: return s+max(0,x-a)
    return TOTAL
q=lambda x: round(x*FPS)/FPS
# графические сцены: имя -> (начало, конец) по новому времени
SCENES={"hist":(q(new(9.40)),q(new(22.15))), "peoples":(q(new(30.60)),q(new(41.15))),
        "word":(q(new(50.40)),q(new(53.20))), "ask":(q(new(64.65)),q(new(69.28)))}
def pieces():
    """(начало оригинала, длина, новое время, сцена или None)"""
    out=[]
    for (a,b),s in zip(cuts,starts):
        marks={s,s+b-a}
        for x,y in SCENES.values():
            for m in (x,y):
                if s+0.05<m<s+b-a-0.05: marks.add(m)
        m=sorted(marks)
        for u,v in zip(m,m[1:]):
            mid=(u+v)/2
            sc=next((k for k,(x,y) in SCENES.items() if x<=mid<y),None)
            out.append((a+u-s,v-u,u,sc))
    return out
