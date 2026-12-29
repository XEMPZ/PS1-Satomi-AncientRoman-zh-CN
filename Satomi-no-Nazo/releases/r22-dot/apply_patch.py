"""python apply_patch.py JAPANESE_TRACK_DIR NEW_OUTPUT_DIR | requires xdelta3."""
from pathlib import Path
import sys,subprocess,shutil,hashlib,json,tempfile,os
def digest(f):
 with f.open('rb') as stream:
  h=hashlib.sha256()
  for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
  return h.hexdigest()
def require(check,msg):
 if not check:raise ValueError(msg)
def main():
 if len(sys.argv)!=3:sys.exit(__doc__)
 root=Path(__file__).resolve().parent
 info=json.loads((root/'patch.json').read_text(encoding='utf8'))
 src,dest=map(lambda s:Path(s).resolve(),sys.argv[1:])
 stem=info['stem']
 patch=root/(stem+'.xdelta');cue=root/(stem+'.cue')
 require(digest(patch)==info['xdelta'] and digest(cue)==info['cue'],'补丁或 CUE 校验失败')
 tool=shutil.which('xdelta3')
 require(tool,'找不到 xdelta3')
 tracks=[src/f'Satomi no Nazo (Japan) (Track {i}).bin' for i in (1,2)]
 require([digest(t) for t in tracks]==info['tracks'],'原盘轨道校验失败')
 dest.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=dest) as scratch:
  path=Path(scratch);base=path/'source.bin';out=path/(stem+'.bin')
  with base.open('xb') as f:
   for t in tracks:
    with t.open('rb') as g:shutil.copyfileobj(g,f)
  require(digest(base)==info['source'],'原盘合并校验失败')
  subprocess.run([tool,'-d','-s',base,patch,out],check=True,env=dict(os.environ,TEMP=scratch,TMP=scratch))
  require(digest(out)==info['target'],'目标校验失败')
  shutil.copyfile(cue,dest/cue.name);out.rename(dest/out.name)
 print(dest/cue.name,info['target'])
if __name__=='__main__':main()
