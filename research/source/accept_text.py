"""Inspect the small menu grid in RAM and index exact full-size glyphs in saved PNGs."""
import numpy as np
from pathlib import Path
from PIL import Image
import csv,json,sys
from build_r7 import code_to_tile
from build_release import loc
base=Path('runs/r7_accept_walk/out')
atlas={}
for i in range(0x8140,0x83a0):
    try:atlas[code_to_tile(i)]=i.to_bytes(2,'big').decode('cp932')
    except ValueError:pass
for c,v in json.loads(Path('build/r7/revision.json').read_text('utf8'))['tiles'].items():atlas[code_to_tile(int(v,16))]=c
atlas[0]=' '
def small(m):
 a=np.frombuffer(m,dtype='<u2',count=32*31,offset=0x1b60d0).reshape(32,31).T
 return '|'.join(f'{y}'+''.join(atlas.get(i,' ') for i in line).strip() for y,line in enumerate(a) if any(atlas.get(i," ").strip() for i in line))
def font(m):
 exe=bytes(0x800)+m[0x10000:0x95000]
 d={}
 for v in range(0x8140,0x82f2):
    i=loc(exe,v)
    if not i:continue
    bits=np.unpackbits(np.frombuffer(exe[i:i+22],np.uint8)).reshape(11,16)[:,:11]
    if bits.sum()>6:d[bits.tobytes()]=v.to_bytes(2,'big').decode('cp932','replace')
 for row in csv.DictReader(open('build/r7/glyph-check.csv',encoding='utf8')):
    i=loc(exe,int(row['code'],16))
    bits=np.unpackbits(np.frombuffer(exe[i:i+22],np.uint8)).reshape(11,16)[:,:11]
    if bits.sum()>6:d[bits.tobytes()]=row['character']
 return d
def big(p,d):
 img=np.asarray(Image.open(p))[:,:,0]>200
 a=np.lib.stride_tricks.sliding_window_view(img,(11,11))
 hits={}
 for y,x in np.ndindex(a.shape[:2]):
    c=d.get(a[y,x].tobytes())
    if c and c not in '一＿￣｜':hits.setdefault(y,[]).append((x,c))
 return '|'.join(str(y)+' '+''.join(c for x,c in row) for y,row in hits.items())
if __name__=='__main__':
 d=font((base/'town/2210.ram').read_bytes())
 for k in sys.argv[1:]:
    for p in sorted(base.glob(k+'*.ram') if k.endswith('/') else base.glob(k+'.ram'),key=lambda p:int(p.stem)):
        m=p.read_bytes()
        print(p.parent.name,p.stem,small(m)[:220],big(p.with_suffix('.png'),d))



