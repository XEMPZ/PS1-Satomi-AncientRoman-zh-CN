from inspect13 import *
from PIL import Image
import numpy as np
from collections import Counter
d=P('r19')
r18=P('r18/satomi-cn-r18.bin').read_bytes()
target=(d/'satomi-cn-r19.bin').read_bytes()
assert len(target)==len(r18)
edits=b.read_csv(d/'edits.csv')
expected=bytearray(r18); areas={}; occupied=set()
for r in edits:
 f=r['file'];i=int(r['offset'],16);old=bytes.fromhex(r['before']);new=bytes.fromhex(r['after'])
 if f not in areas:areas[f]=bytearray(b.extract_file(r18,*files[f]))
 a=areas[f]
 assert len(old)==len(new) and a[i:i+len(old)]==old
 for k in range(i,i+len(new)):assert (f,k) not in occupied;occupied.add((f,k))
 a[i:i+len(new)]=new
for f,data in areas.items():b.put_file(expected,*files[f],data)
assert target==expected
del expected
changed=[]
for lba in range(len(r18)//2352):
 i=lba*2352;a=r18[i:i+2352];z=target[i:i+2352]
 if a!=z:
  assert a[:24]==z[:24] and z[15]==2 and not z[18]&32 and b.repair_sector(z)==z
  changed.append(lba)
assert target[344*2352:42799*2352]==r18[344*2352:42799*2352] and target[83006*2352:]==r18[83006*2352:]
assert b.sha256_file(P('r19-rebuilt/satomi-cn-r19.bin'))==b.sha256_bytes(target)
diffs={}
for i in (1530,2160,3196,5462,8193,8552,25080,25200,27973,28693,28813,29503,29863,30388):
 old=P('r18/QA/full')/f'{i}.png'; new=P('takes/r19full')/f'{i}.png'
 if not old.exists() or not new.exists():continue
 a=np.array(Image.open(old));z=np.array(Image.open(new));assert a.shape==z.shape
 y,x=np.where(np.any(a!=z,axis=2))
 diffs[i]=dict(changed_pixels=len(x),bounds=[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(x) else None)
# Critical title overlay must not bleed into these three original native subtitle captures.
for i in (3196,5462,8193):assert diffs[i]['changed_pixels']==0,(i,diffs[i])
out=dict(r18=b.sha256_bytes(r18),r19=b.sha256_bytes(target),changed_sectors=changed,edit_counts=dict(Counter(r['kind'] for r in edits)),media_unchanged=True,exact_rebuild=True,same_frame=diffs)
(d/'r19-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(out,ensure_ascii=False,indent=2))
