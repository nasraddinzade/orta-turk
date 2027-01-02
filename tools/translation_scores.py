import csv,collections
OLD={'tr':8,'az':8,'tk':8,'uz':8,'kk':8,'ky':8,'tt':8,'ba':6,'ug':6,'crh':6,'kum':6,'gag':4,'kaa':4,'nog':4,'krc':4}
L=list(OLD)
R=[]
def rnd(name,codes,bad):
    b={}
    for l in bad.strip().splitlines():
        c,g,t,n=l.split('|'); assert c in codes,(name,c); b[c]=(int(g),t,n)
    for c in codes:
        g,t,n=b.get(c,(2,'','')); R.append([name,c,g,t,n])
    k=collections.Counter(b.get(c,(2,))[0] for c in codes); print(f"{name}: верно {k[2]} ({round(100*k[2]/len(codes))}%), с ошибкой {k[1]}, сбит {k[0]}, всего {len(codes)}")
old=[f'{l}{i}' for l in L for i in range(1,OLD[l]+1)]
bil='\n'.join(f'{l}3|1|adresiñni yaza bilesen mi?|надо bilersen' for l in 'uz kk ky crh kum gag kaa nog krc'.split())
rnd('круг 2, старые фразы на Orta Türk',old,bil+'''
tr3|0|Men ne yerde yaşağanını añlamadım, sen adresiñni yaza bilersen mi?|вышло «где он живёт»
tr5|1|Hükümet zelzele yerge yardım yiberğenini bildirdi.|zelzele bolğan yerge
az3|0|Men ne yerde yaşağanını añlamadım, sen adresiñni yaza bilersen mi?|вышло «где он живёт»
az8|1|Qapını qapa (yap)! İçeri soğuq kirer.|сейчас, kirmekde
tk6|1|Biz hazır degilmiz (emesmiz), bir az küteñiz (bekleñiz).|kütüñüz
tk8|0|Atam maña at minmekni öyretdi.|дед стал отцом
uz5|1|Pilava sebzi (havuç), soğan ve et qoyular.|pilavğa
uz6|1|Programmanı yañıla-maq üçün internetge bağlanıñız.|лишний дефис
uz7|1|Atam at minmaqnı sever.|minmekni
kk5|0|Atam uruş (savaş) haqqında köp (çoq) söyler edi.|дед стал отцом
ky5|1|Baharda tağda qar erier.|erir
ky6|1|Men hastamen, bugün işge kete bilmezmen.|bu kün
ky7|1|Ana tiliñni bilmegen adam ülkesiñni de bilmez.|лишнее «твой»
tt1|0|Dün anam yañı telefon satıp aldı, amma o işlememekde.|эне «младший брат» стал мамой
tt5|1|Et pişgenge qadar nan (ekmek) kesip qal!|kesip tur
tt6|1|Köl yaqasında (sahil) iki üy (ev) bar.|sahilinde''')
n=[l.split('|')[0] for l in open('validation/translations/new_phrases.txt',encoding='utf8')]
rnd('круг 2, новые фразы на Orta Türk',[c for c in n if c[:-1].endswith('n')],'''
trn1|1|Büyük atam (dede) bu üynü (evni) öz elleri ile etdi.|dedem
trn2|1|Qapınıñ açqıçını yoğaltdım, penceredenden kirdim.|двойное окончание
azn1|1|Yazda deñizge ketecekmiz, baharda bağda (bağçada) işlecekmiz.|işleyecekmiz
tkn1|1|Atam ile büyük ata (dede) bazara ketdiler (bardılar).|büyük atam, bazarğa
tkn3|1|Seniñ fikiriñnı bilmek tilermen.|гармония
uzn1|0|Büyük anam (nenem) hasta, sebebi doktor (hekim) çaqırdıq.|«поэтому» стало «потому что»
uzn3|1|Seniñ resmiñnı kördim.|гармония
kkn1|0|Atam ve büyük anam avulda (köyde) yaşar.|дед стал отцом
kyn1|1|Anam yazda bağda işler.|işlemekde
kyn3|1|Seniñ üyüñni (evüñni) tapa bilmedim.|eviñni
kyn4|1|Büyük atam (dedem) uruşda (savaşta) bolgen.|bolğan
ttn2|1|Yaz künleri avulğa (köyge) qaytarbız.|qaytacaqmiz
ttn3|1|Men seniñ hatıñnı (mektubıñnı) oqudım.|гармония
ban2|1|Bahar qar eriyer.|baharda erir
ban4|1|Qapını (eşiğini) açıp, üyge (evge) kirdi.|eşikni
ugn1|1|Büyük atam (dedem) her kün bazarğa keter (barır).|barar
ugn2|1|Men seniñ soraqıñnı (sualıñnı) añladım.|sorağıñnı
ugn3|1|Qapını (eşiğini) aç!|eşikni
ugn4|1|Baha (fiyat)lar artdı.|окончание оторвано
crhn2|1|Seniñ sesiñni (avazıñnı) eşittim.|eşitdim
kaan1|0|Atam uruşda (savaşda) bolğan.|дед стал отцом
kaan3|1|Seniñ hatıñnı (mektubuñnı) oqudum.|гармония
nogn1|0|Atam avulda (köyde) yaşamaqda.|дед стал отцом''')
rnd('круг 3, повтор худших фраз',['tr3','az3','tk8','uz3','uzn1','kk3','kk5','kkn1','tt1','kaan1','nogn1'],'''
kk5|1|Büyük atam (dedem) uruş (savaş) haqqında köp (çoq) söyleyer (aytar) edi.|söyler
tt1|0|Dün (keçe) anam yañı telefon satıp aldı, amma o işlememekde.|эне «младший брат» стал мамой''')
rnd('круг 3, новые фразы на Orta Türk',[c for c in n if c[:-1].endswith('x')],'''
trx1|1|Sen ne yerde işlegeniñni bilmezmen, maña söyley bilersen mi?|seniñ
trx2|0|Kiçik atam hasta (ağrıq), onıñ üçün bu kün kelmedi.|дядя стал «маленьким отцом»
trx3|1|Qışda bu avulda (köyde) yollar qapanılar.|нет пары, вид действия
azx2|0|Atam yazda avulda (köyde) yaşamaqda.|baba «дед» стал отцом
ttx1|0|Anam mektepde oqumaqda.|эне «младший брат» стал мамой
ttx3|1|Baharda kar erer.|qar erir
bax1|1|Kiçik qardaşım (inim) muallim bolmaq tilemekde.|tiler
nogx2|1|Sen ne yerde ketmekdesen (barmaqdasan)?|ne yerge, barmaqdasen
nogx3|1|Kar yağar.|qar yağmaqda''')
def rev(name,langs,k,bad): rnd(name,[f'{l}{i}' for l in langs for i in k],bad)
S='gag kum nog krc kaa crh tt ba'.split(); B='tr az tk uz ug kk ky'.split()
bad8='''gag5|1|Musaafirler yaarın gelmeyecek emiş.|gelmeyeceymiş
gag6|1|Bän onun neçin ağladıynı bilmeerim.|aaladıını
gag7|1|Gecä suuk idi, ama evdä ateş yandı.|suuktu
gag8|1|Bobam oluna beygir satıp aldı.|ooluna satın aldı
kum3|1|Бу сув ичмеге учун яхшы тюгюл.|лишнее учун
kum6|1|Мен оны неге йылағанын билмеймен.|йылайгъанын
kum7|1|Геҷе сувукъ эди, амма уьйде от янды.|чужая буква
kum8|1|Ата улына ат сатып алды.|уланына
nog2|1|Олар йыл сайын йазда теңизге барады.|барадылар, чужие буквы
nog3|1|Бу сув ичмеге ушын яхшы тувыл.|ишпеге
nog4|1|Ол келгенде биз аш бишире эдик.|пишире
nog5|1|Қонаклар танъла келмеек экен.|чужая буква
nog6|1|Мен оның неге йылағанын билмеймен.|чужие буквы
nog7|1|Туьн сувык эди, амма уьйде от янды.|ама
krc3|1|Бу суу ичмеге ючюн иги тюлдю.|ичерге
krc6|1|Мен онуң нек джыланганын билмейме.|аны джылагъанын
krc7|1|Кече суукъ эди, амма юйде от янды.|амма «бабушка»
krc8|1|Ата джашына ат сатыб алды.|атасы
kaa2|1|Olar hár jılı jazda teńizge barady.|baradı
kaa7|1|Túnde suwıq edi, biraq úyde ot janıp ketti.|вышло «загорелось»
kaa8|1|Áke uwlına at satıp aldı.|ulına
crh1|1|Men şimdi çalışamen, soñ saña yazacağım.|çalışam
crh2|1|Olar her yıl yazın denizge baralar.|deñizge
crh4|1|O kelgende biz yemek pişirmekte edik.|pişire edik
crh6|1|Onıñ ne içün aqlağanını bilmeyim.|ağlağanını
crh8|1|Babası oğluna at satıp aldı.|satın aldı
ba6|1|Мин уның ни өсөн иланғанын белмәйем.|илағанын'''
rev('круг 2, старые фразы с Orta Türk, 8 малых языков',S,range(1,9),bad8)
rev('круг 2, новые фразы с Orta Türk, 8 малых языков',S,range(9,13),'''kum9|1|Мен уллу атамны бек севемен.|сюемен
kum10|1|Бахалар гьар ай артмакъда.|арта
kum11|1|Сенинъ хатынъны тюнегюн алдым.|сени хатынгны
kum12|1|Бахар келди, багьда ағаçлар чичек ачмакъда.|смесь
nog9|1|Мен атайымды бек сейемен.|суьемен
nog12|1|Бахар келди, бағда ағаслар чичек ашып.|чужие буквы
krc9|1|Мен улу атамны бек сеймен.|сюеме
crh9|1|Men qartbabamnı pek severmen.|sevem
crh10|1|Fiyatlar her ay artmakta.|турецкий
crh12|1|Bahar keldi, bağçede ağaçlar çiçek açmakta.|турецкий
ba9|1|Мин ҙур олатайымды бик яратам.|лишнее ҙур''')
b3='''uz7|0|Kecha sovuq edi, lekin uyda olov yondi.|ночь стала «вчера»
ug7|1|كېچە سوغۇق ئىدى، لېكىن ئۆيدە ئوت يانتى.|yandi
ky5|1|Конокторлор эртең келбейт дешет.|коноктор'''
rev('круг 3, старые фразы с Orta Türk, 7 больших языков',B,range(1,9),b3)
rev('круг 3, новые фразы с Orta Türk, 7 больших языков',B,range(9,13),'''ug11|1|تۆنۈگۈن سېنىڭ خېتىڭنى ئالدىم.|опечатка
kk10|1|Бағалар әр ай сайын өсуде.|әр и сайын вместе
ky10|1|Баалар ар ай сайын көтөрүлүүдө.|ар и сайын вместе''')
rev('круг 3, ногайский по packs/nog.md',['nog'],range(1,13),'''nog1|1|Мен аьли ислеймен, сонъ сага жазаякпан.|язаякпан
nog2|1|Олар ҳәр йыл йазда тенъизге барадылар.|чужие буквы
nog3|1|Бу суў ишиў ушын яхшы тувыл.|каракалпакский
nog5|1|Конаклар танъла келмеек эмиш.|экен
nog6|1|Мен онынъ не ушын жыйлағанын билмеймен.|уьшин, йылаганын
nog7|1|Туьн сувық эди, ама уьйде от жанды.|янды
nog10|1|Бағалар ҳәр ай артып барады.|чужие буквы
nog12|1|Бахар келди, бағда теректер гүл ашып атыр.|каракалпакский''')
with open('validation/translations/batch-round2-round3.csv','w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['прогон','код','оценка','перевод (только для фраз с ошибкой)','что не так']);w.writerows(R)
# старые фразы с Orta Türk до и после по языкам
bef={r['код']:int(r['оценка']) for r in csv.DictReader(open('validation/translations/batch-2027-01-02.csv',encoding='utf8')) if r['направление'][0]=='с'}
aft={r[1]:r[2] for r in R if 'старые фразы с Orta' in r[0]}
for l in B+S: print(l,sum(bef[f'{l}{i}']==2 for i in range(1,9)),'->',sum(aft[f'{l}{i}']==2 for i in range(1,9)),end='; ')
print(); print('всего',sum(v==2 for v in bef.values()),'->',sum(v==2 for v in aft.values()),'сбит',sum(v==0 for v in bef.values()),'->',sum(v==0 for v in aft.values()))
