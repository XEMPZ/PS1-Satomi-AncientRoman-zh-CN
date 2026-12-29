from inspect13 import *
from PIL import Image,ImageDraw
import numpy as np,hashlib,zipfile
from collections import Counter
d=P('r21-dot'); target=(d/'satomi-cn-r21-dot.bin').read_bytes()
r19=P('r19/satomi-cn-r19.bin').read_bytes()
edits=b.read_csv(d/'edits.csv'); x=bytearray(b.extract_file(r19,*files[EXE])); occupied=set()
for r in edits:
 assert r['file']==EXE
 i=int(r['offset'],16);old=bytes.fromhex(r['before']);new=bytes.fromhex(r['after'])
 assert len(old)==len(new) and x[i:i+len(old)]==old
 for k in range(i,i+len(new)):assert k not in occupied;occupied.add(k)
 x[i:i+len(new)]=new
expected=bytearray(r19);b.put_file(expected,*files[EXE],x);assert target==expected
del expected
changed=[]
for lba in range(len(target)//2352):
 i=lba*2352;a=r19[i:i+2352];z=target[i:i+2352]
 if a!=z:
  assert a[:24]==z[:24] and z[15]==2 and not z[18]&32 and b.repair_sector(z)==z
  changed.append(lba)
assert target[344*2352:42799*2352]==r19[344*2352:42799*2352] and target[83006*2352:]==r19[83006*2352:]
assert b.sha256_file(P('r21-dot-rebuilt/satomi-cn-r21-dot.bin'))==b.sha256_bytes(target)
def diff(a,b,boxes=[]):
 x=np.array(Image.open(a).convert('RGB'));y=np.array(Image.open(b).convert('RGB'));assert x.shape==y.shape
 z=np.any(x!=y,axis=-1);yy,xx=np.where(z)
 mask=np.zeros(z.shape,bool)
 for x0,y0,x1,y1 in boxes:mask[y0:y1,x0:x1]=True
 return dict(changed_pixels=len(xx),bounds=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]if len(xx)else None,outside=int(np.count_nonzero(z&~mask)))
boxes=[(120,80+j*16,144,92+j*16)for j in range(6)]
full={}
for p in P('takes/r21-dot-full').glob('*.png'):
 q=P('takes/r20-dot-b-full')/p.name
 if q.exists():full[int(p.stem)]=diff(q,p,boxes)
for i in (1530,2160,3196,5462,8193,8552,17811,18382,20022,26652,27973,28693,28813,29863):assert full[i]['changed_pixels']==0,(i,full[i])
saya={}
for i in (3714,5790,8154):
 saya[i]=diff(P('r18/QA/saya')/f'{i}.png',P('takes/r21-dot-saya')/f'{i}.png');assert saya[i]['changed_pixels']==0
sound={}
for i in [1530,1590,1650,1710,1770,1830,1920,2070,2130,2250]:
 sound[i]=diff(P('takes/r20-dot-b-sound')/f'{i}.png',P('takes/r21-dot-sound')/f'{i}.png',[(128,56,176,68),(128,72,176,84)])
cards=json.loads(P('r21-dot-card/sessions.json').read_text());cardsha='3578d2a0874e96f2c3ac47f2b615b028b5ce482395114857aeb838cb92941d78'
assert cards['stages']['write']['after']==cards['stages']['read']['after']==cardsha
cores={name:b.sha256_file(P(r'D:/Program Files/Steam/steamapps/common/RetroArch/cores')/name)for name in ('mednafen_psx_libretro.dll','swanstation_libretro.dll')}
out=dict(r19=b.sha256_bytes(r19),r21=b.sha256_bytes(target),changed_sectors=changed,edit_counts=dict(Counter(r['kind'] for r in edits)),media_unchanged=True,exact_rebuild=True,same_frame=full,saya=saya,sound=sound,card_sha=cardsha,cores=cores)
(d/'r21-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('sectors',changed,'edits',out['edit_counts'],'exact full frames',sum(not x['changed_pixels']for x in full.values()),'total',len(full),'diffs',{k:v for k,v in full.items()if v['changed_pixels']},'saya',saya,'sound',sound,'card',cardsha)
pairs=[('EQUIP 12px',P('takes/r20-dot-b-full/25080.png'),P('takes/r21-dot-full/25080.png')),('EQUIP 12px',P('takes/r20-dot-b-full/25200.png'),P('takes/r21-dot-full/25200.png')),('SOUND',P('takes/r20-dot-b-sound/1830.png'),P('takes/r21-dot-sound/1830.png')),('MEMORY CARD',P('takes/r20-dot-b-beetle/2600.png'),P('takes/r21-dot-beetle-equip/2600.png'))]
pic=Image.new('RGB',(1120,len(pairs)*510),'#151925');draw=ImageDraw.Draw(pic)
for i,(label,a,z)in enumerate(pairs):
 for k,p in enumerate([a,z]):
  if not p.exists():continue
  im=Image.open(p);im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST)
  draw.text((8+560*k,i*510+4),label+' '+('r20-dot-b'if k==0 else'r21-dot'),fill='white')
  pic.paste(im,(560*k,i*510+24))
pic.save(d/'before-after.png')
