from inspect13 import *
s=P(b.__file__).read_text(encoding='utf8')
head="""# Standalone replay of the verified edit log, Python 3.11+, standard library.
import csv,sys,hashlib,json
from pathlib import Path
if not __debug__:raise RuntimeError('Requires assertions')
"""
body=s[s.index('F_LUT ='):s.index('def sha256_bytes')]+s[s.index('def edc('):s.index('def load_lba_map')]
tail="""
def sha(data):return hashlib.sha256(data).hexdigest()
root=Path(__file__).resolve().parent
j=json.loads((root/'build.json').read_text(encoding='utf8'))
src,dest=map(Path,sys.argv[1:])
raw=bytearray(src.read_bytes())
assert sha(raw)==j['base']=='6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6'
seen=set()
with (root/'edits.csv').open(encoding='utf-8-sig')as f:
 for r in csv.DictReader(f):
  off=int(r['offset'],16);a,z=map(bytes.fromhex,[r['before'],r['after']])
  assert r['file']=='SLPS_006.13' and len(a)==len(z) and 0<=off<651264 and off+len(z)<=651264
  for i,(u,v)in enumerate(zip(a,z)):
   sec,pos=divmod(off+i,2048);sec+=23
   idx=sec*2352+24+pos
   assert raw[idx]==u
   raw[idx]=v;seen.add(sec)
for sec in sorted(seen):
 pos=sec*2352
 assert raw[pos+15]==2 and not raw[pos+18]&32
 raw[pos:pos+2352]=repair_sector(raw[pos:pos+2352])
assert sha(raw)==j['bin']
dest.mkdir(exist_ok=False,parents=True)
(dest/'satomi-cn-r24-dot.bin').write_bytes(raw)
cue=(root/'satomi-cn-r24-dot.cue').read_bytes()
assert sha(cue)==json.loads((root/'patch.json').read_text())['cue']
(dest/'satomi-cn-r24-dot.cue').write_bytes(cue)
print(sha(raw))
"""
P('r24-dot/rebuild_from_r22.py').write_text(head+body+tail,encoding='utf8')

