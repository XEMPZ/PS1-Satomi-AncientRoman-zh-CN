import concurrent.futures as cf,subprocess,sys,json,hashlib
from pathlib import Path as P
disc='r24-dot-rebuilt'
card=P('r24-dot-card/read.mcd')
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(card)=='3578d2a0874e96f2c3ac47f2b615b028b5ce482395114857aeb838cb92941d78'
def run(pair):
 core,route=pair
 name='r24-'+core+'-'+route
 tool='r20_beetle.py' if core=='beetle' else 'r21_swan.py'
 dll=P('D:/Program Files/Steam/steamapps/common/RetroArch/cores')/('mednafen_psx_libretro.dll' if core=='beetle' else 'swanstation_libretro.dll')
 args=[sys.executable,'-B','-X','utf8',tool,disc,name,'6000','--card',str(card),'--seq','r22beetlestatus' if route=='status' else 'r21beetleequip','--every','150','--photo','2420','2600','2800','3000','4100','4400','4600','4800','4900','5000','5200','5500','5600','5750']
 with open(name+'.log','w')as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
 (P('takes')/name/'core.json').write_text(json.dumps(dict(core=dll.name,hash=sha(dll),card=sha(card)),indent=2))
 print(name,flush=True)
with cf.ThreadPoolExecutor(4) as t:list(t.map(run,[(c,r)for c in ['beetle','swan']for r in ['equip','status']]))
