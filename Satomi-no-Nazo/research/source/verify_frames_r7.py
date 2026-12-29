"""Extend r6 pixel verifier for r7 (supports 0x83xx tile codes and checks r7 BIN SHA)."""
import json
import struct
import sys
import numpy as np
from PIL import Image

import build_candidate as b
from build_r7 import code_to_tile
from build_release import loc
from build_revision import read
from menu_tiles import tpc

if not __debug__:
    raise RuntimeError('Assertions required')


def verify(run_dir_name='r7_cold_r6gate', version='r7'):
    src = b.ROOT / 'build' / version
    report = json.loads((src / 'revision.json').read_text('utf8'))
    d = b.ROOT / 'runs' / run_dir_name
    p = d / 'work' / 'D1' / 'cold'
    context = json.loads((d / 'context.json').read_text('utf8'))
    recorded = json.loads((p / 'run.json').read_text('utf8'))
    hashes = json.loads((p / 'hashes.json').read_text('utf8'))
    assert recorded['args']['start'] == 0 and not recorded['args']['state']
    assert context['sha256']['test.bin'] == report['bin'] == b.sha256_file(d / 'test.bin')
    for item, key in context['sha256'].items():
        assert b.sha256_file(d / item) == key
    exe = read(d / 'test.bin')
    base = read(b.ORIGINAL_BIN)
    assert exe[0xd574 + 0x800:0xe034 + 0x800] == base[0xd574 + 0x800:0xe034 + 0x800]
    atlas = read(d / 'test.bin', tpc)[0x41200:0x45200]
    tiles = np.frombuffer(atlas, np.uint8)
    tiles = np.stack([tiles & 15, tiles >> 4], axis=-1).reshape(16, 8, 32, 8).transpose(0, 2, 1, 3).reshape(512, 8, 8)
    codes = {r['character']: int(r['code'], 16) for r in b.read_csv(src / 'glyph-check.csv')}
    checks = []

    def screen(i):
        f = p / f'{i}.png'
        assert b.sha256_file(f) == hashes[f.name]
        return np.asarray(Image.open(f))[:, :, 0] > 200

    def check(frame, x, y, s, small=False):
        pic = screen(frame)
        if small:
            ram = (p / f'{frame}.ram').read_bytes()
            vram = (p / f'{frame}.vram').read_bytes()
            assert atlas == b''.join(vram[i * 2048 + 1920:(i + 1) * 2048] for i in range(128))
        for j, c in enumerate(s):
            if small:
                code = int(report['tiles'][c], 16) if c in report['tiles'] else int.from_bytes(c.encode('cp932'), 'big')
                z = code_to_tile(code)
                assert struct.unpack_from('<H', ram, 0x1b60d0 + 62 * (x // 8 + j) + 2 * (y // 8))[0] == z, (frame, c, z)
                bits = tiles[z] == 1
                w = pitch = 8
            else:
                a = loc(exe, codes[c])
                bits = np.unpackbits(np.frombuffer(exe[a:a + 22], np.uint8)).reshape(11, 16)[:, :11]
                w, pitch = 11, 12
            left = x + pitch * j
            assert np.array_equal(bits, pic[y:y + w, left:left + w]), (frame, c, j)
        checks.append(dict(frame=frame, x=x, y=y, text=s, glyphs=len(s), pixels_per_glyph=w * w, sha256=hashes[f'{frame}.png']))

    check(1500, 12, 64, '●不使用记忆卡，')
    check(2200, 16, 96, '姓名？', True)
    check(3800, 36, 32, '你喜欢哪种类型？')
    check(3800, 12, 96, '好奇心强。')
    check(3800, 12, 192, '却有神秘的魅力。')
    check(3800, 192, 216, '○确定', True)
    check(9760, 16, 177, '不就是壶嘛')
    check(9900, 16, 160, '话说回来，')
    check(10200, 88, 160, '得到了壶！')
    check(10240, 36, 32, '壶')
    check(10240, 120, 32, '到手了！')
    for i, s in enumerate(['道具', '法术', '装备', '状态', '丢弃', '存档']):
        check(13850, 24, 80 + 16 * i, s, True)
    check(14000, 64, 80, '没有记忆卡！', True)
    proof = dict(bin=report['bin'], core=recorded['core'], bios=recorded['bios'], args=recorded['args'], checks=checks, total_glyphs=sum(c['glyphs'] for c in checks))
    (d / 'frame-check.json').write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding='utf8')
    print(f'R7 GATE VERIFY OK: {len(checks)} groups, {proof["total_glyphs"]} glyphs')


if __name__ == '__main__':
    verify(*(sys.argv[1:]))
