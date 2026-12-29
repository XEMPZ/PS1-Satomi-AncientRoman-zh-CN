from subtitles import E
from cutscenes import *
sys.path.insert(0,str(BASE))
from verify import patch
FINAL=P('v16')
AUD=P('audit16')
def extend(d):
    tag=f'Roman-CN-D{d}'
    base=OUT/(tag+'.bin')
    dest=FINAL/base.name
    assert filehash(base)==read(OUT/f'D{d}.json')['output']
    assert not dest.exists()
    changes={}
    table=read(E/'table.json')
    for name,_ in assets(d):
        frames=index(base,name)
        for fid,cd,key,n,cap,caption in table:
            if cd!=d or key!=name:continue
            seq=frames[n]
            assert fid==seq[0][0]+d*1000000 and cap==len(seq)*2016
            bs=(E/f'{fid}.bs').read_bytes()
            assert len(bs)<=cap and bs[2:4]==b'\0\x38' and bs[6:8]==b'\2\0'
            data=bs.ljust(cap,b'\0')
            for k,(i,s) in enumerate(seq):
                a=bytearray(s)
                struct.pack_into('<I',a,36,(len(bs)+3)&~3)
                a[44:52]=bs[:8]
                a[56:2072]=data[2016*k:2016*(k+1)]
                assert i not in changes and s==disc.fix(bytearray(s))
                changes[i]=disc.fix(a)
    with base.open('rb') as f,dest.open('xb') as h:
        for i in sorted(changes):
            left=i*2352-f.tell()
            while left:
                b=f.read(min(left,4<<20));h.write(b);left-=len(b)
            f.seek(2352,1)
            h.write(changes[i])
        shutil.copyfileobj(f,h,4<<20)
    with base.open('rb') as f,dest.open('rb') as h:
        idx,_=iso(h)
        assert idx==iso(f)[0]
        f.seek(0);h.seek(0)
        for i in range(base.stat().st_size//2352):
            a=f.read(2352);b=h.read(2352)
            if i not in changes:assert a==b
            else:assert a[:36]==b[:36] and a[40:44]==b[40:44] and a[50:56]==b[50:56] and changes[i]==b
    dump(AUD/f'D{d}/diff-v15.json',sorted(changes))
    metrics=[]
    for name,_ in assets(d):
        frames=index(dest,name)
        for fid,cd,key,n,cap,caption in table:
            if cd!=d or key!=name:continue
            seq=frames[n]
            bs=(E/f'{fid}.bs').read_bytes()
            assert b''.join(s[56:2072] for _,s in seq)==bs.ljust(cap,b'\0')
            metrics.append([key,n,seq[0][0],seq[-1][0],cap,len(bs),int.from_bytes(bs[:2],'little'),bs[4],caption])
    assert len(metrics)==sum(row[1]==d for row in table)
    with open(AUD/f'D{d}/frames.csv','w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['name','frame','first','last','budget','used','half32','q','text']]+metrics)
    shutil.copyfile(base.with_suffix('.cue'),dest.with_suffix('.cue'))
    print('CUE verified',dest,len(metrics),len(changes),flush=True)
if __name__=='__main__':
    if 'package' not in sys.argv:
        FINAL.mkdir(exist_ok=True)
        assert all(p.name in ('apply_patch.py','Roman-CN.m3u') and p.read_bytes()==(OUT/p.name).read_bytes() for p in FINAL.iterdir())
        assert len((E/'decode.csv').read_text().splitlines())==len(read(E/'table.json'))
        for name in ['Roman-CN.m3u','apply_patch.py']:shutil.copyfile(OUT/name,FINAL/name)
        for d in (1,2):extend(d)
    for d in (1,2):patch(d,FINAL,AUD)
    (FINAL/'SHA256SUMS.txt').write_text(''.join(f'{filehash(p)}  {p.name}\n' for p in sorted(FINAL.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'))


