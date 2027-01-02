#!/usr/bin/env python3
"""python3 render.py seg (несколько раз), потом python3 render.py final. Запуск из _work/v2."""
import subprocess, sys, os, time
from plan import *
SRC="../../document_5316697963693648884.mp4"
OUT="../../orta-turk-instagram-v3.mp4"
def ts(x):
    cs=int(round(x*100)); return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"
def write_ass():
    head="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat ExtraBold,82,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,110,110,0,1
Style: Top,Montserrat ExtraBold,58,&H00141414,&H00141414,&H0000B3FF,&H00000000,0,0,0,0,100,100,2,0,3,16,0,8,60,60,190,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev=[f"Dialogue: 0,{ts(0)},{ts(TOTAL)},Top,,0,0,0,,ORTAQ TÜRK TİLİ"]
    for i,(a,b,txt) in enumerate(S):
        st,en=new(a-0.05),new(b+0.15)
        if i+1<len(S): en=min(en,new(S[i+1][0]-0.05))
        w=txt.split(); tot=sum(len(x)+1 for x in w); spoken=min(new(b),en)-st; acc=0
        for k,word in enumerate(w):
            u=st+spoken*acc/tot; acc+=len(word)+1
            v=en if k==len(w)-1 else st+spoken*acc/tot
            line=" ".join(("{\\c&H00B3FF&\\fscx110\\fscy110}"+x+"{\\c&HFFFFFF&\\fscx100\\fscy100}") if j==k else x for j,x in enumerate(w))
            pop="\\fscx90\\fscy90\\t(0,100,\\fscx100\\fscy100)" if k==0 else ""
            ev.append(f"Dialogue: 1,{ts(u)},{ts(v)},Sub,,0,0,0,,{{\\pos(540,1530){pop}}}{line}")
    open("subs.ass","w",encoding="utf-8").write(head+"\n".join(ev)+"\n")
COLOR="curves=all='0/0 0.25/0.22 0.5/0.49 0.8/0.79 1/0.955',eq=saturation=1.07"
ENC=["-c:v","libx264","-preset","fast","-crf","19","-profile:v","high","-colorspace","bt709","-color_primaries","bt709",
     "-color_trc","bt709","-c:a","pcm_s16le","-ar","48000","-ac","2"]
CEN={1:(451,1100),2:(618,1088),4:(558,1024),5:(587,1003),6:(592,986),7:(640,1067),12:(616,1028),15:(514,1032),16:(533,1018)}
D=1340
def seg():
    write_ass(); begin=time.time(); P=pieces(); me=0
    for i,(a,d,s,sc) in enumerate(P):
        if sc is None: me+=1
        out=f"p{i:02d}.mkv"
        if os.path.exists(out): continue
        if time.time()-begin>105: print("ещё не всё"); return
        d=round(d*FPS)/FPS
        af=f"afade=t=in:d=0.015,afade=t=out:st={max(0,d-0.025):.3f}:d=0.025"
        cmd=["ffmpeg","-y","-v","error","-ss",f"{a:.4f}","-t",f"{d+0.1:.4f}","-i",SRC]
        if sc is None:
            z=(1.0,1.16,1.06,1.24)[me%4]; push=0.05 if me%2 else -0.05
            z0=z if push>0 else z+0.05
            k=f"({z0}+({push})*min(t/{d:.3f}\\,1))"
            vf=(f"fps={FPS},setpts=PTS-STARTPTS,scale=w='trunc(1080*{k}/2)*2':h='trunc(1920*{k}/2)*2':eval=frame:in_color_matrix=bt601:out_color_matrix=bt709,"
                f"crop=1080:1920:(iw-1080)/2:(ih-1920)*0.52,{COLOR},setpts=PTS+{s:.4f}/TB,ass=subs.ass:fontsdir=.,setpts=PTS-STARTPTS,format=yuv420p")
            cmd+=["-vf",vf,"-af",af]
        else:
            off=s-SCENES[sc][0]
            cx,cy=CEN[i]
            fc=(f"[0:v]fps={FPS},setpts=PTS-STARTPTS,format=yuv420p,pad=1740:1920:330:0,fillborders=left=330:right=330:mode=mirror,"
                f"crop={D}:{D}:{max(0,min(1740-D,cx+330-D//2))}:{max(0,min(1920-D,cy-D//2))},scale=470:470:in_color_matrix=bt601:out_color_matrix=bt709,{COLOR},format=rgba[f];"
                f"[2:v]format=gray[m];[f][m]alphamerge[c];[1:v]setpts=PTS-STARTPTS[g];[g][c]overlay=305:1205[x];[x][3:v]overlay=295:1195,format=yuv420p[v];"
                f"[0:a]{af}[au]")
            cmd+=["-ss",f"{off:.4f}","-i",f"g_{sc}.mp4","-loop","1","-framerate",str(FPS),"-i","mask.png","-i","ring.png",
                  "-filter_complex",fc,"-map","[v]","-map","[au]"]
        subprocess.run(cmd+["-t",f"{d:.4f}"]+ENC+["tmp.mkv"],check=True)
        os.replace("tmp.mkv",out); print("готов",i+1,"из",len(P),flush=True)
    print("ВСЕ")
def final():
    n=len(pieces()); open("list.txt","w").write("".join(f"file 'p{i:02d}.mkv'\n" for i in range(n)))
    marks=sorted({m for x,y in SCENES.values() for m in (x,y)})
    voice=("[0:a]pan=mono|c0=0.5*c0+0.5*c1,highpass=f=80,afftdn=nr=10:nf=-55,equalizer=f=3000:t=q:w=1:g=2,"
           "acompressor=threshold=-30dB:ratio=3:attack=10:release=150:makeup=4,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[v]")
    # тихий «вжух» на сменах сцен
    fx=[f"anoisesrc=d=0.35:c=pink:r=48000:a=0.5,highpass=f=500,lowpass=f=5000,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.15,volume=0.18,adelay={int(max(0,m-0.2)*1000)}[w{j}]" for j,m in enumerate(marks)]
    mix="[v]"+"".join(f"[w{j}]" for j in range(len(marks)))+f"amix=inputs={len(marks)+1}:duration=first:normalize=0,alimiter=limit=0.84:level=false[a]"
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i","list.txt","-filter_complex",";".join([voice]+fx+[mix]),
        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ac","2","-movflags","+faststart",OUT],check=True)
    print("длина",round(TOTAL,1))
g=sum(y-x for x,y in SCENES.values()); print("кусков",len(pieces()),"длина",round(TOTAL,1),"графики",f"{g/TOTAL:.0%}")
{"seg":seg,"final":final}[sys.argv[1]]()
