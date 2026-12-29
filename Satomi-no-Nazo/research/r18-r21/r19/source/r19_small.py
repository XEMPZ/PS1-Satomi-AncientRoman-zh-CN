from inspect13 import *
from PIL import ImageFont
from fontTools.ttLib import TTCollection
from collections import Counter
import shutil
def build(dirname):
 p=P('r18'); o=json.loads((p/'build.json').read_text()); image=bytearray((p/'satomi-cn-r18.bin').read_bytes()); assert b.sha256_bytes(image)==o['bin']; grid=o['grid']
 data=bytearray(b.extract_file(image,*files[mt.tpc])); other=bytes(data)
 sf=mt.fontdir/'SimSun2.TTC'
 font=ImageFont.truetype(str(sf),8,index=0)
 cmap=TTCollection(str(sf)).fonts[0].getBestCmap()
 edits=[]
 for c,v in grid.items():
  assert ord(c) in cmap
  # Preserve original 8x8 tile, using pixel-exact 7x7 SimSun2 monochrome bitmap,
  # without post-raster antialias/resampling. Leave one interglyph pixel.
  mask=font.getmask(c,mode='1');w,h=mask.size; x,y,r,d=mask.getbbox()
  assert 0<r-x<=7 and 0<d-y<=7
  for j in range(8):
   off=0x41200+1024*(v//32)+4*(v%32)+j*128
   row=[1 if (0<=i-(7-r+x)//2<r-x) and j>=8-d+y and mask[(j-8+d)*w+x+i-(7-r+x)//2] else 5 for i in range(8)]
   new=bytes(row[k]+16*row[k+1] for k in range(0,8,2)); old=data[off:off+4]
   if old!=new:
    data[off:off+4]=new
    edits.append(dict(file=mt.tpc,offset=hex(off),kind='SimSun2 8px',jp=str(v),cn=c,before=old.hex(),after=new.hex()))
 assert other[:0x41200]==data[:0x41200] and other[0x48200:]==data[0x48200:]
 sect=b.put_file(image,*files[mt.tpc],data); assert b.extract_file(image,*files[mt.tpc])==data
 d=P(dirname); d.mkdir(exist_ok=False);stem='satomi-cn-'+dirname
 (d/(stem+'.bin')).write_bytes(image);(d/(stem+'.cue')).write_bytes((p/'satomi-cn-r18.cue').read_bytes().replace(b'satomi-cn-r18',stem.encode()))
 newinfo=dict(bin=b.sha256_bytes(image),source=o['source'],base=o['bin'],grid=grid,codes=o['codes'],font=sf.name,font_sha256=b.sha256_file(sf),sectors=sorted(sect),changed_glyphs=len(set(r['cn']for r in edits)),edits=len(edits))
 (d/'build.json').write_text(json.dumps(newinfo,ensure_ascii=False,indent=2),encoding='utf8');b.write_csv(d/'edits.csv',edits,list(edits[0]))
 print(newinfo['bin'],newinfo['changed_glyphs'],len(sect))
if __name__=='__main__':build(sys.argv[1])
