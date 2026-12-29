from disc import *
import numpy as np
from PIL import Image
def check(d,ver='v06',run='accept06',bin_path=None):
    root=W/f'D{d}'
    v=root/ver
    log=root/run
    meta=read(v/'disc.json')
    assert meta['stage']==filehash(v/'stage.json')
    s=read(v/'stage.json')
    a=read(log/'engine.json')
    assert not a['overlay'] and not a['unmatched'] and a['checked']==s['strings']
    assert all(filehash(log/k)==h for k,h in read(log/'hashes.json').items())
    actual=P(bin_path.format(d=d)) if bin_path else (v/f'Roman-CN-D{d}.bin' if (v/f'Roman-CN-D{d}.bin').exists() else root/f'Roman-CN-D{d}.bin')
    src=original(d)
    assert filehash(src)==meta['source']
    assert filehash(actual)==meta['output']==meta['roundtrip']
    allowed=set()
    with src.open('rb') as f,actual.open('rb') as r:
        idx,_=iso(f)
        for k in s['files']:
            assert k.startswith(('S00/S','SLPS_011.','C05/')) or k=='DATA0000/BASE.FBS'
            l,n=idx[k]
            allowed.update(range(l,l+(n+2047)//2048))
        f.seek(0)
        changed=[]; unchanged=0
        for base in range(0,src.stat().st_size//2352,1024):
            raw=f.read(2352*1024)
            b=r.read(len(raw))
            assert len(raw)==len(b)
            z=np.any(np.frombuffer(raw,'u1').reshape(-1,2352)!=np.frombuffer(b,'u1').reshape(-1,2352),axis=1)
            unchanged+=int((~z).sum())
            for i in np.flatnonzero(z).tolist():
                pos=i*2352
                assert base+i in allowed
                sec=b[pos:pos+2352]
                assert sec[:24]==raw[pos:pos+24] and fix(bytearray(sec))==sec
                changed.append(base+i)
        assert changed==read(v/'lba.json')
    fbs=(v/'files/DATA0000/BASE.FBS').read_bytes()
    jp=(root/'jp/DATA0000/BASE.FBS').read_bytes()
    assert fbs[0x38008:]==jp[0x38008:] and fbs[:8]==jp[:8]
    def planes(packed):return np.stack([packed&15,packed>>4],axis=2).reshape(256,-1)
    srcpix=np.frombuffer(fbs,dtype='u1',offset=8,count=896*256).reshape(256,896)
    atlas=planes(srcpix)
    jp_pix=np.frombuffer(jp,dtype='u1',offset=8,count=896*256).reshape(256,896)
    assert (jp_pix[:,640:]==srcpix[:,640:]).all()
    changes={}
    for p in log.glob('*.vram'):
        buf=np.frombuffer(p.read_bytes(),'u1').reshape(512,2048)
        block=buf[256:,1152:]
        frame=int(p.stem)
        if frame==446:
            assert buf[480:,:640].tobytes()==fbs[0x38010:] and np.array_equal(block,srcpix)
        assert np.array_equal(block[:,:768],srcpix[:,:768]),frame
        changes[frame]=int((block!=srcpix).sum())
    assert changes[446]==0
    glyphs=read(v/'glyphs.json')
    mask_by_char={}
    for ch,fields in glyphs.items():
        for kind in ['dialog','menu']:
            if kind not in fields:continue
            row=fields[kind]
            t=int(row['token'],16)
            m=kind=='menu'
            x=((t>>12)-9)*256+(t&(31 if m else 15))*(8 if m else 16)
            y=(t>>5&(31 if m else 15))*(12 if m else 16)
            bit=t>>10&3
            tile=atlas[y:y+(12 if m else 13),x:x+(8 if m else 13)]
            mask=tile & ((3 if bit==0 else 8) if m else 1<<bit)
            assert ch.isspace() or mask.any()
            if not m:mask_by_char[ch]=mask>0
            if row['source']!='jp':
                assert row['x']==x and row['y']==y and row['bit']==(3 if m else bit)
                assert sha((mask>0).astype('u1').tobytes())==row['pixels']
    lines=read(v/'strings.json')
    assert all(not any(t in x['text'] for t in ['内容内容','场景对白','对白。']) for x in lines)
    facts=dict(total_sectors=unchanged+len(changed),unchanged=unchanged,changed=len(changed),outside_whitelist=0,atlas_diffs_by_frame=changes,verified_glyphs=len(glyphs),engine=a,preformat_text_edits=sum(x['resolved']!=x['zh'] for x in lines),matched=sum('/match' in x['from'] for x in lines))
    ev=[json.loads(l) for l in (log/'trace.jsonl').read_text().splitlines()]
    off=(d-1)*0x148
    calls=[r for r in ev if int(r[1],16)+off==0x3fdbc]
    assert [x[3][:16] for x in calls[:2]]==['40020001c0010001','0000e00140012000']
    facts['FBS']=[dict(frame=r[0],caller=r[2][31],source=r[2][4],rect=r[3][:16]) for r in calls[:2]]
    if d==1:
        frame=np.array(Image.open(log/'2870.png'))[:,:,0]>234
        for i,ch in enumerate(lines[1]['text']):
            assert np.array_equal(frame[189:202,22+14*i:35+14*i],mask_by_char[ch]),ch
        starts=[r for r in ev if int(r[1],16)==0x1f208]
        copies=[r for r in ev if int(r[1],16)==0x83b78 and r[2][31]=='0x8001f270']
        assert len(starts)==len(copies) and len(starts)>=25
        lookup={x['field']:x for x in lines if x['file']=='S000.DAT' and x['field']<0x4050}
        ram=(log/'2650.ram').read_bytes()
        evfh=ram.index(b'EVFH')
        assert ram.count(b'EVFH')==1
        loglines=[]
        for first,copy in zip(starts,copies):
            p=(int(first[2][4],16)&0x1fffff)-evfh+80
            x=lookup[p]
            assert (int(copy[2][5],16)&0x1fffff)==evfh-80+x['new']
            loglines.append([first[0],first[2][4],copy[2][5],hex(p),x['text']])
        facts.update(pixel_match=lines[1]['text'],matched_calls=len(starts),evfh=hex(evfh|0x80000000),opening=loglines)
    dump(log.parent/(run+'-audit.json'),facts)
    print(d,unchanged,len(changed),changes,len(glyphs),facts.get('matched_calls'))
if __name__=='__main__':
    for d in (1,2):check(d,*sys.argv[1:])
