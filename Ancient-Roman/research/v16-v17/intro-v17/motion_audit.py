"""Compare normalized first-line successive frames before/after MDEC. This measures render stability, not subjective full playback."""
import sys,json
from pathlib import Path as P
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2
sys.path.insert(0,str(P.cwd()))
from intro import V14,FONT,LINES
sys.path.insert(0,str(P(__file__).resolve().parent))
import intro_stable as s
D=P(__file__).resolve().parent
def gray(im):return np.asarray(im.convert('L'),dtype=np.float32)
sky=gray(s.sky)
f=ImageFont.truetype(str(FONT/'QYNFLAVORGROTESKGB-BOLD.TTF'),80)
m=Image.new('L',(1200,128));ImageDraw.Draw(m).text((600,64),LINES[0],anchor='mm',font=f,fill=255);m=m.crop(m.getbbox())
mw,mh=m.size
nw,nh=s.masks(2)[0][1].size
def old(n):
 z=n-42;sc=(21-.021*z)/80
 return (320-mw*sc)/2,240-1.38*z+.00098*z*z,mw*sc,mh*sc
def new(n):
 z=n-42;sx,sy=s.scale(z)
 return (320-nw*sx)/2,s.pos(z),nw*sx,nh*sy
def orig(n):
 z=n-42;w=235.4-.222*z;h=19.7-.035*z
 return (320-w)/2,s.pos(z),w,h
def measure(name,path,geom):
    norm=[];centers=[];widths=[]
    for n in range(75,226):
        im=gray(Image.open(path(n)))
        # Suppress stars; avoid neighboring lines and normalize ideal continuous geometry.
        mask=np.maximum(im-sky-15,0)
        x,y,w,h=geom(n)
        xs=np.linspace(x-2,x+w+2,200,dtype=np.float32)
        ys=np.linspace(y-2,y+h+2,24,dtype=np.float32)
        xx,yy=np.meshgrid(xs,ys)
        cell=cv2.remap(mask,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        cell=cell/max(1,cell.sum())
        norm.append(cell)
        centers.append([float(np.sum(cell*xx)-160),float(np.sum(cell*yy)-y)])
        hist=cell.sum(axis=0)
        cdf=hist.cumsum()
        widths.append(float(xs[np.searchsorted(cdf,.95)]-xs[np.searchsorted(cdf,.05)]))
    a=np.stack(norm);c=np.array(centers);widths=np.array(widths)
    # Remove slow trend from centroids to isolate rapid fluctuations; use second differences for jitter.
    diff=np.abs(np.diff(a,axis=0)).sum(axis=(1,2))/2
    r=dict(average_temporal_shape_change=float(diff.mean()),median_temporal_shape_change=float(np.median(diff)),p95_temporal_shape_change=float(np.percentile(diff,95)),centroid_x_second_difference_rms=float(np.sqrt(np.mean(np.diff(c[:,0],2)**2))),centroid_y_second_difference_rms=float(np.sqrt(np.mean(np.diff(c[:,1],2)**2))),width_second_difference_rms=float(np.sqrt(np.mean(np.diff(widths,2)**2))))
    print(name,r)
    return r
paths={
 'JP decoded':(lambda n:V14/f'work/ZA1/INTRO.STR[0][{n:03}].png',orig),
 'CN old rendered':(lambda n:P(f'encoded/{n}.png'),old),
 'CN old decoded':(lambda n:D/f'old-decode/decoded{n}.png',old),
 'CN new rendered':(lambda n:D/f'render-w2/{n}.png',new),
 'CN new decoded':(lambda n:D/f'render-w2/decoded{n}.png',new)}
report={name:measure(name,*args) for name,args in paths.items()}
(D/'motion-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
