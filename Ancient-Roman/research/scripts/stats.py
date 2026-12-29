from layout import *
import numpy as np,itertools,collections
a=exe(1)
b=np.frombuffer((W/'D1/jp/DATA0000/BASE.FBS').read_bytes(),dtype='uint8',offset=8,count=896*256).reshape(256,896)
for i,part in enumerate(np.hsplit(b,7)):
 print(i+9,[(int(np.any((part.reshape(16,16,16,8).transpose(0,2,1,3)&(17<<j)),axis=(2,3)).sum()),int(np.count_nonzero(part&(17<<j)))) for j in range(4)])
for k in [0x83970,0x866b4]:
 t=np.frombuffer(a,dtype='<u2',count=0x16a2,offset=k)
 print([(hex(i),collections.Counter(hex(int(q>>10)) for q in t[i:i+256] if q!=65535).most_common(2)) for i in range(0,0x16a2,256)][:10])
 print('planes',collections.Counter(hex(int(q>>10)) for q in t if q!=65535))
 print('gaps',sorted([(len(list(g)),hex(n)) for n,g in itertools.groupby([],lambda x:x)]))
 import re
 print([(hex(m.start()+k),len(m.group())) for m in re.finditer(b'\xff{80,}',t.tobytes())][:6])
for d in (1,2):
 r=read(W/f'D{d}/text.json')
 diffs=[]
 ft=0
 for (name,c),grp in itertools.groupby(r,lambda x:(x['file'],x['field']//280576)):
    g=list(grp)
    j=(W/f'D{d}/jp/S00'/name).read_bytes()[c*280576:][:280576]
    start=min(x['target']%280576 for x in g)
    size=sum(2*len(x['zh'])+1 for x in g)
    if any(j[start:start+size]) or start+size>0x4050:diffs.append((name,c,start,size,j[start:start+4].hex(),hex(struct.unpack_from('<I',j,4)[0])))
    ft+=len([x for x in g if len(x['zh'])*2>len(x['original'])//2])
 print('overflows',ft,len(diffs),diffs[:6])
 print('疑似',sum('内容内容' in x['zh'] for x in r),sum(' ' in x['zh'] for x in r))
 print('ctrl',[(hex(ord(c)),n) for c,n in collections.Counter(''.join(x['zh'] for x in r)).items() if ord(c)<32])
print('exe changes')
v=next((W/'D1/r4').glob('SLPS*')).read_bytes()
for offset in (0x1170,0x1280,0x3680,0x3990,0x1458,0x810a4):
 i=offset+0x800
 print(hex(i),a[i:i+32].decode('cp932','replace').__repr__(),decode(v[i:i+32]).__repr__())
