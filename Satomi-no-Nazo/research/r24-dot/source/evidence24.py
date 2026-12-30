from pathlib import Path as P
from PIL import Image,ImageDraw,ImageFont
import numpy as np,json,shutil,hashlib
d=P('r24-dot');qa=d/'QA';qa.mkdir(exist_ok=True)
t=P('takes');base=P('../r22-dot/QA')
def path(n):return t/('r24-'+n)
def diff(f,g):
 a,b=[np.array(Image.open(p).convert('RGB'))for p in (f,g)]
 y,x=np.where(np.any(a!=b,2))
 return dict(pixels=len(x),box=[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(x)else None)
def copy(p,q):q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
def load(p):return json.loads(p.read_text(encoding='utf8'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
meta=load(d/'patch.json');records={}
for dr in sorted(t.glob('r24-*')):
 tag=dr.name[4:]
 j=load(dr/'run.json');assert meta['target']in j['hashes'].values() and meta['cue']in j['hashes'].values()
 isQA=(dr/'QA_ONLY_RAM.json').exists()
 dest=qa/('RAM-only'if isQA else 'play')/tag
 for p in dr.iterdir():
  if p.suffix in ('.png','.json'):copy(p,dest/p.name)
 records[tag]=dict(folder=dest.relative_to(d).as_posix(),end=j['end'],seq=j['options']['seq'],state=j['state'],qa_only=isQA,png_count=len(list(dr.glob('*.png'))))
for n in ['read','write','blank']:
 for p in P('r24-dot-card/work/D1',n).iterdir():
  if p.suffix in ('.png','.json'):copy(p,qa/'card'/n/p.name)
for n in ['checks.json','sessions.json']:copy(P('r24-dot-card')/n,qa/'card'/n)
card=load(qa/'card/sessions.json')
assert card['bin']==meta['target'] and card['stages']['read']['after']==card['stages']['write']['after']=='3578d2a0874e96f2c3ac47f2b615b028b5ce482395114857aeb838cb92941d78'
diffs={}
for cur,old in [('full','d-full'),('saya','saya'),('sound','sound'),('pickup','pickup'),('combat','d-combat'),('counter','counter')]:
 diffs[cur]={}
 for p in base.glob(old+'-*.png'):
  g=path(cur)/p.name[len(old)+1:]
  if g.is_file():diffs[cur][g.stem]=diff(p,g)
for cur in ['sound','saya']:assert all(z['pixels']==0 for z in diffs[cur].values())
for i in (1530,3196,5462,8193,8552,17811,18382,20022,26652):assert diffs['full'][str(i)]['pixels']==0
for i in (1530,2160,3196,5462,8193,8552):assert diff(path('full')/f'{i}.png',path('rebuilt')/f'{i}.png')['pixels']==0
def maskdiff(n,i):
 a=np.array(Image.open(path(n)/f'{i}.png'))
 b=a[20:32,24:48].min(2)>150;c=a[206:218,88:112].min(2)>150
 assert b.sum()>60
 return int((b!=c).sum())
masks={i:maskdiff('combat',i)for i in [1330,1360,1390,1420,1450]}
assert not any(masks.values())
def panel(entries,cols,out,scale=1):
 w=256*scale;h=240*scale+30
 img=Image.new('RGB',(w*cols,h*((len(entries)+cols-1)//cols)),'#101926')
 pen=ImageDraw.Draw(img);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
 for i,(label,p) in enumerate(entries):
  pic=Image.open(p).convert('RGB')
  if pic.size==(256,240):pic=pic.resize((w,h-30),Image.Resampling.NEAREST)
  else:pic.thumbnail((w,h-30))
  x=i%cols*w;y=i//cols*h;img.paste(pic,(x+(w-pic.width)//2,y+30))
  pen.text((x+6,y+3),label,font=font,fill='#fcd07a'if label.startswith('r24')else '#c2d7ea')
 img.save(d/out)
items=[]
for n,i,label in [('full',2160,'起名'),('full',20550,'商店·价格'),('full',21000,'商店·类别'),('pickup',1140,'道具对象'),('full',25080,'选人和装备'),('full',25200,'装备候选'),('combat',1330,'战斗红字'),('full',29863,'职业变更')]:
 p=base/(('d-'if n in ['full','combat']else '')+n+'-'+str(i)+'.png')
 copy(p,qa/'r22'/p.name)
 items.extend([('r22  '+label,p),('r24  '+label,path(n)/f'{i}.png')])
panel(items,4,'before-after.png',2)
def show(lst,cols,out):panel([(lab+'  '+str(i),path(n)/f'{i}.png')for n,i,lab in lst],cols,out)
show([('prices',600,'RAM · 99999'),('prices',640,'RAM · +999'),('prices',680,'RAM · 999'),('four',278,'RAM · 5字模拟职业'),('long',278,'RAM · 姓名 / 9999'),('long',400,'RAM · 长短名混排'),('fight',1330,'RAM · 战斗'),('spell',320,'RAM · 法术'),('spell',380,'RAM · HP40000'),('spell',520,'RAM · 防御 +100'),('pack',140,'RAM · 32件'),('pack',320,'RAM · 翻页'),('pack',580,'RAM · 目标'),('empty',140,'RAM · 空栏'),('sale',600,'RAM · 卖出保留小字'),('sale',840,'RAM · 卖出确认')],4,'stress.png')
show([(core+'-'+route,i,core+' '+route)for core in ['beetle','swan']for route,ids in [('equip',[2600,2800,4600,4900]),('status',[3000,4100,4800,5500])]for i in ids],4,'cores.png')
panel([(n+'  '+str(i),qa/'card'/n/f'{i}.png')for n,ids in [('write',[13850,14000,14300,14500,14700]),('read',[2000,2300,2600,7000,7300])]for i in ids],5,'card.png')
show([(n,i,n)for n,ids in [('name',[240,360,400,440]),('inspect',[1140,1280,1360,1450]),('full',[20500,20680,20760,21180,25080,25200,25260,25680]),('remove',[330,410,550,660]),('combat',[1330,1360,1390,1420]),('full',[28693,28813,29863,30388])]for i in ids],4,'regression.png')
dump(d/'tests.json',dict(bin=meta['target'],runs=records,card=card['stages'],r22_pixel_diffs=diffs,battle_name_mismatched_ink_pixels=masks,rebuilt_matches=[1530,2160,3196,5462,8193,8552]))
print(sum(r['png_count']for r in records.values()),len(records),masks)

