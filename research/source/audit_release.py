"""Independent readback of indexed offsets, pointer metadata and VRAM atlas cells."""
import sys,struct,json,collections
from pathlib import Path
import build_candidate as b
from build_revision import read,EXE
from menu_tiles import tpc
from build_release import loc
if not __debug__:raise RuntimeError("Assertions required")
def audit(rev):
    root=b.ROOT/'build'/rev
    report=json.loads((root/'revision.json').read_text('utf8'))
    image=root/('satomi-cn-'+rev+'.bin')
    assert b.sha256_file(image)==report['bin']
    original=b.ORIGINAL_BIN
    groups=collections.defaultdict(list)
    for r in b.read_csv(root/'text-map.csv'):groups[r['file']].append(r)
    p=b.ROOT.parent/'OpenCode_Satomi/out/text-table-streams.json'
    meta=json.loads(p.read_text('utf8'))['files']
    counts=collections.Counter()
    for k,rows in groups.items():
        info=meta[k]
        a=read(original,k); c=read(image,k)
        assert len(a)==len(c)==info['size'] and a[:328]==c[:328]
        assert all(struct.unpack_from('<I',c,4*int(i))[0]==v for i,v in info['h'].items())
        expected=bytearray(a)
        for r in rows:
            i=int(r['offset'],16)
            src=r['jp'].encode('cp932')
            dst=bytes.fromhex(r['target_hex'])
            assert len(src)==len(dst) and expected[i:i+len(src)]==src and i%2==0
            expected[i:i+len(src)]=dst
            counts['verified_spans']+=1
        assert expected==c
        counts['bpc_files']+=1
        for kind,basekey in [('text_tables',54),('scene_tables',17),('tables60',60)]:
            for t in info.get(kind,[]):
                pos=t['base']
                assert struct.unpack_from('<I',c,4*(basekey+t['slot']))[0]==pos,(k,kind,pos)
                if kind=='text_tables':
                    entries=[s['entry_off'] for s in t['streams']]
                    assert all(s['target']==pos+s['entry_off'] for s in t['streams'])
                    counts['unconfirmed_stream_ends']+=sum(not s['terminated'] for s in t['streams'])
                else:entries=t['entries']
                end=pos+2*len(entries)
                assert c[pos:end]==a[pos:end] and list(struct.unpack('<%dH'%len(entries),c[pos:end]))==entries,(k,pos)
                counts[kind+'_entries']+=len(entries)
    x=read(image);orig=read(original)
    assert x[0x6a494:0x6d350]==orig[0x6a494:0x6d350] and x[0x7d21e:]==orig[0x7d21e:]
    assert x[0x4d92:0x6a494]==orig[0x4d92:0x6a494]
    j=read(original,tpc); y=read(image,tpc)
    recon=bytearray(j)
    def cell(n):
        if 0x8140<=n<=0x81ff:return n-0x8120
        if 0x8240<=n<=0x829f:return n-0x8160
        if 0x82a0<=n<=0x82ff:return n-0x8150
        if 0x8340<=n<=0x839f:return n-0x8190
        raise ValueError(hex(n))
    cells=set()
    for c,q in report['tiles'].items():
        z=cell(int(q,16));assert z not in cells;cells.add(z)
        rows=[]
        for i in range(8):
            o=0x41200+1024*(z//32)+4*(z%32)+i*128
            assert j[o:o+4]==b'\x55'*4
            recon[o:o+4]=y[o:o+4]
            rows.append(y[o:o+4])
        assert any(r!=b'\x55'*4 for r in rows)
    assert recon==y
    counts['new_tiles']=len(cells)
    for r in b.read_csv(root/'whitelist.csv'):
        if r['kind']!='kana_tile':continue
        for c,(n,) in zip(r['target'],struct.iter_unpack('>H',bytes.fromhex(r['after']))):
            z=cell(n)
            if c in report['tiles']:assert int(report['tiles'][c],16)==n
            else:assert z not in cells and n.to_bytes(2,'big').decode('cp932')==c
        counts['tile_fields']+=1
    counts['indexed_text_table_metadata_sha256']=b.sha256_file(p)
    counts['bin_sha256']=report['bin']
    (root/'readback.json').write_text(json.dumps(counts,indent=2),encoding='utf8')
    print(counts)
if __name__=='__main__':audit(sys.argv[1])
