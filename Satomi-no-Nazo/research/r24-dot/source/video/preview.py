from sheet import *
import numpy as np,cv2,csv,json
class Take:
 def __init__(self,name):
  self.d=P('takes')/name
  self.f=(self.d/'video.raw').open('rb')
  self.rows={int(r[0]):tuple(map(int,r[1:7])) for r in list(csv.reader((self.d/'frames.csv').open()))[1:]}
 def read(self,x):
  pos,w,h,f,_,_=self.rows[x]
  self.f.seek(pos)
  assert f==2
  buf=np.frombuffer(self.f.read(w*h*2),np.uint16).reshape(h,w)
  return Image.fromarray(lut[buf])
a=np.arange(65536,dtype=np.uint16)
lut=np.stack([((a>>11)*255//31),((a>>5&63)*255//63),((a&31)*255//31)],1).astype('uint8')
if __name__=='__main__':
 t=Take(sys.argv[1])
 xx=[]
 for s in sys.argv[2].split(','):
  if ':' in s:xx.extend(range(*map(int,s.split(':'))))
  else:xx.append(int(s))
 sheet(xx,t.read,*map(int,sys.argv[3:]))
