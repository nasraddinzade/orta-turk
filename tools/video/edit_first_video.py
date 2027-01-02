#!/usr/bin/env python3
"""Монтаж: вырезает паузы, чередует крупность, цвет, субтитры, чистит звук.
Запуск из папки _work: python3 render.py seg  (можно несколько раз), затем python3 render.py final"""
import subprocess, sys, os, time, glob
SRC = "../document_5316697963693648884.mp4"
OUT = "../orta-turk-instagram.mp4"
# (начало, конец, текст) по времени оригинала
S = [
 (0.29,1.96,"Selam, dostlar!"),
 (2.22,4.36,"Siz meni añlarsiz mı?"),
 (4.84,6.96,"Bu saatda men ortaq"),
 (7.31,8.86,"türk tilinde söylemekdemen."),
 (9.52,10.72,"Bu eski bir fikir."),
 (11.07,13.10,"Taşkentli alimler"),
 (13.10,15.31,"Bahtiyar Karimov ve Şoahmad Mutalov"),
 (15.73,16.85,"«Ortatürk» tilini qurdular."),
 (17.95,18.95,"Birinçi variantı"),
 (19.45,21.30,"1992-nçi yılda çıqdı."),
 (23.26,24.62,"Men bu fikirni aldım"),
 (24.94,27.40,"ve onıñ üstünde süniy intellekt,"),
 (28.01,30.14,"AI yardımı ile işlemekdemen."),
 (30.71,31.40,"Maqsadım bir."),
 (32.33,35.00,"Türk, azerbaycanlı, özbek, qazaq,"),
 (35.86,37.57,"qırğız, türkmen, tatar"),
 (38.26,41.00,"ve uyğur bir-birini añlasın."),
 (43.14,45.77,"Men bu yerde yeñi videolar qoyacaqmen."),
 (46.57,49.05,"Her videoda başqa bir metin oquyacaqmen."),
 (50.49,53.03,"Bu tilde köp-çoq hata bar."),
 (54.68,56.35,"AI her tilni bilmez,"),
 (56.72,58.65,"men de bilmezmen."),
 (59.50,61.70,"Onıñ üçün sizniñ yardımıñız kerek."),
 (64.76,65.99,"Ne añlamadıñız?"),
 (67.40,69.10,"Sizniñ tiliñizde bu söz ne?"),
 (70.27,72.20,"Videonıñ astında yazıñız"),
 (72.20,73.80,"ya maña yazıñız."),
 (75.71,76.18,"Keliñiz,"),
 (76.75,77.60,"birge işleyeyik!"),
 (78.47,79.93,"Bu tilni her türk añlasın!"),
 (80.54,81.72,"Sağ boluñuz!"),
]
PRE, POST, FPS, DUR = 0.14, 0.20, 30, 81.74
cuts = []
for a, b, _ in S:
    a2, b2 = max(0, a - PRE), min(DUR, b + POST)
    if cuts and a2 - cuts[-1][1] < 0.30: cuts[-1][1] = max(cuts[-1][1], b2)
    else: cuts.append([a2, b2])
for c in cuts:                                   # ровно по кадрам
    c[0] = round(c[0]*FPS)/FPS; c[1] = c[0] + round((c[1]-c[0])*FPS)/FPS
starts, t = [], 0
for a, b in cuts: starts.append(t); t += b - a
TOTAL = t
def new(x):
    for (a, b), s in zip(cuts, starts):
        if x <= b: return s + max(0, x - a)
    return TOTAL
def ts(x):
    cs = int(round(x*100)); return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"

def write_ass():
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat ExtraBold,74,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,6,2,5,90,90,0,1
Style: Top,Montserrat ExtraBold,58,&H00141414,&H00141414,&H0000B3FF,&H00000000,0,0,0,0,100,100,2,0,3,16,0,8,60,60,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{ts(0)},{ts(TOTAL)},Top,,0,0,0,,ORTAQ TÜRK TİLİ"]
    for i, (a, b, txt) in enumerate(S):
        st, en = new(a - 0.06), new(b + 0.15)
        if i + 1 < len(S): en = min(en, new(S[i+1][0] - 0.06))
        for w in ("Ortatürk", "AI", "añlarsiz", "añlasın"):
            txt = txt.replace(w, "{\\c&H00C8FF&}" + w + "{\\c&HFFFFFF&}")
        ev.append(f"Dialogue: 1,{ts(st)},{ts(en)},Sub,,0,0,0,,{{\\pos(540,1575)\\fscx88\\fscy88\\t(0,110,\\fscx100\\fscy100)}}{txt}")
    open("subs.ass", "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
    # отдельный .srt для правок
    def s2(x): ms=int(round(x*1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
    with open("../orta-turk-instagram.srt", "w", encoding="utf-8") as f:
        for i, (a, b, txt) in enumerate(S):
            en = new(b + 0.15)
            if i + 1 < len(S): en = min(en, new(S[i+1][0] - 0.06))
            f.write(f"{i+1}\n{s2(new(a-0.06))} --> {s2(en)}\n{txt}\n\n")

COLOR = "curves=all='0/0 0.25/0.22 0.5/0.49 0.8/0.79 1/0.955',eq=saturation=1.07"
def seg():
    write_ass(); begin = time.time()
    for i, ((a, b), s) in enumerate(zip(cuts, starts)):
        out = f"seg{i:02d}.mkv"
        if os.path.exists(out): continue
        if time.time() - begin > 110: print("ещё не всё"); return
        z = 1.0 if i % 2 == 0 else 1.11
        d = b - a
        vf = (f"fps={FPS},setpts=PTS-STARTPTS,crop=trunc(iw/{z}/2)*2:trunc(ih/{z}/2)*2:(iw-ow)/2:(ih-oh)*0.52,"
              f"scale=1080:1920:flags=lanczos:in_color_matrix=bt601:out_color_matrix=bt709,{COLOR},"
              f"setpts=PTS+{s:.4f}/TB,ass=subs.ass:fontsdir=.,setpts=PTS-STARTPTS,format=yuv420p")
        af = f"afade=t=in:d=0.02,afade=t=out:st={d-0.03:.3f}:d=0.03"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{a:.4f}","-t",f"{d:.4f}","-i",SRC,"-vf",vf,"-af",af,
            "-t",f"{d:.4f}","-c:v","libx264","-preset","fast","-crf","19","-profile:v","high",
            "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
            "-c:a","pcm_s16le","-ar","48000","tmp.mkv"], check=True)
        os.replace("tmp.mkv", out); print("готов", i+1, "из", len(cuts), flush=True)
    print("ВСЕ")

def final():
    open("list.txt","w").write("".join(f"file 'seg{i:02d}.mkv'\n" for i in range(len(cuts))))
    af = ("pan=mono|c0=0.5*c0+0.5*c1,highpass=f=80,afftdn=nr=10:nf=-55,equalizer=f=3000:t=q:w=1:g=2,"
          "acompressor=threshold=-30dB:ratio=3:attack=10:release=150:makeup=4,loudnorm=I=-14:TP=-1.5:LRA=9")
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i","list.txt","-c:v","copy","-af",af,
        "-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",OUT], check=True)
    print("длина", round(TOTAL,1), "с")

print("кусков", len(cuts), "итог", round(TOTAL,1))
{"seg": seg, "final": final}[sys.argv[1]]()
