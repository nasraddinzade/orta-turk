import base64, json, subprocess, os
from plan import *
from playwright.sync_api import sync_playwright
T={k:[round(new(x),3) for x in v] for k,v in {
 "hist":[9.52,11.07,13.10,14.2,15.73,17.95,19.45],
 "peoples":[30.71,32.35,33.0,33.75,34.45,35.9,36.45,37.05,38.4,39.2],
 "word":[50.49,50.9,51.2,51.5,51.8,52.1],
 "ask":[64.76,67.40]}.items()}
font=lambda f:base64.b64encode(open(f,'rb').read()).decode()
HTML="""<!doctype html><meta charset=utf-8><style>
@font-face{font-family:M;src:url(data:font/ttf;base64,"""+font("Montserrat-ExtraBold.ttf")+""");font-weight:800}
@font-face{font-family:M;src:url(data:font/ttf;base64,"""+font("Montserrat-Bold.ttf")+""");font-weight:700}
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden;background:#0e1a2b;font-family:M;color:#fff}
.a{position:absolute;left:0;width:1080px;text-align:center}
.y{color:#ffb300}.chip{position:absolute;background:#fff;color:#0e1a2b;font-weight:800;font-size:46px;padding:18px 30px;border-radius:60px;white-space:nowrap;transform:translate(-50%,-50%)}
.card{position:absolute;left:90px;width:900px;background:#fff;color:#0e1a2b;border-radius:36px;padding:38px;font-size:62px;font-weight:800;text-align:center}
svg{position:absolute;left:0;top:0}
</style><body><div id=bg></div><div id=s></div></body>"""
JS="""
const E=p=>{p=Math.max(0,Math.min(1,p));const c=1.5;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const L=p=>Math.max(0,Math.min(1,p));
function pop(t,at,html,style,cls){if(t<at)return'';const p=(t-at)/.32;return `<div class="${cls||'a'}" style="${style};opacity:${L(p*2)};scale:${.55+.45*E(p)}">${html}</div>`}
function slide(t,at,html,style,dx){if(t<at)return'';const p=L((t-at)/.4),e=1-Math.pow(1-p,3);return `<div class="card" style="${style};opacity:${p};translate:${dx*(1-e)}px 0">${html}</div>`}
function bg(t){let s='<svg width=1080 height=1920>';for(let i=0;i<26;i++){const x=(i*397)%1080,y=((i*613)%1920+t*(14+i%5*6))%1920,r=3+i%4*3;s+=`<circle cx=${x} cy=${y} r=${r} fill="#ffb300" opacity=.22 />`}return s+'</svg>'}
const badge='<div class=a style="top:190px"><span style="background:#ffb300;color:#141414;font-size:42px;font-weight:800;padding:10px 22px;letter-spacing:2px">ORTAQ TÜRK TİLİ</span></div>';
const SC={
hist(t,T){let h=badge;
 if(t<T[1]) h+=pop(t,T[0],'Bu eski<br>bir <span class=y>fikir</span>','top:480px;font-size:150px;line-height:1.1');
 else if(t<T[4]) h+=pop(t,T[1],'Taşkentli <span class=y>alimler</span>','top:380px;font-size:74px')+slide(t,T[2],'Bahtiyar<br>Karimov','top:540px',-500)+slide(t,T[3],'Şoahmad<br>Mutalov','top:840px',500);
 else if(t<T[5]) h+=pop(t,T[4],'<span class=y>«Ortatürk»</span>','top:520px;font-size:138px')+pop(t,T[4]+.4,'tilini qurdular','top:740px;font-size:76px');
 else{const yr=Math.round(1900+92*L((t-T[5])/(T[6]-T[5]+.25)));
  h+=pop(t,T[5],'Birinçi variantı','top:400px;font-size:84px')+pop(t,T[5]+.15,String(yr),'top:560px;font-size:310px;color:#ffb300')
   +`<div style="position:absolute;top:960px;left:140px;height:14px;border-radius:7px;width:${800*L((t-T[5])/1.6)}px;background:#fff"></div>`
   +pop(t,T[6]+.9,'yılda çıqdı','top:1010px;font-size:80px')}
 return h},
peoples(t,T){let h=badge+pop(t,T[0],t<T[9]?'Maqsadım <span class=y>bir</span>':'bir-birini <span class=y>añlasın</span>','top:300px;font-size:88px');
 const N=['Türk','Azerbaycanlı','Özbek','Qazaq','Qırğız','Türkmen','Tatar','Uyğur'],cx=540,cy=800;
 let pts=N.map((n,i)=>{const a=-Math.PI/2+i*Math.PI/4;return[cx+330*Math.cos(a),cy+290*Math.sin(a)]});
 let s='<svg width=1080 height=1920>';
 pts.forEach((p,i)=>{if(t>T[i+1]){const k=L((t-T[i+1])/.3);s+=`<line x1=${p[0]} y1=${p[1]} x2=${p[0]+(cx-p[0])*k} y2=${p[1]+(cy-p[1])*k} stroke="#ffb300" stroke-width=7 />`}});
 if(t>T[9])pts.forEach((p,i)=>pts.forEach((q,j)=>{if(j>i)s+=`<line x1=${p[0]} y1=${p[1]} x2=${q[0]} y2=${q[1]} stroke="#ffb300" stroke-width=3 opacity=${.55*L((t-T[9])/.6)} />`}));
 h+=s+'</svg>';
 pts.forEach((p,i)=>h+=pop(t,T[i+1],N[i],`left:${Math.max(180,Math.min(900,p[0]))}px;top:${p[1]}px`,'chip'));
 return h},
word(t,T){let h=badge+pop(t,T[0],'<span class=y>köp-çoq</span>','top:330px;font-size:170px');
 const R=[['Türkçe','çok'],['Azərbaycanca','çox'],['Oʻzbekcha','koʻp'],['Қазақша','көп'],['Татарча','күп']];
 R.forEach((r,i)=>h+=pop(t,T[i+1]-.25,`<span style="float:left;color:#6b7686;font-size:46px">${r[0]}</span><span style="float:right">${r[1]}</span>`,`top:${600+i*122}px;padding:24px 44px;height:108px;font-size:52px`,'card'));
 return h},
ask(t,T){let h=badge;
 h+=pop(t,T[0],'Ne<br><span class=y>añlamadıñız?</span>','top:350px;font-size:112px;line-height:1.15');
 if(t>T[1]){const s='köp = ?',n=Math.floor(L((t-T[1]-.3)/1.1)*s.length);
  h+=pop(t,T[1],'Sizniñ tiliñizde<br>bu söz ne?','top:700px;font-size:70px;line-height:1.3')
   +pop(t,T[1]+.2,`<span style="color:#0e1a2b">${s.slice(0,n)}</span><span style="color:#ffb300">|</span>`,'top:950px;height:150px;font-size:70px;text-align:left;padding:32px 50px','card')}
 return h}};
window.render=(name,t,T)=>{document.getElementById('bg').innerHTML=bg(t);document.getElementById('s').innerHTML=SC[name](t,T)};
"""
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1080,"height":1920}); err=[]
    pg.on("pageerror",lambda e:err.append(str(e)))
    pg.set_content(HTML); pg.add_script_tag(content=JS); pg.evaluate("document.fonts.ready")
    for name,(x,y) in SCENES.items():
        f=subprocess.Popen(["ffmpeg","-y","-v","error","-f","image2pipe","-framerate",str(FPS),"-i","-","-vf","scale=out_color_matrix=bt709,format=yuv420p",
            "-c:v","libx264","-crf","19","-preset","medium","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",f"g_{name}.mp4"],stdin=subprocess.PIPE)
        n=int(round((y-x)*FPS))
        for i in range(n):
            pg.evaluate("a=>render(...a)",[name,x+i/FPS,T[name]]); f.stdin.write(pg.screenshot(type="jpeg",quality=93))
        pg.screenshot(path=f"/tmp/g_{name}.png"); f.stdin.close(); f.wait(); print(name,n,os.path.getsize(f"g_{name}.mp4"),err)
    b.close()
# окно с лицом: скруглённый прямоугольник
from PIL import Image, ImageDraw
m=Image.new("L",(1680,2016),0); ImageDraw.Draw(m).rounded_rectangle((0,0,1679,2015),radius=192,fill=255); m.resize((420,504),Image.LANCZOS).save("mask.png")
r=Image.new("RGBA",(1760,2096),(0,0,0,0)); ImageDraw.Draw(r).rounded_rectangle((8,8,1751,2087),radius=232,outline=(255,179,0,255),width=44); r.resize((440,524),Image.LANCZOS).save("ring.png")
