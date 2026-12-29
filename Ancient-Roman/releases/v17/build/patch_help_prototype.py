"""Experimental isolated help-only native large-glyph renderer.
No original / accepted candidate writes. Whitelist static pointer, count 22, and reuse
existing 40-byte polygon buffer, original large glyph table and CLUT. On all other
final-help calls restore the small 8x12 geometry before original routine.
"""
from patch_magic_def import *
import capstone
REG={'zero':0,'v0':2,'a0':4,'a1':5,'a2':6,'a3':7,'t0':8,'t1':9,'t2':10,'t3':11,'t4':12,'t5':13,'t6':14,'t7':15,'t8':24,'sp':29,'ra':31}
def r(reg):return REG[reg]
def I(op,rs,rt,imm):return op<<26|r(rs)<<21|r(rt)<<16|(imm&0xffff)
def R(f,rs,rt,rd):return r(rs)<<21|r(rt)<<16|r(rd)<<11|f
def jump(op,va):return op<<26|((va>>2)&0x03ffffff)
class Asm:
 def __init__(self,base):self.base=base;self.code=[];self.labels={};self.pending=[]
 def i(self,op,rs,rt,imm):self.code.append(I(op,rs,rt,imm))
 def li(self,rt,v):self.i(9,'zero',rt,v)
 def lhu(self,rt,off,rs):self.i(0x25,rs,rt,off)
 def lh(self,rt,off,rs):self.i(0x21,rs,rt,off)
 def lw(self,rt,off,rs):self.i(0x23,rs,rt,off)
 def sh(self,rt,off,rs):self.i(0x29,rs,rt,off)
 def sw(self,rt,off,rs):self.i(0x2b,rs,rt,off)
 def addi(self,rt,rs,v):self.i(9,rs,rt,v)
 def addu(self,rd,rs,rt):self.code.append(R(0x21,rs,rt,rd))
 def mv(self,rd,rs):self.addu(rd,rs,'zero')
 def label(self,n):self.labels[n]=len(self.code)
 def branch(self,op,rs,rt,label):
  self.pending.append((len(self.code),label));self.i(op,rs,rt,0)
 def beq(self,rs,rt,label):self.branch(4,rs,rt,label)
 def bne(self,rs,rt,label):self.branch(5,rs,rt,label)
 def j(self,target):self.code.append(jump(2,target))
 def jal(self,target):self.code.append(jump(3,target))
 def jr(self,rs):self.code.append(R(8,rs,'zero','zero'))
 def nop(self):self.code.append(0)
 def pack(self):
  for i,n in self.pending:
   delta=self.labels[n]-i-1;assert -32768<=delta<=32767
   self.code[i]|=delta&0xffff
  return struct.pack('<%dI'%len(self.code),*self.code)
# Same final-help box across the static selection prompts. No amounts or changing format strings.
WHITELIST={0x419c:'要查看谁的参数？',0x4228:'请选择使用者。',0x4250:'要使用哪种魔法？',0x426c:'没有可用的魔法。',0x4294:'要对谁使用？',0x42b8:'要使用哪个？',0x42d0:'没有可用的道具。',0x42f0:'要对谁使用？',0x456c:'谁参加战斗？',0x458c:'要更改谁的装备？',0x45b0:'要更改哪件装备？',0x45e0:'请选择装备。'}
def makecode(d,cave,table,entries):
 delta=(d-1)*328
 a=Asm(cave)
 # Count must equal common help box descriptor count22.
 a.lhu('t2',4,'a2');a.li('t3',22);a.bne('t2','t3','orig');a.li('t0',8)
 a.li('t1',12);a.i(0xf,'zero','t3',(table>>16)&0xffff);a.i(0xd,'t3','t3',table&0xffff);a.li('t4',entries)
 a.label('check')
 a.lw('t5',0,'t3');a.lw('t6',4,'t3');a.beq('a3','t5','large');a.addi('t3','t3',8)
 a.addi('t4','t4',-1);a.bne('t4','zero','check');a.nop()
 a.beq('zero','zero','geom');a.nop()
 a.label('large');a.mv('t2','t6');a.li('t0',13);a.li('t1',13)
 a.label('geom')
 a.lh('t3',8,'a1');a.lh('t4',10,'a1');a.mv('t5','a1');a.addu('t7','t4','t1');a.mv('t6','t2')
 a.label('geomloop');a.addu('t8','t3','t0')
 for rr,off in [('t3',8),('t4',10),('t8',16),('t4',18),('t3',24),('t7',26),('t8',32),('t7',34)]:a.sh(rr,off,'t5')
 a.addi('t5','t5',40);a.addi('t6','t6',-1);a.bne('t6','zero','geomloop');a.mv('t3','t8')
 # Small fallback geometry was restored for all 22 slots.
 a.li('t3',8);a.beq('t0','t3','orig');a.nop()
 a.addi('sp','sp',-32);a.sw('ra',28,'sp');a.sw('a0',16,'sp');a.sw('a1',20,'sp');a.sw('t2',24,'sp')
 a.mv('a0','a1');a.mv('a1','a3');a.lhu('a2',6,'a2')
 a.jal(0x8003e0d8-delta);a.nop()
 a.lw('a0',16,'sp');a.lw('a1',20,'sp');a.lw('a2',24,'sp')
 a.jal(0x8003dda8-delta);a.nop()
 a.lw('ra',28,'sp');a.addi('sp','sp',32);a.jr('ra');a.nop()
 a.label('orig');a.j(0x800403b4-delta);a.nop()
 b=a.pack();assert len(b)<=256,len(b)
 return b
def build(d,base,out,refs):
 delta=(d-1)*328;mt=0x83970-delta;dt=0x866b4-delta
 src=base/f'Roman-CN-D{d}.bin';dst=out/src.name
 fore=sha(src)
 assert not dst.exists()
 with src.open('rb') as f:
  idx,get=iso(f);exe=next(k for k in idx if k.startswith('SLPS_'));old=bytearray(get(*idx[exe]));new=bytearray(old)
  glyphs=readjson(refs/f'D{d}'/'v13_status_labels_candidate6'/'glyphs.json')
  cave=mt+2*(0x8500-0x8140)
  table=mt+2*(0x85fe-0x8140)
  assert cave%4==table%4==0
  assert old[cave:cave+256]==b'\xff'*256
  assert old[table:table+132]==b'\xff'*132
  assert all(not(0x8500<=int(v['code'],16)<=0x857f or 0x85fe<=int(v['code'],16)<=0x863f) for v in glyphs.values())
  entries=[]
  for off,s in WHITELIST.items():
   raw=b''.join(bytes.fromhex(glyphs[c]['code']) for c in s)
   assert len(s)<=13 and old[off:off+len(raw)+1]==raw+b'\0',(d,off,s,old[off:off+len(raw)+1].hex())
   for c in s:
    code=int(glyphs[c]['code'],16)
    token=struct.unpack_from('<H',old,dt+2*(code-0x8140))[0]
    assert token==int(glyphs[c]['dialog']['token'],16) and token!=0xffff
   entries.append((EXEBASE+off,len(s)))
  new[table:table+8*len(entries)]=b''.join(struct.pack('<II',*x) for x in entries)
  code=makecode(d,EXEBASE+cave,EXEBASE+table,len(entries))
  new[cave:cave+len(code)]=code
  hook=0x80056694-delta-EXEBASE
  assert struct.unpack_from('<I',old,hook)[0]==jump(3,0x800403b4-delta)
  assert struct.unpack_from('<I',old,hook+4)[0]==0x02c03821
  struct.pack_into('<I',new,hook,jump(3,EXEBASE+cave))
  diff=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
  assert all(hook<=i<hook+4 or cave<=i<cave+len(code) or table<=i<table+8*len(entries) for i in diff)
  patches={}
  for i in sorted(set(j//2048 for j in diff)):
   lba=idx[exe][0]+i;f.seek(lba*2352);raw=f.read(2352)
   assert bytes(fix(bytearray(raw)))==raw
   a=bytearray(raw);a[24:2072]=new[i*2048:(i+1)*2048];patches[lba]=fix(a)
 with src.open('rb') as f,dst.open('xb') as h:
  for lba,b in sorted(patches.items()):
   left=lba*2352-f.tell()
   while left:
    s=f.read(min(left,4<<20));assert s;h.write(s);left-=len(s)
   f.seek(2352,1);h.write(b)
  shutil.copyfileobj(f,h,4<<20)
 with dst.open('rb') as f:
  i2,get=iso(f);assert i2==idx and get(*idx[exe])==new
 shutil.copyfile(src.with_suffix('.cue'),dst.with_suffix('.cue'))
 dis=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32)
 (out/f'D{d}-code.txt').write_text('\n'.join(f'{i.address:08x} {i.mnemonic:<8} {i.op_str}' for i in dis.disasm(code,EXEBASE+cave)),encoding='ascii')
 info=dict(disc=d,source=fore,output=sha(dst),hook=f'{EXEBASE+hook:08x}',cave=f'{EXEBASE+cave:08x}',code_bytes=len(code),whitelist_table=f'{EXEBASE+table:08x}',whitelist=WHITELIST,lbas=sorted(patches),changed_exe_bytes=len(diff))
 print(info,flush=True);writejson(out/f'D{d}-prototype.json',info)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('base',type=P);a.add_argument('out',type=P);a.add_argument('references',type=P);a.add_argument('--disc',type=int,choices=(1,2))
 o=a.parse_args();assert o.base.resolve()!=o.out.resolve();o.out.mkdir(parents=True,exist_ok=True)
 for d in [o.disc] if o.disc else (1,2):build(d,o.base,o.out,o.references)
 shutil.copyfile(o.base/'Roman-CN.m3u',o.out/'Roman-CN.m3u')
