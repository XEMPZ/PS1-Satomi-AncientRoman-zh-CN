from build import *
import zipfile
Z=R/'handoff/project/roman/patches/subtitles/roman-cn-subtitles-revised.zip'
D=P('movie')
def assets(d):
    with zipfile.ZipFile(Z) as z:
        for k in z.namelist():
            if k.startswith(f'srt/Videos/disc_{d}/') and 'FINAL_1' not in k:
                yield k.split('/')[-1].split('.')[0],z.read(k).decode('utf-8-sig').replace('\r','').strip()
def index(img,name):
    frames=collections.defaultdict(list)
    with open(img,'rb') as f:
        l,n=iso(f)[0]['ZA0/'+name+'.STR']
        f.seek(l*2352)
        for i in range(l,l+n//2048):
            s=f.read(2352)
            if s[24:28]!=bytes.fromhex('60010180'):continue
            idx,num,t,size,w,h,half,tag,q,v=struct.unpack_from('<HHIIHHHHHH',s,28)
            assert not s[18]&32 and idx==len(frames[t]) and (w,h,tag,v)==(320,240,14336,2)
            frames[t].append((i,s))
            if idx==0:assert s[44:52]==s[56:64]
            else:assert s[30:56]==frames[t][0][1][30:56]
    assert list(frames)==list(range(1,len(frames)+1))
    for seq in frames.values():assert len(seq)==seq[0][1][30]
    return frames
def seconds(t):
    h,m,s=t.replace(',','.').split(':')
    return 3600*int(h)+60*int(m)+float(s)
def tasks(d):
    for name,text in assets(d):
        sub={}
        for block in text.split('\n\n'):
            num,times,*lines=block.splitlines()
            start,end=map(seconds,times.split(' --> '))
            for n in range(1+round(start*15000/1001),1+round(end*15000/1001)):
                assert n not in sub
                sub[n]=''.join(lines)
        if name=='PROG':
            sub={n:'' for n in [*range(720,801),*range(1990,2101)]}
        yield name,sub
def unpack():
    D.mkdir(exist_ok=True)
    jobs=[]
    table=[]
    for d in (1,2):
        for name,sub in tasks(d):
            frames=index(src(d),name)
            for n,caption in sub.items():
                seq=frames[n];fid=seq[0][0]+d*1000000
                size=struct.unpack_from('<I',seq[0][1],36)[0]
                (D/f'{fid}.bs').write_bytes(b''.join(s[56:2072] for l,s in seq)[:size])
                jobs.append(f'{fid} {len(seq)*2016}\n')
                table.append([fid,d,name,n,len(seq)*2016,caption])
            print(d,name,len(sub),len(frames),flush=True)
    dump(D/'table.json',table)
    (D/'jobs.txt').write_text(''.join(jobs))
    codec(D)
if __name__=='__main__':unpack()
