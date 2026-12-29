"""Read the candidate discs, inventory STR streams, decode targeted frames and sample remaining movies."""
from v16 import *
CHECK=AUD/'media'
def run():
    CHECK.mkdir(parents=True,exist_ok=True)
    jobs=[];groups=[];summary=[]
    for d in (1,2):
        target=FINAL/f'Roman-CN-D{d}.bin'
        with target.open('rb') as f,ORIG[d].open('rb') as orig,(OUT/target.name).open('rb') as old:
            idx=iso(f)[0]
            for key,(base,size) in sorted(idx.items()):
                if not key.endswith('.STR'):continue
                frames=collections.defaultdict(list)
                audio=hashlib.sha256()
                xa=[];changed=set();changed15=set()
                for stream in (f,orig,old):stream.seek(base*2352)
                for i in range(base,base+size//2048):
                    s=f.read(2352);a=orig.read(2352);b=old.read(2352)
                    assert s[:24]==a[:24]==b[:24]
                    if s[18]&4:
                        assert s==a==b
                        audio.update(s);xa.append(i)
                    if s[24:28]!=b'\x60\x01\x01\x80':
                        assert s==a==b
                        continue
                    chunk,num,t,length,w,h,half,tag,q,v=struct.unpack_from('<HHIIHHHHHH',s,28)
                    assert (w,h,tag,v)==(320,240,14336,2)
                    assert chunk==len(frames[t]) and length<=num*2016
                    if chunk==0:assert s[44:52]==s[56:64]
                    else:assert s[30:56]==frames[t][0][1][30:56]
                    assert s[:36]==a[:36] and s[40:44]==a[40:44] and s[50:56]==a[50:56]
                    frames[t].append((i,s))
                    if s!=a:changed.add(t)
                    if s!=b:changed15.add(t)
                name=P(key).stem
                if name=='PROG':assert changed==changed15==set(range(738,781))|set(range(2007,2067))
                if name=='INTRO':assert not changed15 and changed==set(range(42,584))
                assert all(len(seq)==seq[0][1][30] for seq in frames.values())
                assert list(frames)==list(range(1,len(frames)+1))
                summary.append(dict(disc=d,path=key,lba=base,sectors=size//2048,frames=len(frames),audio_count=len(xa),audio_first=xa[0] if xa else None,audio_last=xa[-1] if xa else None,audio_sha256=audio.hexdigest(),changed_original=len(changed),changed_v15=len(changed15)))
                # For changed clips inspect each caption start/middle/end and 5 overview samples.
                spans=[];last=None
                for fid,discno,clip,n,cap,text in read(E/'table.json'):
                    if discno!=d or clip!=name:continue
                    if text!=last:spans.append([n,n]);last=text
                    spans[-1][1]=n
                sample={int((len(frames)-1)*fraction)+1 for fraction in (.07,.27,.5,.72,.92)}
                if not changed:sample.update(range(8,len(frames),23))
                for lo,hi in spans:sample.update([lo,(hi+lo)//2,hi])
                if name=='PROG':sample.update([737,738,745,775,780,781,2006,2007,2015,2065,2066,2067])
                if name=='INTRO':sample.update([1,42,75,200,301,370,506,580,583,584])
                entries=[]
                for n in sorted(sample):
                    seq=frames[n]
                    fid=seq[0][0]+d*1000000
                    size=struct.unpack_from('<I',seq[0][1],36)[0]
                    data=b''.join(s[56:2072] for l,s in seq)
                    (CHECK/f'{fid}.bs').write_bytes(data[:size])
                    jobs.append(f'{fid} {len(data)}\n')
                    entries.append([fid,n])
                groups.append([d,name,entries])
    dump(AUD/'streams.json',summary)
    dump(CHECK/'samples.json',groups)
    (CHECK/'jobs.txt').write_text(''.join(jobs))
    codec(CHECK)
def sheets():
    for d,name,entries in read(CHECK/'samples.json'):
        im=Image.new('RGB',(4*200,((len(entries)+3)//4)*166))
        for k,(fid,n) in enumerate(entries):
            x=k%4*200;y=k//4*166
            im.paste(Image.open(CHECK/f'decoded{fid}.png').resize((200,150)),(x,y))
            ImageDraw.Draw(im).text((x,y+150),f'D{d} {name} / {n}',fill='white')
        im.save(AUD/f'D{d}/{name}.jpg',quality=94)
if __name__=='__main__':run();sheets()
