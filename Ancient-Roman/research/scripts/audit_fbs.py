from recover import W, dump
from layout import exe
import argparse, struct, sys
import numpy as np

MT_LEN = 0x169D
DT_LEN = 0x1733
D2_DELTA = 0x148
MT_FO = 0x83970
DT_FO = 0x866B4
MCLUT_FO = 0x8396C
CODE_CAVE = range(0x8500, 0x8580)

def unpack(fbs):
    packed = np.frombuffer(fbs, dtype=np.uint8, offset=8, count=896 * 256).reshape(256, 896)
    return np.stack([packed & 15, packed >> 4], 2).reshape(256, -1)

def dialogue_bits(tokens):
    bits = np.zeros((256, 1792), dtype=np.uint8)
    for token in tokens:
        if token == 0xFFFF:
            continue
        page, plane, row, col = token >> 12, (token >> 10) & 3, (token >> 5) & 15, token & 15
        x = (page - 9) * 256 + col * 16
        y = row * 16
        bits[y:y + 16, x:x + 16] |= 1 << plane
    return bits

def menu_bits(tokens):
    bits = np.zeros((256, 1792), dtype=np.uint8)
    for token in tokens:
        if token == 0xFFFF:
            continue
        page, selector, row, col = token >> 12, (token >> 10) & 3, (token >> 5) & 31, token & 31
        x = (page - 9) * 256 + col * 8
        y = row * 12
        bits[y:y + 12, x:x + 8] |= 3 << (selector * 2)
    return bits

def audit(disc, version, allow_legacy_u_wrap=False):
    root = W / f'D{disc}'
    folder = root / version
    offset = D2_DELTA * (disc - 1)
    jp_exe = exe(disc)
    cn_exe = next((folder / 'files').glob('SLPS*')).read_bytes()
    jp_fbs = (root / 'jp/DATA0000/BASE.FBS').read_bytes()
    cn_fbs = (folder / 'files/DATA0000/BASE.FBS').read_bytes()
    jp_dt = np.frombuffer(jp_exe, dtype='<u2', count=DT_LEN, offset=DT_FO - offset)
    jp_mt = np.frombuffer(jp_exe, dtype='<u2', count=MT_LEN, offset=MT_FO - offset)
    cn_dt = np.frombuffer(cn_exe, dtype='<u2', count=DT_LEN, offset=DT_FO - offset)
    cn_mt = np.frombuffer(cn_exe, dtype='<u2', count=MT_LEN, offset=MT_FO - offset)
    assert len(jp_dt) == len(cn_dt) == DT_LEN
    assert len(jp_mt) == len(cn_mt) == MT_LEN
    extra = int(np.count_nonzero(jp_dt[MT_LEN:] != 0xFFFF))
    assert extra == 15
    cmclut = struct.unpack_from('<2H', cn_exe, MCLUT_FO - offset)
    assert cmclut[1] == 0x4A38

    jp_dt_bits = dialogue_bits(jp_dt)
    jp_mt_bits = menu_bits(jp_mt)
    cn_dt_bits = np.zeros((256, 1792), dtype=np.uint8)
    cn_mt_bits = np.zeros((256, 1792), dtype=np.uint8)
    collisions = dict.fromkeys([
        'dt_vs_jp_dt', 'dt_vs_jp_mt', 'dt_dup', 'dt_bad_page', 'dt_clut_hit',
        'mt_vs_jp_dt', 'mt_vs_jp_mt', 'mt_vs_cn_dt', 'mt_dup', 'mt_bad_page', 'mt_v_wrap', 'mt_u_wrap'
    ], 0)
    for index, token in enumerate(cn_dt):
        code = 0x8140 + index
        if token == jp_dt[index] or code in CODE_CAVE:
            continue
        page, plane, row, col = token >> 12, (token >> 10) & 3, (token >> 5) & 15, token & 15
        if page not in range(9, 14):
            collisions['dt_bad_page'] += 1
            continue
        x, y, mask = (page - 9) * 256 + col * 16, row * 16, 1 << plane
        if page == 14 and x < 1344 and y < 48:
            collisions['dt_clut_hit'] += 1
        if np.any(jp_dt_bits[y:y + 16, x:x + 16] & mask):
            collisions['dt_vs_jp_dt'] += 1
        if np.any(jp_mt_bits[y:y + 16, x:x + 16] & mask):
            collisions['dt_vs_jp_mt'] += 1
        if np.any(cn_dt_bits[y:y + 16, x:x + 16] & mask):
            collisions['dt_dup'] += 1
        cn_dt_bits[y:y + 16, x:x + 16] |= mask
    menu_mask = 8 if cmclut[1] == 0x4A38 else 12
    for index, token in enumerate(cn_mt):
        if token == jp_mt[index]:
            continue
        page, selector, row, col = token >> 12, (token >> 10) & 3, (token >> 5) & 31, token & 31
        if page not in range(9, 14) or selector not in (0, 1):
            collisions['mt_bad_page'] += 1
            continue
        x, y = (page - 9) * 256 + col * 8, row * 12
        if col * 8 + 8 >= 256:
            collisions['mt_u_wrap'] += 1
        if y + 12 > 256:
            collisions['mt_v_wrap'] += 1
            continue
        mask = 3 if selector == 0 else menu_mask
        if np.any(jp_dt_bits[y:y + 12, x:x + 8] & mask):
            collisions['mt_vs_jp_dt'] += 1
        if np.any(jp_mt_bits[y:y + 12, x:x + 8] & mask):
            collisions['mt_vs_jp_mt'] += 1
        if np.any(cn_dt_bits[y:y + 12, x:x + 8] & mask):
            collisions['mt_vs_cn_dt'] += 1
        if np.any(cn_mt_bits[y:y + 12, x:x + 8] & mask):
            collisions['mt_dup'] += 1
        cn_mt_bits[y:y + 12, x:x + 8] |= mask

    jp_atlas, cn_atlas = unpack(jp_fbs), unpack(cn_fbs)
    fbs_checks = {
        'block1_identical': jp_fbs[0x38008:] == cn_fbs[0x38008:],
        'page12_identical': bool(np.array_equal(jp_atlas[:, 768:1024], cn_atlas[:, 768:1024])),
        'page14_clut_area_identical': bool(np.array_equal(jp_atlas[:, 1280:1536], cn_atlas[:, 1280:1536])),
        'page15_dynamic_identical': bool(np.array_equal(jp_atlas[:, 1536:1792], cn_atlas[:, 1536:1792])),
        'cleared_original_bits': int(np.count_nonzero(jp_atlas & ~cn_atlas)),
    }
    collision_sum = sum(v for k, v in collisions.items() if not (allow_legacy_u_wrap and k == 'mt_u_wrap'))
    result = {
        'disc': disc,
        'version': version,
        'dt_len': DT_LEN,
        'mt_len': MT_LEN,
        'jp_dt_extra_0x97dd_0x9872': extra,
        'new_dt_count': int(np.count_nonzero((cn_dt != jp_dt) & np.array([code not in CODE_CAVE for code in range(0x8140, 0x8140 + DT_LEN)]))),
        'new_mt_count': int(np.count_nonzero(cn_mt != jp_mt)),
        'collisions': collisions,
        'fbs_checks': fbs_checks,
        'all_clear': collision_sum == 0 and fbs_checks['cleared_original_bits'] == 0 and all(value for key, value in fbs_checks.items() if key != 'cleared_original_bits'),
    }
    dump(folder / 'fbs-audit.json', result)
    assert result['all_clear'], result
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('version')
    parser.add_argument('discs', nargs='*', type=int)
    args = parser.parse_args()
    discs = args.discs or [1, 2]
    assert all(disc in (1, 2) for disc in discs)
    for disc in discs:
        print(disc, audit(disc, args.version))
