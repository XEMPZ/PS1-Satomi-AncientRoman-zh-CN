"""Build from original tracks. Run normal Python with assertions enabled."""
import json,struct,sys,re
from collections import defaultdict,Counter
from pathlib import Path
import build_candidate as b
import menu_tiles as mt
from translation import translate
if not __debug__:raise RuntimeError('Assertions required')
EXE='SLPS_006.13'
ROOT=b.ROOT
files=b.load_lba_map()
def loc(x,n):
    if 0x889f<=n<=0x9872 and 64<=n%256<=252 and n%256!=127:
        group=2*((n>>8)-136)-int(n%256<127)
        start,idx=struct.unpack_from('<HH',x,0x6a52c+4*group)
        return 0x6d350+22*(idx+n-start)
    for i,end in enumerate([0x817e,0x81ac,0x81bf,0x81ce,0x81e8,0x81f7,0x81fc,0x8258,0x8279,0x829a,0x82f1]):
        start,idx=struct.unpack_from('<HH',x,0x6a494+4*i)
        if start<=n<=end:return 0x6a648+22*(idx+n-start)
    return None

def main(name):
    assert re.fullmatch(r'r[5-9][0-9]*',name)
    out=ROOT/'build'/name
    if sys.argv[2:]==['--recheck']:out=ROOT/'build'/(name+'-recheck')
    if out.exists():raise FileExistsError(out)
    disc=ROOT.parents[1]/'Satomi no Nazo (Japan)'
    tracks=[(disc/('Satomi no Nazo (Japan) (Track %d).bin'%i)).read_bytes() for i in (1,2)]
    raw=b''.join(tracks)
    assert b.sha256_bytes(raw)==b.EXPECTED_ORIGINAL_SHA256 and len(tracks[0])==83006*2352
    img=bytearray(raw)
    patches=[]; staged={};allowed=defaultdict(list)
    def get(k):
        if k not in staged:staged[k]=bytearray(b.extract_file(raw,*files[k]))
        return staged[k]
    def patch(k,a,old,new,jp,cn,why):
        f=get(k)
        assert len(old)==len(new) and f[a:a+len(old)]==old,(k,hex(a),jp,cn)
        if old==new:return
        f[a:a+len(old)]=new
        patches.append(dict(file=k,offset=hex(a),length=len(old),source=jp,target=cn,kind=why,before=old.hex(),after=new.hex()))
        allowed[k].append((a,a+len(old)))
    x=bytes(get(EXE))
    rows=b.read_csv(b.MANIFEST_5408)
    assert len(rows)==6486
    base=b.read_csv(b.FROZEN_MAP)
    assert len(base)==494
    codes={g['character']:int(g['carrier_cp932'],16) for g in base}
    old={g['character']:int(g['file_offset'],16) for g in base}
    fields=[(0x1db0,'つぼ'+'　'*5,'壶'),(0x43ec,'を手にいれた！','到手了！'),(0x4b80,'あなたの好みのタイプはどっち？','你喜欢哪种类型？')]
    if name!='r5':fields.append((0x3e1c,'なりわい','职业'))
    for r in b.read_csv(ROOT/'type-source.csv'):
        fields.append((int(r['offset'],16),r['source'],r['new']))
    freq=Counter(''.join(translate(r) for r in rows)+''.join(t[2] for t in fields)+''.join(mt.kanji.values()))
    reserve=set(codes.values())
    for c in set(''.join(r['source'] for r in rows))|set(freq):
        p=b.direct_cp932(c)
        if p and len(p)==2:reserve.add(int.from_bytes(p,'big'))
    # Protect all original EXE non-font byte pairs. Use only manifest-based BPC text coverage.
    for part in (x[:0x6a52c],x[0x82f88:0x83970],x[0x85970:]):
        reserve.update(a*256+d for a,d in zip(part,part[1:]) if 0x88<=a<=0x98)
    def slots():
        for n in range(0x9872,0x8940-1,-1):
            a=loc(x,n)
            if not a or n in reserve or not any(x[a:a+22]):continue
            try:c=n.to_bytes(2,'big').decode('cp932')
            except UnicodeError:continue
            if int.from_bytes(c.encode('cp932'),'big')==n:yield n
    pool=slots()
    for c in sorted(freq):
        if c in codes:continue
        p=b.direct_cp932(c)
        if not p or not loc(x,int.from_bytes(p,'big')):codes[c]=next(pool)
    assert len(set(codes.values()))==len(codes)
    glyphs=[]
    for c,n in codes.items():
        a=loc(x,n)
        assert a and a==old.get(c,a) and a+22<=0x7d21e
        val=mt.font12(c)
        assert any(val) and not any(i&31 for i in struct.unpack('>11H',val))
        patch(EXE,a,x[a:a+22],val,n.to_bytes(2,'big').decode('cp932'),c,'frozen code' if c in old else 'extension')
        glyphs.append(dict(character=c,carrier_cp932=f'{n:04X}',file_offset=hex(a),record_be=val.hex(),uses=freq[c],frozen_code=c in old))
    assert len({g['record_be'] for g in glyphs})==len(glyphs)
    mapping={c:codes[c] if c in codes else int.from_bytes(c.encode('cp932'),'big') for c in freq}
    assert len(set(mapping.values()))==len(mapping)
    def encode(s):return b''.join(mapping[c].to_bytes(2,'big') for c in s)
    for a,jp,cn in fields:
        src=jp.encode('cp932')
        assert x[a+len(src):a+len(src)+2]==b'\0\0'
        patch(EXE,a,src,encode(cn).ljust(len(src),b'\0'),jp,cn,'exe_kanji')
    tiles=mt.menus(patch,x,bytes(get(mt.tpc)),encode,field=name!='r5')
    index=[]
    for r in rows:
        k=r['file'];a=int(r['offset'],16)
        jp=r['source'];cn=translate(r)
        assert not re.search('[ぁ-ヺ\\x00-\\x7f]',cn)
        src=bytes.fromhex(r['source_hex'])
        assert src==jp.encode('cp932') and len(src)%2==0
        new=encode(cn)+b'\x81\x40'*(len(src)//2-len(cn))
        patch(k,a,src,new,jp,cn,'bpc:'+r['id'])
        index.append(dict(id=r['id'],file=k,offset=hex(a),jp=jp,cn=cn,old_cn=r['translation_cn'],target_hex=new.hex()))
    print('prepared',len(patches),len(glyphs),len(index),flush=True)
    changed=[]
    for k,f in staged.items():
        ranges=sorted(allowed[k])
        assert all(e<=a for (_,e),(a,_) in zip(ranges,ranges[1:]))
        if ranges:changed+=b.put_file(img,*files[k],f)
        assert b.extract_file(img,*files[k])==f
    assert len(set(changed))==len(changed)
    # Exhaustive byte verification against a sector whitelist, including headers and parity.
    expected=defaultdict(dict)
    for p in patches:
        a=int(p['offset'],16)
        for j,(u,v) in enumerate(zip(bytes.fromhex(p['before']),bytes.fromhex(p['after']))):
            if u==v:continue
            sector=files[p['file']][0]+(a+j)//2048
            expected[sector][24+(a+j)%2048]=v
    assert sorted(changed)==sorted(expected)
    for lba in range(83006):
        a=lba*2352
        if lba not in expected:assert raw[a:a+2352]==img[a:a+2352]
        else:
            t=bytearray(raw[a:a+2352])
            assert t[15]==2 and not (t[18]&32)
            for pos,value in expected[lba].items():t[pos]=value
            assert b.repair_sector(t)==img[a:a+2352]
    assert img[len(tracks[0]):]==tracks[1] and len(img)==len(raw)
    result=get(EXE)
    assert result[0x6a648:0x6d350]==x[0x6a648:0x6d350]
    glyph_proof=[]
    for c,n in sorted(mapping.items()):
        pos=loc(result,n)
        assert pos is not None
        bits=result[pos:pos+22]
        assert any(bits) or c=='　',(c,hex(n))
        if c not in codes:assert bits==x[pos:pos+22] and n.to_bytes(2,'big').decode('cp932')==c
        glyph_proof.append(dict(character=c,code=f'{n:04X}',file_offset=hex(pos),kind='frozen' if c in old else 'added' if c in codes else 'native',record=bits.hex()))
    inverse={n:c for c,n in mapping.items()}
    for r in index:
        a=int(r['offset'],16)
        data=get(r['file'])[a:a+len(r['target_hex'])//2]
        assert data.hex()==r['target_hex']
        assert ''.join(inverse[n[0]] for n in struct.iter_unpack('>H',data))==r['cn'].ljust(len(data)//2,'　')
    out.mkdir()
    stem='satomi-cn-'+name
    target=out/(stem+'.bin');target.write_bytes(img)
    cue=out/(stem+'.cue')
    cue.write_bytes(('FILE "'+target.name+'" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n  TRACK 02 AUDIO\r\n    INDEX 00 18:26:56\r\n    INDEX 01 18:28:56\r\n').encode())
    assert b.sha256_file(b.ORIGINAL_BIN)==b.EXPECTED_ORIGINAL_SHA256
    delta=b.run_xdelta(b.ORIGINAL_BIN,target,out/(stem+'.xdelta'),out/'roundtrip.bin')
    assert delta['round_trip_exact']
    for label,items in [('text-map',index),('glyph-map',glyphs),('glyph-check',glyph_proof),('whitelist',patches)]:
        b.write_csv(out/(label+'.csv'),items,list(items[0]))
    report=dict(bin=b.sha256_file(target),cue=b.sha256_file(cue),tracks=[b.sha256_bytes(t) for t in tracks],source=b.EXPECTED_ORIGINAL_SHA256,
      track2_preserved_from_lba=83006,delta=delta,fonts={p.name:b.sha256_file(p) for p in [mt.simsun,mt.fusion]},tiles=tiles,
      glyph_count=len(glyphs),used_characters=len(mapping),spans=len(index),text_revisions=sum(r['cn']!=r['old_cn'] for r in index),
      patched_files=len(set(p['file'] for p in patches)),changed_sectors=sorted(changed))
    (out/'revision.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    if sys.argv[2:]==['--recheck']:
        other=ROOT/'build'/name
        for f in out.iterdir():
            assert b.sha256_file(f)==b.sha256_file(other/f.name),f.name
    print(report['bin'],len(changed),flush=True)
if __name__=='__main__':main(sys.argv[1])
