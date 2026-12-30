from PIL import Image, ImageDraw
from pathlib import Path as P
import sys
def sheet(xs,fn,w=190,cols=6,file='sheet.jpg'):
 h=w*3//4
 im=Image.new('RGB',(cols*w,(h+17)*((len(xs)+cols-1)//cols)))
 d=ImageDraw.Draw(im)
 for j,x in enumerate(xs):
  l,t=j%cols*w,j//cols*(h+17)
  pic=fn(x)
  im.paste(pic.resize((w,h)),(l,t))
  d.text((l+3,t+h),str(x),fill='white')
 im.save(file,quality=92)
if __name__=='__main__':
 root=P('../../Satomi/r8_gateai_20261228/r10_targeted/coldfinal/out/cold')
 sheet(list(range(500,4200,100))+list(range(4200,10401,400)),lambda x:Image.open(root/f'{x}.png'))
