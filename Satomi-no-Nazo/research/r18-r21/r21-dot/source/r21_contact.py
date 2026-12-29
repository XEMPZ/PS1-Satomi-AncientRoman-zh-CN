from PIL import Image,ImageDraw
from pathlib import Path
groups=[('Beetle','r21-dot-beetle-equip',[2600,4100,4700,4850,5000,5600]),('Swan','r21-dot-swan-probe',[2420,2600,2900,3350,4100,4500,4700,4850,5000])]
for name,tag,frames in groups:
 out=Image.new('RGB',(3*320,((len(frames)+2)//3)*260)); d=ImageDraw.Draw(out)
 for i,f in enumerate(frames):
  p=Path('takes')/tag/f'{f}.png'
  if p.exists():
   img=Image.open(p);img.thumbnail((320,240),Image.Resampling.NEAREST)
   x=i%3*320;y=i//3*260
   out.paste(img,(x,y+20));d.text((x,y),str(f),fill='white')
 out.save('r21-dot/'+name+'.png')
