from PIL import Image,ImageDraw
import numpy as np,csv
from pathlib import Path as P
root=P(r'D:\PS1-L10N\DOT接管_20261226\汉化发布视频新版_20261230')
def raw(dir,tag,n):
 d=root/dir/'takes'/tag
 rows={int(r[0]):tuple(map(int,r[1:7])) for r in list(csv.reader((d/'frames.csv').open()))[1:]}
 p,w,h,f,*_=rows[n];assert f==2
 with (d/'video.raw').open('rb')as q:q.seek(p);a=np.frombuffer(q.read(w*h*2),'<u2').reshape(h,w)
 return Image.fromarray(np.stack([((a>>11)*255//31),((a>>5&63)*255//63),((a&31)*255//31)],2).astype('uint8'))
out=Image.new('RGB',(1024,3*510),'#151925');d=ImageDraw.Draw(out)
for i,(label,tag,a,b)in enumerate([('SHOP','counter',680,800),('BATTLE','north',1347,1347),('STATUS','north',2160,2160)]):
 for j,(dep,f)in enumerate([('Satomi',a),('Satomi_r22',b)]):
  x=512*j;y=510*i
  d.text((x+8,y+5),label+' '+('r21'if j==0 else'r22'),fill='white')
  out.paste(raw(dep,tag,f).resize((512,480),Image.Resampling.NEAREST),(x,y+25))
out.save('r22-dot/before-after.png')
