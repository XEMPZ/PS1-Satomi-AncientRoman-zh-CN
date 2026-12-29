"""v16.1 incremental terminology fixes. Operates on the private v16 build."""
from v16 import *
from subtitles import stamp
FIX=P('caption16.1')
TARGET=P('v16.1')
LOG=P('audit16.1')
NAMES={'OLDD':('约翰','乔纳森'),'SLFAR':('布洛尔','布罗亚')}
EDITS={
 '犬良屋特制馒头，只有这里才买得到哦\n▽':'犬罗屋特制馒头，\n只有这里才买得到哦▽',
 '获得了强壮男子。':'获得了强壮包。',
 '吃了硬汉馒头就会变得坚强':'吃了强壮包就能强身，',
 '吃了能量馒头就会变得更有力气。':'吃了力量包就能增加力气。',
 '吃了坚果馒头就能获得抵御魔法的力\n量。':'吃了坚果包就能增强\n抵御魔法的能力。',
 '吃下赫卡馒头，体力就会恢复。':'吃下赫卡包就能恢复体力。',
 '吃下魔力馒头，魔力就会恢复。':'吃下玛卡包就能恢复魔力。',
 '只有在这里才能买到犬罗屋和特制馒头\n哦▽':'犬罗屋特制馒头，\n只有这里才买得到哦▽',
 '伯克：你还在犹豫吧？米希莉亚酱。':'伯克：米希莉亚，你还在犹豫吧？',
 '伯克：呃，连米希莉亚酱也……':'伯克：呃，连米希莉亚也……'}
def updates(d):
    b=src(d).parent
    g=read(P(f'audit/D{d}/glyphs.json'))
    def enc(s):
        return b''.join(bytes.fromhex(g[c]['code']) if c!='\n' else b'\x81\x8f' for c in s)
    for r in read(b/'strings.json'):
        old=r['text'].replace('米希里亚','米希莉亚')
        if old not in EDITS:continue
        new=EDITS[old]
        assert r['mode']=='relative' and new.count('\n')==old.count('\n') and max(map(len,new.splitlines()))<=17 and len(new)<=len(old)
        yield 'S00/'+r['file'],r['new'],enc(old),enc(new),old,new
    m=next(r for r in read(b/'menu.json') if r['source']=='タフまん')
    assert all(g[c]['menu'] for c in '强壮包') and m['text']=='强壮男子'
    yield next((b/'files').glob('SLPS*')).name,m['offset'],enc(m['text']),enc('强壮包'),m['text'],'强壮包'
def prepare():
    FIX.mkdir(exist_ok=True)
    jobs=[];rows=[]
    limits={key:max(struct.unpack_from('<H',a[0][1],44)[0] for a in index(src(1),key).values()) for key in NAMES}
    for row in read(E/'table.json'):
        fid,d,name,n,cap,caption=row
        if name not in NAMES or NAMES[name][0] not in caption:continue
        text=caption.replace(*NAMES[name]);row[-1]=text;rows.append(row)
        orig=Image.open(D/f'decoded{fid}.png').convert('RGB')
        im=orig.copy();stamp(im,text,160,213)
        blocks=np.any((np.asarray(orig)!=np.asarray(im)).reshape(15,16,20,16,3),axis=(1,3,4))
        im.save(FIX/f'{fid}.png')
        jobs.append(f'{fid} {cap} {limits[name]} '+' '.join(map(str,np.flatnonzero(blocks)))+'\n')
    dump(FIX/'table.json',rows)
    (FIX/'jobs.txt').write_text(''.join(jobs))
    subprocess.run(['javac','-cp',JAR,'CaptionCodec.java'],check=True)
    with open(FIX/'encode.csv','w') as f:subprocess.run(['java','-Xmx512m','-Djava.awt.headless=true','-cp',f'.;{JAR}','CaptionCodec',FIX],check=True,stdout=f)
    codec(FIX)
def make(d):
    base=FINAL/f'Roman-CN-D{d}.bin'
    target=TARGET/base.name
    assert not target.exists() and filehash(base)==read(FINAL/f'D{d}.json')['output']
    patchmap={};edits=[]
    with open(base,'rb') as f:
        idx,get=iso(f)
        for name,p,old,new,zh,text in updates(d):
            assert get(*idx[name])[p:p+len(old)+1]==old+b'\0',(name,p,zh)
            for j,value in enumerate(new.ljust(len(old),b'\0')):
                sector,k=divmod(p+j,2048);sector+=idx[name][0]
                if sector not in patchmap:
                    f.seek(sector*2352)
                    patchmap[sector]=bytearray(f.read(2352))
                assert patchmap[sector][24+k] in (old[j],value)
                patchmap[sector][24+k]=value
            edits.append(dict(file=name,offset=p,old=zh,new=text))
    if d==1:
        for key in NAMES:
            frames=index(base,key)
            for fid,_,name,n,cap,caption in read(FIX/'table.json'):
                if key!=name:continue
                seq=frames[n]
                bs=(FIX/f'{fid}.bs').read_bytes()
                assert fid==seq[0][0]+1000000 and len(bs)<=cap==2016*len(seq)
                payload=bs.ljust(cap,b'\0')
                for k,(i,raw) in enumerate(seq):
                    assert i not in patchmap
                    a=bytearray(raw)
                    struct.pack_into('<I',a,36,(len(bs)+3)&~3)
                    a[44:52]=bs[:8];a[56:2072]=payload[k*2016:k*2016+2016]
                    patchmap[i]=a
    with base.open('rb') as f,target.open('xb') as out:
        for i in sorted(patchmap):
            left=i*2352-f.tell()
            assert left>=0
            while left:
                b=f.read(min(left,4<<20));out.write(b);left-=len(b)
            f.seek(2352,1);out.write(disc.fix(patchmap[i]))
        shutil.copyfileobj(f,out,4<<20)
    with target.open('rb') as f:
        idx2,get=iso(f)
        assert idx2==idx
        for name,p,old,new,zh,text in updates(d):assert get(*idx[name])[p:p+len(new)+1]==new+b'\0'
        assert sha(get(*idx['DATA0000/BASE.FBS']))==readback_hash(base,'DATA0000/BASE.FBS')
    dump(LOG/f'D{d}/edits.json',edits)
    dump(LOG/f'D{d}/lba-v16.json',sorted(patchmap))
    shutil.copyfile(base.with_suffix('.cue'),target.with_suffix('.cue'))
    print('ready',d,len(edits),len(patchmap),flush=True)
def readback_hash(path,name):
    with path.open('rb') as f:
        idx,get=iso(f)
        return sha(get(*idx[name]))
if __name__=='__main__':
    if 'package' not in sys.argv:
        for d in (1,2):list(updates(d))
        prepare()
        TARGET.mkdir(exist_ok=False)
        for name in ['Roman-CN.m3u','apply_patch.py']:shutil.copyfile(FINAL/name,TARGET/name)
        for d in (1,2):make(d)
    for d in (1,2):patch(d,TARGET,LOG)
    (TARGET/'SHA256SUMS.txt').write_text(''.join(f'{filehash(p)}  {p.name}\n' for p in sorted(TARGET.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'))

