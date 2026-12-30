import sys,json,subprocess
from pathlib import Path as P
from capture import capture
if len(sys.argv)>1:
 n=sys.argv[1]; d={'sound':(2300,None,[]),'combat':(1540,26652,[]),'story':(26652,None,[17811,18382,20022,26652]),'pickup':(1495,17811,[]),'town':(1352,18382,[]),'counter':(1055,20022,[]),'north':(3734,26652,[])}
 end,st,saves=d[n]
 capture(n,end,json.loads(P('inputs/r19sound.json' if n=='sound' else f'inputs/{n}.json').read_text()),st=f'takes/story/{st}.state' if st else None,saves=saves)
else:
 for n in ('story','sound','pickup','town','counter','combat','north'):subprocess.run([sys.executable,'-X','utf8',__file__,n],check=True)
 subprocess.run([sys.executable,'-X','utf8','edit.py'],check=True)
