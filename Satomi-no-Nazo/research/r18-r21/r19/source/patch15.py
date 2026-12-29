from inspect13 import *
import subprocess,shutil
v=sys.argv[1];d=P(v);stem='satomi-cn-'+v
info=json.loads((d/'build.json').read_text())
sha=b.sha256_file
target=d/(stem+'.bin');delta=d/(stem+'.xdelta')
src=D.parents[1]/'Satomi no Nazo (Japan)'
tracks=[src/f'Satomi no Nazo (Japan) (Track {i}).bin' for i in (1,2)]
assert [sha(t) for t in tracks]==json.loads((R/'revision.json').read_text())['tracks']
assert sha(b.ORIGINAL_BIN)==info['source'] and sha(target)==info['bin']
if not delta.exists():subprocess.run(['xdelta3','-e','-9','-s',b.ORIGINAL_BIN,target,delta],check=True)
p=dict(stem=stem,source=info['source'],tracks=[sha(t) for t in tracks],target=info['bin'],cue=sha(d/(stem+'.cue')),xdelta=sha(delta))
(d/'patch.json').write_text(json.dumps(p,indent=2))
shutil.copyfile('apply_patch.py',d/'apply_patch.py')
dest=P(v+'-rebuilt')
subprocess.run([sys.executable,d/'apply_patch.py',src,dest],check=True)
assert (dest/target.name).read_bytes()==target.read_bytes()
print(p)
