from pathlib import Path as P
import subprocess,sys,json,concurrent.futures as cf
disc,pfx=sys.argv[1:3]
def run(name,seq,end,step=60,st=0,photo=[],save=[],snap=[],tool='qa'):
 tag=pfx+name
 args=[sys.executable,'-B','-X','utf8',tool+'.py',disc,tag,str(end),'--seq',seq,'--every',str(step),'--photo',*map(str,photo),'--save',*map(str,save),'--snap',*map(str,snap)]
 if st:args+=['--state',f'takes/{pfx}full/{st}.state']
 with open(tag+'.log','w')as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
 print(tag,flush=True)
def photos(k):return json.loads(P('../r22-dot/QA/'+k+'-run.json').read_text())['options']['photo']
def full():
 run('full','full',30388,120,0,photos('d-full')+[20460,20500,20680,20760,21180,25020,25260,25320,25440,25680,25752,26492,27960,29860], [1700,17811,18382,20022,24800,26652],[20550,25080,25200,28000])
def branches():
 with cf.ThreadPoolExecutor(4) as t:
  jobs=[t.submit(run,n,n,e,step,st,photos(k))for n,e,step,st,k in [('pickup',1495,20,17811,'pickup'),('combat',1540,10,26652,'d-combat'),('counter',875,25,20022,'counter')]]
  jobs.append(t.submit(run,'name','name_test',700,20,1700))
  for h in jobs:h.result()
if __name__=='__main__':
 with cf.ThreadPoolExecutor(3) as t:
  q=t.submit(full)
  if 'all'in sys.argv:
   a=t.submit(run,'sound','r19sound',2300,60,0,photos('sound'))
   b=t.submit(run,'saya','saya',10400,240,0,photos('saya'))
   a.result();b.result()
  q.result()
 branches()
