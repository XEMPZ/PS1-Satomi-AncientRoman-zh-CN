"""Verify all changed physical sectors against both edit lists, and inspect the final tables."""
from inspect13 import *
from proof18 import translate
from places import place,native_code
from collections import Counter
import re
if not __debug__:raise ValueError
d=P(sys.argv[1])
info=json.loads((d/'build.json').read_text())
p=json.loads((d/'patch.json').read_text())
raw=b.ORIGINAL_BIN.read_bytes()
img=next(d.glob('*.bin')).read_bytes()
assert b.sha256_bytes(raw)==info['source']==p['source']
assert b.sha256_bytes(img)==info['bin']==p['target']
assert len(img)==len(raw)
for ext in ('cue','xdelta'):assert b.sha256_file(next(d.glob('*.'+ext)))==p[ext]
media={}
for f,l,e in [('LOGO.STR',344,1551),('SATOMI.XA',1551,42799),('Track2',83006,len(raw)//2352)]:
 a=2352*l;c=2352*e
 assert raw[a:c]==img[a:c]
 media[f]=dict(first_lba=l,bytes=c-a,sha256=b.sha256_bytes(raw[a:c]))
changes=b.read_csv(d/'edits.csv')
base=b.read_csv(R/'whitelist.csv')
bufs={}
for rows in [base,changes]:
 occupied=set()
 for r in rows:
  f=r['file'];a=int(r['offset'],16);old=bytes.fromhex(r['before']);new=bytes.fromhex(r['after'])
  assert len(old)==len(new)
  if f not in bufs:bufs[f]=bytearray(b.extract_file(raw,*files[f]))
  x=bufs[f]
  assert x[a:a+len(new)]==old,(f,hex(a))
  x[a:a+len(new)]=new
  for pos in range(a,a+len(new)):
   assert (f,pos) not in occupied
   occupied.add((f,pos))
 if rows is base:
  prev=(R/'satomi-cn-r10.bin').read_bytes()
  assert b.sha256_bytes(prev)==info['base']
  for f,x in bufs.items():assert x==b.extract_file(prev,*files[f])
expected=bytearray(raw)
sectors=[]
for f,x in bufs.items():
 sectors+=b.put_file(expected,*files[f],x)
 assert x==b.extract_file(img,*files[f])
assert img==expected
for lba in sectors:
 s=img[2352*lba:2352*(lba+1)]
 assert s[15]==2 and not s[18]&32 and b.repair_sector(s)==s
x=bufs[EXE];oldexe=b.extract_file(raw,*files[EXE])
grid=info['grid'];codes=info['codes']
assert len(set(grid.values()))==len(grid)
assert len(set(codes.values()))==len(codes)
inverse={n:c for c,n in codes.items()}
inverse[0x96b2]='梦'
atlas=bufs[mt.tpc][0x41200:0x48200]
start=next(int(r['offset'],16) for r in changes if r['kind']=='native renderer')
entries=list(struct.iter_unpack('<HH',x[0x6c6c4+48:start]))
assert entries[-1]==(0,0) and len(dict(entries))==len(entries)
lookup={n:t+32 for n,t in entries[:-1]}
def tile(v,data):
 a=v//32*1024+v%32*4
 return b''.join(data[a+j*128:a+j*128+4]for j in range(8))
for ch,v in grid.items():
 assert v<896 and len(set(tile(v,atlas)))>=2,(ch,v)
for c,n in codes.items():
 off=loc(x,n);assert off and (c=='　' or any(x[off:off+22]))
for row in b.read_csv(R/'glyph-check.csv'):
 off=int(row['file_offset'],16)
 assert x[off:off+22].hex()==row['record']
def decode(s,small=False):
 text=''
 for n, in struct.iter_unpack('>H',s):
  if n==0:break
  c=inverse[n];text+=c
  if small and n>=0x889f:assert grid[c]==lookup[n],(c,n)
 return text.strip()
manifest=b.read_csv(R/'text-map.csv')
for r in manifest:
 a=int(r['offset'],16);f=r['file'];s=translate(r);n=len(r['jp'])*2
 assert decode(bufs[f][a:a+n])==s.strip() and not re.search('[ぁ-ヺ]',s)
edits=[]
for r in changes:
 if r['kind']in ('dual','message','class heading'):
  assert decode(bytes.fromhex(r['after']),r['kind']=='dual')==r['cn'].strip(),r
for cat,count,baseoff,step,length in [('items',235,0x1ba0,16,14),('jobs',98,0x7d256,34,10),('spells',37,0x833c4,24,12),('party',8,0x82c88,48,12)]:
 for i in range(count):
  a=baseoff+i*step
  s=decode(x[a:a+length],True)
  jp=oldexe[a:a+length].decode('cp932').rstrip(chr(0)+'　')
  assert not re.search('[ぁ-ヺ]',s) and bool(jp)==bool(s),(a,jp,s)
  if cat=='spells':assert x[a+12:a+24]==oldexe[a+12:a+24]
  if cat=='jobs':assert x[a+10:a+34]==oldexe[a+10:a+34]
  if cat=='party':assert x[a+12:a+48]==oldexe[a+12:a+48]
  if jp:edits.append(dict(table=cat,index=i,offset=hex(a),source=jp,target=s))
assert len(set(e['target']for e in edits if e['table']=='spells'))==37
for i,s in enumerate(place):
 a=0x3888+i*16
 assert [lookup[n]for n, in struct.iter_unpack('>H',x[a:a+len(s)*2])]==[grid[c] for c in s]
 assert x[a+12:a+16]==oldexe[a+12:a+16]
for a,size in [(0x83d44,24*236),(0x85950,160),(0x859f0,328),(0x85d04,24)]:
 assert x[a:a+size]==oldexe[a:a+size]
# Verify every editable kana/symbol, excluding the eight fixed right-side buttons.
t0=b.extract_file(raw,*files[mt.tpc])[0x41200:0x48200]
kana=set()
for i in range(0x44d0,0x47f0,2):
 if any(0<=i-j<6 for k in [0x4518,0x46a8]for j in range(k,k+160,40)):continue
 n=int.from_bytes(oldexe[i:i+2],'big')
 assert x[i:i+2]==oldexe[i:i+2]
 if n in (0,0x8140):continue
 v=n-(0x8120 if n<0x8240 else 0x8160 if n<=0x829f else 0x8150 if n<0x8340 else 0x8190)
 assert tile(v,t0)==tile(v,atlas),(hex(n),hex(v))
 kana.add(n)
for i in (0x4518,0x46a8):
 assert [decode(x[a:a+6],True)for a in range(i,i+160,40)]==['确定','平假名' if i==0x4518 else '片假名','删除','自动']
b.write_csv(d/'names.csv',edits,list(edits[0]))
report=dict(patch=p,original_sector_count=len(raw)//2352,verified_changed_sectors=len(sectors),media=media,full_image_whitelist_exact=True,all_changed_EDC_ECC=True,checked_BPC=len(manifest),line_changes=sum(r['kind'].startswith('line ') for r in changes),changed_line_ids=len(set(r['kind'] for r in changes if r['kind'].startswith('line '))),checked_tables=Counter(e['table']for e in edits),save_locations=len(place),small_tiles=len(grid),large_codes=len(codes),preserved_input_codes=len(kana),lookup_count=len(lookup),spell_parameters='unchanged',delta_vs_r10=Counter(r['kind'].split()[0] for r in changes))
# Recover both list heads from the actual linked MIPS immediates in the disc.
from lines import izumi,saya
va=0x8000f800
renderer=next(r for r in changes if r['kind']=='native renderer')
code=x[start:start+len(bytes.fromhex(renderer['after']))]
assert start+len(code)<=0x6d350
heads=[]
for i in range(8,len(code)-4,4):
 hi,lo=struct.unpack_from('<II',code,i)
 if hi==0x3c098008 and lo>>16==0x3529:heads.append(((hi&65535)<<16)|(lo&65535))
assert len(heads)==2
records={int(r['offset'],16):r for r in changes if r['kind']=='caption'}
visited=set()
for ptr,rows in zip(heads,(izumi,saya)):
 prev=-1
 for time,text in rows:
  i=ptr-va
  assert i%4==0 and i in records and i not in visited
  visited.add(i)
  ptr,tick,n,left=struct.unpack_from('<IHBB',x,i)
  assert 40+round(time*30)==tick and tick>prev
  prev=tick
  assert n==len(text)<=18 and left+6*n==128
  assert decode(x[i+8:i+8+n*2])==text==records[i]['cn']
  assert len(bytes.fromhex(records[i]['after']))==8+2*n
  assert all(int(h,16) not in inverse for h in records[i]['jp'].split(','))
 assert ptr==0
assert visited==set(records)
for r in changes:
 if r['kind']=='native hook':
  slot=int(r['offset'],16)
  ins=struct.unpack_from('<I',x,slot)[0]
  assert ins>>26==3 and (0x80000000|(ins&0x3ffffff)<<2)==int(r['cn'],16)
  assert x[slot+4:slot+8]==oldexe[slot+4:slot+8]
report['caption_chains']={'heads':list(map(hex,heads)),'aligned_unique_terminated':len(visited),'hook_delay_slots':'unchanged'}
report['BPC_files_changed']=len(set(r['file'] for r in changes if r['kind'].startswith('line ')))

(d/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(report)



