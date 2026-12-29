from inspect13 import *
from PIL import Image,ImageDraw
import numpy as np,hashlib
from collections import Counter
d=P('r22-dot');old=P('r21-dot/satomi-cn-r21-dot.bin').read_bytes();target=(d/'satomi-cn-r22-dot.bin').read_bytes()
edits=b.read_csv(d/'edits.csv');x=bytearray(b.extract_file(old,*files[EXE]));occupied=set()
for r in edits:
 assert r['file']==EXE
 i=int(r['offset'],16);a=bytes.fromhex(r['before']);z=bytes.fromhex(r['after'])
 assert len(a)==len(z) and x[i:i+len(a)]==a
 for k in range(i,i+len(z)):assert k not in occupied;occupied.add(k)
 x[i:i+len(z)]=z
expected=bytearray(old);b.put_file(expected,*files[EXE],x);assert target==expected
del expected
changed=[]
for lba in range(len(target)//2352):
 i=lba*2352;a=old[i:i+2352];z=target[i:i+2352]
 if a!=z:
  assert a[:24]==z[:24] and z[15]==2 and not z[18]&32 and b.repair_sector(z)==z
  changed.append(lba)
assert target[344*2352:42799*2352]==old[344*2352:42799*2352] and target[83006*2352:]==old[83006*2352:]
assert b.sha256_file(P('r22-dot-rebuilt/satomi-cn-r22-dot.bin'))==b.sha256_bytes(target)==b.sha256_file(P('r22-dot-d/satomi-cn-r22-dot-d.bin'))
def diff(a,b):
 x=np.array(Image.open(a).convert('RGB'));y=np.array(Image.open(b).convert('RGB'));assert x.shape==y.shape
 z=np.any(x!=y,axis=-1);yy,xx=np.where(z)
 return dict(changed_pixels=len(xx),bounds=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]if len(xx)else None)
full={}
for p in P('takes/r22-dot-d-full').glob('*.png'):
 q=P('takes/r21-dot-full')/p.name
 if q.exists():full[int(p.stem)]=diff(q,p)
for i in (1530,2160,3196,5462,8193,8552,17811,18382,20022,26652):assert full[i]['changed_pixels']==0,(i,full[i])
saya={}
for i in (3714,5790,8154):
 saya[i]=diff(P('r18/QA/saya')/f'{i}.png',P('takes/r22-dot-saya')/f'{i}.png')
 assert saya[i]['changed_pixels']==0
sound={}
for i in [1530,1590,1650,1710,1770,1830,1920,2070,2130,2250]:
 sound[i]=diff(P('takes/r21-dot-sound')/f'{i}.png',P('takes/r22-dot-sound')/f'{i}.png')
 assert sound[i]['changed_pixels']==0
out=dict(base=b.sha256_bytes(old),r22=b.sha256_bytes(target),changed_sectors=changed,edit_count=len(edits),media_unchanged=True,exact_rebuild=True,full=full,saya=saya,sound=sound)
(d/'r22-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('sectors',changed,'edits',len(edits),'full',len(full),'exact',sum(not v['changed_pixels']for v in full.values()),'diffs',{k:v for k,v in full.items()if v['changed_pixels']})

