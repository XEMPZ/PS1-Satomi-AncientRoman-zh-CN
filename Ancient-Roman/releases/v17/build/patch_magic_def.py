"""One guarded status-label fix; no atlas/code change. v16.1->v17-glyph.
Can also apply to a later compatible image with explicit --compatible and label/MT guards.
Independent build, never modifies source files.
"""
from pathlib import Path
import struct,hashlib,json,shutil,subprocess,argparse,sys,zipfile
from collections import Counter
P=Path
BASEHASH={1:'4692be8815b7e19d6fa013219ee76f7374b75b9cb8377d1f43d3d7b3bdc6c445',2:'43f4af11d3b412d03132eda9876e91b8ff1b91a24907f4a42e9fee509bcbe8e'}
BASEHASH[2]='43f4af11d3b412d03132eda9876e91b8ff1b91a24907f4a42e9fee509bcb4b8e'
ORIGHASH={1:'0aa14007783baae369811fc306651359c0055c4c44382285f3e7ecc0b61ab5e5',2:'4333032347d737da6bbd8d0eb490a0d4ab19bdf2ff5829c93ef63c596b774303'}
EXEBASE=0x8000f800
F=[];B=[0]*256;T=[]
for i in range(256):
    j=(i<<1)^(0x11d if i>=128 else 0)
    F.append(j); B[i^j]=i
    v=i
    for _ in range(8):v=(v>>1)^(0xd8018001 if v&1 else 0)
    T.append(v)
def ecc(src,major,minor,mult,step):
    r=bytearray(major*2)
    for j in range(major):
        i=(j>>1)*mult+(j&1);a=b=0
        for _ in range(minor):
            x=src[i];i=(i+step)%(major*minor);a=F[a^x];b^=x
        a=B[F[a]^b];r[j]=a;r[j+major]=a^b
    return r
def fix(s):
    assert len(s)==2352 and s[15]==2 and s[16:20]==s[20:24] and not s[18]&32
    edc=0
    for x in s[16:2072]:edc=(edc>>8)^T[(edc^x)&255]
    struct.pack_into('<I',s,2072,edc)
    src=bytearray(4)+s[16:2076]
    s[2076:2248]=ecc(src,86,24,2,86);s[2248:]=ecc(src+s[2076:2248],52,43,86,88)
    return s
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bsha(b): return hashlib.sha256(b).hexdigest()
def iso(f):
    def get(l,n):
        f.seek(l*2352)
        return b''.join(f.read(2352)[24:2072] for _ in range((n+2047)//2048))[:n]
    pvd=get(16,2048); assert pvd[1:6]==b'CD001'
    files={}
    def walk(r,path):
        l,n=struct.unpack_from('<I4xI',r,2)
        if not r[25]&2:
            files[path]=(l,n);return
        b=get(l,n);i=0
        while i<n:
            if not b[i]:i=(i//2048+1)*2048;continue
            rec=b[i:i+b[i]];i+=len(rec)
            if rec[33]<2:continue
            name=rec[33:33+rec[32]].decode().split(';')[0]
            assert '/' not in name and chr(92) not in name and '..' not in name
            walk(rec,(path+'/' if path else '')+name)
    walk(pvd[156:190],'')
    return files,get
def readjson(p):return json.loads(p.read_text(encoding='utf-8'))
def writejson(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def readlabels(e,d,g):
    delta=(d-1)*328
    table=0x8d748-delta;mt=0x83970-delta
    labels=['等级','魔攻','攻击','魔抗','防御','暴伤','速度','暴率']
    res=[]
    for i,text in enumerate(labels):
        p=struct.unpack_from('<I',e,table+12*i+8)[0]-EXEBASE
        raw=e[p:p+5]
        chars=''.join({int(v['code'],16):k for k,v in g.items()}.get(int.from_bytes(raw[j:j+2],'big'),'?') for j in (0,2))
        if i==3:assert chars in ('魔抗','魔防'),(d,chars,raw.hex())
        else:assert chars==text and raw[-1]==0,(d,i,chars,raw.hex())
        res.append(dict(characters=chars,offset=p,raw=raw.hex(),codes=[raw[j:j+2].hex() for j in (0,2)],tokens=[f'{struct.unpack_from("<H",e,mt+2*(int.from_bytes(raw[j:j+2],"big")-0x8140))[0]:04x}' for j in (0,2)]))
    return res
def verify_patch(source,target,patch,expected):
    subprocess.run(['xdelta3','-e','-9','-A','-s',str(source),str(target),str(patch)],check=True)
    h=hashlib.sha256()
    with subprocess.Popen(['xdelta3','-d','-c','-s',str(source),str(patch)],stdout=subprocess.PIPE) as proc:
        while b:=proc.stdout.read(4<<20):h.update(b)
        assert proc.wait()==0 and h.hexdigest()==expected
    return sha(patch)
def build(d,base,out,ref,orig=None,compatible=False):
    tag=f'Roman-CN-D{d}'; source=base/(tag+'.bin'); target=out/source.name
    oldhash=sha(source)
    if not compatible:assert oldhash==BASEHASH[d],(d,oldhash)
    assert not target.exists()
    glyphs=readjson(ref/f'D{d}'/'v13_status_labels_candidate6'/'glyphs.json')
    with source.open('rb') as f:
        idx,get=iso(f)
        exe=next(n for n in idx if n.startswith('SLPS_'))
        e=bytearray(get(*idx[exe])); atlas_before=bsha(get(*idx['DATA0000/BASE.FBS']))
        labels=readlabels(e,d,glyphs)
        a=labels[3]['offset'];raw=bytes.fromhex(labels[3]['raw'])
        assert a==0x4284 and raw==bytes.fromhex('96828d5200') and labels[3]['tokens']==['d409','ffff'],labels[3]
        assert labels[4]['codes'][0]=='9668' and labels[4]['tokens'][0]=='d52c'
        e[a+2:a+4]=bytes.fromhex('9668')
        fixedlabels=readlabels(e,d,glyphs)
        assert all(x['tokens'][0]!='ffff' and x['tokens'][1]!='ffff' for x in fixedlabels)
        assert fixedlabels[3]['characters']=='魔防'
        lba=idx[exe][0]+(a+2)//2048; k=(a+2)%2048
        f.seek(lba*2352);old=f.read(2352);assert bytes(fix(bytearray(old)))==old
        assert old[24+k:26+k]==bytes.fromhex('8d52')
        new=bytearray(old);new[24+k:26+k]=bytes.fromhex('9668');new=fix(new)
        assert old[:24]==new[:24] and sum(x!=y for x,y in zip(old[24:2072],new[24:2072]))==2
    with source.open('rb') as f,target.open('xb') as dst:
        left=lba*2352
        while left:
            b=f.read(min(left,4<<20));assert b;dst.write(b);left-=len(b)
        assert f.read(2352)==old;dst.write(new);shutil.copyfileobj(f,dst,4<<20)
    newhash=sha(target)
    assert target.stat().st_size==source.stat().st_size
    with source.open('rb') as a0,target.open('rb') as b0:
        n=0
        while True:
            x=a0.read(2352*1024);y=b0.read(2352*1024)
            assert len(x)==len(y)
            if not x:break
            if x!=y:
                for j in range(0,len(x),2352):
                    if x[j:j+2352]!=y[j:j+2352]:
                        assert n+j//2352==lba and x[j:j+2352]==old and y[j:j+2352]==new
            n+=len(x)//2352
        assert n==source.stat().st_size//2352
        idx2,get=iso(b0);assert idx==idx2 and get(*idx2[exe])==e
        assert bsha(get(*idx2['DATA0000/BASE.FBS']))==atlas_before
    shutil.copyfile(source.with_suffix('.cue'),target.with_suffix('.cue'))
    incremental=out/'incremental'
    incremental.mkdir(exist_ok=True)
    incfile=incremental/(tag+'-from-v16.1.xdelta')
    inc_hash=verify_patch(source,target,incfile,newhash)
    info=dict(version=out.name,disc=d,base=oldhash,output=newhash,size=target.stat().st_size,cue=sha(target.with_suffix('.cue')),lba=lba,exe=exe,exe_offset=a+2,before='8d52',after='9668',atlas_sha256=atlas_before,before_labels=labels,after_labels=fixedlabels,changed_sectors_v16_1=1,incremental_patch=inc_hash)
    if orig:
        original=orig/f'Ancient Roman - Power of Dark Side (Japan) (Disc {d})'/f'Ancient Roman - Power of Dark Side (Japan) (Disc {d}).bin'
        assert sha(original)==ORIGHASH[d]
        patch_hash=verify_patch(original,target,target.with_suffix('.xdelta'),newhash)
        info.update(source=ORIGHASH[d],patch=patch_hash)
    writejson(out/f'D{d}.json',info)
    print(json.dumps(info,ensure_ascii=False),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('base',type=P);a.add_argument('out',type=P)
    a.add_argument('reference_work',type=P);a.add_argument('--original_root',type=P)
    a.add_argument('--compatible',action='store_true');a.add_argument('--disc',type=int,choices=(1,2))
    o=a.parse_args();assert o.base.resolve()!=o.out.resolve()
    o.out.mkdir(exist_ok=True,parents=True)
    for d in (1,2) if not o.disc else (o.disc,):build(d,o.base,o.out,o.reference_work,o.original_root,o.compatible)
    for n in ('Roman-CN.m3u','apply_patch.py'):
        if not (o.out/n).exists():shutil.copyfile(o.base/n,o.out/n)
    (o.out/'SHA256SUMS.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(o.out).as_posix()}\n' for p in sorted(o.out.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt'),encoding='utf-8')
