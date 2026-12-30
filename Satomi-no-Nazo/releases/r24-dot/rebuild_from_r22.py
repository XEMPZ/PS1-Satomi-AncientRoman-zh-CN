# Standalone replay of the verified edit log, Python 3.11+, standard library.
import csv,sys,hashlib,json
from pathlib import Path
if not __debug__:raise RuntimeError('Requires assertions')
F_LUT = [(((value << 1) ^ (0x11D if value & 0x80 else 0)) & 0xFF) for value in range(256)]
B_LUT = [0] * 256
for value, mapped in enumerate(F_LUT):
    B_LUT[mapped ^ value] = value
EDC_LUT = [0] * 256
for value in range(256):
    result = value
    for _ in range(8):
        result = (result >> 1) ^ (0xD8018001 if result & 1 else 0)
    EDC_LUT[value] = result & 0xFFFFFFFF


def edc(data: bytes) -> bytes:
    value = 0
    for byte in data:
        value = ((value >> 8) ^ EDC_LUT[(value ^ byte) & 0xFF]) & 0xFFFFFFFF
    return value.to_bytes(4, "little")


def ecc(address: bytes, source: bytes, major_count: int, minor_count: int,
        major_mult: int, minor_inc: int) -> bytes:
    output = bytearray(2 * major_count)
    length = major_count * minor_count
    for major in range(major_count):
        index = ((major >> 1) * major_mult) + (major & 1)
        ecc_a = 0
        ecc_b = 0
        for _ in range(minor_count):
            byte = address[index] if index < 4 else source[index - 4]
            index = (index + minor_inc) % length
            ecc_a ^= byte
            ecc_b ^= byte
            ecc_a = F_LUT[ecc_a]
        ecc_a = B_LUT[F_LUT[ecc_a] ^ ecc_b]
        output[major] = ecc_a
        output[major + major_count] = ecc_a ^ ecc_b
    return bytes(output)


def repair_sector(sector: bytes) -> bytes:
    repaired = bytearray(sector)
    repaired[2072:2076] = edc(bytes(repaired[16:2072]))
    repaired[2076:2248] = ecc(bytes(4), bytes(repaired[16:2076]), 86, 24, 2, 86)
    repaired[2248:2352] = ecc(bytes(4), bytes(repaired[16:2248]), 52, 43, 86, 88)
    return bytes(repaired)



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
