from inspect13 import *
from lines import *
from ot import packets
import numpy as np,collections
from PIL import Image
exec(P('clockxa.py').read_text().split('takes=')[0])
v=sys.argv[1];disk=P(v);info=json.loads((disk/'build.json').read_text())
exe=b.extract_file(next(disk.glob('*.bin')).read_bytes(),*files[EXE])
samples={ch:resample_poly(xx,1,21).astype('f') for ch,lba,xx in streams() if ch in (1,2)}
def verify(name,lines,ch):
 out=P('takes')/(v+name)
 run=json.loads((out/'run.json').read_text())
 assert run['start']==0 and run['state'] is None and info['bin'] in run['hashes'].values()
 audio=[]
 for i in (3000,5900,8150):
  a=np.fromfile(out/f'{i}.pcm','<i2').reshape(-1,2).mean(1)/32768
  y=resample_poly(a,2,49).astype('f')
  z=samples[ch]
  r=correlate(z,y,'valid');h=np.cumsum(np.r_[0.,z.astype(float)**2]);r/=np.sqrt((h[len(y):]-h[:-len(y)])*sum(y*y)+1e-8)
  peak=float(r.max());zero=i-float(r.argmax())/30
  print(name,i,peak,zero)
  assert peak>0.88 and abs(2964-zero)<2
  audio.append(dict(frame=i,correlation=peak,XA_origin_in_frames=zero))
 traces=collections.defaultdict(list)
 evidence=[]
 for row in (out/'trace.txt').open():
  fields=row.split()
  frame=int(fields[0])
  if fields[1]=='8001ea50' and 0x8007c000<=int(fields[-2],16)<0x8007d000:
   traces[frame].append(fields[-1][:4])
  if frame in (2883,4199,4201,8541,8551,8553,20640) or frame==min(traces,default=-1):evidence.append(row)
 (disk/(name+'-cpu.txt')).write_text(''.join(evidence))
 assert len(traces)==len(lines)
 check=[]
 for (first,chars),(t,s),(_,_) in zip(traces.items(),lines,lines[1:]+[(89.3,'')]):
  assert ''.join(chars)==''.join('%04x'%info['codes'][c] for c in s)
  assert abs(first-2964-t*60)<4,(first,t)
  next_t=next((tt for tt,ss in lines if tt>t),89.3)
  mid=round(2964+30*(t+next_t))
  frame=np.asarray(Image.open(out/f'{mid}.png'))
  hits=total=0
  for k,c in enumerate(s):
   pos=loc(exe,info['codes'][c]);assert pos
   glyph=np.unpackbits(np.frombuffer(exe[pos:pos+22],dtype='u1')).reshape(11,16)[:,:11].astype(bool)
   x=128-6*len(s)+k*12
   fg=frame[208:219,x:x+11].min(axis=2)>224
   hits+=int((fg&glyph).sum());total+=int(glyph.sum())
  print(first,mid,s,hits,total)
  assert hits==total and total>0
  check.append(dict(start_XA=t,upload_frame=first,sampled_frame=mid,subtitle=s,glyph_pixels=total,matched=hits))
 details={}
 for i in [4200,4201,5700,8120,8329,8550,8551,8552,8553]:
  m=(out/f'{i}.ram').read_bytes()
  sel,ot,cmd=next(c for c in packets(m) if c[0])
  ps=[(hex(a),[hex(w) for w in z]) for a,z in cmd if len(z)==5 and z[0]==0xe100021f and z[1]==0x64808080]
  cap=[q for q in ps if q[1][3]=='0x3c3cd010']
  assert bool(cap)==(i<8329)
  details[i]=dict(ot=hex(ot),timer=int.from_bytes(m[0x1c737c:0x1c7380],'little'),choice=m[0x9260c],sprites=ps)
 assert details[4200]['ot']!=details[4201]['ot']
 return dict(XA=ch,audio=audio,rows=check,packets=details)
report={key:verify(key,rows,ch) for key,rows,ch in [('full',izumi,1),('saya',saya,2)]}
(disk/'live.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
