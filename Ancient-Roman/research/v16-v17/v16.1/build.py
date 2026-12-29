"""Local v15 build from immutable v13 candidate6 and personal JP discs."""
from intro import *
import sys,os,shutil,numpy as np,re,json,csv
from PIL import Image
BASE=P.cwd()
sys.path.insert(0,str(R.resolve()))
os.chdir(R)
import disc,glyphs,audit_fbs
from recover import read,sha,dump,filehash,iso,original
ORIG={d:original(d).resolve() for d in [1,2]}
glyphs.FONT=FONT
os.chdir(BASE)
OUT=P('v15')
HASH=['','a5155050d5631a27c7e4322f0ee5f032ccb0c01905ef1e03a24bbda14a304bd5','95db63906fcf3e1718f93377e20f2ffb7c2aa7dac18e3716fbe8e101611baec1']
def paint(d,b,readfile,report):
    ex=readfile(next((b/'files').glob('SLPS*')).name)
    off=328*(d-1)
    dt=np.frombuffer(ex,'<u2',0x1733,0x866b4-off)
    mt=np.frombuffer(ex,'<u2',0x169d,0x83970-off)
    menu=audit_fbs.menu_bits(mt.tolist())&11
    path='DATA0000/BASE.FBS'
    fb=bytearray(readfile(path))
    g=read(b/'glyphs.json')
    raw=audit_fbs.unpack(fb)
    before=raw.copy()
    occupied=np.zeros_like(raw)
    contact=np.zeros((2*32,16*23),np.uint8)
    probes='凯爷爷出什么事了乔纳森我就来叫你痛苦地喊着妈妈'
    changed=collections.Counter()
    for c,v in g.items():
        t=int(v['dialog']['token'],16)
        assert dt[int(v['code'],16)-0x8140]==t and t>>12 in range(9,14) and t&0x210==0
        x=(t//4096-9)*256+t%16*16;y=t//32%16*16;bit=t//1024%4
        sl=np.s_[y:y+16,x:x+16]
        mask=1<<bit
        assert not ((menu[sl]|occupied[sl])&mask).any()
        occupied[sl]|=mask
        a,f=glyphs.raster(c,False)
        # Preserve the shared 13x13 draw box, align the same 12px font for all hanzi.
        if c=='藓':
            # Missing in Fusion. Adapt the existing Song bitmap, 11 rows high.
            a=np.array(Image.fromarray(a).resize((12,12),Image.Resampling.NEAREST))
        pix=np.zeros((16,16),np.uint8)
        pix[:a.shape[0],:a.shape[1]]=a
        assert not pix[12:,:].any() and not pix[:,12:].any()
        raw[sl]=(raw[sl]&(255-mask))|(pix<<bit)
        assert np.array_equal(raw[sl]>>bit&1,pix)
        changed['all']+=1
        if v['dialog']['source']=='jp':changed['native']+=1
        if not np.array_equal(raw[sl],before[sl]):changed['updated']+=1
        v['dialog']=dict(token=f'{t:04x}',x=x,y=y,bit=bit,source=f,pixels=sha(pix.tobytes()))
        for j,key in enumerate(probes):
            if c==key:
                for i,atlas in enumerate([before,raw]):
                    contact[i*16:i*16+16,j*16:j*16+16]=atlas[sl]>>bit&1
    delta=raw^before
    assert not (delta&~occupied).any() and not (delta&menu).any() and not delta[:,1280:].any()
    assert not any(int(t)&31==31 for t in mt if int(t)>>10==53)
    packed=np.frombuffer(fb,'u1',896*256,8).reshape(256,896)
    packed[:]=raw[:,::2]|raw[:,1::2]<<4
    dump(report/'glyphs.json',g)
    Image.fromarray(contact[:32]*255).resize((contact.shape[1]*3,96),Image.Resampling.NEAREST).save(report/'glyphs.png')
    dump(report/'font.json',dict(changed=changed,clut=hex(struct.unpack_from('<H',ex,0x8396e-off)[0]),menu_bit_changes=0,page14_15_changes=0,code_changes=0,labels=read(b/'labels.json')))
    return {path:fb},g
REPLACE={'海因洛格':'海因罗格','海恩洛格':'海因罗格','米西利亚':'米希莉亚','米希里亚':'米希莉亚','第一连队':'第一联队','王座之间':'王座大厅',
 '凯：怎么了，爷爷，出什么事了？':'凯：爷爷，出什么事了？',
 '集合的号令已经下了。':'已经在叫大家集合了。',
 '凯：别说了！事到如今，'+chr(10)+'别再假惺惺地同情我。':'凯：别说了！事到如今，'+chr(10)+'我才不需要你同情！',
 '而且还被不知是什么的怪物，':'还有那群来历不明的怪物，',
 '天天不停地被逼着挖洞……':'天天逼着他挖洞……',
 '伯克：你问我我也不知道啊。':'伯克：问我也没用啊。',
 '米希莉亚：…………・':'米希莉亚：……………'}
def dialogue(b,g,readfile,files,report):
    table=read(b/'strings.json')
    edits=[]
    def enc(s):return b''.join(bytes.fromhex(g[c]['code']) if c!='\n' else b'\x81\x8f' for c in s)
    for row in table:
        a=row['text'];z=a
        for k,v in REPLACE.items():z=z.replace(k,v)
        if z==a:continue
        name='S00/'+row['file']
        if name not in files:files[name]=bytearray(readfile(name))
        p=row['new'];raw=files[name]
        assert max(map(len,z.splitlines()))<=17 and a.count('\n')==z.count('\n')
        old=enc(a);new=enc(z)
        assert len(new)<=len(old),(a,z)
        if row['mode']=='relative':new=new.ljust(len(old),b'\0')
        else:new+=b'\x81\x40'*((len(old)-len(new))//2)
        assert raw[p:p+len(old)] in (old,new)
        raw[p:p+len(old)]=new
        edits.append(dict(file=name,offset=hex(p),mode=row['mode'],jp=bytes.fromhex(row['original']).decode('cp932','replace'),old=a,text=z))
        row['text']=z
    for row in table:
        name='S00/'+row['file']
        if name not in files:continue
        raw=files[name];i=row['field'];p=row['new']
        assert p==(i if raw[i]<248 else i+(raw[i+1]&127)+128*(raw[i+2]&127))
        assert raw.index(0,i)==i+len(row['original'])//2
        expected=enc(row['text'])
        assert raw[p:p+len(expected)]==expected and (row['mode']!='relative' or raw[p+len(expected)]==0)
    dump(report/'edits.json',edits)
    dump(report/'scan.json',dict(rows=len(table),edits=len(edits),kana=[x['text'] for x in table if re.search('[ぁ-ヺ]',x['text'])],latin=[x['text'] for x in table if re.search('[a-zA-Z]',x['text'])]))
def movie(patches):
    frames,xa=scan(src(1))
    for n in range(42,584):
        bs=P(f'encoded/{n}.bs').read_bytes()
        nbytes=(len(bs)+3)&~3
        assert nbytes<=len(frames[n])*2016 and bs[2:4]==b'\0\x38' and bs[6:8]==b'\2\0'
        buf=bs.ljust(len(frames[n])*2016,b'\0')
        for k,(i,s) in enumerate(frames[n]):
            r=bytearray(s)
            struct.pack_into('<I',r,36,nbytes)
            r[44:52]=bs[:8]
            r[56:2072]=buf[k*2016:k*2016+2016]
            assert i not in patches
            patches[i]=disc.fix(r)
def build(d):
    assert __debug__
    tag=f'Roman-CN-D{d}'
    b=src(d).parent
    report=P(f'audit/D{d}')
    report.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True)
    path=OUT/(tag+'.bin')
    assert not path.exists()
    old=read(b/'disc.json')
    assert filehash(src(d))==old['output']==HASH[d]
    stage=read(b/'stage.json')
    patches={}
    with open(src(d),'rb') as source:
        idx,get=iso(source)
        def readfile(name):
            data=get(*idx[name])
            assert sha(data)==stage['files'][name]
            return data
        files,g=paint(d,b,readfile,report)
        dialogue(b,g,readfile,files,report)
        for name,data in files.items():
            base,size=idx[name]
            assert len(data)==size
            for k in range(0,size,2048):
                i=base+k//2048
                source.seek(i*2352)
                s=source.read(2352);part=data[k:k+2048]
                if s[24:24+len(part)]==part:continue
                assert i not in patches and disc.fix(bytearray(s))==s
                r=bytearray(s);r[24:24+len(part)]=part
                patches[i]=disc.fix(r)
        if d==1:movie(patches)
        source.seek(0)
        with path.open('xb') as out:
            for i in sorted(patches):
                n=i*2352-source.tell()
                assert n>=0
                while n:
                    a=source.read(min(n,4194304));out.write(a);n-=len(a)
                source.seek(2352,1)
                out.write(patches[i])
            shutil.copyfileobj(source,out,4194304)
    with open(path,'rb') as f:
        idx2,get=iso(f)
        assert idx2==idx
        for key,h in stage['files'].items():assert sha(get(*idx[key]))==(sha(files[key]) if key in files else h)
    shutil.copyfile(src(d).with_suffix('.cue'),path.with_suffix('.cue'))
    dump(report/'sectors-vs-v13.json',sorted(patches))
    print(tag,'verified',len(patches),'sectors vs v13',flush=True)
if __name__=='__main__':
    for d in (1,2):build(d)
    (OUT/'Roman-CN.m3u').write_bytes(b'Roman-CN-D1.cue\r\nRoman-CN-D2.cue\r\n')

