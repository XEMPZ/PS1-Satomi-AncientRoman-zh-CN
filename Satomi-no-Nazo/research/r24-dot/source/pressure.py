"""QA only: inject into volatile emulated RAM on a branch of THIS revision."""
import json,sys,subprocess,concurrent.futures as cf
from pathlib import Path as P
part="""
  if i==o.inject:
   scenario=o.case
   def put(off,buf):c.memmove(ram+off,buf,len(buf))
   def get(off,n):return c.string_at(ram+off,n)
   def setitem(dst,src):put(0x93544+24*dst,get(0x93544+24*src,4))
   if scenario=='prices':
    for dst,src,price,attack in [(69,176,99999,9999),(71,195,9999,999),(75,116,999,99),(178,178,1,9)]:
     setitem(dst,src);base=0x93544+24*dst
     put(base+20,struct.pack('<I',price));put(base+12,struct.pack('<H',attack))
    put(0x92610,struct.pack('<I',99999))
   else:
    put(0x92610,struct.pack('<I',9999 if scenario=='four' else 99999))
    put(0x1b5da0,'あいうえお'.encode('cp932')+bytes(2))
    put(0x1b5ec0,'カタカナ'.encode('cp932')+bytes(2))
    for addr in (0x1b5da0,0x1b5ec0):
     put(addr+14,struct.pack('<4H',9999,9999,9999,9999))
    put(0x8ca56,get(0x8ca56+18*34,12) if scenario!='four' else get(0x8ca56+18*34,8)+get(0x8ca56,2)+bytes(2))
    if scenario!='fight':
     setitem(69,176);setitem(75,116)
     put(0x1b5dbc,b'\\x45')
   dump(out/'QA_ONLY_RAM.json',dict(case=scenario,frame=i,note='temporary RAM only; see pressure.py'))
"""
s=P('qa.py').read_text().replace('  lib.retro_run()',part+'  lib.retro_run()').replace(' o=ap.parse_args()',""" ap.add_argument('--inject',type=int)
 ap.add_argument('--case')
 o=ap.parse_args()""")
P('volatile.py').write_text(s)
v,pfx=sys.argv[1:3]
seq=json.loads(P('inputs/full.json').read_text())
P('inputs/equip23.json').write_text(json.dumps([[a-24801,e-24801,k]for a,e,k in seq if a>=24801]))
P('inputs/unequip23.json').write_text(json.dumps([[a-24801,e-24801,k]for a,e,k in seq if 24801<=a<25095]+[[i,i+5,[k]]for i,k in [(297,'up'),(360,'A'),(420,'B'),(480,'B'),(540,'B'),(600,'B')]]))
P('inputs/inspect23.json').write_text(json.dumps([[a,e,k]for a,e,k in json.loads(P('inputs/pickup.json').read_text())if a<1250]+[[1250,1256,['A']],[1340,1346,['B']],[1410,1416,['B']],[1470,1476,['B']]]))
def run(r):
 n,route,st,end,inject,frames=r
 args=[sys.executable,'-B','-X','utf8','volatile.py'if inject else 'qa.py',v,pfx+n,str(end),'--state',f'takes/{pfx}full/{st}.state','--seq',route,'--every','30','--photo',*map(str,frames)]
 if inject:args+=['--case',n,'--inject',str(inject)]
 with open(pfx+n+'.log','w')as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
 print(n,flush=True)
with cf.ThreadPoolExecutor(4) as pool:
 list(pool.map(run,[('prices','counter',20022,875,375,[600,640,680,700,735]),('four','equip23',500+24300,575,35,[278,400,450]),('long','equip23',24800,575,35,[278,400,450]),('fight','combat',26652,1540,1180,[1330,1420,1450]),('remove','unequip23',24800,660,0,[330,410,550]),('inspect','inspect23',17811,1520,0,[1140,1280,1360,1450])]))

