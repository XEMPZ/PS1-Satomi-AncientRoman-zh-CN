from pathlib import Path as P
import sys,subprocess,json
from lines import izumi,saya
v=sys.argv[1]; d=P(v)
j=lambda s:json.loads((P('inputs')/(s+'.json')).read_text())
def save(n,l):
 p=P('inputs')/(n+'.json')
 if p.exists():assert j(n)==l
 else:p.write_text(json.dumps(l))
def run(n,end,seq,step=60,*args):
 cmd=[sys.executable,'-B','qa.py',v,v+n,str(end),'--seq',seq,'--every',str(step),*map(str,args)]
 print(cmd,flush=True)
 with P(v+n+'.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
save('full',[e for e in j('story') if e[0]<26653]+[[x+26653,y+26653,k] for x,y,k in j('north')])
def cold(n,lines):
 pts=[round(2964+60*(a+b)/2) for (a,s),(b,_) in zip(lines,lines[1:]+[(89.3,'')])]
 if n=='full':pts.extend([1350,1530,1800,2160,2520,2790,8550,9000,9450,13000,13950,15840,20640,25080,25200]+[26653+i for i in [1320,1440,1620,2040,2160,2850,2940,3090,3210,3300,3390,3450,3510]])
 run(n,30388 if n=='full' else 10400,n,90,'--audio','--photo',*pts,'--snap',3200,4200,4201,5700,8120,8329,8550,8551,8552,8553,9300,'--watch','1713c','1ea50','1d574','1fa4c','1c3c4','16270','667dc','--save',*[i for i in [1700,17811,18382,20022,26652,27840] if n=='full'])
if sys.argv[2]=='saya':cold('saya',saya)
if sys.argv[2]=='full':
 cold('full',izumi)
 for name,st,end in [('pickup',17811,1495),('town',18382,1352),('counter',20022,875)]:
  run(name,end,name,30,'--state',f'takes/{v}full/{st}.state','--watch','1c3c4')

