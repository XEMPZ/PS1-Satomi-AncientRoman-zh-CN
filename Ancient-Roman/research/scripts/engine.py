from recover import *
import ctypes as c,collections
def evaluate(lib,ram,d,ver,path,out):
    base=W/f'D{d}'/ver
    ss=read(base/'strings.json')
    g=read(base/'glyphs.json')
    off=(d-1)*0x148
    lib.roman_eval.restype=c.c_uint
    def grab(addr,n):return c.string_at(ram+(addr&0x1fffff),n)
    def write(addr,b):c.memmove(ram+(addr&0x1fffff),b,len(b))
    def call(pc,a,b,n):return lib.roman_eval(0x80000000+pc-off,a,b,n,0)
    overlay=not (base/'disc.json').exists()
    if overlay:write(0x10000,next((base/'files').glob('SLPS*')).read_bytes()[2048:])
    else:assert filehash(path)==read(base/'disc.json')['output']
    assert grab(0x108b4,3)==b'\x84\x40\0'
    table=grab(0x95eb4-off,0x2d3a)
    for char,entry in g.items():
        i=int(entry['code'],16)-0x8140
        assert int.from_bytes(table[i*2:i*2+2],'little')==int(entry['dialog']['token'],16),char
    issues=[]; loaded=None; lines=collections.Counter();h=hashlib.sha256()
    with path.open('rb') as f:
        idx,get=iso(f)
        for x in ss:
            p=x['field']
            start=p//280576*280576
            if loaded!=(x['file'],start):
                loaded=(x['file'],start)
                l,n=idx['S00/'+x['file']]
                if overlay:
                    with (base/'files/S00'/x['file']).open('rb') as raw:
                        raw.seek(start)
                        chunk=raw.read(0x4050)
                else:chunk=get(l+start//2048,0x4050)
                # Relocate this test chunk so the routine cannot rely on a fixed base.
                addr=0x80160000+(start//280576%3)*0x6000
                write(addr,chunk)
            src=addr+p-start
            win=0x13acd4-off
            write(win,struct.pack('<HHH',180,19,2))
            result=call(0x1f208,src,0x800108b4,0x800108b4)
            assert result==0x800b78f4-off,(hex(result),x['file'],p)
            content=grab(result,200).split(b'\0')[0]
            expected=b''.join(bytes.fromhex(g[ch]['code']) if ch!='\n' else b'\x81\x8f' for ch in x['text'])
            assert content==expected or x['mode']=='pad' and content.startswith(expected),(x['file'],p,content[:25],expected[:25])
            h.update(content+b'\0')
            y,w,count=struct.unpack('<HHH',grab(win,6))
            assert count==max(2,x['text'].count('\n')+1) and y==228-24*count,(x['file'],p,y,w,count)
            lines[count]+=1
            call(0x3f958,result,w,count)
            actual=[grab(0x1022f8-off+i*118,50) for i in range(count)]
            desired=[b''.join(bytes.fromhex(g[ch]['code']) for ch in line) for line in x['text'].splitlines()]
            if any(not line.startswith(part) for line,part in zip(actual,desired)):
                issues.append([x['file'],p,x['text'],[a[:16].hex() for a in actual]])
    report=dict(overlay=overlay,checked=len(ss),tokens=len(g),windows=lines,digest=h.hexdigest(),unmatched=len(issues),cases=issues[:12])
    print(report['checked'],lines,len(issues),issues[:1])
    dump(out/'engine.json',report)
