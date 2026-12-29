from glyphs import *
from resolve_text import resolved
import itertools,re
chunk=280576
def hook(ex,d):
    off=(d-1)*0x148
    cave=0x86e34-off
    assert ex[cave:cave+160]==b'\xff'*160
    copy=(0x83b78-off)//4
    for va in [0x1f268,0x1b2f8]:
        p=va-off-0xf800
        assert struct.unpack_from('<I',ex,p)[0]==0x0c000000|copy
        struct.pack_into('<I',ex,p,0x0c000000|((cave+0xf800)//4))
    # Marker FA..FC, two nonzero relative offset bytes, remaining source intact.
    # Preserve the original strlen seen by the script interpreter.
    code=[]; branches=[]
    def br(x):
        branches.append(len(code));code.append(x)
    code.extend([0x90a80000,0,0x2508ff08,0x2d090005]) # lbu t0,0(a1); t0 -= 248; sltiu t1,t0,5
    br(0x11200000)
    code.extend([0,0x90a90001,0x90aa0002,0x3129007f,0x314a007f,0x000a51c0,0x012a4821,0x00a92821])
    # Only enlarge normal dialogue windows, not shop titles or other windows.
    code.extend([0x2d090003])
    br(0x15200000)
    code.extend([0,0x34090000|(0x1f270-off)&0xffff,0x33eaFFFF])
    br(0x152a0000)
    code.extend([0,0x3c098014,0x25290000|((0xacd4-off)&65535),0x952a0000,0x240b00b4])
    br(0x154b0000)
    code.extend([0,0x952a0002,0x240b0013])
    br(0x154b0000)
    code.extend([0,0xa5280004,0x00085040,0x01485021,0x000a50c0,0x240b00e4,0x016a5823,0xa52b0000])
    for i in branches:code[i]|=len(code)-i-1
    code.extend([0x08000000|copy,0])
    assert len(code)<=40
    struct.pack_into('<%dI'%len(code),ex,cave,*code)
    return hex(cave+0x8000f800)
def fmt(s):
    s=s.rstrip('\0\n')
    # The game itself pulls line-opening punctuation onto the previous row.
    # Split only between whole code units and keep 1 column for hanging punctuation.
    avoid='。！？、，」』】）》：…ー'
    lines=[]
    s=s.replace(chr(10),'')
    while len(s)>17:
        low=max(9,len(s)-17*((len(s)-1)//17))
        k=next((i for i in range(17,low-1,-1) if s[i] not in avoid and s[i-1] in '。！？、，」：'),0)
        if not k:k=next((i for i in range(17,low-1,-1) if s[i] not in avoid),17)
        lines.append(s[:k])
        s=s[k:]
    s=chr(10).join(lines+[s])
    assert s and s.count('\n')<=3 and '\0' not in s
    return s
def stage(d,ver,menu_font='chill',fresh_menu_carriers=False):
    root=W/f'D{d}'
    out=root/ver
    assert out.resolve().is_relative_to(root.resolve()) and not out.exists()
    data=resolved()[d]
    hashes=read(root/'recover.json')['hashes']
    assert filehash(root/'text.json')==hashes['text.json']
    ex=bytearray(exe(d))
    fbs='DATA0000/BASE.FBS'
    fb=bytearray((root/'jp'/fbs).read_bytes())
    mm=menu(d)
    for x in data:x['text']=fmt(x['resolved'])
    g=generate(d,ex,fb,[x['text'] for x in data],mm,menu_font=menu_font,fresh_menu_carriers=fresh_menu_carriers)
    def enc(s,small=False):
        return b''.join((c.encode() if small and ord(c)<128 else bytes.fromhex('818f' if c=='\n' else g[c]['code'])) for c in s)
    assert ex[0x10b4:0x10ba]==bytes.fromhex('834a83430000')
    assert enc('凯')[1]<128
    ex[0x10b4:0x10ba]=enc('凯').ljust(6,bytes(1))
    stub=hook(ex,d)
    changes={}
    for x in mm:
        p,n=x['offset'],x['length']
        b=enc(x['text'],True)
        assert len(b)<n and not any(i in changes for i in range(p,p+n))
        assert sorted(re.findall(r'%[a-z]',x['source']))==sorted(re.findall(r'%[a-z]',x['text']))
        ex[p:p+n]=b.ljust(n,b'\0')
        changes.update(dict.fromkeys(range(p,p+n)))
    exname=next((root/'jp').glob('SLPS*')).name
    files={exname:ex,fbs:fb}
    for t in audit(d)['tree_audit']['TIM_files']:
        k=t['file']
        b=(root/'r4'/k).read_bytes()
        assert sha(b)==t['sha256']
        files[k]=b
    kinds=collections.Counter()
    for name,group in itertools.groupby(data,lambda x:x['file']):
        k='S00/'+name
        jp=(root/'jp'/k).read_bytes()
        b=bytearray(jp)
        for c,rows_ in itertools.groupby(group,lambda x:x['field']//chunk):
            rows_=list(rows_)
            base=c*chunk
            start,end=struct.unpack_from('<II',b,base)
            assert b[base+start:base+start+4]==b'EVFH'
            end+=base
            pos=max(min(x['target'] for x in rows_),len(jp[:end].rstrip(b'\0'))+1)
            pos=max(pos,max(x['field']+len(x['original'])//2+1 for x in rows_))
            assert end==base+0x4050
            pool={}
            for x in sorted(rows_,key=lambda x:(len(x['original'])%4==0 and x['text'].count(chr(10))<2,len(x['original'])-4*len(x['text']))):
                p=x['field']
                src=bytes.fromhex(x['original'])
                n=len(src)
                dst=enc(x['text'])
                assert dst and len(dst)<190 and b[p:p+n+1]==src+b'\0'
                lines=max(2,x['text'].count('\n')+1)
                if n==len(dst) and lines==2:
                    b[p:p+n]=dst
                    mode='direct'
                elif dst in pool or pos+len(dst)+1<=end:
                    if dst not in pool:
                        assert not any(jp[pos:pos+len(dst)+1])
                        pool[dst]=pos
                        b[pos:pos+len(dst)]=dst
                        pos+=len(dst)+1
                    delta=pool[dst]-p
                    assert n>=3 and 0<delta<16384
                    b[p:p+3]=bytes([248+lines,128|delta&127,128|delta>>7])
                    mode='relative'
                else:
                    assert n>len(dst) and n%2==0 and lines==2,(d,name,c,pos,end,n,len(dst))
                    b[p:p+n]=dst+b'\x81\x40'*((n-len(dst))//2)
                    mode='pad'
                kinds[mode]+=1
                x['mode']=mode
            for x in rows_:
                p=x['field']
                assert b.index(0,p)==jp.index(0,p)
                t=p if b[p]<248 else p+(b[p+1]&127)+((b[p+2]&127)<<7)
                assert b[t:b.index(0,t)]==enc(x['text']) or (x['mode']=='pad' and b[t:t+len(enc(x['text']))]==enc(x['text']))
                x['new']=t
        files[k]=b
    for k,b in files.items():
        src=root/'jp'/k
        assert filehash(src)==hashes['jp\\'+k.replace('/','\\')] and len(b)==src.stat().st_size,k
    out.mkdir()
    for k,b in files.items():
        path=out/'files'/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    dump(out/'glyphs.json',g)
    dump(out/'menu.json',mm)
    dump(out/'strings.json',data)
    with (out/'dialogue.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['file','offset','jp','old','zh','source','mode','target'])
        for x in data:w.writerow([x['file'],hex(x['field']),bytes.fromhex(x['original']).decode('cp932','replace'),x['zh'],x['text'],x['from'],x['mode'],hex(x['new'])])
    review=[]
    for x in data:
        s=x['resolved']
        reasons=[]
        if '内容内容' in s or '场景对白' in s:reasons.append('占位')
        if ' ' in s or re.search('[a-zA-Z]',s):reasons.append('混排')
        if re.search(r'我明白了。$|：……$|^……$',s):reasons.append('重复短句')
        if s!=x['text']:reasons.append('换行或尾零')
        if x['from'].startswith('edits/'):reasons.append('新修')
        if reasons:review.append([x['file'],hex(x['field']),'|'.join(reasons),bytes.fromhex(x['original']).decode('cp932','replace'),s])
    with (out/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['file','offset','flag','jp','zh']]+review)
    info=dict(disc=d,stub=stub,strings=len(data),modes=kinds,menu=len(mm),review=len(review),fonts={k:filehash(FONT/k) for k in fonts},files={k:sha(b) for k,b in files.items()},tables={p.name:filehash(p) for p in out.glob('*.*')})
    if menu_font!='chill' or fresh_menu_carriers:
        info['menu_font']=menu_font
        info['fresh_menu_carriers']=fresh_menu_carriers
    dump(out/'stage.json',info)
    print(d,kinds,stub,len(mm),len(review),filehash(out/'stage.json'))
if __name__=='__main__':
    muzai='--muzai' in sys.argv[3:]
    stage(int(sys.argv[1]),sys.argv[2],menu_font='muzai' if muzai else 'chill',fresh_menu_carriers=muzai)


