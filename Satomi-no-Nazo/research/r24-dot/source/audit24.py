from inspect13 import *
import hashlib,subprocess,collections
v='r24-dot';d=P(v);p=json.loads((d/'patch.json').read_text());j=json.loads((d/'build.json').read_text())
t=next(d.glob('*.bin'));src=b.ORIGINAL_BIN.read_bytes();old=next(P('../r22-dot').glob('*.bin')).read_bytes();img=t.read_bytes()
assert b.sha256_bytes(src)==p['source']==j['source'] and b.sha256_bytes(old)==j['base']=='6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6'
assert len(img)==len(src)==len(old) and b.sha256_bytes(img)==j['bin']==p['target']==b.sha256_file(P(v+'-rebuilt')/t.name)
assert next(d.glob('*.cue')).read_bytes()==next(P('../r22-dot').glob('*.cue')).read_bytes().replace(b'r22-dot',b'r24-dot')
edits=b.read_csv(d/'edits.csv');x=bytearray(b.extract_file(old,*files[EXE]));used=set()
for e in edits:
 i=int(e['offset'],16);a=bytes.fromhex(e['before']);z=bytes.fromhex(e['after'])
 assert e['file']==EXE and x[i:i+len(a)]==a and len(a)==len(z)
 for k in range(i,i+len(z)):assert k not in used;used.add(k)
 x[i:i+len(a)]=z
expected=bytearray(old);b.put_file(expected,*files[EXE],x);assert expected==img;del expected
changed=[];orig=[]
for lba in range(len(img)//2352):
 i=lba*2352;s=src[i:i+2352];z=img[i:i+2352]
 if old[i:i+2352]!=z:changed.append(lba)
 if s!=z:
  assert s[:24]==z[:24] and z[15]==2 and not z[18]&32 and z==b.repair_sector(z),lba
  orig.append(lba)
assert all(23<=i<341 for i in changed)
media={}
for key,a,h in [('LOGO.STR',344,1551),('SATOMI.XA',1551,42799),('CDDA+pregap',83006,len(img)//2352)]:
 data=src[a*2352:h*2352];assert img[a*2352:h*2352]==data
 media[key]=dict(first=a,end_exclusive=h,sha256=b.sha256_bytes(data))
# A local, non-release inverse delta also proves restoration to concatenated JP.
scratch=P('reverse24');scratch.mkdir(exist_ok=True)
rev=scratch/'reverse.xdelta';back=scratch/'restored.bin'
if not rev.exists():subprocess.run(['xdelta3','-e','-9','-s',t,b.ORIGINAL_BIN,rev],check=True)
if not back.exists():subprocess.run(['xdelta3','-d','-s',t,rev,back],check=True)
assert b.sha256_file(back)==p['source']
inv={v:k for k,v in j['codes'].items()}
def read(addr):
 off=addr-0xf800;res=[]
 assert 0<=off<len(x)
 for i in range(off,off+48,2):
  n=int.from_bytes(x[i:i+2],'big')
  if not n:break
  res.append(n)
 else:raise ValueError(addr)
 while res and res[-1]==0x8140:res.pop()
 s=''.join(inv.get(n,n.to_bytes(2,'big').decode('cp932','replace')) for n in res)
 if addr==0x12378:s='拾取物'
 return s
def ptr(a):return struct.unpack_from('<I',x,a-0xf800)[0]-0x80000000
tables={}
tables['items']=[(i,read(ptr(0x93544+24*i)),struct.unpack_from('<I',x,0x93544+24*i+20-0xf800)[0]) for i in range(256)]
tables['item_effects']=[(i,read(ptr(0x94d44+4*i)))for i in range(256)]
tables['spells']=[(i,read(0x92bc4+24*i))for i in range(37)]
tables['spell_effects']=[(i,read(ptr(0x95144+4*i)))for i in range(64)]
tables['jobs']=[(i,read(0x8ca56+34*i))for i in range(98)if i not in (19,45,71,97)]
stats={}
for k,rows in tables.items():
 lens=collections.Counter(len(r[1])for r in rows)
 stats[k]=dict(count=len(rows),lengths=dict(lens),longest=[r for r in rows if len(r[1])==max(lens)][:8])
assert max(r[2]for r in tables['items'])==99999
assert max(map(lambda r:len(r[1]),tables['item_effects']))<=7
(d/'tables.json').write_text(json.dumps(tables,ensure_ascii=False),encoding='utf8')
slots=j['r23']['slots']
assert len({(v['x'],v['y'],v['layer'])for v in slots.values()})==len(slots)
for key,r in slots.items():
 assert r['px']+12*r['cap']<=256 and r['py']+12<=240 and r['uv_x']+12*r['cap']+4<=256 and r['uv_y']+12<=256,key
out=dict(patch=p,base=j['base'],reverse=b.sha256_file(back),whitelist_exact=True,edits=len(edits),slots=len(slots),calls=len(j['r23']['calls']),media=media,r22_changed=changed,original_changed=orig,edc_ecc_checked=len(orig),dynamic=stats)
(d/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(len(orig),len(changed),stats)

