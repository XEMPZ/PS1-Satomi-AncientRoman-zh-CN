from r22_carriers import *
from r21_dot_b import ASM,VA
import math
# Base r21 immutable. Reclaim only previously audited unused font carriers.
# Every new block is in a separately reserved range; never overwrite r21 blocks.
raw=P('r21-dot/satomi-cn-r21-dot.bin').read_bytes();assert b.sha256_bytes(raw)==info['bin']
img=bytearray(raw);x=bytearray(x)
allocs={};edits=[];used=set()
def alloc(label,n,align=4):
 runs=[]
 for a in sorted(avail):
  if a in used:continue
  if runs and a==runs[-1][-1]+22:runs[-1].append(a)
  else:runs.append([a])
 cand=[]
 for rr in runs:
  off=(rr[0]+align-1)//align*align;end=off+n
  if end<=rr[-1]+22:
   hit=[z for z in rr if z<end and z+22>off]
   cand.append((len(hit),len(rr),off,hit))
 assert cand,(label,n)
 _,_,off,hit=min(cand)
 used.update(hit);allocs[label]=dict(offset=off,max=n,carriers=[hex(avail[z])for z in hit])
 return VA+off
def put(a,buf,why):
 off=a-VA;old=bytes(x[off:off+len(buf)]);assert old!=buf
 x[off:off+len(buf)]=buf
 edits.append(dict(file=EXE,offset=hex(off),kind=why,jp='',cn='',before=old.hex(),after=buf.hex()))
def install(label,buf):
 q=allocs[label];assert len(buf)<=q['max'],(label,len(buf),q['max'])
 put(VA+q['offset'],buf,'r22 '+label)
def rawcode(c):
 if c=='　':return b'\x81\x40'
 return info['codes'][c].to_bytes(2,'big')
def native(label,s):
 ss=b''.join(rawcode(c)for c in s)+b'\0\0'
 a=alloc(label,len(ss),2);install(label,ss);return a
slotlist=[];slots={};markers={}
def marker(n,total):
 assert n%2==0 and n<=total
 key=(n,total)
 if key not in markers:
  label='mk%d_%d'%key
  s=b'\x81\x46\x81\x40'*(n//2)+b'\x81\x40'*(total-n)+b'\0\0'
  a=alloc(label,len(s),2);install(label,s);markers[key]=a
 return markers[key]
def slot(name,x0,y0,cap,total,shift=0,maxpairs=None,px=None):
 pairs=maxpairs or math.ceil(cap/2)
 n=pairs*2
 label='slot_'+name;s=struct.pack('<I',0)
 for i in range(pairs):
  # pair descriptor: original grid location, screen/VRAM X,Y, two native codes.
  s+=struct.pack('<HBB',(x0+2*i)*31+y0,(x0*8 if px is None else px)+24*i,y0*8+shift)+b'\x81\x40'*2
 ptr=alloc(label,len(s));install(label,s);slotlist.append((ptr,pairs));slots[name]=dict(ptr=ptr,pairs=pairs,x=x0,y=y0,cap=cap,total=total,shift=shift)
 return ptr
# dynamic status names (cap 6; 7/8-char no-equipment message overrides use extra pair).
for y in [17,19,21,23,25,27]:
 slot('status_name_'+str(y),7,y,6,10,maxpairs=4)
 slot('status_attr_'+str(y),17,y,8,12)
# battle bottom three boxes and enemy labels. Center on single-tile row.
slot('battle_weapon',2,26,5,7,-2)
slot('battle_player',11,26,6,6,-2)
slot('battle_action',17,26,2,4,-2)
slot('battle_value',23,26,4,7,-2)
slot('battle_enemy1',6,23,6,9,-2)
slot('battle_enemy2',18,23,6,9,-2)
slot('battle_enemy3',12,20,6,9,-2)
# shop native item names/selected actors, static headers. 
for y in range(9,24,2):slot('shop_item_'+str(y),2,y,4,9)
slot('shop_cat',2,6,2,2)
slot('shop_name',18,9,2,4,-2)
slot('shop_attr',24,9,2,4,-2)
for y in [11,13]:
 slot('shop_actor_'+str(y),18,y,3,4,-2)
 slot('shop_diff_'+str(y),24,y,3,5,-2)
for y in range(9,24,2):slot('shop_price_'+str(y),9,y,3,5,px=76)
# static known strings, converted away from synthetic small-only CP932.
fixed={}
for s in ['没有法术！','未装备道具！','未装备武器！','身体未装备防具！','头部未装备防具！','脚部未装备防具！','攻击','名称','防御','武器','防具','道具','法术','空手','未装备','待机']:
 fixed[s]=native('fixed_'+s,s)
# count/pointer pairs, two list blocks and generic scanner.
lists=[]
for group in ['status','battle','shop']:
 group_slots=[(v['ptr'],v['pairs'])for k,v in slots.items()if k.startswith(group+'_')]
 for i in range(0,len(group_slots),10):
  chunk=group_slots[i:i+10];label='drawlist_'+group+str(i)
  dat=b''.join(struct.pack('<II',a,n)for a,n in chunk)+bytes(8)
  ptr=alloc(label,len(dat));install(label,dat);lists.append((group,ptr))
# handler preflight, bounded at 24 source chars. Native direct call sites only;
# extra non-blank glyphs fall back to original grid path.
gpre=alloc('preflight',104)
gcopy=alloc('copy',132)
# split if necessary; exact current assembly sizes known below
fallback=0x8001c3c4
a=ASM(gpre);a.move(11,6);a.move(12,0);a.ori(14,0,0x4081)
a.mark('loop');a.lhu(13,0,11);a.add(11,11,2);a.branch('ok',13);a.sltiu(15,12,24)
a.branch('fail',15);a.r(15,12,10,0x2b) # sltu count,cap
a.branch('within',15,0,True);a.nop();a.branch('fail',13,14,True);a.nop()
a.mark('within');a.add(12,12,1);a.branch('loop',0);a.nop()
a.mark('fail');a.j(fallback);a.nop()
a.mark('ok');a.j(gcopy);a.nop()
install('preflight',a.finish())
a=ASM(gcopy)
a.move(11,6);a.add(12,8,8);a.move(24,0);a.andi(25,10,1);a.addu(10,10,25)
a.mark('loop');a.branch('blank',24,0,True);a.nop()
a.lhu(13,0,11);a.add(11,11,2);a.branch('got',13,0,True);a.nop()
a.add(24,0,1);a.mark('blank');a.move(13,14)
a.mark('got');a.lhu(25,0,12);a.nop();a.branch('same',13,25);a.nop()
a.sh(13,0,12);a.sw(0,0,8)
a.mark('same');a.add(10,10,-1);a.branch('done',10);a.andi(25,10,1)
a.branch('loop',25,0,True);a.add(12,12,2)
a.add(12,12,4);a.branch('loop',0);a.nop()
a.mark('done');a.move(6,9);a.j(fallback);a.nop()
install('copy',a.finish())
# Clone r21 pair renderer in small verified carrier code islands. New grid
# signature [38,32], not r21 [38,38]. Draw only paired marker + blank.
# Separate scene gates prevent stale overlapping descriptor hits.
rp=alloc('pair_prologue',68);rl=alloc('pair_loop',104);rs=alloc('pair_step',88)
a=ASM(rp);a.add(29,29,-72)
for i,r in enumerate([31,16,17,18,19,20,21]):a.sw(r,40+4*i,29)
a.sw(6,36,29);a.move(16,4);a.lw(17,0,6);a.move(18,0);a.add(19,0,1);a.move(20,5);a.j(rl);a.nop()
install('pair_prologue',a.finish())
a=ASM(rl);a.labels['step']=rs+12;a.labels['draw']=rs
a.lhu(8,0,16);a.lui(9,0x801b);a.add(9,9,0x60d0);a.sll(10,8,1);a.addu(9,9,10);a.lhu(10,0,9);a.lhu(11,62,9);a.add(12,0,38)
a.branch('step',10,12,True);a.add(12,0,32);a.branch('step',11,12,True);a.sll(9,8,5)
a.sll(8,8,2);a.addu(8,8,9);a.lui(9,0x801b);a.add(9,9,0x691e);a.addu(9,9,8);a.lhu(21,0,9)
a.band(8,17,19);a.branch('draw',8,0,True);a.bor(18,18,19)
a.jal(0x8007cae8);a.move(4,16)
a.j(rs);a.nop()
install('pair_loop',a.finish())
a=ASM(rs);a.labels['loop']=rl;a.move(4,16);a.jal(0x800875e8);a.move(5,21);a.add(16,16,8);a.add(20,20,-1);a.branch('loop',20,0,True);a.sll(19,19,1)
a.lw(8,36,29);a.nop();a.sw(18,0,8)
for i,r in enumerate([31,16,17,18,19,20,21]):a.lw(r,40+4*i,29)
a.add(29,29,72);a.jr(31);a.nop()
install('pair_step',a.finish())
# gate per context (a0 list, a1 sentinel address1, a2 sentinel address2,
# a3 expected tile value). Reset cached VRAM on inactive scenes.
gscan=alloc('scan',108);a=ASM(gscan);a.add(29,29,-32);a.sw(31,24,29);a.sw(16,20,29);a.sw(17,16,29);a.move(16,4)
a.lhu(8,0,5);a.nop();a.r(17,8,7,0x26)
a.mark('loop');a.lw(6,0,16);a.lw(5,4,16);a.branch('end',6);a.add(4,6,4)
a.branch('clear',17,0,True);a.nop();a.jal(rp);a.nop();a.branch('next',0);a.nop()
a.mark('clear');a.sw(0,0,6);a.mark('next');a.branch('loop',0);a.add(16,16,8)
a.mark('end');a.lw(17,16,29);a.lw(16,20,29);a.lw(31,24,29);a.add(29,29,32);a.jr(31);a.nop()
install('scan',a.finish())
# chain wrapper blocks (each calls up to 2 lists to stay in carrier ceiling).
def tileaddr(x,y):return 0x801b60d0+2*(x*31+y)
sentinels={'status':(tileaddr(2,17),tileaddr(3,17),38),'battle':(tileaddr(1,25),tileaddr(10,25),2),'shop':(tileaddr(2,6),tileaddr(2,6),38)}
nxt=0x8007d610
for k in range(len(lists)-1,-1,-1):
 group,ptr=lists[k];label='wraplist_'+str(k);ga=alloc(label,64);a=ASM(ga);a.add(29,29,-24);a.sw(31,20,29)
 a.li(4,ptr);a.li(5,sentinels[group][0]);a.li(6,sentinels[group][1]);a.add(7,0,sentinels[group][2]);a.jal(gscan);a.nop()
 a.lw(31,20,29);a.add(29,29,24);a.j(nxt);a.nop();install(label,a.finish());nxt=ga
gwrap=nxt
# Bounded sign+digits assembler. Input args a0..a3 stay original on fallback.
# t0 slot, t1 marker, t2 cap, t3 scratch start (sign preloaded), t4 target x.
# Only native fullwidth 0-9 and +/- accepted; too long or missing sign -> 8px.
# First stage loads scratch sign and validates source length.
numpre=alloc('numpre',84);numloop=alloc('numloop',108)
a=ASM(numpre);a.labels['numloop']=numloop;a.lhu(13,0,11);a.ori(14,0,0x7b81);a.branch('valid',13,14);a.ori(14,0,0x7c81);a.branch('fallback',13,14,True);a.nop()
a.mark('valid');a.move(14,6);a.add(15,11,2);a.move(24,0);a.j(numloop);a.nop()
a.mark('fallback');a.j(fallback);a.nop();install('numpre',a.finish())
a=ASM(numloop);a.add(25,10,-1);a.mark('loop');a.lhu(13,0,14);a.add(14,14,2)
a.branch('done',13);a.r(25,24,25,0x2b) # sltu count, limit
a.branch('fallback',25);a.andi(25,13,255);a.add(25,25,-0x82);a.branch('fallback',25,0,True);a.emit((13<<16)|(25<<11)|(8<<6)|2)
# high byte check (0x4f..0x58), correct native CP932 digits.
a.add(25,25,-0x4f);a.sltiu(25,25,10);a.branch('fallback',25);a.sh(13,0,15);a.add(15,15,2);a.add(24,24,1);a.branch('loop',0);a.add(25,10,-1)
a.mark('done');a.branch('fallback',24);a.nop();a.sh(0,0,15);a.move(6,11);a.move(4,12);a.j(gpre);a.nop()
a.mark('fallback');a.j(fallback);a.nop();install('numloop',a.finish())
# all call replacements whitelist original JAL. RA values observed on r21.
callmap={}
def patch_ra(ra,addr,label):
 off=ra-8-0xf800;assert struct.unpack_from('<I',x,off)[0]==0x0c0070f1,(hex(ra),x[off:off+4].hex())
 put(VA+off,struct.pack('<I',0x0c000000|((addr>>2)&0x3ffffff)),'r22 call '+label)
 callmap[hex(ra)]=label
def wrapper(ra,name,cap=None,text=None,label=None):
 q=slots[name];c=cap or q['cap'];n=math.ceil(c/2)*2;mp=marker(n,q['total'])
 label=label or name+'_'+hex(ra)
 addr=alloc('w_'+label,40 if text else 32)
 a=ASM(addr);a.li(8,q['ptr']);a.li(9,mp);a.add(10,0,c)
 if text:a.li(6,fixed[text])
 a.j(gpre);a.nop();install('w_'+label,a.finish());patch_ra(ra,addr,label)
# status native item names and attributes: shared callsite must discriminate
# x7 missing-field branch versus x17 actual item/stat branch.
for ra,y in [(0x4c274,17),(0x4c348,19),(0x4c41c,21),(0x4c4f0,23),(0x4c5c4,25),(0x4c698,27)]:wrapper(ra,'status_name_'+str(y))
def make_wrapper(name,cap,label,text=None):
 q=slots[name];c=cap or q['cap'];n=math.ceil(c/2)*2;mp=marker(n,q['total'])
 addr=alloc('w_'+label,40 if text else 32);a=ASM(addr);a.li(8,q['ptr']);a.li(9,mp);a.add(10,0,c)
 if text:a.li(6,fixed[text])
 a.j(gpre);a.nop();install('w_'+label,a.finish());return addr
for ra,y,text in [(0x4c2bc,17,'未装备武器！'),(0x4c390,19,'没有法术！'),(0x4c464,21,'未装备道具！'),(0x4c538,23,'身体未装备防具！'),(0x4c60c,25,'头部未装备防具！'),(0x4c6e0,27,'脚部未装备防具！')]:
 e=make_wrapper('status_name_'+str(y),len(text),'missing_'+str(y),text);f=make_wrapper('status_attr_'+str(y),8,'attribute_'+str(y))
 label='status_mix_'+str(y);a0=alloc(label,28);a=ASM(a0)
 a.add(15,0,7);a.branch('empty',4,15);a.nop();a.j(f);a.nop();a.mark('empty');a.j(e);a.nop()
 # seven instructions: 28 bytes
 install(label,a.finish());patch_ra(ra,a0,'status_mixed_'+str(y))
# Battle: weapon name, player, action, enemy names (not icon glyphs).
for ra,slotname in [(0x263d8,'battle_weapon'),(0x26978,'battle_player'),(0x26a80,'battle_enemy1'),(0x26ba0,'battle_enemy2'),(0x26b10,'battle_enemy3')]:wrapper(ra,slotname)
wrapper(0x263a8,'battle_action',text='攻击')
wrapper(0x2648c,'battle_action',text='法术')
wrapper(0x265b4,'battle_action',text='道具')
wrapper(0x26434,'battle_weapon',text='空手')
wrapper(0x264bc,'battle_weapon')
wrapper(0x2655c,'battle_weapon',text='未装备')
wrapper(0x265e4,'battle_weapon')
wrapper(0x26618,'battle_weapon',text='未装备')

# shop variable list row wrapper indexed y9,11,13,15.
p=alloc('shop_ptrs',32);install('shop_ptrs',struct.pack('<8I',*[slots['shop_item_'+str(y)]['ptr'] for y in range(9,24,2)]))
a0=alloc('shop_list_wrap',84);a=ASM(a0);a.add(15,5,-9);a.sltiu(24,15,16);a.branch('fallback',24);a.andi(24,15,1);a.branch('fallback',24,0,True);a.sll(15,15,1)
a.li(24,p);a.addu(24,24,15);a.lw(8,0,24);a.li(9,marker(4,9));a.add(10,0,4);a.j(gpre);a.nop()
a.mark('fallback');a.j(fallback);a.nop();install('shop_list_wrap',a.finish());patch_ra(0x5c6f0,a0,'shop_list');patch_ra(0x5c060,a0,'shop_list_selected')
# shop heading "名称" and damage/defense headings, right character names.
wrapper(0x5bc10,'shop_name',text='名称')
# attack/defense: actual source chosen by category, preserve same choice.
e=make_wrapper('shop_attr',2,'shop_attack','攻击');f=make_wrapper('shop_attr',2,'shop_defense','防御')
a0=alloc('shop_attr_wrap',32);a=ASM(a0);a.li(15,0x8001452c);a.branch('atk',6,15);a.nop();a.j(f);a.nop();a.mark('atk');a.j(e);a.nop();install('shop_attr_wrap',a.finish());patch_ra(0x5bc48,a0,'shop_attr')
# left category title converted using exact known pointers.
p=alloc('shopcat_text',24);install('shopcat_text',b''.join((rawcode(a)+rawcode(c)+b'\0\0\0\0')for a,c in ['武器','防具','道具']))
e=make_wrapper('shop_cat',2,'shop_cat_native')
a0=alloc('shop_cat_wrap',60);a=ASM(a0);a.li(15,0x80014508);a.r(15,6,15,0x23);a.sltiu(24,15,24);a.branch('fallback',24);a.andi(24,15,7);a.branch('fallback',24,0,True);a.nop();a.li(6,p);a.addu(6,6,15)
a.j(e);a.nop();a.mark('fallback');a.j(fallback);a.nop();install('shop_cat_wrap',a.finish());patch_ra(0x5badc,a0,'shop_cat')
# names in right comparison box: 3 glyph max, fourth blank to complete pair.
e=make_wrapper('shop_actor_11',3,'shop_actor1');f=make_wrapper('shop_actor_13',3,'shop_actor2')
a0=alloc('shop_actor_wrap',44);a=ASM(a0);a.add(15,0,11);a.branch('hero',5,15);a.add(15,0,13);a.branch('fallback',5,15,True);a.nop();a.j(f);a.nop();a.mark('hero');a.j(e);a.nop();a.mark('fallback');a.j(fallback);a.nop();install('shop_actor_wrap',a.finish());patch_ra(0x5c858,a0,'shop_actor')
# Sign+digits slots. Capture source sign via tiny wrapper, but preserve real
# small draw until successful numeric combined hook overwrites the field.
num_scratch={}
for name in ['battle_value','shop_diff_11','shop_diff_13']:
 label='num_scratch_'+name;a0=alloc(label,12,2);install(label,b'\x00'*12);num_scratch[name]=a0
def sign_wrapper(name,label):
 addr=alloc('sign_'+label,36);a=ASM(addr);a.li(11,num_scratch[name]);a.lhu(13,0,6);a.add(14,0,1);a.sh(13,0,11);a.sh(14,10,11);a.j(fallback);a.nop();install('sign_'+label,a.finish());return addr
def val_wrapper(name,label):
 q=slots[name];addr=alloc('val_'+label,64);a=ASM(addr);a.li(11,num_scratch[name]);a.lhu(13,10,11);a.nop();a.branch('fallback',13);a.sh(0,10,11)
 a.li(8,q['ptr']);a.li(9,marker(math.ceil(q['cap']/2)*2,q['total']));a.add(10,0,q['cap']);a.add(12,0,q['x']);a.j(numpre);a.nop();a.mark('fallback');a.j(fallback);a.nop();install('val_'+label,a.finish());return addr
patch_ra(0x263f0,sign_wrapper('battle_value','battle'),'battle_sign')
battle_num=val_wrapper('battle_value','battle')
idle=make_wrapper('battle_action',2,'battle_idle','待机')
a0=alloc('battle_val_choose',32);a=ASM(a0);a.li(15,0x80010d98);a.branch('idle',6,15);a.nop();a.j(battle_num);a.nop();a.mark('idle');a.j(idle);a.nop();install('battle_val_choose',a.finish());patch_ra(0x26648,a0,'battle_number_or_idle')
def choose_y(label,ra,e,f):
 addr=alloc(label,44);a=ASM(addr);a.add(15,0,11);a.branch('hero',5,15);a.add(15,0,13);a.branch('fallback',5,15,True);a.nop();a.j(f);a.nop();a.mark('hero');a.j(e);a.nop();a.mark('fallback');a.j(fallback);a.nop();install(label,a.finish());patch_ra(ra,addr,label)
choose_y('shop_sign_choose',0x5ca7c,sign_wrapper('shop_diff_11','shop1'),sign_wrapper('shop_diff_13','shop2'))
choose_y('shop_value_choose',0x5cb04,val_wrapper('shop_diff_11','shop1'),val_wrapper('shop_diff_13','shop2'))
# Left price: item cap4 visible maximum 48px; price x76..111 (3×12)
# and unit x112. 4/5 digit prices retain old 8px, no overlap. A0=14-digit_count.
p=alloc('price_ptrs',32);install('price_ptrs',struct.pack('<8I',*[slots['shop_price_'+str(y)]['ptr']for y in range(9,24,2)]))
scratch=alloc('price_scratch',8,2);install('price_scratch',b'\x81\x40'*3+b'\0\0')
a0=alloc('price_select',56);a=ASM(a0);a.add(15,4,-11);a.sltiu(24,15,3);a.branch('fallback',24);a.nop();a.add(15,5,-9);a.sltiu(24,15,16);a.branch('fallback',24);a.andi(24,15,1);a.branch('fallback',24,0,True);a.sll(15,15,1);a.j(0);a.nop();a.mark('fallback');a.j(fallback);a.nop()
nextp=alloc('price_dispatch',56);pcalc=alloc('price_calc',32);ploop=alloc('price_copy',64)
a.words[10]=0x08000000|((nextp>>2)&0x3ffffff)
install('price_select',a.finish())
a=ASM(nextp);a.li(24,p);a.addu(24,24,15);a.lw(8,0,24)
a.li(11,scratch);a.ori(13,0,0x4081);a.sh(13,0,11);a.sh(13,2,11);a.sh(13,4,11);a.sh(0,6,11);a.j(pcalc);a.nop();install('price_dispatch',a.finish())
a=ASM(pcalc);a.add(14,4,-11);a.sll(14,14,1);a.addu(14,14,11);a.add(15,0,14);a.r(15,15,4,0x23);a.j(ploop);a.nop();install('price_calc',a.finish())
a=ASM(ploop);a.mark('digitloop');a.lhu(13,0,6);a.add(6,6,2);a.sh(13,0,14);a.add(15,15,-1);a.branch('digitloop',15,0,True);a.add(14,14,2)
a.move(6,11);a.li(9,marker(4,5));a.add(10,0,3);a.add(4,0,9);a.j(gpre);a.nop();install('price_copy',a.finish());patch_ra(0x5c744,a0,'shop_price')
# r21 common renderer gate now executes new slots plus old slots.
off=0x1c200-0xf800;assert struct.unpack_from('<I',x,off)[0]==0x08000000|((0x8007d610>>2)&0x3ffffff)
put(VA+off,struct.pack('<I',0x08000000|((gwrap>>2)&0x3ffffff)),'r22 tile gate')
name=sys.argv[1];d=P(name);d.mkdir(exist_ok=False)
sect=b.put_file(img,*files[EXE],x);assert b.extract_file(img,*files[EXE])==x
stem='satomi-cn-'+name;(d/(stem+'.bin')).write_bytes(img);(d/(stem+'.cue')).write_bytes(P('r21-dot/satomi-cn-r21-dot.cue').read_bytes().replace(b'satomi-cn-r21-dot',stem.encode()))
newinfo=dict(info,bin=b.sha256_bytes(img),base=info['bin'],r22=dict(allocations=allocs,slots=slots,calls=callmap,sectors=sect))
(d/'build.json').write_text(json.dumps(newinfo,ensure_ascii=False,indent=2),encoding='utf8');b.write_csv(d/'edits.csv',edits,list(edits[0]));print(newinfo['bin'],len(edits),len(used))



