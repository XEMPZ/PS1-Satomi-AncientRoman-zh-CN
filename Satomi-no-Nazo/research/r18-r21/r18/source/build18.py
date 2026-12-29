from inspect13 import *
from proof18 import *
from places import *
from small16 import glyphs,bitmap
from PIL import ImageFont
import re,hashlib
if not __debug__: raise RuntimeError('Assertions required')
def build(out,subs=True):
 raw=(R/'satomi-cn-r10.bin').read_bytes()
 assert b.sha256_bytes(raw)=='c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61'
 src=b.ORIGINAL_BIN.read_bytes()
 assert b.sha256_bytes(src)==b.EXPECTED_ORIGINAL_SHA256
 orig=b.extract_file(src,*files[EXE])
 staged={}; edits=[]; used={}
 def get(f):
  if f not in staged:staged[f]=bytearray(b.extract_file(raw,*files[f]))
  return staged[f]
 def put(f,i,new,why,jp='',cn=''):
  x=get(f);old=x[i:i+len(new)]
  assert len(old)==len(new)
  if old==new:return
  for p in range(i,i+len(new)):
   assert (f,p) not in used,(f,hex(p),why,used.get((f,p)))
   used[f,p]=why
  x[i:i+len(new)]=new
  edits.append(dict(file=f,offset=hex(i),kind=why,jp=jp,cn=cn,before=old.hex(),after=new.hex()))
 x=get(EXE);tpc=get(mt.tpc)
 table=b.read_csv(R/'text-map.csv')
 codes={r['character']:int(r['code'],16) for r in b.read_csv(R/'glyph-check.csv')}
 held=set(codes.values())|{int(r['carrier_cp932'],16) for r in b.read_csv(R/'glyph-map.csv')}
 for buf in [orig[:0x6a52c],orig[0x7d21e:],x[:0x6a52c],x[0x7d21e:]]:
  held.update(u*256+v for u,v in zip(buf,buf[1:]) if 136<=u<=152)
 held.update(int.from_bytes(c.encode('cp932'),'big') for c in set(''.join(r['jp'] for r in table)))
 pool=[n for n in range(0x9872,0x8940,-1) if n not in held and loc(x,n) and any(x[loc(x,n):loc(x,n)+22])]
 print('large free',len(pool))
 def encode(s):
  for c in s:
   if c not in codes:
    n=pool.pop(0);off=loc(x,n);assert off+22<=0x7d21e
    put(EXE,off,mt.font12(c),'large',hex(n),c);codes[c]=n
  return b''.join(codes[c].to_bytes(2,'big') for c in s)
 grid=json.loads((R/'revision.json').read_text())['grid']
 # Duplicate placeholder tiles preceding kana, unused alphabet/symbols only if needed.
 free=[*range(0x120,0x13f),*range(0x140,0x14f),*range(0xc0,0xd0)]
 symbols=[0x24,0x25,0x2a,0x2b,0x2c,0x2d,0x2e,0x2f,0x30,0x31,0x3a,0x3c,0x3d,0x3f,0x41,0x42,0x44,0x45,0x46,0x47,0x48,0x4b,0x4c,0x4d,0x4e,0x4f,0x50,0x51,0x52,0x53,0x54,0x57,0x58,0x59,0x5a,0x60,0x63,0x64,0x65,0x66,0x67,0x68,0x69,0x6a,0x6b,0x6c,0x6d,0x6f,0x71,0x73,0x74,0x75,0x76,0x77,0x78]
 for cell in symbols:
  assert (0x8120+cell).to_bytes(2,'big') not in x[0x800:0x4e00]+x[0x7d21e:0x83970]
 free.extend(symbols)
 for cell in range(0x100,0x11a):
  if cell not in [0x110,0x114] and (0x8160+cell).to_bytes(2,'big') not in x[0x800:0x4e00]+x[0x7d21e:0x83970]:free.append(cell)
 def tileput(cell,c,j,row):
  put(mt.tpc,0x41200+1024*(cell//32)+4*(cell%32)+j*128,bitmap(c,j) if c in glyphs else row,'tile',str(cell),c)
 for c in glyphs:
  if c in grid:
   for j in range(8):tileput(grid[c],c,j,None)
 font=ImageFont.truetype(str(mt.fontdir/'ChillBitmap_7px.ttf'),7)
 start=0x6c6c4+1620-4
 assert x[start:start+4]==bytes(4)
 lookup=dict(struct.iter_unpack('<HH',x[0x6c6c4+48:start]))
 extra={}
 def small(c,n=None):
  if n is None:n=codes[c]
  if n<0x889f:return
  if c not in grid:
   cell=free.pop(0)
   assert cell not in grid.values()
   grid[c]=cell
   m=font.getmask(c,mode='1');w,h=m.size;l,u,r,d=m.getbbox()
   assert r-l<=7 and d-u<=7,(c,m.getbbox())
   for j in range(8):
    row=[1 if i<r-l and j>=8-d+u and m[(j-8+d)*w+l+i] else 5 for i in range(8)]
    tileput(cell,c,j,bytes(row[k]+16*row[k+1] for k in range(0,8,2)))
  if n not in lookup and n not in extra:extra[n]=grid[c]-32
  else:assert lookup.get(n,extra.get(n))==grid[c]-32,c
 print('new small',''.join(sorted(set(''.join(dual.values()))-set(grid))),len(set(''.join(dual.values()))-set(grid)))
 def length(i):
  j=i
  while orig[j:j+2] not in (bytes(2),bytes.fromhex('feff')):
   j+=2
   assert j-i<=64
  return (j-i)//2
 for m in re.finditer(rb'(?:(?:[\x82][\x9f-\xf1]){1,2})(?:\x82[\x4f-\x58])+',orig[0x36f4:0x3888]):
  text=m[0].decode('cp932')
  for jp,cn in zip(['きん','かぜ','つち','みず','ひ'],'金风地水火'):
   if text.startswith(jp):dual[0x36f4+m.start()]=cn+text[len(jp):]
 assert sum(0x36f4<=i<0x3888 for i in dual)==30
 for i,s in dual.items():
  count=6 if i>=0x82c88 else 2 if i==0x4acc else length(i)
  old=orig[i:i+count*2].decode('cp932').rstrip(chr(0)).ljust(count,'　')
  assert len(old)==count and len(s)<=count and orig[i+count*2:i+count*2+2]==bytes(2),(hex(i),old,s)
  after=encode(s)
  for c in s:small(c)
  after+= (b'\0\0' if 0x82c88<=i<0x833c4 else b'\x81\x40')*(count-len(s))
  if i==0x82c88:
   # Exact CP932 default name for BIOS. Retain the inherited in-game 梦 code too.
   n=int.from_bytes('夢'.encode('cp932'),'big')
   assert n not in codes.values() and n not in pool
   put(EXE,loc(x,n),mt.font12('梦'),'alias',hex(n),'梦')
   small('梦',n)
   after=n.to_bytes(2,'big')+after[2:]
  put(EXE,i,after,'dual',old.rstrip('\0　'),s)
 print('remaining tiles',len(free),len(set(''.join(place))-set(grid)))
 for j,s in enumerate(place):
  i=0x3888+j*16
  assert len(s)<=6 and length(i)==6
  for c in s:small(c,native_code(c))
  put(EXE,i,b''.join(native_code(c).to_bytes(2,'big') for c in s)+bytes.fromhex('8140')*(6-len(s)),'save area',orig[i:i+12].decode('cp932').strip(),s)
 end=start+4*len(extra)+4
 put(EXE,start,b''.join(struct.pack('<HH',n,v) for n,v in extra.items())+bytes(4),'lookup')
 print('grid',len(grid),'end',hex(end),'left',0x6d350-end)
 for i,s in large.items():
  n=length(i)
  old=orig[i:i+2*n].decode('cp932')
  assert len(s)<=n,(old,s,n)
  put(EXE,i,encode(s.ljust(n,'　')),'message',old,s)
 # The class suffix was previously nine spaces then a dangling exclamation mark.
 assert length(0x13b4)==16
 put(EXE,0x13b4,bytes(32),'class suffix','になったぞ！」','')
 put(EXE,0x1388,encode('职业变更').ljust(22,bytes(1)),'class heading','「おおっ！　なりわいが','职业变更')
 # Preserve final linebreak after class by keeping the existing control call.
 put(EXE,0x13a4,encode('　　　').ljust(14,bytes(1)),'class indent','　'*7,'　'*3)
 for r in table:
  s=translate(r)
  if s==r['cn']:continue
  assert len(s)<=len(r['jp']),(s,r['jp'])
  i=int(r['offset'],16);f=r['file']
  assert get(f)[i:i+len(r['jp'])*2].hex()==r['target_hex']
  put(f,i,encode(s.ljust(len(r['jp']),'　')),'line '+r['id'],r['jp'],s)
 if subs:
  import native16
  native16.apply(x,put,encode,end,pool)
 img=bytearray(raw);sectors=[]
 for f,data in staged.items():
  sectors+=b.put_file(img,*files[f],data)
  assert b.extract_file(img,*files[f])==data
 assert img[344*2352:42799*2352]==src[344*2352:42799*2352] and img[83006*2352:]==src[83006*2352:]
 folder=P(out);folder.mkdir()
 stem='satomi-cn-'+out
 (folder/(stem+'.bin')).write_bytes(img)
 (folder/(stem+'.cue')).write_bytes((R/'satomi-cn-r10.cue').read_bytes().replace(b'satomi-cn-r10',stem.encode()))
 b.write_csv(folder/'edits.csv',edits,list(edits[0]))
 info=dict(bin=b.sha256_bytes(img),source=b.EXPECTED_ORIGINAL_SHA256,base=b.sha256_bytes(raw),sectors=sorted(sectors),grid=grid,codes=codes,extra=extra)
 (folder/'build.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
 print(info['bin'])
if __name__=='__main__':build(sys.argv[1])




