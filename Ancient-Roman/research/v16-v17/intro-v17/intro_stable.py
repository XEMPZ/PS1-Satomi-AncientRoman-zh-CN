"""Roman INTRO.STR test: fixed high-res glyph masks, continuous center and original-derived motion; run from Roman."""
from pathlib import Path as P
from PIL import Image, ImageDraw, ImageFont
import math,sys,json
import numpy as np
sys.path.insert(0,str(P.cwd()))
from intro import LINES,scan,src,codec,V14
D=P(__file__).resolve().parent
F=D/'SourceHanSerifSC-Light.otf'
SS=4
def get(n):
    return Image.open(V14/f'work/ZA1/INTRO.STR[0][{n:03}].png').convert('RGB')
sky=get(70)
sky.paste(get(550).crop((0,176,320,240)),(0,176))
font=ImageFont.truetype(str(F),100)
def masks(weight=0):
    res=[]
    for k,line in enumerate(LINES):
        if not line:continue
        m=Image.new('L',(1600,200))
        ImageDraw.Draw(m).text((800,100),line,anchor='mm',font=font,fill=255,stroke_width=weight,stroke_fill=255)
        m=m.crop(m.getbbox())
        res.append((42+19*k,m))
    return res
def pos(z):
    # From 35 original frame bounding-box observations, 0.353px RMS y fit.
    return 237.899926 - 1.46935423*z + .00124309183*z*z
def scale(z):
    # Original row 1 measured 231px wide at n60, 193px at n230; height 19→13.
    return (.260-.000255*z,.225-.000350*z)
def stamp(im,mask,z,luma):
    sx,sy=scale(z)
    x0=(320-mask.width*sx)/2
    y0=pos(z)
    # Composite with the same continuous centre every frame. No rounded resize dimensions.
    L=max(0,math.floor(x0)-3);T=max(0,math.floor(y0)-3)
    R=min(320,math.ceil(x0+mask.width*sx)+3);B=min(240,math.ceil(y0+mask.height*sy)+3)
    if R<=L or B<=T:return
    hi=mask.transform(((R-L)*SS,(B-T)*SS),Image.Transform.AFFINE,(1/(SS*sx),0,(L-x0)/sx,0,1/(SS*sy),(T-y0)/sy),Image.Resampling.BICUBIC)
    a=hi.resize((R-L,B-T),Image.Resampling.LANCZOS)
    im.paste((luma,luma,luma),(L,T,R,B),a)
def frame(n,ms):
    im=sky.copy()
    if n<70:
        edge=240-(n-40)*2
        im.paste(get(n).crop((0,0,320,edge)),(0,0))
    if n>=570:
        im=get(n)
        im.paste(Image.blend(Image.new('RGB',sky.size),sky,max(0,(583-n)/14)).crop((0,0,320,24)),(0,0))
    luma=round(248*min(1,max(0,(583-n)/14)))
    for t,mask in ms:
        z=n-t
        if 0<=z<=244:stamp(im,mask,z,luma)
    return im
def preview():
    variants=[masks(w) for w in [0,1,2]]
    nums=[60,100,140,200,250,300,420,500]
    result=Image.new('RGB',(320*5,260*len(nums)),(20,20,20))
    draw=ImageDraw.Draw(result)
    for row,n in enumerate(nums):
        ims=[get(n),Image.open(f'encoded/{n}.png').convert('RGB')]+[frame(n,v) for v in variants]
        for col,(im,lab) in enumerate(zip(ims,['original','v16.1','serif light','light +1','light +2'])):
            result.paste(im,(col*320,row*260+20))
            draw.text((col*320,row*260),f'{n} {lab}',fill='white')
    result.save(D/'font-preview.jpg',quality=95)
def render(weight=1):
    folder=D/f'render-w{weight}'
    folder.mkdir(exist_ok=False)
    frames,_=scan(src(1))
    ms=masks(weight)
    jobs=[]
    for n in range(42,584):
        frame(n,ms).save(folder/f'{n}.png',compress_level=1)
        jobs.append(f'{n} {2016*len(frames[n])}\n')
    (folder/'jobs.txt').write_text(''.join(jobs))
    codec(folder,True)
if __name__=='__main__':
    if len(sys.argv)==1:preview()
    else:render(int(sys.argv[1]))
