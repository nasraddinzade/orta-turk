import numpy as np, subprocess, wave, sys, math
from PIL import Image, ImageDraw, ImageFont
FPS=30; W,H=1080,1920
NAVY=(14,26,43); Y=(255,179,0); WHITE=(255,255,255); INK=(12,16,24); CYAN=(70,190,210)
F='/mnt/user-data/outputs/v2/Montserrat-ExtraBold.ttf'
font=lambda s,p=F: ImageFont.truetype(p,s)
# (start, end in source, caption, scene, big word, background)
S=[(0.90,1.64,"Selam, dostlar!","a","SELAM!","cream"),
(2.54,3.53,"Siz meni añlarsiz mı?","b","AÑLARSIZ|MI?","cream"),
(4.89,6.40,"Bu saatda men","c","ORTAQ|TÜRK TİLİ","night"),(6.64,9.07,"ortaq türk tilinde söylemekdemen.","c","ORTAQ|TÜRK TİLİ","night"),
(10.97,11.90,"Bu eski bir fikir.","d","ESKİ|FİKİR","cream"),
(12.65,14.74,"Taşkentli alimler Bahtiyar Karimov","e","TAŞKENT","night"),(15.39,16.91,"ve Şoahmad Mutalov","e","TAŞKENT","night"),
(17.26,19.03,"«Ortatürk» tilini qurdular.","f","ORTATÜRK","night"),
(20.26,23.65,"Birinçi variantı 1992-nçi yılda çıqdı.","g","#year","yellow"),
(24.98,26.23,"Men bu fikirni aldım","h","BU FİKİR","cream"),
(26.87,29.15,"ve onıñ üstünde süniy intellekt,","i","AI","night"),(29.87,32.16,"AI yardımı ile işlemekdemen.","i","AI","night"),
(33.22,33.99,"Maqsadım bir.","j","MAQSAD|BİR","yellow"),
(34.93,37.56,"Türk, azerbaycanlı, özbek, qazaq,","k","#peoples","night"),(37.84,39.57,"qırğız, türkmen, tatar","k","#peoples","night"),
(40.26,42.82,"ve uyğur bir-birini añlasın.","k","#peoples","night"),
(43.97,46.56,"Men bu yerde yeñi videolar qoyacaqmen.","l","YEÑİ|VİDEOLAR","cream"),
(47.36,50.25,"Her videoda başqa bir metin oquyacaqmen.","m","BAŞQA|METİN","cream"),
(51.99,54.28,"Bu tilde köp-çoq hata bar.","n","#words","night"),
(55.24,56.77,"AI her tilni bilmez,","o","AI|BİLMEZ","night"),(57.87,58.61,"men de bilmezmen.","p","MEN DE","cream"),
(60.15,62.80,"Onıñ üçün sizniñ yardımıñız kerek.","q","YARDIM|KEREK","yellow"),
(64.26,65.28,"Ne añlamadıñız?","r","?","night"),
(65.78,67.71,"Sizniñ tiliñizde bu söz ne?","s","#box","cream"),
(68.97,70.57,"Videonıñ astında yazıñız","t","YAZIÑIZ","yellow"),(71.18,72.33,"ya maña yazıñız.","t","YAZIÑIZ","yellow"),
(73.39,73.88,"Keliñiz,","u","BİRGE!","cream"),(74.32,75.07,"birge işleyeyik!","u","BİRGE!","cream"),
(75.66,76.26,"Bu tilni","v","HER TÜRK|AÑLASIN","night"),(76.78,77.63,"her türk añlasın!","v","HER TÜRK|AÑLASIN","night"),
(78.64,79.34,"Sağ boluñuz!","w","SAĞ|BOLUÑUZ","cream")]
# --- audio driven cut points: extend each phrase until the voice really stops
w=wave.open('clean.wav'); SR=w.getframerate(); A=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
def db(t): c=A[int(t*SR):int((t+0.02)*SR)]; return -99 if not len(c) else 20*np.log10(np.sqrt((c**2).mean())+1e-9)
cuts=[]
for a,b,*_ in S:
    a0,b0=a,b
    while a>a0-0.25 and db(a-0.02)>-48: a-=0.02
    while b<b0+0.6 and db(b)>-48: b+=0.02
    a,b=max(0,a-0.10),min(len(A)/SR,b+0.18)
    if cuts and a-cuts[-1][1]<0.30: cuts[-1][1]=max(cuts[-1][1],b)
    else: cuts.append([a,b])
cuts=[(round(a*FPS),round(b*FPS)) for a,b in cuts]
src=[i for a,b in cuts for i in range(a,min(b,int(79.9*FPS)))]
N=len(src); seam=set(); k=0
for a,b in cuts: seam.add(k); k+=b-a
def new(t):
    f=t*FPS
    return int(np.searchsorted(src,f))
caps=[]; 
for a,b,txt,sc,big,bg in S: caps.append((new(a),new(b),txt,sc,big,bg))
scenes=[]
for c in caps:
    if not scenes or scenes[-1]['id']!=c[3]: scenes.append(dict(id=c[3],s=max(0,c[0]-4),big=c[4],bg=c[5],caps=[c]))
    else: scenes[-1]['caps'].append(c)
scenes[0]['s']=0
for x,y in zip(scenes,scenes[1:]): x['e']=y['s']
scenes[-1]['e']=N
def audio():
    out=[]; f=int(0.008*SR)
    for a,b in cuts:
        c=A[int(a/FPS*SR):int(b/FPS*SR)].copy(); c=np.pad(c,(0,max(0,int((b-a)/FPS*SR)-len(c))))
        r=np.linspace(0,1,f); c[:f]*=r; c[-f:]*=r[::-1]; out.append(c)
    x=np.concatenate(out)[:int(N/FPS*SR)]
    rng=np.random.default_rng(3)
    for s in scenes[1:]:   # soft air swoosh on scene change
        n=int(0.22*SR); z=np.convolve(rng.standard_normal(n+60),np.ones(60)/60,'valid')[:n]
        z*=np.hanning(n); z*=0.03/np.abs(z).max(); i=max(0,int(s['s']/FPS*SR)-n//2); x[i:i+n]+=z[:len(x[i:i+n])]
    o=wave.open('voice.wav','wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
# ---------- drawing
ease=lambda p:1-(1-min(1,max(0,p)))**3
RUNE=ImageFont.truetype('runes.ttf',120); TUR="\U00010C45\U00010C07\U00010C3C\U00010C30"
def strip(col):
    im=Image.new('RGBA',(2400,150),(0,0,0,0)); d=ImageDraw.Draw(im)
    x=0
    while x<2400: d.text((x,0),TUR,font=RUNE,fill=col); x+=int(d.textlength(TUR,font=RUNE))+90
    return im
RS={'cream':strip((14,26,43,22)),'night':strip((255,255,255,22)),'yellow':strip((14,26,43,26))}
def backdrop(bg,i):
    base={'night':NAVY,'yellow':Y,'cream':(244,238,226)}[bg]
    im=Image.new('RGB',(W,H),base); st=RS[bg]
    for r in range(11):
        off=int((i*(1.4 if r%2 else -1.4))+r*173)%600
        im.paste(st,(-600+off,40+r*175),st)
    return im
def fit(txt,maxw,start):
    s=start
    while font(s).getlength(txt)>maxw: s-=6
    return font(s)
def textimg(lines,col,start=300,maxw=1010):
    fs=[fit(l,maxw,start) for l in lines]
    hs=[int(f.size*0.98) for f in fs]
    im=Image.new('RGBA',(W,sum(hs)+90),(0,0,0,0)); d=ImageDraw.Draw(im); y=20
    for l,f,h in zip(lines,fs,hs):
        d.text((W//2,y+h//2),l,font=f,fill=col,anchor='mm'); y+=h
    return im
def place(canvas,im,top,p):
    s=1.18-0.18*ease(p)
    if s!=1: im2=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    else: im2=im
    canvas.paste(im2,((W-im2.width)//2,int(top+(im.height-im2.height)/2)),im2)
PEOPLE=[("TÜRK",34.95),("AZERBAYCANLI",35.5),("ÖZBEK",36.4),("QAZAQ",37.0),("QIRĞIZ",37.9),("TÜRKMEN",38.6),("TATAR",39.1),("UYĞUR",40.4)]
WORDS=[("çok",100,430),("çox",810,430),("koʻp",450,430),("көп",100,540),("күп",820,540),("köp",460,540)]
def big(canvas,sc,i):
    bg=sc['bg']; col=Y if bg=='night' else INK
    p=(i-sc['s'])/9; b=sc['big']; d=ImageDraw.Draw(canvas)
    if b=='#year':
        q=ease((i-sc['s'])/(1.6*FPS)); y=int(round(1900+92*q))
        place(canvas,textimg([str(y)],INK,400),290,p)
        place(canvas,textimg(["ORTATÜRK · 1-NÇİ VARİANT"],INK,60),210,p)
    elif b=='#peoples':
        for k,(n,t) in enumerate(PEOPLE):
            f0=new(t)
            if i<f0: continue
            q=ease((i-f0)/8); cx=285 if k%2==0 else 795; cy=240+(k//2)*92-(1-q)*40
            f=fit(n,470,78); d.text((cx,cy),n,font=f,fill=Y if i-f0<14 else WHITE,anchor='mm')
    elif b=='#words':
        place(canvas,textimg(["HATA BAR"],Y,180),170,p)
        for k,(t,x,y) in enumerate(WORDS):
            if i<sc['s']+6+k*6: continue
            d.text((x,y+14*math.sin(i/14+k)),t,font=font(110),fill=WHITE if k<5 else Y,anchor='lm')
    elif b=='#box':
        q=ease(p); y0=int(230-(1-q)*60)
        d.rounded_rectangle((90,y0,990,y0+290),36,fill=(255,255,255))
        d.text((140,y0+60),"Sizniñ tiliñizde?",font=font(48),fill=(110,118,130),anchor='lm')
        txt="köp = ?"; n=max(0,min(len(txt),int((i-sc['s']-10)/4)))
        d.text((140,y0+180),txt[:n]+("|" if (i//10)%2 else ""),font=font(120),fill=INK,anchor='lm')
    else:
        lines=b.split('|')
        start=620 if b=='?' else (440 if b=='AI' else 215)
        if b=='?': place(canvas,textimg(['?'],col,560),110,p)
        else:
            e=sc['id']=='e'
            top=450 if e else (200 if len(lines)>1 or b=='AI' else 300)
            place(canvas,textimg(lines,col,190 if e else (min(start,200) if len(lines)>1 else start)),top,p)
    if sc['id']=='e':
        for k,(n,t) in enumerate([("Bahtiyar Karimov",13.4),("Şoahmad Mutalov",15.5)]):
            f0=new(t)
            if i>=f0:
                q=ease((i-f0)/9); x=int(90-(1-q)*700); y=420+k*0
                y=130+k*0
                yy=220+k*108
                d.rectangle((x,yy,x+14,yy+70),fill=Y); d.text((x+40,yy+35),n,font=font(62),fill=WHITE,anchor='lm')
def grade(a):
    x=a/255.0
    x=np.interp(x,[0,.25,.5,.8,1],[0,.215,.49,.79,.955])
    g=x.mean(axis=2,keepdims=True); return np.clip((g+(x-g)*1.08)*255,0,255).astype(np.uint8)
LUT=grade(np.dstack([np.arange(256)]*3).astype(float)).reshape(256,3)[:,0]
def captions(canvas,i):
    cur=None
    for k,c in enumerate(caps):
        end=caps[k+1][0] if k+1<len(caps) else N
        if c[0]-3<=i<min(end,c[1]+12): cur=c
    if not cur: return
    a,b,txt=cur[:3]; f=font(70); d=ImageDraw.Draw(canvas)
    words=txt.split(); lines=[[]]
    for wd in words:
        if f.getlength(' '.join(lines[-1]+[wd]))>940 and lines[-1]: lines.append([])
        lines[-1].append(wd)
    tot=sum(len(w)+1 for w in words); acc=0; pos=(i-a)/max(1,b-a)*tot
    y=1640-(len(lines)-1)*45
    for ln in lines:
        x=W/2-f.getlength(' '.join(ln))/2
        for wd in ln:
            on=acc<=pos<acc+len(wd)+1
            d.text((x,y),wd,font=f,fill=Y if on else WHITE,stroke_width=7,stroke_fill=INK,anchor='lm')
            x+=f.getlength(wd+' '); acc+=len(wd)+1
        y+=90
_g=(np.clip(np.linspace(0,1.5,520),0,1)**1.4*245).astype(np.uint8)
FADE=(Image.new('RGB',(W,520),INK),Image.fromarray(np.repeat(_g[:,None],W,1)))
def frame(i,rgb,al):
    sc=next(s for s in scenes if s['s']<=i<s['e']); n=scenes.index(sc)
    z=(0.73 if sc['id'] in('b','j','l','m','o','q','v','w') else 0.76 if sc['id'] in('k','n','s') else [0.80,0.84,0.78,0.86][n%4])+0.025*ease((i-sc['s'])/max(30,sc['e']-sc['s']))
    tw,th=int(W*z),int(H*z); ox,oy=(W-tw)//2,H-th
    P=Image.fromarray(LUT.astype(np.uint8)[rgb]).resize((tw,th),Image.LANCZOS)
    am=np.asarray(Image.fromarray(al).resize((tw,th),Image.BILINEAR),np.float32)
    ramp=np.clip(np.minimum(np.arange(tw),np.arange(tw)[::-1])/110.0,0,1)   # soft shoulder edges
    low=np.clip((np.arange(th)/th-0.62)/0.12,0,1)[:,None]
    M=Image.fromarray(am.astype(np.uint8))
    c=backdrop(sc['bg'],i)
    big(c,sc,i)
    shadow=Image.new('RGB',(tw,th),NAVY if sc['bg']=='yellow' else Y)
    c.paste(shadow,(ox-22,oy+4),M)
    c.paste(P,(ox,oy),M)
    dr=ImageDraw.Draw(c); dr.rectangle((0,1525,W,H),fill=INK); dr.rectangle((0,1525,W,1533),fill=Y)
    captions(c,i)
    k=i-sc['s']
    if n>0 and k<7:   # wipe
        d=ImageDraw.Draw(c); x=int(-700+(k/7)*2100)
        d.polygon([(x,0),(x+330,0),(x+130,H),(x-200,H)],fill=Y if sc['bg']!='yellow' else NAVY)
    return c
def reader(path,fmt,ch):
    p=subprocess.Popen(['ffmpeg','-v','error','-i',path,'-f','rawvideo','-pix_fmt',fmt,'-'],stdout=subprocess.PIPE)
    k=-1; last=None
    def get(j):
        nonlocal k,last
        while k<j:
            b=p.stdout.read(720*1280*ch)
            if len(b)<720*1280*ch: break
            last=b; k+=1
        a=np.frombuffer(last,np.uint8); return a.reshape(1280,720,3) if ch==3 else a.reshape(1280,720)
    return get
if __name__=='__main__':
    audio()
    print('dur',N/FPS,'scenes',[(s['id'],round(s['s']/FPS,2)) for s in scenes],flush=True)
    rv,ra=reader('stab.mp4','rgb24',3),reader('alpha.mp4','gray',1)
    if len(sys.argv)>1:
        for t in sys.argv[1:]:
            i=int(float(t)*FPS); frame(i,rv(src[i]),ra(src[i])).save(f't/o_{int(float(t)*10):04d}.png')
        sys.exit()
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','voice.wav',
      '-af','highpass=f=70,equalizer=f=3000:t=q:w=1:g=1.5,acompressor=threshold=-28dB:ratio=2.5:attack=10:release=150:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000',
      '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
      '-c:v','libx264','-preset','medium','-crf','20','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','v5.mp4'],stdin=subprocess.PIPE)
    for i in range(N):
        enc.stdin.write(frame(i,rv(src[i]),ra(src[i])).tobytes())
        if i%300==0: print(i,flush=True)
    enc.stdin.close(); enc.wait(); print('done')
