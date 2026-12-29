"""Compare direct PCSX callbacks. Run after verify_live. No state, no card."""
import numpy as np
from PIL import Image
from pathlib import Path as P
import sys,json,subprocess,hashlib
v=sys.argv[1]
d=P(v)
rd=lambda p: json.loads(p.read_text(encoding='utf8'))
live=rd(d/'live.json')
data={}
for key in ['full','saya']:
 frames=[r['sampled_frame'] for r in live[key]['rows']]
 extra=sorted(set(frames+[4200,8329,8552,9000,9450]))
 base=P('takes')/(v+key)
 def capture(disc,tag):
  folder=P('takes')/tag
  if not folder.exists():
   subprocess.run([sys.executable,'-B','qa.py',disc,tag,'9450','--seq',key,'--every','90','--photo',*map(str,extra)],check=True)
  run=rd(folder/'run.json')
  assert run['start']==0 and run['state'] is None
  assert rd(folder/'inputs.json')==rd(base/'inputs.json')
  assert rd(d/'build.json')['base' if disc=='r10' else 'bin'] in run['hashes'].values()
  return folder
 old=capture('r10',v+'ref'+key)
 checks={}
 for i in sorted(set(frames+list(range(2970,8371,90))+[4200,8329])):
  a,b=(np.asarray(Image.open(t/f'{i}.png')) for t in (old,base))
  pix=np.any(a!=b,axis=2);y,x=np.where(pix)
  if len(x):assert min(y)>=208 and max(y)<220,i
  if i in frames:assert len(x)>0
  if i>=8329:assert not len(x)
  checks[i]=int(len(x))
 data[key]={'diff_pixels_inside':checks,'outside':0}
 if key=='full':
  again=capture(v+'-rebuilt',v+'rebuilt')
  shared=[f for f in again.glob('*.png') if (base/f.name).exists()]
  for f in shared:assert f.read_bytes()==(base/f.name).read_bytes(),f
  data[key]['rebuilt_identical_pngs']=len(shared)
 print(key,len(checks),data[key].get('rebuilt_identical_pngs'),flush=True)
(d/'compare.json').write_text(json.dumps(data,indent=2))
