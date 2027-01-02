import onnxruntime as ort, numpy as np, subprocess, time
W,H=720,1280
s=ort.InferenceSession('rvm.onnx',providers=['CPUExecutionProvider'])
dec=subprocess.Popen(['ffmpeg','-v','error','-i','stab.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','alpha.mp4'],stdin=subprocess.PIPE)
r=[np.zeros((1,1,1,1),np.float32)]*4; dr=np.array([0.4],np.float32); n=0; t=time.time()
while True:
    b=dec.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    x=np.frombuffer(b,np.uint8).reshape(H,W,3).transpose(2,0,1)[None].astype(np.float32)/255
    o=s.run(None,{'src':x,'r1i':r[0],'r2i':r[1],'r3i':r[2],'r4i':r[3],'downsample_ratio':dr})
    r=o[2:]
    enc.stdin.write((np.clip(o[1][0,0],0,1)*255).astype(np.uint8).tobytes()); n+=1
    if n in(30,600): print(n,(time.time()-t)/n,flush=True)
enc.stdin.close(); enc.wait(); print('frames',n,time.time()-t)
