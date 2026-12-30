from pathlib import Path as P
import sys,json,subprocess,concurrent.futures as cf
src=P('qa.py').read_text()
insert="""
  if i==32:
   test=name[4:]
   def put(off,buf):c.memmove(ram+off,buf,len(buf))
   def get(off,n):return c.string_at(ram+off,n)
   if test=='pack':
    put(0x1c19f8,bytes([176,195,203,116,69,75,178,201]+list(range(24))))
   if test=='spell':
    put(0x1b5da0+0x21,bytes([35]))
    put(0x1b5da0+0x28,b'\\\\xff'*4+b'\\\\x1f')
    put(0x1b5da0+0x1c,bytes([203]))
    put(0x1b5da0+0x1d,bytes([195]))
    put(0x1b5da0+0x1f,bytes([176]))
    put(0x1b5da0+0x20,bytes([7]))
   if test=='empty':put(0x1c19f8,bytes([255])*32)
   if test=='sale':put(0x92610,struct.pack('<I',9999));put(0x1c19f8,bytes([176,195,203,116,69,75,178,201]+[255]*24))
   dump(out/'QA_ONLY_RAM.json',dict(case=test,frame=i,note='volatile data, no save, see extra24.py'))
"""
P('extra_qa.py').write_text(src.replace('  lib.retro_run()',insert+'  lib.retro_run()'))
def run(n):
 seq=json.loads(P('inputs/equip23.json').read_text())
 if n=='sale':
  seq=[e for e in json.loads(P('inputs/counter.json').read_text())if e[0]<523]+[[i,i+5,[k]] for i,k in [(520,'down'),(560,'A'),(620,'A'),(690,'down'),(740,'A'),(800,'A')]]
 elif n=='spell':
  seq=[e for e in seq if e[0]<290]+[[i,i+5,[k]]for i,k in [(300,'down'),(350,'down'),(400,'down'),(450,'down'),(500,'down'),(550,'up'),(600,'up'),(650,'A')]]
 else:
  seq=[e for e in seq if e[0]<105]+[[i,i+5,[k]]for i,k in [(120,'A'),(190,'down'),(240,'down'),(300,'right'),(380,'left'),(430,'up'),(490,'up'),(550,'A'),(610,'B'),(670,'B')]]
 P(f'inputs/{n}24.json').write_text(json.dumps(seq))
 state=20022 if n=='sale' else 24800
 with open('r24-'+n+'.log','w')as f:subprocess.run([sys.executable,'-B','-X','utf8','extra_qa.py','r24-dot','r24-'+n,'850','--state',f'takes/r24-full/{state}.state','--seq',n+'24','--every','20'],stdout=f,stderr=subprocess.STDOUT,check=True)
with cf.ThreadPoolExecutor(4)as pool:list(pool.map(run,['sale']))

