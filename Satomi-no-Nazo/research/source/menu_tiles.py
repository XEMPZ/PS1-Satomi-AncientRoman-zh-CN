from pathlib import Path
import struct
from PIL import Image,ImageFont,ImageDraw
import build_candidate as b
fontdir=b.ROOT.parents[3]/'汉化常用字体及说明'
fusion=fontdir/'fusion-pixel-12px-monospaced-zh_hans.ttf'
simsun=fontdir/'SimSun2.TTC'
tpc='0_S/SYSTEM0.TPC'
kanji={0x47f0:'●不使用记忆卡，',0x4814:'　直接开始吗？',0x4824:'开始　　　　　　　○键',0x4844:'返回标题　　　　　×键',0x4b54:'还没有输入名字！'}
small={
0x4864:'开始游戏',0x4878:'继续游戏',0x488c:'声音设置',0x48a4:'立体声',0x48b0:'单声道',
0x48c0:'请选择记忆卡',0x48e0:'卡槽　１　（左侧）',0x4900:'卡槽　２　（右侧）',
0x4920:'请选择存档',0x4938:'存档１',0x4944:'无存档！',0x4954:'存档２',0x4960:'存档３',
0x496c:'没有存档！',0x498c:'请开始新游戏！',0x49ac:'正在读取存档！',0x49c8:'请稍候！',
0x49e4:'读取失败！',0x4a00:'请检查记忆卡',0x4a1c:'是否正常！',0x4a38:'记忆卡数据已损坏！',
0x4a64:'请检查记忆卡',0x4a90:'是否正常！',0x4af8:'岁',0x4b00:'姓名？',0x4b70:'○确定',
0x4ce0:'买入',0x4ce8:'卖出',0x4cf0:'金',0x4cf8:'枚',0x4d08:'武器',0x4d10:'防具',
0x4d18:'道具',0x4d20:'　名称　',0x4d2c:'　攻击　',0x4d38:'　防御　',0x4d7c:'道具已满！'}
def font12(c):
    font=ImageFont.truetype(str(fusion),12)
    im=Image.new('1',(16,16))
    ImageDraw.Draw(im).text((0,0),c,font=font,fill=1)
    x,y,w,h=im.getbbox()
    assert w-x<=11 and h-y<=11,(c,im.getbbox())
    dx=(11-w+x)//2-x
    dy=(11-h+y)//2-y
    return struct.pack('>11H',*(sum(1<<(15-i-dx) for i in range(x,w) if 0<=j-dy<16 and im.getpixel((i,j-dy))) for j in range(11)))
def make_tiles(data,labels=small):
    # 4bpp. VRAM x=960 words, y=0; tile number = 32 + code - 0x8140 for 81xx.
    buf=bytearray(data)
    font=ImageFont.truetype(str(simsun),8)
    chars=list(dict.fromkeys(c for s in labels.values() for c in s if '\u4e00'<=c<='\u9fff'))
    slots=[*range(0x8d,0xc0),*range(0xd0,0xe0),*range(0xe0,0xef),*range(0xf9,0x100),*range(0x11a,0x120),*range(0x1a2,0x1b0)]
    assert len(chars)<=len(slots),len(chars)
    codes={}
    for c,n in zip(chars,slots):
        code=n+(0x8120 if n<0xe0 else 0x8160 if n<0x1a2 else 0x8150)
        codes[c]=code.to_bytes(2,'big')
        m=font.getmask(c,mode='1')
        w,h=m.size
        x,y,r,d=m.getbbox()
        assert r-x<=7 and d-y<=7,(c,m.getbbox())
        for j in range(8):
            a=1024*(n//32)+4*(n%32)+j*128
            assert buf[a:a+4]==b'\x55'*4
            row=[1 if i<r-x and j>=8-d+y and m[(j-8+d)*w+x+i] else 5 for i in range(8)]
            buf[a:a+4]=bytes(row[k]+16*row[k+1] for k in range(0,8,2))
    return bytes(buf),codes
def menus(patch,exe,data,encode,field=False):
    import field_menu
    labels=small|field_menu.labels if field else small
    atlas=data[0x41200:0x45200]
    new,codes=make_tiles(atlas,labels)
    patch(tpc,0x41200,atlas,new,'空白字块',''.join(codes),'SYSTEM0 4bpp / SimSun2 8px')
    rows=b.read_csv(b.ROOT/'menu-source.csv')
    if field:rows.extend(field_menu.records(exe))
    for r in rows:
        a=int(r['exe_offset'],16)
        if a not in labels and a not in kanji:continue
        old=r['source_text'].encode('cp932')
        assert exe[a:a+len(old)+2]==old+b'\0\0'
        if a in labels:
            cn=labels[a]
            if a in field_menu.labels:cn=cn.ljust(len(old)//2,'　')
            assert r['render_path']=='kana_tile'
            val=b''.join(codes[c] if c in codes else c.encode('cp932') for c in cn)
        else:
            cn=kanji[a]
            assert r['render_path']=='kanji'
            val=encode(cn)
            for i in range(0,len(val),2):
                n=int.from_bytes(val[i:i+2],'big')
                assert 0x8140<=n<=0x84be or 0x889f<=n<=0x9872,(cn[i//2],hex(n))
        assert len(val)<=len(old),(cn,len(old))
        patch('SLPS_006.13',a,old,val.ljust(len(old),b'\0'),r['source_text'],cn,r['render_path'])
    return {c:v.hex() for c,v in codes.items()}
