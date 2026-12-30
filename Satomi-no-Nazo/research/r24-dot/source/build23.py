"""Build from unchanged r22-dot. Run with python -B -X utf8 build23.py FRESH_NAME."""
from carriers import *
from r21_dot_b import ASM,VA
import re
name=sys.argv[1]
assert __debug__ and re.fullmatch('[a-z][a-zA-Z0-9-]+',name) and not P(name).exists()
raw=next(d.glob('*.bin')).read_bytes()
assert b.sha256_bytes(raw)==info['bin']=='6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6'
x=bytearray(x);edits=[];occupied=set();allocs={};calls={};slots={}
base=0x8007f000
free=[[r[0]+VA,r[-1]+22+VA] for r in runs]
def put(ptr,s,tag):
 off=ptr-VA;old=x[off:off+len(s)]
 assert old!=s and len(old)==len(s),(tag,old.hex())
 for i in range(off,off+len(s)):assert i not in occupied;occupied.add(i)
 x[off:off+len(s)]=s
 edits.append(dict(file=EXE,offset=hex(off),kind=tag,jp='',cn='',before=old.hex(),after=s.hex()))
def alloc(tag,n,align=4):
 choices=[]
 for i,(st,en) in enumerate(free):
  a=(st+align-1)&-align
  if a+n<=en:choices.append((en-st,a-st,i,a))
 assert choices,(tag,n,sorted((q-p for p,q in free),reverse=True)[:12])
 _,_,i,p=min(choices);s,e=free.pop(i)
 if p>s:free.append([s,p])
 if p+n<e:free.append([p+n,e])
 assert 0<p-base<65536 and tag not in allocs
 allocs[tag]=dict(va=hex(p),length=n,carriers=[hex(avail[v])for v in sorted(avail) if v+VA<p+n and v+VA+22>p])
 return p
def data(tag,s):
 a=alloc(tag,len(s),2);put(a,s,tag);return a
def word(addr):return struct.unpack_from('<I',x,addr-VA)[0]
def replace(addr,v,w,tag):
 assert word(addr)==v,(hex(addr),hex(word(addr)),hex(v))
 put(addr,struct.pack('<I',w),tag)
def j(addr):return 0x08000000|((addr>>2)&0x3ffffff)
def sub(addr):return j(addr)|0x04000000
def old22(k):return VA+info['r22']['allocations'][k]['offset']
def chunk(tag,n):
 a=ASM(alloc(tag,n*4));a.tag=tag;return a
def end(a):
 s=a.finish()
 assert len(s)<=allocs[a.tag]['length'],(a.tag,len(s)//4)
 put(a.base,s,a.tag);return a.base
def sb(a,r,off,s):a.emit(a.im(40,r,s,off))
def B(a,r):a.lui(r,0x8008);a.add(r,r,-4096)
fall=0x8001c3c4
# Decode private FE01..FE3F only in the small-text extension. High bits
# survive grid saves, while the game's 8-bit UV uses the empty tile 38.
a=chunk('marker',11);a.ori(2,0,0xfe00);a.r(2,3,2,0x23);a.sltiu(4,2,64)
a.branch('normal',4);a.sll(5,2,10);a.j(0x8001c564);a.add(5,5,6)
a.mark('normal');a.j(0x8007bec4);a.nop()
replace(0x8001c554,j(0x8007bec4),j(end(a)),'FE dispatch')
# Compact linked records. Renderer checks first grid cell at draw time;
# a covered row loses its cache and gets re-uploaded on restoration.
# s0 descriptor s1 char s2 remaining s3 screenX s4 y s5 CLUT s6 texX s7 valid
entry=chunk('entry',15);scan=chunk('scan',16);select=chunk('select',16)
loop=chunk('loop',16);draw=chunk('draw',20);sprite=chunk('sprite',16)
advance=chunk('advance',16);restore=chunk('restore',14)
a=entry;a.add(29,29,-88)
for i,r in enumerate([31,*range(16,24)]):a.sw(r,44+4*i,29)
# final pointer linked after slot allocation
a.li(16,0);a.j(scan.base);a.nop()
a=scan;a.lhu(8,2,16);a.lhu(9,8,16);a.sll(10,8,1);a.lui(11,0x801b);a.addu(11,11,10);a.lhu(10,0x60d0,11);a.lbu(23,7,16)
a.branch('next',9,10,True);sb(a,0,7,16)
a.sll(9,8,5);a.sll(8,8,2);a.addu(8,8,9);a.lui(9,0x801b);a.addu(9,9,8);a.j(select.base);a.lhu(21,0x691e,9)
a=select;a.lbu(19,4,16);a.lbu(20,5,16);a.lbu(18,6,16);a.nop();a.andi(22,18,96);a.branch('ordinary',22);a.move(22,19);a.andi(22,18,32);a.add(22,22,128);a.mark('ordinary');a.andi(18,18,15)
a.add(17,16,12);a.j(loop.base);a.nop()
a=loop;a.lhu(8,0,17);a.ori(9,0,0x4081);a.branch('skip',8,9);a.nop()
a.branch('draw',23,0,True);a.nop();a.jal(0x8001ea50);a.move(4,17);a.move(4,2);a.move(5,22);a.jal(0x8001d574);a.move(6,20);a.j(draw.base);a.nop()
a=draw;a.sw(0,16,29);a.sh(19,20,29);a.add(8,20,-240);a.branch('regular',8,0,True);a.sh(20,22,29);a.add(8,0,206);a.sh(8,22,29);a.mark('regular');a.add(8,0,12);a.sh(8,24,29);a.sh(8,26,29)
a.sll(8,22,16);a.sll(9,20,24);a.bor(8,8,9);a.ori(8,8,31);a.sw(8,28,29)
a.sll(8,21,16);a.ori(8,8,960);a.sw(8,32,29);a.j(sprite.base);a.nop()
a=sprite;a.li(8,0x00808080);a.sw(8,36,29);a.lui(5,0x801b);a.lw(5,0x5d9c,5);a.add(4,29,16);a.jal(0x80065d4c);a.add(6,0,10);a.j(advance.base);a.nop()
a=advance;a.add(17,17,2);a.add(18,18,-1);a.add(19,19,12);a.branch('repeat',18,0,True);a.add(22,22,12)
a.add(8,0,1);sb(a,8,7,16);a.mark('next');a.lhu(16,0,16);B(a,9);a.branch('scan',16,0,True);a.addu(16,16,9);a.j(restore.base);a.nop()
a=restore
for i,r in enumerate([31,*range(16,24)]):a.lw(r,44+4*i,29)
a.add(29,29,88);a.j(old22('wraplist_0'));a.nop()
scan.labels['next']=advance.labels['next'];advance.labels.update(scan=scan.base,repeat=loop.base);loop.labels.update(skip=advance.base,draw=draw.base)
for a in (scan,select,loop,draw,sprite,advance,restore):end(a)
# Slot dispatch: t0 first offset, t1 list limit. Only exact coordinates.
dispatch=chunk('dispatch',16);check=chunk('check',16);copy=chunk('copy',16);finish=chunk('finish',16)
a=dispatch;B(a,15);a.sll(10,4,5);a.r(10,10,4,0x23);a.addu(10,10,5)
a.mark('search');a.addu(8,8,15);a.lhu(11,2,8);a.add(9,9,-1);a.branch('found',11,10);a.nop()
a.lhu(8,0,8);a.branch('search',9,0,True);a.nop();a.j(fall);a.nop()
a=check;a.lbu(10,6,8);a.move(11,6);a.andi(12,10,128);a.branch('ready',12,0,True);a.andi(10,10,15)
a.move(12,0);a.ori(14,0,0x4081);a.j(copy.base);a.add(24,8,12)
# one pass; if input too long, original small text overwrites marker
a=copy;a.mark('cycle');a.lbu(13,0,11);a.lbu(25,1,11);a.branch('blank',13);a.sll(25,25,8)
a.bor(13,13,25);a.branch('got',0);a.add(11,11,2);a.mark('blank');a.move(13,14)
a.mark('got');a.branch('extra',10);a.lhu(25,0,24);a.add(10,10,-1);a.branch('same',25,13);a.sh(13,0,24);sb(a,0,7,8)
a.mark('same');a.j(copy.base);a.add(24,24,2)
a=finish;a.branch('over',13,14,True);a.lbu(13,0,11);a.add(12,12,1);a.sltiu(25,12,20);a.branch('over',25);a.nop()
a.branch('cycle',13,0,True);a.nop();a.mark('ready');a.lhu(6,10,8);a.nop();a.j(fall);a.addu(6,6,15)
a.mark('over');a.j(fall);a.nop()
dispatch.labels['found']=check.base;check.labels['ready']=finish.labels['ready'];copy.labels['extra']=finish.base;finish.labels['cycle']=copy.base
for a in (dispatch,check,copy,finish):end(a)
print('code',sum(q-p for p,q in free))

head=0;marks={};patches={}
def enc(s):
 out=b''
 for c in s:
  if c not in info['codes'] and c not in '　１２ＨＭ／':
   off=next(a for a in sorted(avail,reverse=True) if any(p<=a+VA and a+VA+22<=q for p,q in free))
   p,q=next((p,q) for p,q in free if p<=off+VA and off+VA+22<=q)
   free.remove([p,q]);free.extend([[p,VA+off],[VA+off+22,q]])
   info['codes'][c]=avail[off];put(VA+off,mt.font12(c),'12px '+c)
  out+=info['codes'][c].to_bytes(2,'big') if c in info['codes'] else c.encode('cp932')
 return out
def row(tag,gx,gy,c,w=None,px=None,dy=-2,alt=False,layer=1):
 global head
 static=isinstance(c,(str,bytes))
 buf=enc(c) if isinstance(c,str) else c if static else b'\x81\x40'*c
 cap=len(buf)//2
 if w==None:w=cap
 if (layer,w) not in marks:
  marks[layer,w]=data('blank%d.%d'%(layer,w),bytes([254,layer])+b'\x81\x40'*(w-1)+bytes(2))
 m=marks[layer,w];px=gx*8 if px==None else px
 assert px%4==0 and px+12*cap<=252 and cap<=15,(tag,px,cap)
 rawslot=struct.pack('<HHBBBBHH',head,31*gx+gy,px,gy*8+dy,cap+128*static+(32 if alt==2 else 64 if alt else 0),0,1024*layer+38,m-base)+buf
 ptr=data(tag,rawslot);head=ptr-base
 slots[tag]=dict(x=gx,y=gy,px=px,py=206 if gy*8+dy==240 else gy*8+dy,uv_y=gy*8+dy,cap=cap,static=static,clear=w,layer=layer,uv_x=160 if alt==2 else 128 if alt else px)
 return head
def hook(ra,addr,tag,old=fall):
 replace(0x80000000+ra-8,sub(old),sub(addr),'call '+tag)
 calls[hex(ra)]=tag
def group(tag,ras,rows,guard=None,other=fall,old=fall):
 for i,r in enumerate(rows):row(tag+str(i),*r)
 a=chunk('route_'+tag,3+(6 if guard else 0))
 if guard:
  a.li(11,guard);a.branch('accept',6,11);a.nop();a.j(other);a.nop();a.mark('accept')
 a.ori(8,0,head);a.j(dispatch.base);a.add(9,0,len(rows))
 addr=end(a)
 for ra in ras:hook(ra,addr,tag,old)
 return addr
def single(tag,ra,*r):return group(tag,[ra],[r])
# Memory card. Keep original 8px save record and cursor rows. Shift the
# heading up within the original inset. Increase message box height by 1 tile.
replace(0x8005681c,0x34070010,0x34070011,'continue message height')
replace(0x80052168,0x24e7000c,0x24e7000d,'write card picker height')
for label,ra,gx,gy,text,delta,layer in [
 ('pickLoad',0x5659c,4,5,'请选择存档',-4,12),
 ('noData',0x5685c,4,14,'没有存档！',-2,13),
 ('newGame',0x56874,4,15,'请开始新游戏！',6,14),
 ('loading',0x56898,4,14,'正在读取存档！',-2,15),
 ('waitLoad',0x568b0,4,15,'请稍候！',6,16),
 ('saveDevice',0x52198,8,10,'选择存档用的记忆卡',-4,17),
 ('writeLeft',0x521bc,8,11,'卡槽　１（左侧）',2,18),
 ('writeSlot',0x52710,8,10,'请选择存档',-4,19),
 ('saveBusy',0x52a84,8,10,'正在存档！',-2,20),
 ('waitSave',0x52a9c,8,12,'请稍候！',-2,21)]:
 single(label,ra,gx,gy,text,len(text),None,delta,False,layer)
group('writeRight',[0x521e8],[(8,y,'卡槽　２（右侧）',9,None,2,False,22)for y in (11,13)])
group('saveDone',[0x52d4c],[(8,10,'存档完成！',5,None,-2,False,23)],0x80013b60)
# Long rows first to reserve contiguous glyph runs
single('leftcard',0x561e8,4,7,'卡槽　１（左侧）',9)
group('rightcard',[0x56218],[(4,y,'卡槽　２（右侧）',9,None,-2,False,2) for y in (7,9)])
group('shop_info',[0x5be00,0x5c1b4],[(2,16,8,9)])
# special note "没有法术" is encoded for the 8px atlas only
note=group('detail',[],[(15,25,7,9)])
helpaddr=group('no_spell',[],[(15,25,'没有法术',9,None,-2,False,2)],0x800138e4,note)
single('poor',0x5c024,18,16,'金币不足！',9)
# Inline name entry commands: leave kana grid, input logic and cursor unchanged.
for mode,offset in enumerate([0,0x190]):
 for i,y in enumerate((14,16,18,20)):
  if i==2:continue # x208 is the selection arrow, 3*12 would clip it
  addr=0x80013f20-40*i-offset
  s=x[addr-VA:addr-VA+6].rstrip(b'\0')
  if s.endswith(b'\x81\x40'):s=s[:-2]
  assert len(s)==(6 if i==2 else 4)
  layer=3+mode;tag='kana%d.%d'%(mode,i)
  row(tag,27,y,bytes(s),3,208 if i==2 else 216,-2,False,layer)
  put(addr,bytes([254,layer])+b'\x81\x40'*2,tag+' suffix')
single('namehead',0x57160,2,12,'姓名？')
single('namejob',0x57110,2,21,4,5)
single('age',0x57128,2,23,'岁')
single('years',0x57148,5,23,2,2,40)
for y,ra,f,label in [(17,0x57068,0x570b8,'Ｈ'),(19,0x570a0,0x570d0,'Ｍ')]:
 group('points'+str(y),[ra],[(7-i,y,i,i,64-12*i)for i in range(1,4)])
 single('stat'+str(y),f,2,y,label,1,16,-2,True)
# Top panel has 48 px of inner height. Keep original independent H/M and bars.
group('topname',[0x2551c],[(xx,3,3,4,None,-4)for xx in (3,10,17,24)])
# Status effects use synthetic tile aliases and are intentionally left alone
job=group('topjob',[],[(xx,7,3,5,None,-1)for xx in (3,10,17,24)])
a=chunk('job_guard',10);a.li(8,0x8008ca56);a.r(8,6,8,0x23);a.sltiu(8,8,0xd04);a.branch('small',8);a.nop();a.j(job);a.nop();a.mark('small');a.j(fall);a.nop()
hook(0x25f4c,end(a),'topjob')
single('who',0x4eefc,8,10,'谁的？',4)
group('actor',[0x4ef54,0x4f0d8,0x4f338],[(8,y,3,5)for y in range(12,20,2)])
single('give',0x48d4c,17,10,'给谁？',4)
group('target',[0x48da4],[(17,y,3,5)for y in range(12,20,2)])
group('everyone',[0x48df8],[(17,y,'全员',2,None,-2,False,2)for y in range(14,22,2)])
group('inventory',[0x4920c,0x488d0,0x4894c,0x48a40,0x4acb8],[(8,y,4,7,None,-2,False,5)for y in range(12,28,2)])
# category labels go through the r21 filter; use independent value descriptors
for y,ra,empty in [(10,0x4f5f4,0x4f624),(12,0x4f670,0x4f7dc),(14,0x4f834,0x4f864),(16,0x4f8b0,0x4f8e0),(18,0x4f92c,0x4f95c),(20,0x4f9a8,0x4f9d8)]:
 if y!=12:single('equipped'+str(y),ra,19,y,4,7)
 else:
  skill=group('equipped12',[],[(19,12,4,7)])
  a=chunk('skillGuard',10);a.li(8,0x80092bc4);a.r(8,6,8,0x23);a.sltiu(8,8,37*24);a.branch('small',8);a.nop();a.j(skill);a.nop();a.mark('small');a.j(fall);a.nop()
  hook(ra,end(a),'equipped12')
 if y==12:
  missing=group('spellmissing',[],[(19,y,'未装备',7,None,-2,False,6)])
  group('spellnone',[empty],[(19,y,'没有法术',7,None,-2,False,2)],0x800138b4,missing)
 else:single('empty'+str(y),empty,19,y,'未装备',7,None,-2,False,2)
group('candidate',[0x51aa0],[(20,y,4,7)for y in range(12,24,2)])
# Bottom battle warning chain preserves the original r22 sign and idle handling.
old=old22('battle_val_choose')
red=group('noaction',[],[(23,26,'无法用',7)],0x80010d80,old)
group('nomp',[0x26648],[(23,26,'ＭＰ不足',7,None,-2,False,2)],0x80010d60,red,old)
# Shop
for i,(label,ras) in enumerate([('买入',[0x5b254,0x5b470]),('卖出',[0x5b280,0x5b49c]),('武器',[0x5b6e4,0x5b80c]),('防具',[0x5b6fc,0x5b824]),('道具',[0x5b714,0x5b83c])]):
 group('choice'+str(i),ras,[(2,6+2*(i if i<2 else i-2),label,2,None,-2,False,1+i//2)])
for label,ra,ys in [('买入',0x5c0b8,[9,16]),('取消',0x5c0d0,[11,18])]:
 group(label,[ra],[(18,y,label,2,None,-2,False,3)for y in ys])
group('priceunit',[0x5c75c],[(14,y,'枚',1,112,0,True)for y in range(9,24,2)])
for label,gx,y,ra,ras,rb in [('shop',7,6,0x5b2b4,[0x5b2ec,0x5c5ac],0x5b304),('menu',21,27,0x48070,[0x480a8],0x480c0)]:
 single(label+'gold',ra,gx,y,'金',1,gx*8-4,0 if gx==21 else -2,True)
 single(label+'unit',rb,gx+7,y,'枚',1,gx*8+60,0 if gx==21 else -2,2)
 group(label+'amount',ras,[(gx+7-i,y,i,i,gx*8+60-12*i,0 if gx==21 else -2)for i in range(1,5)])

# 8 slots per inventory page. The description popup uses a right border at
# x29; 7 native glyphs from x144 finish at x228. Keep the left arrow.
replace(0x800489d0,0x24c60012,0x2406001d,'item popup width')
desc=group('effect',[],[(18,y,7,9,None,-2,False,7)for y in range(12,28,2)])
# Original key item 201 has synthetic small-only codes. Translate its pointer
# only on the affected renderer entry.
pickup=data('pickupText',enc('拾取物')+bytes(2))
def redirect(tag,ra,original,repl,dst):
 a=chunk(tag,8);a.li(8,original);a.branch('go',8,6,True);a.nop();a.li(6,repl);a.mark('go');a.j(dst);a.nop()
 hook(ra,end(a),tag)
redirect('pickupHelp',0x4fcf8,0x80012378,pickup,helpaddr)
redirect('pickupEffect',0x48a84,0x80012378,pickup,desc)
# Equipment help is sometimes small-only (8 chars, deliberate fallback).
# The unload row uses two independently covered pairs.
row('unloadA',15,22,'卸下',2,120,-2,False,8)
row('unloadC',19,22,'装备',2,148,-2,False,8)
put(0x80013850,bytes.fromhex('fe08814081408140fe08'),'unload pair visibility')
# Reserve texture Y=240 for the player; weapon uploads reach x91.
# Battle player to action gap is 48px, so restrict names to four and
# render with our own marker, keeping the action at x136.
group('battleActor',[0x26978],[(11,26,4,6,88,32,False,10)],old=old22('w_battle_player_0x26978'))
# Page counters: restore left padding, move the left arrow 2 tiles to the left.
# Keep both original numeric converters. Replace final call only if each
# page number is one digit. Feed a single joined field at x11 / x23.
scratch=data('counterScratch',bytes.fromhex('824f815e824f0000'))
for n,addr,last,gx in [('bag',0x490a0,0x49110,11),('equip',0x51878,0x518e8,23)]:
 replace(0x80000000+addr,0x34040000+gx-1,0x34040000+gx-3,n+' left arrow')
 route=group('page'+n,[],[(gx,10,3,3,gx*8-12,-2,False,11)])
 a=chunk(n+'digits',21)
 a.li(8,0x80095478);a.lbu(9,2,8);a.lbu(10,2,6);a.branch('keep',9);a.nop();a.j(fall);a.nop()
 a.mark('keep');a.branch('fallback',10,0,True);a.lhu(9,0,8);a.lhu(10,0,6)
 a.li(6,scratch);a.sh(9,0,6);a.sh(10,4,6);a.j(route);a.add(4,0,gx)
 a.mark('fallback');a.j(fall);a.nop()
 hook(last,end(a),n+'digits')
assert len({(v['x'],v['y'],v['layer']) for v in slots.values()})==len(slots)
# Arrow x17 in the important-item message is painted after the text.
for k in (0x4acc4,0x4ace0):replace(0x80000000+k,0x34040011,0x34040012,'key item marker after arrow')
a=chunk('route_keyitem',4);a.li(6,data('keyLabel',enc('重要道具！')+bytes(2)));a.j(desc);a.nop();hook(0x4ad04,end(a),'effectKey')
for k in (0x483a8,0x4a7a8):replace(0x80000000+k,0x3406000f,0x34060010,'empty window')
group('emptyBag',[0x483e8,0x4a7ec],[(8,y,'没有道具！',5,None,-2,False,25)for y in (10,18)])
# finalize
entry.words[10]=0x3c100000|((base+head)>>16);entry.words[11]=0x36100000|((base+head)&65535)
replace(0x8001c200,j(old22('wraplist_0')),j(end(entry)),'draw gate')
print('space remaining',sum(q-p for p,q in free),'max',max(q-p for p,q in free))
img=bytearray(raw);sect=b.put_file(img,*files[EXE],x);assert b.extract_file(img,*files[EXE])==x
dest=P(name);dest.mkdir();stem='satomi-cn-'+name
(dest/(stem+'.bin')).write_bytes(img);(dest/(stem+'.cue')).write_bytes(next(d.glob('*.cue')).read_bytes().replace(b'satomi-cn-r22-dot',stem.encode()))
newinfo=dict(info,bin=b.sha256_bytes(img),base=info['bin'],r23=dict(allocations=allocs,slots=slots,calls=calls,sectors=sect))
(dest/'build.json').write_text(json.dumps(newinfo,ensure_ascii=False,indent=2),encoding='utf8')
b.write_csv(dest/'edits.csv',edits,list(edits[0]));print(newinfo['bin'],len(edits),len(slots))



