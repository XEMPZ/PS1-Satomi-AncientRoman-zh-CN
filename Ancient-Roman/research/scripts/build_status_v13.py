"""Build the isolated status-label candidate from the accepted v12 stage."""
import shutil
import struct
import numpy as np
from audit_fbs import menu_bits, dialogue_bits
from disc import *
from glyphs import raster
BASE = 'v12_title_only'
OUT = 'v13_status_labels_candidate6'
LABELS = dict(LV=chr(0x7b49)+chr(0x7ea7), MG=chr(0x9b54)+chr(0x653b), AP=chr(0x653b)+chr(0x51fb), IQ=chr(0x9b54)+chr(0x6297), DP=chr(0x9632)+chr(0x5fa1), ST=chr(0x66b4)+chr(0x4f24), QP=chr(0x901f)+chr(0x5ea6), SK=chr(0x66b4)+chr(0x7387))
def prepare(d):
    root = W / f'D{d}'
    source, out = root / BASE, root / OUT
    assert source.is_dir() and not out.exists()
    shutil.copytree(source, out)
    for name in ('disc.json', 'lba.json', f'Roman-CN-D{d}.bin', f'Roman-CN-D{d}.cue', f'Roman-CN-D{d}.xdelta'):
        (out / name).unlink(missing_ok=True)
    stage = read(out / 'stage.json')
    sl = next((out / 'files').glob('SLPS*'))
    exe = bytearray(sl.read_bytes())
    fbs_path = out / 'files' / 'DATA0000/BASE.FBS'
    raw = bytearray(fbs_path.read_bytes())
    packed = np.frombuffer(raw, dtype='u1', offset=8, count=896 * 256).reshape(256, 896)
    atlas = np.stack([packed & 15, packed >> 4], 2).reshape(256, 1792).copy()
    delta = (d - 1) * 328
    mt = np.frombuffer(exe, '<u2', 0x169d, 0x83970 - delta)
    dt = np.frombuffer(exe, '<u2', 0x1733, 0x866b4 - delta)
    protected = menu_bits(mt) & 11
    mm = read(out / 'menu.json')
    jp = (root / 'jp' / sl.name).read_bytes()
    slots = []
    for row in mm:
        p = row['offset']; end = p + len(row['source'].encode('cp932'))
        if 0x4190 < p < 0x4600 and end - p - row['length'] >= 6 and jp[p:end] == row['source'].encode('cp932'):
            slots.append(end - 4)
    assert len(slots) >= len(LABELS)
    glyphs = read(out / 'glyphs.json')
    code = int(glyphs['\u7387']['code'], 16) - 0x8140
    assert mt[code] == 0xFFFF
    busy = protected | dialogue_bits(dt.tolist()) | atlas
    for j in reversed(range(21 * 32)):
        x, y = 1024 + j % 32 * 8, j // 32 * 12
        if j % 32 != 31 and not (busy[y:y + 12, x:x + 8] & 8).any(): break
    else: raise RuntimeError('no isolated menu carrier')
    mask, font = raster('\u7387', True, 'muzai')
    assert not (atlas[y:y + 12, x:x + 8] & 8).any()
    atlas[y:y + 12, x:x + 8] |= mask << 3
    mt[code] = 0xD400 + j
    glyphs['\u7387']['menu'] = dict(token=f'{mt[code]:04x}', bit=3, x=x, y=y, source=font, pixels=sha(mask.tobytes()))
    for n, (key, text) in enumerate(LABELS.items()):
        descriptor = 0x8D748 - delta + n * 12
        pos = next(row['offset'] for row in mm if row['source'] == key and 18090 <= row['offset'] <= 18120)
        assert struct.unpack_from('<I', exe, descriptor + 8)[0] == 0x8000F800 + pos
        dst = slots[n]
        encoded = b''.join(bytes.fromhex(glyphs[c]['code']) for c in text) + b'\0'
        assert len(encoded) <= 6
        exe[dst:dst + len(encoded)] = encoded
        struct.pack_into('<HHI', exe, descriptor + 4, 4, 7, 0x8000F800 + dst)
    packed[:] = atlas[:, ::2] | (atlas[:, 1::2] << np.uint8(4))
    sl.write_bytes(exe); fbs_path.write_bytes(raw)
    stage['files'][sl.name] = filehash(sl)
    stage['files']['DATA0000/BASE.FBS'] = filehash(fbs_path)
    dump(out / 'glyphs.json', glyphs); dump(out / 'labels.json', LABELS)
    stage['status_base'] = BASE; stage['status_labels'] = LABELS; stage['status_carrier'] = glyphs['\u7387']['menu']
    dump(out / 'stage.json', stage)
    print(f'prepared D{d}: {out}', flush=True)
if __name__ == '__main__':
    for disc in (1, 2):
        prepare(disc)
        build(disc, OUT, isolated=True)












