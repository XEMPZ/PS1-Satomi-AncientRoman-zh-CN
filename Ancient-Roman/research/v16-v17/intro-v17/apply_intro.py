"""Apply freshly encoded Roman CN INTRO only, independently from menu patches. Run from Roman workspace."""
from pathlib import Path as P
import sys,struct,hashlib,shutil,json,argparse
sys.path.insert(0,str(P.cwd()))
from intro import scan,R
sys.path.insert(0,str(R.resolve()))
import os
_here=P.cwd()
os.chdir(R)
import disc
os.chdir(_here)
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    a=argparse.ArgumentParser()
    a.add_argument('source',type=P)
    a.add_argument('output',type=P)
    a.add_argument('--render',type=P,default=P(__file__).parent/'render-w2')
    args=a.parse_args()
    source=args.source.resolve(); dest=args.output.resolve()
    assert source!=dest and not dest.exists()
    frames,xa=scan(source)
    patchmap={}
    for n in range(42,584):
        bs=(args.render/f'{n}.bs').read_bytes()
        nbytes=(len(bs)+3)&~3
        cap=2016*len(frames[n])
        assert 0<nbytes<=cap and bs[2:4]==b'\x00\x38' and bs[6:8]==b'\x02\x00'
        buf=bs.ljust(cap,b'\0')
        for k,(i,s) in enumerate(frames[n]):
            assert i not in patchmap and bytes(disc.fix(bytearray(s)))==s
            r=bytearray(s)
            struct.pack_into('<I',r,36,nbytes)
            r[44:52]=bs[:8]
            r[56:2072]=buf[k*2016:(k+1)*2016]
            patchmap[i]=disc.fix(r)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as f,dest.open('xb') as out:
        for i,data in sorted(patchmap.items()):
            left=i*2352-f.tell()
            while left:
                v=f.read(min(left,4<<20));assert v
                out.write(v);left-=len(v)
            f.seek(2352,1);out.write(data)
        shutil.copyfileobj(f,out,4<<20)
    assert dest.stat().st_size==source.stat().st_size
    got,xa2=scan(dest)
    assert xa2==xa and len(xa)==365
    for n in range(1,585):
        assert [i for i,_ in got[n]]==[i for i,_ in frames[n]]
        if not 42<=n<=583:
            assert got[n]==frames[n];continue
        bs=(args.render/f'{n}.bs').read_bytes()
        joined=b''.join(s[56:2072] for _,s in got[n])
        assert joined==bs.ljust(len(joined),b'\0') and all(disc.fix(bytearray(s))==s for _,s in got[n])
    # Verify all untouched sectors in large runs; changed set contains no audio or non-INTRO sectors.
    diffs=0
    with source.open('rb') as f,dest.open('rb') as g:
        for i in sorted(patchmap):
            left=i*2352-f.tell()
            while left:
                n=min(left,4<<20);assert f.read(n)==g.read(n);left-=n
            x,y=f.read(2352),g.read(2352)
            assert y==patchmap[i] and x[:24]==y[:24]
            diffs+=x!=y
        while True:
            x,y=f.read(4<<20),g.read(4<<20);assert x==y
            if not x:break
    cue=source.with_suffix('.cue')
    if cue.exists():
        txt=cue.read_text(encoding='utf-8-sig')
        assert source.name in txt
        dest.with_suffix('.cue').write_text(txt.replace(source.name,dest.name),encoding='ascii')
    report=dict(source_sha256=sha(source),target_sha256=sha(dest),frame_count=542,sector_count=len(patchmap),different_sectors=diffs,xa_sectors_identical=365,all_nonintro_bytes_identical=True,sector_header_edc_ecc_valid=True,all_frame_payloads_roundtrip=True)
    dest.with_suffix('.intro-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()

