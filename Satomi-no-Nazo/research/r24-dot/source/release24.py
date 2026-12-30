from pathlib import Path as P
import shutil,json,zipfile,hashlib,subprocess,sys
d=P('r24-dot');vid=P('recordings/r24')
pub=P(r'release-output/Satomi-no-Nazo')
out=pub/d;stem='satomi-cn-r24-dot';z=d/(stem+'-patch.zip')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def copy(p,q):
 q.parent.mkdir(exist_ok=True,parents=True)
 if not q.exists():shutil.copy2(p,q)
 assert sha(p)==sha(q),(p,q)
def load(f):return json.loads(f.read_text(encoding='utf8'))
def write(f,s):f.write_text(s,encoding='utf8')
def pack():
 src=d/'source'
 for n in 'build23 carriers inspect13 r21_dot_b patch15 apply_patch routes23 audit24 card15 r20_beetle r21_swan cores23 pressure qa evidence24 extra24 sale24 trace readtrace prepare_video movie24 release24 make_portable'.split():copy(P(n+'.py'),src/(n+'.py'))
 for f in P('inputs').glob('*.json'):copy(f,src/f)
 for f in [*vid.glob('*.py'),*(vid/'inputs').glob('*.json')]:copy(f,src/'video'/f.relative_to(vid))
 for f in ['edl.json','剪辑清单.md','encoder.json','ffprobe.json','timeline.csv','DOT_new_video_contact.jpg','DOT_new_video_verify.json','DOT_decode.log','video-QA.json','strict-decode.log','video-focus.jpg','r24_av_provenance.json','encode.progress']:
  copy(vid/f,d/f)
 for f in pub.glob('详细攻略_里见之谜_PS1.*'):copy(f,d/f.name)
 files=['README.md','KNOWN_ISSUES.md','apply_patch.py','patch.json',stem+'.cue',stem+'.xdelta']
 checks=''.join(sha(d/p)+'  '+p+'\n'for p in files)
 write(d/'SHA256SUMS',checks)
 if not z.exists():
  with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED)as arc:
   for f in files+['SHA256SUMS']:arc.write(d/f,f)
 with zipfile.ZipFile(z)as arc:
  assert arc.testzip()is None and set(arc.namelist())==set(files+['SHA256SUMS'])
  for f in arc.namelist():assert arc.read(f)==(d/f).read_bytes()
  expanded=vid/'package-test'
  if not expanded.exists():arc.extractall(expanded)
 write(P(str(z)+'.sha256'),sha(z)+'  '+z.name+'\n')
 target=vid/'from-zip'
 if not target.exists():
  from inspect13 import D
  subprocess.run([sys.executable,'-B','-X','utf8',expanded/'apply_patch.py',D.parents[1]/'Satomi no Nazo (Japan)',target],check=True)
 for ext in ['bin','cue']:assert sha(target/(stem+'.'+ext))==sha(d/(stem+'.'+ext))
 print('ZIP',sha(z))
def publish():
 assert not out.exists(),out
 assert sha(pub/'r22-dot/satomi-cn-r22-dot.bin')==load(d/'audit.json')['base']
 out.mkdir()
 for p in d.rglob('*'):
  if p.is_file():copy(p,out/p.relative_to(d))
 mp=vid/load(vid/'video-QA.json')['file'];copy(mp,out/mp.name)
 print(out)
if __name__=='__main__':
 pack();publish()
