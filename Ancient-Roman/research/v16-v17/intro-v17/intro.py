from pathlib import Path as P
from PIL import Image,ImageFont,ImageDraw
import subprocess,struct,collections,hashlib
R=P('../../Roman')
V14=R/'v14_final_20261229'
JAR=next((V14/'tools').rglob('jpsxdec.jar'))
FONT=P('D:/Game-L10N/汉化常用字体及说明')
V='v13_status_labels_candidate6'
def src(d):return R/f'work/D{d}'/V/f'Roman-CN-D{d}.bin'
def codec(folder,encode=False):
    subprocess.run(['javac','-encoding','UTF-8','-cp',JAR,'StrCodec.java'],check=True)
    with open(folder/'decode.csv','w') as log:
        subprocess.run(['java','-Xmx512m','-Djava.awt.headless=true','-cp',f'.;{JAR}','StrCodec',folder]+([] if encode else ['read']),stdout=log,check=True)
def scan(path):
    frames=collections.defaultdict(list)
    audio={}
    with open(path,'rb') as f:
        f.seek(137989*2352)
        for i in range(137989,143834):
            s=f.read(2352)
            assert s[16:20]==s[20:24]
            if s[18]==0x64:
                audio[i]=s
                continue
            magic,idx,n,t,size,w,h,num,tag,q,v,pad=struct.unpack_from('<IHHIIHHHHHHI',s,24)
            assert (magic,idx,w,h,tag,v,pad)==(0x80010160,len(frames[t]),320,240,0x3800,2,0)
            assert n in (9,10) and size<=2016*n and s[18] in (72,200)
            if idx==0:assert s[44:52]==s[56:64]
            else:assert s[30:56]==frames[t][0][1][30:56]
            frames[t].append((i,s))
    assert len(audio)==365 and list(frames)==list(range(1,585))
    for seq in frames.values():assert len(seq)==seq[0][1][30]
    return frames,audio

LINES=['在遥远的时空里，','一个曾被世人视为','永恒不灭的文明，','竟无端灰飞烟灭。','',
       '一股无来由的恨意','在虚空中漂泊了无数岁月。','十七年前的那一天，','它终于袭向了','海因罗格大地。','',
       '凯啊，','自幼便失去一切的','悲苦的王子啊，','去夺回和平与爱，','也找回你自己吧！','',
       '少年的冒险','就此展开。']
def prepare():
    folder=P('encoded')
    folder.mkdir(exist_ok=False)
    frames,_=scan(src(1))
    def get(i):return Image.open(V14/f'work/ZA1/INTRO.STR[0][{i:03}].png').convert('RGB')
    # Static star field. Combine unobstructed rows at two instants; retain lens flare in/out.
    sky=get(70)
    sky.paste(get(550).crop((0,176,320,240)),(0,176))
    font=ImageFont.truetype(str(FONT/'QYNFLAVORGROTESKGB-BOLD.TTF'),80)
    lines=[]
    for k,line in enumerate(LINES):
        if not line:continue
        mask=Image.new('L',(1200,128))
        ImageDraw.Draw(mask).text((600,64),line,anchor='mm',font=font,fill=255)
        mask=mask.crop(mask.getbbox())
        lines.append((42+19*k,mask))
    jobs=[]
    for n in range(42,584):
        im=sky.copy()
        if n<70:
            edge=240-(n-40)*2
            im.paste(get(n).crop((0,0,320,edge)),(0,0))
        if n>=570:
            im=get(n)
            im.paste(Image.blend(Image.new('RGB',sky.size),sky,max(0,(583-n)/14)).crop((0,0,320,24)),(0,0))
        for t,mask in lines:
            z=n-t
            if not 0<=z<=230:continue
            y=round(240-1.38*z+.00098*z*z)
            scale=(21-0.021*z)/80
            w,h=round(mask.width*scale),round(mask.height*scale)
            m=mask.resize((w,h),Image.Resampling.LANCZOS)
            pos=((320-w)//2,y)
            for x1,y1 in [(1,1),(-1,1),(0,-1),(0,2)]:
                im.paste((0,0,0),(pos[0]+x1,pos[1]+y1,pos[0]+x1+w,pos[1]+y1+h),m)
            lum=round(248*min(1,max(0,(583-n)/14)))
            im.paste((lum,lum,lum),(pos[0],y,pos[0]+w,y+h),m)
        im.save(folder/f'{n}.png',compress_level=1)
        jobs.append(f'{n} {2016*len(frames[n])}\n')
    (folder/'jobs.txt').write_text(''.join(jobs))
    codec(folder,True)
if __name__=='__main__': prepare()
