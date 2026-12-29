"""Apply the local r10 patch to verified Japanese tracks."""
import hashlib,os,shutil,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    if len(sys.argv)!=2:raise SystemExit('python -B apply_patch.py "original track directory"')
    src=Path(sys.argv[1]).resolve();tracks=[src/f'Satomi no Nazo (Japan) (Track {i}).bin' for i in (1,2)]
    expected=['6fae755c9baf8266e838f37c2d990b2302a6decdd600f5c262538ffacd744ee8','7d97afd3daa5ce8bb77adcdb1f88baff8f52f4b838d6c4570bdd0f9cfe9dd54b']
    for p,h in zip(tracks,expected):
        if sha(p)!=h:raise ValueError('Original track SHA-256 mismatch: '+p.name)
    tool=shutil.which('xdelta3')
    if not tool:raise RuntimeError('xdelta3 must be on PATH')
    if sha(ROOT/'patch'/'satomi-cn-r10.xdelta')!='0ce3c674f7e6dfb286c95f295900111ac29a4df974b977184809ae3416decabf':raise ValueError('Patch SHA-256 mismatch')
    out=ROOT/'applied'
    if out.exists():raise FileExistsError(out)
    with TemporaryDirectory(dir=ROOT) as d:
        merged=Path(d)/'original.bin'
        with merged.open('xb') as f:
            for p in tracks:
                with p.open('rb') as q:shutil.copyfileobj(q,f)
        if sha(merged)!='8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889':raise ValueError('Concatenated original mismatch')
        target=Path(d)/'r10.bin'
        subprocess.run([tool,'-d','-s',str(merged),str(ROOT/'patch'/'satomi-cn-r10.xdelta'),str(target)],check=True,env=dict(os.environ,TEMP=d,TMP=d))
        if sha(target)!='c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61':raise ValueError('Decoded r10 mismatch')
        out.mkdir();shutil.copyfile(target,out/'satomi-cn-r10.bin');shutil.copyfile(ROOT/'patch'/'satomi-cn-r10.cue',out/'satomi-cn-r10.cue')
    print('SHA-256 OK',out/'satomi-cn-r10.cue')
if __name__=='__main__':main()


