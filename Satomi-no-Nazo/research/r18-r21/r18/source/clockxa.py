from pathlib import Path
base=Path.cwd().parents[1]/'Satomi/r8_gateai_20261228'
src=(base/'r10_targeted/xa.py').read_text().split('def match():')[0].replace('os.chdir(Path(__file__).parent)','').replace("p=Path('../r9_followup')","p=base/'r9_followup'")
exec(src)
takes=base.parents[1]/'汉化发布视频_20261229/Satomi/takes/story'
import csv
a=np.fromfile(takes/'sound.s16le','<i2').reshape(-1,2).mean(1)/32768
clock=[int(r['samples_end']) for r in csv.DictReader((takes/'frames.csv').open())]
for ch,lba,x in streams():
 z=resample_poly(x,1,21).astype('f')
 v=np.array([np.std(t) for t in np.array_split(z,max(1,len(z)//900))])
 print('XA',ch,lba,len(x)/37800,np.round(np.percentile(v,[5,25,50,95]),4),flush=True)
 if ch==1:
  h=np.cumsum(np.r_[0.,z.astype(float)**2])
  for frame in [3000,3300,4400,5900,7400,7950,8150]:
   y=resample_poly(a[clock[frame]:clock[frame]+44100],2,49).astype('f')
   r=correlate(z,y,'valid');r/=np.sqrt((h[len(y):]-h[:-len(y)])*sum(y*y)+1e-8)
   print(frame,round(r.argmax()/1800,3),round(float(r.max()),3),'frame0',frame-r.argmax()/30,flush=True)
