import os,struct,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly,correlate
from numba import njit
os.chdir(Path(__file__).parent)
p=Path('../r9_followup')
@njit
def decode(blocks):
    out=np.empty(len(blocks)*112,np.float32)
    for ch in range(2):
        a=b=t=0
        for block in blocks:
            for i in range(4):
                h=int(block[4+i*2+ch]); f=h>>4; s=h&15
                assert f<=3 and s<=12
                for j in range(28):
                    d=(block[16+j*4+i]>>(4*ch))&15
                    if d>=8:d-=16
                    v=(d<<(12-s))+((a*(0,60,115,98)[f]+b*(0,0,-52,-55)[f]+32)>>6)
                    b,a=a,max(-32768,min(32767,v))
                    if ch==0:out[t]=a
                    else:out[t]+=a
                    t+=1
    return out/65536
def streams():
    raw=np.fromfile(p/'media/SATOMI.XA','u1').reshape(-1,2336)
    for ch in range(8):
        k=np.where((raw[:,1]==ch)&(raw[:,2]&4!=0))[0]
        for g in np.split(k,np.where((np.diff(k)!=8)|(raw[k[:-1],2]&129!=0))[0]+1):
            assert np.all(raw[g,:4]==raw[g,4:8]) and np.all(raw[g,3]==1)
            yield ch,int(g[0])+1551,decode(raw[g,8:2312].reshape(-1,128))
def match():
    audio=np.fromfile('boot/sound.raw','<i2').reshape(-1,2).mean(1)/32768
    clock=np.loadtxt('boot/clock.tsv',dtype=int)[:,1]
    for ch,lba,x in streams():
        z=resample_poly(x,1,21).astype('f')
        result=[]
        for frame in (4400,5900,7400,8590):
            y=resample_poly(audio[clock[frame]:clock[frame]+44100],2,49).astype('f')
            r=correlate(z,y,'valid'); h=np.cumsum(np.r_[0.,z.astype(float)**2]); r/=np.sqrt((h[len(y):]-h[:-len(y)])*sum(y*y)+1e-8)
            result.append((frame,round(r.argmax()/1800,3).item(),round(float(r.max()),3)))
        print(ch,lba,result,flush=True)
def speech(ch,times):
    x=next(v for c,l,v in streams() if c==ch)
    proc=subprocess.Popen([p/'asr/asr_ja.exe','-m',p/'asr_src/range.bin'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for start in times:
        y=resample_poly(x[int(start*37800):int((start+28)*37800)],80,189).astype('<f')
        proc.stdin.write(struct.pack('<i',len(y))+y.tobytes());proc.stdin.flush()
        for line in proc.stdout:
            if line.strip()==b'#':break
            a,b,s=line.decode().strip().split('\t',2)
            print(start+int(a)/100,start+int(b)/100,s,flush=True)
    proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
    if len(sys.argv)==1:match()
    else:speech(int(sys.argv[1]),map(float,sys.argv[2:]))
