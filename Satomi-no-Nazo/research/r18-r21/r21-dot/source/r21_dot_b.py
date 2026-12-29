"""r20-dot: local fixed-label 12px renderer. Experimental, preserves global tile geometry.
Rebuild from verified Satomi r19 plus original r18 developer text/glyph data.
"""
from inspect13 import *
from collections import defaultdict
import re
VA=0x8000f800
r19=P('r19')
MARKER=38
entries=[
 (3,10,0x3cc0,'道具'),(3,12,0x3cc8,'法术'),(3,14,0x3cd0,'装备'),(3,16,0x3cd8,'状态'),(3,18,0x3ce0,'丢弃'),(3,20,0x3ce8,'存档'),
 (2,17,0x3e2c,'武器'),(2,19,0x3cc8,'法术'),(2,21,0x3cc0,'道具'),(2,23,0x3ee0,'身体'),(2,25,0x3f14,'头部'),(2,27,0x3f48,'脚部'),
 (15,10,0x3e2c,'武器'),(15,12,0x3cc8,'法术'),(15,14,0x3cc0,'道具'),(15,16,0x3ee0,'身体'),(15,18,0x3f14,'头部'),(15,20,0x3f48,'脚部')
]
# marker-grid x,y; actual pixel X; pair glyphs. The memory-card heading
# fits 72px on its own line; save-slot picker header has only 8px vertical
# clearance and is deliberately NOT modified. Sound choices use a blank
# fourth marker and fullwidth blank second glyph in the final sprite pair.
extra_entries=[(4,5,32,'请选'),(6,5,56,'择记'),(8,5,80,'忆卡'),
 (16,7,128,'立体'),(18,7,152,'声　'),(16,9,128,'单声'),(18,9,152,'道　')]
class ASM:
 def __init__(self,base):
  self.base=base;self.words=[];self.labels={};self.branches=[]
 def pc(self):return self.base+4*len(self.words)
 def mark(self,n):self.labels[n]=self.pc()
 def emit(self,*v):self.words.extend(v)
 def im(self,op,d,s,n):return op<<26|s<<21|d<<16|(n&65535)
 def add(self,d,s,n):self.emit(self.im(9,d,s,n))
 def lui(self,d,n):self.emit(self.im(15,d,0,n))
 def ori(self,d,s,n):self.emit(self.im(13,d,s,n))
 def li(self,d,n):self.lui(d,n>>16);self.ori(d,d,n&65535)
 def lw(self,d,n,s):self.emit(self.im(35,d,s,n))
 def sw(self,d,n,s):self.emit(self.im(43,d,s,n))
 def lhu(self,d,n,s):self.emit(self.im(37,d,s,n))
 def lbu(self,d,n,s):self.emit(self.im(36,d,s,n))
 def sh(self,d,n,s):self.emit(self.im(41,d,s,n))
 def sltiu(self,d,s,n):self.emit(self.im(11,d,s,n))
 def andi(self,d,s,n):self.emit(self.im(12,d,s,n))
 def r(self,d,s,t,func):self.emit(s<<21|t<<16|d<<11|func)
 def addu(self,d,s,t):self.r(d,s,t,0x21)
 def sll(self,d,t,sa):self.emit(t<<16|d<<11|sa<<6)
 def bor(self,d,s,t):self.r(d,s,t,0x25)
 def band(self,d,s,t):self.r(d,s,t,0x24)
 def branch(self,l,s,t=0,ne=False):self.branches.append((len(self.words),l));self.emit(self.im(5 if ne else 4,t,s,0))
 def j(self,a):self.emit(0x08000000|((a>>2)&0x3ffffff))
 def jal(self,a):self.emit(0x0c000000|((a>>2)&0x3ffffff))
 def move(self,d,s):self.addu(d,s,0)
 def nop(self):self.emit(0)
 def jr(self,d):self.emit(d<<21|8)
 def finish(self):
  for i,n in self.branches:
   addr=self.labels[n]
   delta=(addr-self.base)//4-i-1
   assert -32768<=delta<32768
   self.words[i]|=delta&65535
  return struct.pack('<%dI'%len(self.words),*self.words)

def build(dirname):
 stem='satomi-cn-'+dirname
 raw=(r19/'satomi-cn-r19.bin').read_bytes()
 info=json.loads((r19/'build.json').read_text())
 assert b.sha256_bytes(raw)==info['bin']=='7c87025a9b7acf474a427b09962eb7ec3c284c6c4635464ef67a20b5bd1e8fdf'
 img=bytearray(raw);del raw
 x=bytearray(b.extract_file(img,*files[EXE]));orig=P('jp.exe').read_bytes()
 data=b.extract_file(img,*files[mt.tpc]);a=0x41200+1024*(MARKER//32)+4*(MARKER%32)
 assert b''.join(data[a+j*128:a+j*128+4] for j in range(8))==b'\x55'*32
 # Original r18 allocator, plus all allocated caption carrier slots. Keep
 # allocated regular glyphs, known original Japanese strings and encoded EXE refs.
 held=set(info['codes'].values())|{int(r['carrier_cp932'],16) for r in b.read_csv(R/'glyph-map.csv')}
 for buf in [orig[:0x6a52c],orig[0x7d21e:],x[:0x6a52c],x[0x7d21e:]]:
  held.update(u*256+v for u,v in zip(buf,buf[1:]) if 136<=u<=152)
 held.update(int.from_bytes(c.encode('cp932'),'big') for c in set(''.join(r['jp'] for r in b.read_csv(R/'text-map.csv'))))
 for r in b.read_csv(P('r18/edits.csv')):
  if r['kind']=='caption':held.update(int(s,16)for s in r['jp'].split(','))
 available={}
 for n in range(0x8940,0x9873):
  if n in held:continue
  a=loc(x,n)
  if a and any(x[a:a+22]) and a>=0x6d350:available[a]=n
 edits=[];occupied=set()
 def put(off,s,why):
  assert len(s)>0 and off+len(s)<=len(x);old=bytes(x[off:off+len(s)])
  assert old!=s
  for k in range(off,off+len(s)):assert k not in occupied;occupied.add(k)
  x[off:off+len(s)]=s;edits.append(dict(file=EXE,offset=hex(off),kind=why,jp='',cn='',before=old.hex(),after=s.hex()))
 ceiling={'filter':(0x75d14,196),'main':(0x75f50,240),'upload':(0x6d2e8,104),'sprite':(0x77de8,130),'desc':(0x6e29c,176),'params':(0x7623c,130),'extra':(0x6dd08,130),'wrapper':(0x6de10,108),'markerwrapper':(0x6f3b8,108)}
 addr={n:VA+a for n,(a,_)in ceiling.items()}
 carriers={}
 def install(n,s):
  a,maxlen=ceiling[n];assert len(s)<=maxlen,(n,len(s),maxlen)
  if n=='upload':
   assert a>=0x6d164+388 and a+len(s)<=0x6d350
   for z in [*range(0x8140,0x84bf),*range(0x889f,0x9873)]:
    k=loc(x,z)
    if k:assert not(k<a+len(s) and k+22>a)
  else:
   hits=[z for z in range(0x6d350,0x7d21e,22) if z<a+len(s) and z+22>a]
   assert hits and all(z in available for z in hits),(n,hits)
   carriers[n]=[hex(available[z]) for z in hits]
  put(a,s,'r20 '+n)
 # Small-only labels may lack a native large-font glyph. Allocate the missing
 # ones in proven-unused CP932 carriers outside our code/data blocks.
 for c in dict.fromkeys(''.join(label for _,_,_,label in entries+extra_entries)):
  if c in info['codes']:continue
  off=next(a for a in sorted(available,reverse=True) if all(a+22<=x or a>=x+l for x,l in ceiling.values()))
  n=available.pop(off);info['codes'][c]=n
  put(off,mt.font12(c),'r20 added large glyph '+c)
 # descriptors = tile index, native screen X/Y, two big glyph codes
 desc=b''.join(struct.pack('<HBB',i*31+j,i*8,j*8)+b''.join(info['codes'][c].to_bytes(2,'big')for c in label) for i,j,ptr,label in entries)
 install('desc',desc)
 extra=b''.join(struct.pack('<HBB',i*31+j,px,j*8)+b''.join(info['codes'][c].to_bytes(2,'big')for c in label) for i,j,px,label in extra_entries)
 install('extra',extra)
 # params: 6 status pointers, 6-byte blank marker encoding, two alignment
 # pad bytes, u32 prior renderer active mask
 params=struct.pack('<6I',*[VA+p for _,_,p,_ in entries[6:12]])+bytes.fromhex('8146814600000000')+bytes(8)+bytes.fromhex('8146'*6+'0000'+'8146'*4+'0000')
 marker=addr['params']+24;history=addr['params']+32;history2=addr['params']+36;marker6=addr['params']+40;marker4=addr['params']+54
 install('params',params)
 # filter the small text renderer to marker only for chosen original label
 # pointers at exact fixed coordinates. Cursor, values, names, all other
 # calls and the game's grid/window restoration remain untouched.
 f=ASM(addr['filter'])
 f.add(8,0,3);f.branch('status',4,8,True);f.add(9,5,-10)
 f.sltiu(10,9,12);f.branch('normal',10);f.andi(10,9,1)
 f.branch('normal',10,0,True);f.sll(9,9,2)
 f.li(10,VA+entries[0][2]);f.addu(10,10,9)
 f.branch('normal',6,10,True);f.nop()
 f.branch('mark',0);f.nop()
 f.mark('status')
 f.add(8,0,2);f.branch('check',4,8);f.add(9,5,-17)
 f.add(8,0,15);f.branch('normal',4,8,True);f.add(9,5,-10)
 f.mark('check')
 f.sltiu(10,9,12);f.branch('normal',10);f.andi(10,9,1)
 f.branch('normal',10,0,True);f.sll(9,9,1)
 f.li(10,addr['params']);f.addu(10,10,9);f.lw(11,0,10);f.nop()
 f.branch('mark',6,11);f.add(8,0,15)
 f.branch('normal',4,8,True);f.add(8,0,20)
 f.branch('alt',9);f.lui(10,(VA+0x409c)>>16);f.branch('normal',9,8,True);f.sll(9,9,1)
 f.mark('alt');f.ori(10,10,(VA+0x409c)&65535);f.addu(10,10,9)
 f.branch('normal',6,10,True);f.nop()
 f.mark('mark');f.li(6,marker)
 f.mark('normal');f.lui(2,0x801c);f.j(0x8001c3cc);f.lw(2,0x73cc,2)
 install('filter',f.finish())
 # upload the two 12px glyphs via the game's own text API using coordinates
 # equal to screen coordinates; no extra page or texture bank allocation.
 u=ASM(addr['upload']);u.add(29,29,-32);u.sw(31,20,29);u.sw(16,16,29);u.move(16,4)
 u.jal(0x8001ea50);u.add(4,16,4)
 u.move(4,2);u.lbu(5,2,16);u.lbu(6,3,16);u.jal(0x8001d574);u.nop()
 u.jal(0x8001ea50);u.add(4,16,6)
 u.move(4,2);u.lbu(5,2,16);u.lbu(6,3,16);u.add(5,5,12);u.jal(0x8001d574);u.nop()
 u.lw(16,16,29);u.lw(31,20,29);u.add(29,29,32);u.jr(31);u.nop()
 install('upload',u.finish())
 # Original game GsSPRITE: X,Y,width,height,TPage,u,v,cx,cy, RGB.
 # CLUT y directly from the original per-tile color state; retain highlight.
 v=ASM(addr['sprite']);v.add(29,29,-56);v.sw(31,48,29);v.sw(0,16,29)
 v.lbu(8,2,4);v.lbu(9,3,4);v.sh(8,20,29);v.sh(9,22,29)
 v.add(10,0,24);v.sh(10,24,29);v.add(10,0,12);v.sh(10,26,29)
 v.sll(8,8,16);v.sll(9,9,24);v.bor(8,8,9);v.ori(8,8,31);v.sw(8,28,29)
 v.sll(5,5,16);v.ori(5,5,960);v.sw(5,32,29)
 v.li(8,0x00808080);v.sw(8,36,29)
 v.lui(5,0x801b);v.lw(5,0x5d9c,5);v.add(4,29,16);v.jal(0x80065d4c);v.add(6,0,10)
 v.lw(31,48,29);v.add(29,29,56);v.jr(31);v.nop()
 install('sprite',v.finish())
 # Field VSync hook, scan the original grid for exact pairs. After a new
 # marker appears upload that row once. Cache invalidates upon marker removal.
 w=ASM(addr['main']);w.add(29,29,-72)
 for i,r in enumerate([31,16,17,18,19,20,21]):w.sw(r,40+4*i,29)
 w.sw(6,36,29);w.move(16,4);w.lw(17,0,6);w.move(18,0);w.add(19,0,1);w.move(20,5)
 w.mark('loop')
 w.lhu(8,0,16);w.lui(9,0x801b);w.add(9,9,0x60d0);w.sll(10,8,1);w.addu(9,9,10);w.lhu(10,0,9);w.lhu(11,62,9);w.add(12,0,MARKER)
 w.branch('step',10,12,True);w.sll(9,8,5);w.branch('step',11,12,True);w.sll(8,8,2)
 # color address = 0x801b691e + tile_index * 36
 w.addu(8,8,9);w.lui(9,0x801b);w.add(9,9,0x691e);w.addu(9,9,8);w.lhu(21,0,9)
 w.band(8,17,19);w.branch('draw',8,0,True);w.bor(18,18,19)
 w.jal(addr['upload']);w.move(4,16)
 w.mark('draw');w.move(4,16);w.jal(addr['sprite']);w.move(5,21)
 w.mark('step');w.add(16,16,8);w.add(20,20,-1);w.branch('loop',20,0,True);w.sll(19,19,1)
 w.lw(8,36,29);w.nop();w.sw(18,0,8)
 for i,r in enumerate([31,16,17,18,19,20,21]):w.lw(r,40+4*i,29)
 w.add(29,29,72);w.jr(31);w.nop()
 install('main',w.finish())
 # Scan two disjoint descriptor tables with independent caches. Only marker
 # hits call upload/draw; other rows do nothing. Preserve original tile
 # renderer's entry stack instructions and caller return address.
 z=ASM(addr['wrapper']);z.add(29,29,-24);z.sw(31,20,29)
 for tab,num,cache in [(addr['desc'],len(entries),history),(addr['extra'],len(extra_entries),history2)]:
  z.li(4,tab);z.add(5,0,num);z.li(6,cache);z.jal(addr['main']);z.nop()
 z.lw(31,20,29);z.add(29,29,24);z.add(29,29,-48);z.j(0x8001c208);z.sw(21,36,29)
 install('wrapper',z.finish())
 h=ASM(addr['markerwrapper']);h.mark('mem');h.li(6,marker6);h.j(0x8001c3c4);h.nop()
 h.mark('sound');h.li(6,marker4);h.j(0x8001c3c4);h.nop()
 install('markerwrapper',h.finish())
 for call,which in [(0x561bc,'mem'),(0x55eac,'sound'),(0x55ec4,'sound'),(0x58154,'sound'),(0x5816c,'sound'),(0x58190,'sound'),(0x581a8,'sound')]:
  off=call-0xf800;assert struct.unpack_from('<I',x,off)[0]==0x0c0070f1
  put(off,struct.pack('<I',0x0c000000|((h.labels[which]>>2)&0x3ffffff)),'r21 title submenu marker '+which)
 # patch original renderer entry, preserving displaced two instructions; and
 # chain field hook to r18 native subtitle routine (unchanged).
 origwords=struct.unpack_from('<2I',x,0x1c3c4-0xf800)
 assert origwords==(0x3c02801c,0x8c4273cc),origwords
 put(0x1c3c4-0xf800,struct.pack('<2I',0x08000000|((addr['filter']>>2)&0x3ffffff),0),'r20 small label entry hook')
 at=0x1c200-0xf800
 assert struct.unpack_from('<2I',x,at)==(0x27bdffd0,0xafb50024)
 put(at,struct.pack('<2I',0x08000000|((addr['wrapper']>>2)&0x3ffffff),0),'r20 tile renderer hook')
 # r18 VSync hook remains untouched. Title and field scene render through the
 # common 0x8001c200 grid draw task even when 0x16278 is not active.
 assert struct.unpack_from('<I',x,0x16278-0xf800)[0]==0x0c01f1fc
 sect=b.put_file(img,*files[EXE],x);assert b.extract_file(img,*files[EXE])==x
 d=P(dirname);d.mkdir(exist_ok=False);(d/(stem+'.bin')).write_bytes(img)
 (d/(stem+'.cue')).write_bytes((r19/'satomi-cn-r19.cue').read_bytes().replace(b'satomi-cn-r19',stem.encode()))
 info.update(bin=b.sha256_bytes(img),base=json.loads((r19/'build.json').read_text())['bin'],sectors=sect,r20={'marker':MARKER,'addresses':{n:hex(a)for n,a in addr.items()},'blocks':{n:len(bytes.fromhex(r['after']))for n in ceiling for r in edits if r['kind']=='r20 '+n},'carriers':carriers,'entries':entries,'extra_entries':extra_entries})
 (d/'build.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8');b.write_csv(d/'edits.csv',edits,list(edits[0]))
 print(info['bin'],info['r20'])
if __name__=='__main__':build(sys.argv[1])
