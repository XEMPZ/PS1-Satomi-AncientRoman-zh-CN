"""MIPS I, PS-X EXE file offsets → cached KSEG0. Preserve delay slots."""
from lines import izumi,saya
from inspect13 import struct,EXE,loc
import itertools
VA=0x8000f800
def apply(x,put,encode,end,pool):
 # Store each 4-aligned linked row wholly inside unused large font carriers.
 for _,s in izumi+saya:encode(s)
 available={loc(x,n):n for n in pool}
 def chain(rows):
  ptr=0
  for t,s in reversed(rows):
   assert 0<len(s)<=18
   record=struct.pack('<IHBB',ptr,40+round(t*30),len(s),128-6*len(s))+encode(s)
   for a in sorted(available,reverse=True):
    pad=(-a)%4
    cells=list(range(a,a+len(record)+pad,22))
    if all(v in available for v in cells):break
   else:raise ValueError('carriers exhausted')
   slots=[available.pop(v) for v in cells]
   put(EXE,a+pad,record,'caption',','.join(map(hex,slots)),s)
   ptr=a+pad+VA
  return ptr
 p1,p2=chain(izumi),chain(saya)
 # two private words: start timestamp and last rendered record; -1 means off.
 base=VA+end
 code=[0xffffffff,0];labels={};fix=[]
 def pc():return base+len(code)*4
 def mark(l):labels[l]=pc()
 def emit(*vals):code.extend(vals)
 def imm(op,d,s,n):return op<<26|s<<21|d<<16|n&65535
 def li(d,n):emit(imm(15,d,0,n>>16),imm(13,d,d,n))
 def add(d,s,n):emit(imm(9,d,s,n))
 def lw(d,n,s):emit(imm(35,d,s,n))
 def sw(d,n,s):emit(imm(43,d,s,n))
 def branch(l,s,t=0,ne=False):fix.append((len(code),l));emit(imm(5 if ne else 4,t,s,0))
 def j(a):return 0x08000000|((a>>2)&0x3ffffff)
 def jal(a):return j(a)|0x04000000
 def hook(at,target,orig):
  a=at-0xf800
  assert struct.unpack_from('<I',x,a)[0]==jal(orig)
  put(EXE,a,struct.pack('<I',jal(target)),'native hook',hex(at),hex(target))
 hook(0x1713c,pc(),0x1f2c4)
 # Scene fade entry is common to many maps. Only enable on BG00, entrance 0.
 li(8,base)
 emit(0x3c098009);lw(10,0x2608,9);add(11,0,-1)
 branch('init',10,0,True);emit(0x3c0c801c)
 lw(11,0x737c,12);emit(0)
 mark('init');sw(11,0,8);emit(j(0x1f2c4));sw(0,4,8)
 hook(0x16278,pc(),0x6b36c)
 # After DrawSync(0). VSync(2) is tail-called with its original RA.
 li(8,base);lw(9,0,8);add(10,0,-1)
 branch('done',9,10);emit(0x3c0b801c)
 lw(12,0x737c,11);emit(0x3c0d8009,0x01896023) # subu t4,t4,t1
 lw(14,0x2608,13);emit(imm(11,15,12,40+round(89.3*30)))
 branch('stop',14,0,True);emit(imm(36,13,13,0x260c))
 branch('stop',15);emit(0)
 li(9,p1);branch('find',13);emit(0);li(9,p2)
 mark('find')
 add(14,0,0)
 mark('loop')
 emit(imm(37,10,9,4));lw(11,0,9)
 emit(0x018a782b) # sltu t7,t4,t2
 branch('found',15,0,True);emit(0)
 add(14,9,0);branch('loop',11,0,True);add(9,11,0)
 mark('found');branch('done',14);lw(10,4,8)
 add(29,29,-64)
 for i,v in enumerate([31,16,17,18]):sw(v,44+i*4,29)
 add(16,14,0)
 branch('sprite',14,10);sw(14,4,8)
 # Use native large-text glyph lookup + rasterizer. VRAM (964,464), pitch 12px.
 emit(imm(36,18,16,6));add(17,0,16);add(16,16,8)
 mark('upload')
 emit(jal(0x1ea50));add(4,16,0)
 add(4,2,0);add(5,17,0);emit(jal(0x1d574));add(6,0,208)
 add(17,17,12);add(18,18,-1)
 branch('upload',18,0,True);add(16,16,2)
 li(8,base);lw(16,4,8);emit(0)
 mark('sprite')
 # GsSPRITE local structure; SortSprite copies it to the current packet arena.
 sw(0,16,29)
 emit(imm(36,9,16,7));add(10,0,208)
 emit(imm(41,9,29,20),imm(41,10,29,22))
 add(11,0,128);emit(0x01695823,0x000b5840,imm(41,11,29,24))
 add(10,0,12);emit(imm(41,10,29,26))
 li(9,0xd010001f);sw(9,28,29)
 li(9,0x00f003c0);sw(9,32,29)
 li(9,0x00808080);sw(9,36,29)
 emit(0x3c05801b);lw(5,0x5d9c,5);add(4,29,16)
 emit(jal(0x65d4c));add(6,0,10)
 for i,v in enumerate([31,16,17,18]):lw(v,44+i*4,29)
 add(29,29,64)
 mark('done');emit(j(0x6b36c));add(4,0,2)
 mark('stop');add(9,0,-1);sw(9,0,8);emit(j(0x6b36c));add(4,0,2)
 for i,l in fix:code[i]|=((labels[l]-base)//4-i-1)&65535
 print('native',hex(base),hex(pc()),'size',len(code)*4, {l:hex(a) for l,a in labels.items()})
 assert end%4==0 and pc()<=VA+0x6d350
 put(EXE,end,struct.pack('<%dI'%len(code),*code),'native renderer')
