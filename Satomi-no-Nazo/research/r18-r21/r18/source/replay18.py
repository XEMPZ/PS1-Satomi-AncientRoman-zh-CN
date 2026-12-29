"""Run from the original Satomi work directory under Python UTF-8 mode."""
from pathlib import Path as P
import subprocess,sys,os,json,hashlib,re
if not __debug__ or not sys.flags.utf8_mode:sys.exit('Use python -X utf8 replay18.py FRESH_NAME without -O')
v=sys.argv[1]
if not re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,29}',v):sys.exit('Need a new simple folder name')
if any(P(n).exists() for n in [v,v+'-card',v+'-rebuilt',v+'-scratch']) or list(P('takes').glob(v+'*')):sys.exit('Choose an unused name')
def run(tool,*args):
 print(tool,*args,flush=True)
 subprocess.run([sys.executable,'-B',tool+'.py',v,*args],check=True)
scratch=P(v+'-scratch').resolve()
scratch.mkdir()
os.environ.update(TEMP=str(scratch),TMP=str(scratch),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
run('build18')
assert json.loads((P(v)/'build.json').read_text())['bin']=='9e36cd2768c2aea6b95238f536df8e2d2d3da59258588f4024a69bb5d3907dce'
run('patch15')
run('audit18')
run('baseline18')
run('qa_routes','full')
run('qa_routes','saya')
run('qa',v+'name','700','--seq','name_test','--state',f'takes/{v}full/1700.state','--every','20')
run('qa',v+'combat','1540','--seq','combat','--state',f'takes/{v}full/26652.state','--every','10','--watch','1c3c4')
run('card15')
run('verify_live')
run('compare18')
run('evidence')
