from inspect13 import *
from collections import Counter
d=P('../r22-dot');info=json.loads((d/'build.json').read_text());x=b.extract_file((d/'satomi-cn-r22-dot.bin').read_bytes(),*files[EXE]);orig=P('../jp.exe').read_bytes()
held=set(info['codes'].values())|{int(r['carrier_cp932'],16) for r in b.read_csv(R/'glyph-map.csv')}
for buf in [orig[:0x6a52c],orig[0x7d21e:],x[:0x6a52c],x[0x7d21e:]]:
 held.update(u*256+v for u,v in zip(buf,buf[1:]) if 136<=u<=152)
held.update(int.from_bytes(c.encode('cp932'),'big') for c in set(''.join(r['jp'] for r in b.read_csv(R/'text-map.csv'))))
for r in b.read_csv(P('../r18/edits.csv')):
 if r['kind']=='caption':held.update(int(s,16)for s in r['jp'].split(','))
for l in info['r20']['carriers'].values():held.update(int(k,16)for k in l)
for q in info['r22']['allocations'].values():held.update(int(k,16)for k in q['carriers'])
avail={}
for n in range(0x8940,0x9873):
 if n in held:continue
 a=loc(x,n)
 if a and any(x[a:a+22]) and a>=0x6d350:avail[a]=n
runs=[]
for a in sorted(avail):
 if runs and a==runs[-1][-1]+22:runs[-1].append(a)
 else:runs.append([a])
print('available',len(avail),'largest runs',[(hex(r[0]),22*len(r))for r in sorted(runs,key=len,reverse=True)[:30]])
print('grid',len(info['grid']),'codes',len(info['codes']),'joint',len(set(info['grid'])&set(info['codes'])))
