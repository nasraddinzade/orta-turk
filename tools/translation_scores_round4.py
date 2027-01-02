import csv,collections
R=[]
def rnd(name,codes,bad):
    b={}
    for l in bad.strip().splitlines():
        c,g,t,n=l.split('|'); assert c in codes,c; b[c]=(int(g),t,n)
    for c in codes: g,t,n=b.get(c,(2,'','')); R.append([name,c,g,t,n])
    k=collections.Counter(b.get(c,(2,))[0] for c in codes); o=[c for c in codes if c.rstrip('0123456789') in('nog','crh','gag','kum','krc') and int(c.lstrip('abcdefghijklmnopqrstuvwxyz'))<=8]
    print(f"{name}: верно {k[2]} из {len(codes)}, с ошибкой {k[1]}, сбит {k[0]}"+(f"; старые восемь: {sum(b.get(c,(2,))[0]==2 for c in o)}" if o else ''))
N=list(range(1,9))+list(range(13,27))
rnd('ногайский, packs/nog.md',[f'nog{i}' for i in range(1,21)],'''nog1|1|Мен соьле ислеймен, соңъ сага язаякпан.|чужая буква
nog6|1|Мен онынъ неге ыглаганын билмеймен.|йылаганын
nog9|1|Мен уьйкен атайымды бек суьемен.|лишнее уьйкен
nog14|1|Бизинъ ауылда янъы мектеп ашылды.|авылда
nog15|1|Ана базардан балык эм алма сатып алды.|анам
nog18|1|Егер ямгыр явмаса, биз денъизге барарбыз.|бараякпыз
nog19|1|Бу таш бек ауыр, мен оны коьтере билмеймен.|тас, авыр, коьтере алмайман
nog20|1|Кызым калада окыйды, улым ауылда яшайды.|авылда''')
rnd('крымскотатарский, packs/crh.md',[f'crh{i}' for i in N],'''crh2|1|Olar her yıl yazda deñizge baralar.|er
crh5|0|Qonaqlar yarın kelecek eken.|потеряно «не»
crh7|1|Gece soğuq edi, amma evde od yandı.|suvuq, ateş
crh13|1|Gece çoq qar yağdı, yollar kapalı.|qapalı
crh16|1|Sen meniñ sözümni eşitmediñmi?|menim
crh19|1|Bu taş çoq ağır, men onı köteremem.|турецкий
crh20|1|Qızım şeerde oquyı, oğlum köyde yaşay.|oquy
crh22|1|Suv qaynay, siz çay içecek misiz?|içeceksizmi
crh23|1|Onıñ qızı doktor bolmaq ister.|istey''')
rnd('гагаузский, packs/gag.md',[f'gag{i}' for i in N],'''gag2|1|Onnar her yıl yazın deñizä giderlär.|denizä
gag4|1|O geldiynän biz imää bişirärdik.|pişirärdik
gag8|1|Baba oolunä at satın aldı.|bobası ooluna
gag14|1|Bizim küümüzdä yeni şkola açıldı.|eni
gag18|1|Eger yaamur yaamazsa, biz denizä gidecäz.|gidecez
gag20|1|Kızım şeerdä okuyêr, oğlum küüdä yaşêêr.|oolum''')
rnd('кумыкский, packs/kum.md',[f'kum{i}' for i in N],'''kum1|1|Мен гьали ишлейман, сонг сагъа язажакъман.|ишлеймен
kum3|1|Бу су ичмек учун яхшы тюгюл.|сув
kum5|1|Къонаклар тангала гелмежек экен.|къонакълар
kum6|0|Мен онынг неге йыламағанын билмейман.|вышло «почему не плачет»
kum13|1|Гече кёп къар яғды, ёллар ябыкъ болды.|чужая буква
kum18|1|Эгер янгур яғмаса, биз денгизге баражакъбыз.|чужая буква
kum20|1|Къызым шагьарда окъуй, уланым юртда яшай.|охуй
kum21|1|Биз сизни узакъ вахт кютдик.|так не говорят
kum22|1|Су къайнай, сиз чай ичежексиз ми?|слитно, сув
kum23|1|Онынг къызы доктор болмакъ сюе.|ону''')
rnd('карачаево-балкарский, packs/krc.md',[f'krc{i}' for i in N],'''krc3|1|Бу суу ичерге ючюн иги тюйюлдю.|лишнее ючюн
krc5|1|Къонакълар тамбла келлик тюлдюле, дейдиле.|къонакъла
krc6|1|Мен онынг не ючюн джылағанын билмейме.|аны, джылагъанын
krc7|1|Кече сууукъ эди, амма юйде от янды.|алай а, джанды
krc8|1|Ата улана ат сатыб алды.|уланына
krc14|1|Бизни элде янгъы мектеп ачылды.|джангы
krc16|1|Сен сёзюмню эшитмедиңми?|чужая буква
krc17|1|Олар бу кюн ишлемейдиле.|ала бюгюн
krc20|0|Къызым шахарда окъуйма, огълум элде джашайма.|вышло «я учусь, я живу»
krc22|1|Су къайнайды, сиз чай ичерсиз ми?|суу
krc23|1|Онынг къызы врач болмакъ сюеди.|аны''')
z='trz1 trz2 azz1 azz2 tkz1 tkz2 uzz1 uzz2 ugz1 ugz2 kkz1 kkz2 kyz1 kyz2 ttz1 ttz2 ttz3 baz1 baz2 crhz1 crhz2 kumz1 kumz2 gagz1 gagz2 kaaz1 kaaz2 nogz1 nogz2 krcz1 krcz2'.split()
rnd('новые бытовые фразы на Orta Türk',z,'''trz2|1|Pencereni (terezeni) qaparsen (yaparsen) mı? Men toñmaqdamen.|mi
uzz1|0|Kiçik qız qardaşım universitetde oqudu.|«учится» стало «училась»
kkz2|1|Dairenıñ (kvartiranıñ) bahası artdı.|гармония
ttz3|0|Anam mektepde oqumaqda.|эне «младший брат» стал мамой
baz2|1|Küneş (kün) çıqdı, qar erir.|eridi
nogz1|1|Men onı dün (keçe) kördim.|гармония''')
n1='tr39 az39 kk39 tr44 ky44 uz27 ky27 ba27 ky35 ba35 az17 uz17 ky0 kk45 tr49'.split()
rnd('новости X-WMT на Orta Türk, до правок',n1,'\n'.join(f'{c}|1||окончания после имён и чисел, подбор слов' for c in n1 if c not in('az17','uz17')))
n2='tr39 kk39 tr44 ky44 uz27 ba27 ky35 ky0 kk45 tr49'.split()
rnd('те же новости после правок',n2,'''kk39|1|2020-nçi yılnıñ yanvar ayında oyun bolacaq.|розыгрыш
tr44|1|Oyunçılar, EURO'da yarışmaq üçün imkan tapacaqlar.|апостроф
ky44|1|Oyunçılar, EURO'da yarışmaq üçün imkan tapacaqlar.|апостроф, время
ky35|1|Lil Vayne'ge yalğan (sahte) konsert üçün 150 miñ dollardan artıq aqça (pul) tölemek (ödemek) kerek.|апостроф
ky0|1|Hindistan istihbarat büroso bildirgen kibi, terrorçılar deñizge kirmek usullarnı öyretmekde.|bürosu
tr49|1|Fedniñ yüzde 2 maqsatına ketgen yolda ekonomikanı küçlü körgenini söyledi (ayttı).|aytdı''')
rnd('повтор и новые фразы на Orta Türk после правок','uzz1 uzv1 ttz3 ttv1 trv1 azv1 uzv2 kkv1 kyv1 ttv2'.split(),'''uzz1|1|Kiçik qız qardaşım universitetda oqumaqda.|гармония
ttv1|1|Kiçik qardaşımnıñ (inimniñ) balaları Kazanda yaşamaqdalar.|Qazanda
azv1|1|Prezident Bakıda Türkiyeniñ dış işler ministrı (bakanı) ile körüşdi.|гармония
uzv2|1|Taşkentda yañı metro stantsiyası 2024-nçi yılda açılacaq.|гармония
kkv1|1|Prezident Astanada studentler (talebeler) ile körüşdi.|гармония
ttv2|1|Kazanda yañı mektep açıldı, o yerde miñ bala (çocuq) oqumaqda.|Qazanda''')
with open('validation/translations/batch-round4.csv','w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['прогон','код','оценка','перевод (только для фраз с ошибкой)','что не так']);w.writerows(R)
