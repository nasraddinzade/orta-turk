import sherpa_onnx, numpy as np, wave, sys
w=wave.open('/mnt/user-data/uploads/orta-turk-video/_work/n/a48.wav'); sr=w.getframerate(); ch=w.getnchannels()
x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,ch).mean(1).astype(np.float32)/32768
c=sherpa_onnx.OfflineSpeechDenoiserConfig(model=sherpa_onnx.OfflineSpeechDenoiserModelConfig(dpdfnet=sherpa_onnx.OfflineSpeechDenoiserDpdfNetModelConfig(model='dpdf48.onnx'),num_threads=2))
r=sherpa_onnx.OfflineSpeechDenoiser(c).run(x,sr)
y=np.asarray(r.samples,np.float32); n=min(len(x),len(y))
# 12 % of the original is mixed back so consonants keep their natural edge
m=0.9*y[:n]+0.1*x[:n]
o=wave.open('clean.wav','wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(r.sample_rate); o.writeframes((np.clip(m,-1,1)*32767).astype(np.int16).tobytes())
def q(a,s):
    f=a[:len(a)//(s//20)*(s//20)].reshape(-1,s//20); d=20*np.log10(np.sqrt((f**2).mean(1))+1e-9); return [round(float(v),1) for v in np.percentile(d,[5,95])]
print(sr,r.sample_rate,len(x),len(y),'before',q(x,sr),'after',q(m,r.sample_rate))
