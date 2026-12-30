from inspect13 import *
j=json.loads(P('../r22-dot/build.json').read_text())
inv={v:k for k,v in j['codes'].items()}
small={n+(0x8120 if n<0xe0 else 0x8160 if n<0x1a2 else 0x8150):k for k,n in j['grid'].items()}
def txt(h):
 out=''
 for i in range(0,len(h),4):
  v=int(h[i:i+4],16)
  if not v:break
  out+=small.get(v,inv.get(v,v.to_bytes(2,'big').decode('cp932','replace'))) if v<0x8800 else inv.get(v,'~')
 return out.rstrip('　')
for a in sys.argv[1:]:
 rows={}
 for l in (P('takes/tr'+a)/'trace.txt').read_text().splitlines():
  if len(l.split())!=7:continue
  t,k,x,y,ptr,col,h=l.split()
  v=txt(h)
  if not v or v.startswith('：'):continue
  rows.setdefault(k,{}).setdefault((x,y,v),(t,ptr,col))
 for k,r in sorted(rows.items()):
  print(k,' '.join(f'{x},{y}:{v}@{t}/{p[-5:]}#{c}' for (x,y,v),(t,p,c) in list(r.items())[:6]))


