from layout import *
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
import numpy as np, collections
FONT=P('../../../../汉化常用字体及说明')
def menu(d):
    tr={chr(int(r['pua_unicode'].removeprefix('U+'),16)):r['char'] for r in manifest}
    result=[]
    for group in audit(d)['tree_audit']['menu_and_name_audit']['sections']:
        for r in group['write_ranges']:
            s=''.join(tr.get(c,c) for c in r['translation'].split('<')[0])
            assert not any(0xe000<=ord(c)<0xf900 for c in s)
            s={'Ｋａｉ':'凯','%d experience':'经验值%d','%d gahme':'%d盖姆',' acquired!':'已获得！','%d Gahme。确定吗？':'%d盖姆。确定吗？','gahme':'盖姆','Gahme':'盖姆','Ancient Roman':'远古罗曼'}.get(s,s)
            result.append(dict(offset=int(r['offset'],16),length=r['length'],source=r['source'],text=s))
    return result
fonts={}
def raster(c,small,menu_font='chill'):
    w,h=(8,12) if small else (13,13)
    if small and menu_font=='muzai':
        candidates=[('MuzaiPixelFix.ttf',12),('SIMSUN.TTC',12)]
    elif small:
        candidates=[('ChillBitmap_7px.ttf',7),('SIMSUN.TTC',12)]
    else:
        candidates=[('fusion-pixel-12px-monospaced-zh_hans.ttf',12),('SIMSUN.TTC',12)]
    for key,size in candidates:
        if key not in fonts:fonts[key]=(ImageFont.truetype(str(FONT/key),size),TTFont(FONT/key,fontNumber=0).getBestCmap())
        f,cmap=fonts[key]
        if ord(c) in cmap:break
    else:raise ValueError(c)
    if small and key=='MuzaiPixelFix.ttf':
        im=Image.new('1',(w,h))
        ImageDraw.Draw(im).text((0,0),c,fill=1,font=f)
        a=np.array(im,np.uint8)
        # Ensure zero clipping against the 8x12 cell by checking a wider canvas once.
        chk=Image.new('1',(16,16))
        ImageDraw.Draw(chk).text((0,0),c,fill=1,font=f)
        ca=np.array(chk,np.uint8)
        assert not ca[:,w:].any() and not ca[h:,:].any(),(key,c)
        assert a.any() or c.isspace(),(key,c)
        return a,key
    im=Image.new('1',(size,size))
    ImageDraw.Draw(im).text((0,0),c,fill=1,font=f)
    if size>w:im=im.resize((w,h),Image.Resampling.NEAREST)
    a=np.zeros((h,w),np.uint8)
    a[(h-im.height)//2:(h+im.height)//2,:im.width]=np.array(im)
    assert a.any() or c.isspace(),(key,c)
    return a,key
def generate(d,ex,fb,dialog,m,menu_font='chill',fresh_menu_carriers=False):
    off=0x148*(d-1)
    dt=np.frombuffer(ex,dtype='<u2',count=0x1733,offset=0x866b4-off)
    mt=np.frombuffer(ex,dtype='<u2',count=0x169d,offset=0x83970-off)
    packed=np.frombuffer(fb,dtype='u1',offset=8,count=896*256).reshape(256,896)
    orig=np.stack([packed&15,packed>>4],2).reshape(256,-1)
    atlas=orig.copy()
    # Padded menu line uses two bits per pixel on D plane 0/1. Selector 1 is unused.
    assert set(int(x)>>10 for x in mt if x!=65535)=={0x34}
    assert ex[0x8396e-off:0x83970-off]==bytes.fromhex('3842')
    struct.pack_into('<H',ex,0x8396e-off,0x4a38)
    centers=set()
    for x in dt:
        x=int(x)
        if x>>12 in (12,13):centers.add((x>>12,(x>>10)&3,x&15,(x>>5)&15))
    def slots():
        for page in [13,9,10,11]:
            for y in range(16):
                for x in range(16):
                    l=(page-9)*256+x*16
                    a=orig[y*16:y*16+16,l:l+16]
                    if page!=13 and a.any():continue
                    for bit in range(3 if page==13 else 4):
                        if page==13 and (y<7 and bit<2 or (a&(1<<bit)).any()):continue
                        if (page,bit,x,y) in centers:continue
                        yield (page<<12)|(bit<<10)|(y<<5)|x,l,y*16,bit
    dg=slots()
    def menuslots():
        # PS1 menu renderer computes u1 = (col*8 + 8) & 0xFF, so col==31 (u0=248)
        # wraps u1 to 0 and corrupts the glyph. Original JP mt only uses cols 0..30.
        cols=31 if fresh_menu_carriers else 32
        for row in range(21):
            for col in range(cols):
                x,y=1024+col*8,row*12
                if not (orig[y:y+12,x:x+8]&8).any() and not any((13,3,col//2,k//16) in centers for k in (y,y+11)):
                    yield 0xd400|(row<<5)|col,x,y,3
    mg=menuslots()
    need=collections.Counter(''.join(dialog).replace('\n',''))
    small=collections.Counter(c for r in m for c in r['text'] if ord(c)>=128)
    pool=iter(i for i in range(0x8440,0x97dd) if 0x40<=i%256<=0xfc and i%256!=127 and dt[i-0x8140]==65535 and (i-0x8140>=len(mt) or mt[i-0x8140]==65535) and not 0x8500<=i<=0x857f)
    native={i+0x8140 for i in range(len(dt)) if dt[i]!=65535 or (i<len(mt) and mt[i]!=65535)}
    mapping={}
    alloc=collections.Counter()
    priority=collections.Counter(c for disc in (1,2) for r in menu(disc) for c in r['text'] if ord(c)>=128)
    for c in ['凯']+[c for c,_ in priority.most_common() if c!='凯']+[c for c,_ in need.most_common() if c not in priority]:
        cp=int.from_bytes(c.encode('cp932','replace'),'big')
        valid=0x8140<=cp<0x97dd and cp not in [0x818f,0x8194]
        has_native_mt=valid and (cp-0x8140)<len(mt) and mt[cp-0x8140]!=65535
        if valid and cp in native and not (fresh_menu_carriers and c in priority and has_native_mt):
            code=cp
        else:code=next(pool)
        rec={'code':f'{code:04x}'}
        for kind,tab,tiles in [('dialog',dt,dg),('menu',mt,mg)]:
            if kind=='menu' and c not in priority:continue
            token=int(tab[code-0x8140])
            if token!=65535:
                rec[kind]={'token':f'{token:04x}','source':'jp'}
            else:
                token,x,y,bit=next(tiles)
                a,font=raster(c,kind=='menu',menu_font=menu_font)
                h,w=a.shape
                tile=atlas[y:y+h,x:x+w]
                assert not (tile&(1<<bit)).any()
                tile|=a<<bit
                tab[code-0x8140]=token
                rec[kind]=dict(token=f'{token:04x}',x=x,y=y,bit=bit,source=font,pixels=sha(a.tobytes()))
                alloc[kind,token>>12]+=1
        mapping[c]=rec
    print('allocated',alloc,len(mapping))
    assert len(set(v['code'] for v in mapping.values()))==len(mapping)
    assert np.array_equal(atlas[:,1280:],orig[:,1280:])
    assert np.array_equal(atlas[:,768:1024],orig[:,768:1024])
    packed[:]=atlas[:,::2]|(atlas[:,1::2]<<4)
    return mapping
if __name__=='__main__':
    for d in (1,2):
        g=generate(d,bytearray(exe(d)),bytearray((W/f'D{d}/jp/DATA0000/BASE.FBS').read_bytes()),[x['zh'].rstrip('\0') for x in read(W/f'D{d}/text.json')],menu(d))
        print(d,g['凯'],g['乔'],g['确'])


