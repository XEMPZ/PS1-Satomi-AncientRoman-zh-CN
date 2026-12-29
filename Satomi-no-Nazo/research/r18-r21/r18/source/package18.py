from pathlib import Path as P
import re,json,shutil,hashlib,zipfile,subprocess,sys,os,tempfile
base=P('r18')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
manifest=json.loads((base/'patch.json').read_text())
stem=manifest['stem']
def pack(path,files):
 if path.exists():
  with zipfile.ZipFile(path) as z:
   assert set(z.namelist())==set(p.relative_to(base).as_posix() for p in files)
   for p in files:assert z.read(p.relative_to(base).as_posix())==p.read_bytes()
  return
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(f,f.relative_to(base).as_posix())
 with zipfile.ZipFile(path) as z:assert z.testzip() is None
def player():
 z=P(stem+'-patch.zip')
 pack(z,[base/name for name in ['README.md','KNOWN_ISSUES.md','apply_patch.py','patch.json',stem+'.cue',stem+'.xdelta']])
 with tempfile.TemporaryDirectory(dir=P.cwd()) as scratch:
  d=P(scratch)/'patch'
  with zipfile.ZipFile(z) as bundle:bundle.extractall(d)
  src=P.cwd().parents[2]/'Satomi no Nazo (Japan)'
  output=d.parent/'new'
  cmd=[sys.executable,'-X','utf8','apply_patch.py',src,output]
  subprocess.run(cmd,check=True,cwd=d,env=dict(os.environ,TEMP=scratch,TMP=scratch))
  for ext in ('cue','bin'):
   f=output/(stem+'.'+ext)
   assert digest(f)==digest(base/f.name)
  rejected=subprocess.run(cmd,cwd=d,capture_output=True)
  assert rejected.returncode and b'FileExistsError' in rejected.stderr
  assert digest(output/(stem+'.bin'))==manifest['target']
  print('ZIP decode passed, destination overwrite rejected',z,z.stat().st_size,digest(z))
def evidence():
 dst=base/'source';dst.mkdir(exist_ok=True)
 sources='build18 inspect13 proof18 final_text revision text13 native16 lines small16 places qa qa_routes card15 audit18 verify_live clockxa ot patch15 apply_patch evidence compare18 baseline18 replay18 package18 confirm_results'
 for name in sources.split():
  src=P(name+'.py')
  compile(src.read_bytes(),str(src),'exec')
  shutil.copyfile(src,dst/src.name)
 (dst/'inputs').mkdir(exist_ok=True)
 for src in P('inputs').glob('*.json'):shutil.copyfile(src,dst/'inputs'/src.name)
 (base/'QA/logs').mkdir(exist_ok=True)
 for name in ['clockxa','r18audit','r18live','r18patch','r18compare','r18name','r18card','r18combat','r18full','r18saya','r18town','r18counter','r18pickup','route18-alt','route18-full','confirm18']:
  src=P(name+'.log')
  shutil.copyfile(src,base/'QA/logs'/src.name)
 for p in (base/'QA').rglob('*.png'):
  assert digest(p)==digest(P('confirm18')/p.relative_to(base))
 for f in ('live.json','compare.json','edits.csv','names.csv','name-comparison.csv','build.json'):
  assert digest(base/f)==digest(P('confirm18')/f)
 (base/'SHA256SUMS.txt').touch(exist_ok=True)
 for f in base.glob('*.md'):
  for rel in re.findall(r'\]\((.*?)\)',f.read_text(encoding='utf-8-sig')):assert (base/rel).is_file(),rel
 page=base/'QA/index.html'
 for rel in re.findall(r'(?:href|src)="([^"#]+)"',page.read_text(encoding='utf8')):assert (page.parent/rel).is_file(),rel
 for r in json.loads((base/'QA/frames.json').read_text(encoding='utf8')):
  assert digest(base/'QA'/r['path'])==r['sha256']==digest(P(r['original']))
 tree=sorted(p for p in base.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
 (base/'SHA256SUMS.txt').write_text(''.join(digest(p)+'  '+p.relative_to(base).as_posix()+'\n' for p in tree),encoding='utf8')
 print('checked',len(tree),'files and independent rerun')
 print(digest(base/'SHA256SUMS.txt'))
if __name__=='__main__':
 if sys.argv[1]=='patch':player()
 elif sys.argv[1]=='evidence':evidence()


