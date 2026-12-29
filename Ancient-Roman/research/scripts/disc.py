from recover import *
import shutil
F=[];B=[0]*256;T=[]
for i in range(256):
    j=(i<<1)^(0x11d if i>=128 else 0)
    F.append(j)
    B[i^j]=i
    v=i
    for _ in range(8):v=(v>>1)^(0xd8018001 if v&1 else 0)
    T.append(v)
def ecc(src,major,minor,mult,step):
    r=bytearray(major*2)
    for j in range(major):
        i=(j>>1)*mult+(j&1)
        a=b=0
        for _ in range(minor):
            x=src[i]
            i=(i+step)%(major*minor)
            a=F[a^x]
            b^=x
        a=B[F[a]^b]
        r[j]=a
        r[j+major]=a^b
    return r
def fix(s):
    assert len(s)==2352 and s[15]==2 and s[16:20]==s[20:24] and not s[18]&32
    edc=0
    for x in s[16:2072]:edc=(edc>>8)^T[(edc^x)&255]
    struct.pack_into('<I',s,2072,edc)
    src=bytearray(4)+s[16:2076]
    s[2076:2248]=ecc(src,86,24,2,86)
    s[2248:]=ecc(src+s[2076:2248],52,43,86,88)
    return s
def build(d,ver,dry=False,isolated=False):
    root=W/f'D{d}'
    folder=root/ver
    a=read(folder/'stage.json')
    orig=original(d)
    source=filehash(orig)
    assert source==audit(d)['source_BIN_sha256']
    tag=f'Roman-CN-D{d}'
    result=(folder if isolated else root)/(tag+'.bin')
    patch=folder/(tag+'.xdelta')
    assert not patch.exists() and not (folder/'disc.json').exists()
    if isolated:
        assert not result.exists()
    elif result.exists() and not dry:
        previous=read(root/'active.json')
        assert filehash(result)==previous['output'] and filehash(root/previous['version']/patch.name)==previous['patch']
    modified={}
    with orig.open('rb') as f:
        idx,get=iso(f)
        for path,digest in a['files'].items():
            payload=(folder/'files'/path).read_bytes()
            l,n=idx[path]
            jp=get(l,n)
            assert len(payload)==n and sha(payload)==digest and sha(jp)==filehash(root/'jp'/path)
            for i in range(0,n,2048):
                portion=payload[i:i+2048]
                if portion==jp[i:i+2048]:continue
                sec=l+i//2048
                f.seek(sec*2352)
                raw=f.read(2352)
                assert fix(bytearray(raw))==raw,(path,sec,raw[:24].hex())
                s=bytearray(raw)
                s[24:24+len(portion)]=portion
                assert sec not in modified
                modified[sec]=fix(s)
    class Sink:
        def __init__(self):self.h=hashlib.sha256()
        def write(self,b):self.h.update(b)
        def __enter__(self):return self
        def __exit__(self,*args):pass
    with (Sink() if dry else result.open('wb')) as out,orig.open('rb') as f:
        for i in sorted(modified):
            left=i*2352-f.tell()
            while left:
                part=f.read(min(left,4194304))
                assert part
                out.write(part);left-=len(part)
            f.seek(2352,1)
            out.write(modified[i])
        shutil.copyfileobj(f,out,4194304)
    if dry:
        return out.h.hexdigest(),sorted(modified)
    assert result.stat().st_size==orig.stat().st_size
    digest=filehash(result)
    print('BIN',len(modified),digest,flush=True)
    with result.open('rb') as f:
        idx2,get=iso(f)
        assert idx==idx2
        for k,v in a['files'].items():assert sha(get(*idx[k]))==v
    cue=folder/(tag+'.cue')
    text=orig.with_suffix('.cue').read_text()
    assert text.count(orig.name)==1
    cue.write_text(text.replace(orig.name,result.name),encoding='ascii')
    if not isolated:(root/cue.name).write_bytes(cue.read_bytes())
    subprocess.run(['xdelta3','-e','-9','-A','-s',orig,result,patch],check=True)
    proc=subprocess.Popen(['xdelta3','-d','-c','-s',orig,patch],stdout=subprocess.PIPE)
    h=hashlib.sha256()
    while part:=proc.stdout.read(4194304):h.update(part)
    assert proc.wait()==0 and h.hexdigest()==digest
    info=dict(version=ver,disc=d,source=source,output=digest,size=result.stat().st_size,roundtrip=h.hexdigest(),patch=filehash(patch),cue=filehash(cue),sectors=len(modified),stage=filehash(folder/'stage.json'))
    dump(folder/'disc.json',info)
    if not isolated:dump(root/'active.json',info)
    dump(folder/'lba.json',sorted(modified))
    print('verified',patch,patch.stat().st_size,info['patch'])
    if not isolated:
        with open('PROGRESS.md','a',encoding='utf8') as f:f.write(f"\n- python disc.py {d} {ver} 完成 D{d}，{len(modified)} 个 Mode2 Form1 修改扇区，ISO 位置及文件复核、xdelta3 流式回解通过。BIN {digest}，补丁 {info['patch']}。\n")
if __name__=='__main__':build(int(sys.argv[1]),sys.argv[2],isolated='--isolated' in sys.argv[3:])
