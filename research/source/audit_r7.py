"""Independent readback audit for r7, including strict r6 651-kanji + 102-tile invariance."""
import collections
import csv
import json
import struct
import sys

import build_candidate as b
from build_r7 import R7_EXTRA_KANJI, R7_EXTRA_SMALL, code_to_tile
from build_revision import EXE, read
from menu_tiles import tpc

if not __debug__:
    raise RuntimeError('Assertions required')


def audit(rev='r7'):
    root = b.ROOT / 'build' / rev
    report = json.loads((root / 'revision.json').read_text('utf8'))
    image = root / f'satomi-cn-{rev}.bin'
    assert b.sha256_file(image) == report['bin']
    original = b.ORIGINAL_BIN

    # 1. Strict r6 frozen invariance: 651 large glyphs + 102 small tiles identical!
    r6_dir = b.ROOT / 'build' / 'r6'
    r6_rep = json.loads((r6_dir / 'revision.json').read_text('utf8'))
    r6_gm = list(csv.DictReader((r6_dir / 'glyph-map.csv').open(encoding='utf-8-sig')))
    r7_gm = list(csv.DictReader((root / 'glyph-map.csv').open(encoding='utf-8-sig')))
    assert len(r6_gm) == len(r7_gm) == 651
    for g6, g7 in zip(r6_gm, r7_gm):
        assert (g6['character'], g6['carrier_cp932'], g6['file_offset'], g6['record_be']) == (
            g7['character'], g7['carrier_cp932'], g7['file_offset'], g7['record_be']
        ), (g6, g7)
    for ch, hx in r6_rep['tiles'].items():
        assert report['tiles'][ch] == hx, (ch, hx, report['tiles'][ch])

    # 2. All 6486 BPC spans + pointer metadata intact (3453+1258+889).
    groups = collections.defaultdict(list)
    for r in b.read_csv(root / 'text-map.csv'):
        groups[r['file']].append(r)
    meta_path = b.ROOT.parent / 'OpenCode_Satomi/out/text-table-streams.json'
    meta = json.loads(meta_path.read_text('utf8'))['files']
    counts = collections.Counter()
    for k, rows in groups.items():
        info = meta[k]
        a = read(original, k)
        c = read(image, k)
        assert len(a) == len(c) == info['size'] and a[:328] == c[:328]
        assert all(struct.unpack_from('<I', c, 4 * int(i))[0] == v for i, v in info['h'].items())
        expected = bytearray(a)
        for r in rows:
            i = int(r['offset'], 16)
            src = r['jp'].encode('cp932')
            dst = bytes.fromhex(r['target_hex'])
            assert len(src) == len(dst) and expected[i:i + len(src)] == src and i % 2 == 0
            expected[i:i + len(src)] = dst
            counts['verified_spans'] += 1
        assert expected == c
        counts['bpc_files'] += 1
        for kind, basekey in [('text_tables', 54), ('scene_tables', 17), ('tables60', 60)]:
            for t in info.get(kind, []):
                pos = t['base']
                assert struct.unpack_from('<I', c, 4 * (basekey + t['slot']))[0] == pos, (k, kind, pos)
                if kind == 'text_tables':
                    entries = [s['entry_off'] for s in t['streams']]
                    assert all(s['target'] == pos + s['entry_off'] for s in t['streams'])
                    counts['unconfirmed_stream_ends'] += sum(not s['terminated'] for s in t['streams'])
                else:
                    entries = t['entries']
                end = pos + 2 * len(entries)
                assert c[pos:end] == a[pos:end] and list(struct.unpack('<%dH' % len(entries), c[pos:end])) == entries, (k, pos)
                counts[kind + '_entries'] += len(entries)

    # 3. EXE strict bounds check: allow only known data patches outside font region.
    x = read(image)
    orig = read(original)
    assert x[0x6a494:0x6d350] == orig[0x6a494:0x6d350]  # kana/symbols + tables preserved
    assert x[0x4d92:0x6a494] == orig[0x4d92:0x6a494]    # ALL MIPS code preserved byte-for-byte!

    # Outside font region (>0x7d21e), ONLY futsuubito (0x7d256..0x7d260), defeat1 (0x83382..0x83398), defeat2 (0x8339e..0x833b8).
    allowed_high = [
        (0x7d256, 0x7d256 + 10),
        (0x83382, 0x83382 + 22),
        (0x8339e, 0x8339e + 26),
    ]
    recon_high = bytearray(orig[0x7d21e:])
    for s, e in allowed_high:
        recon_high[s - 0x7d21e:e - 0x7d21e] = x[s:e]
    assert bytes(recon_high) == x[0x7d21e:], 'Unexpected diff in EXE above 0x7d21e!'

    # Check dynamic player/dog names and 20 ff prefixes untouched.
    assert x[0x82c88:0x82c90] == orig[0x82c88:0x82c90]  # ゆめわか
    assert x[0x82da8:0x82db0] == orig[0x82da8:0x82db0]  # ラブリー
    assert x[0x83380:0x83382] == b'\x20\xff'
    assert x[0x8339c:0x8339e] == b'\x20\xff'

    # 4. SYSTEM0.TPC atlas strict check against original + r6.
    j = read(original, tpc)
    y = read(image, tpc)
    j6 = read(r6_dir / 'satomi-cn-r6.bin', tpc)
    recon = bytearray(j)
    cells = set()
    r6_cells = {code_to_tile(int(q, 16)) for q in r6_rep['tiles'].values()}
    for c, q in report['tiles'].items():
        z = code_to_tile(int(q, 16))
        assert z not in cells
        cells.add(z)
        rows_tile = []
        for i in range(8):
            o = 0x41200 + 1024 * (z // 32) + 4 * (z % 32) + i * 128
            assert j[o:o + 4] == b'\x55' * 4
            if z in r6_cells:
                assert y[o:o + 4] == j6[o:o + 4], f'Frozen r6 tile altered: {c} {hex(z)}'
            recon[o:o + 4] = y[o:o + 4]
            rows_tile.append(y[o:o + 4])
        assert any(r != b'\x55' * 4 for r in rows_tile)
    assert recon == y
    counts['new_tiles'] = len(cells)
    counts['r6_frozen_tiles_verified'] = len(r6_cells)
    counts['r7_added_tiles'] = len(cells) - len(r6_cells)

    # 5. All kana_tile / kana_tile_r7 fields decode cleanly with zero invalid tiles.
    for r in b.read_csv(root / 'whitelist.csv'):
        if r['kind'] not in ('kana_tile', 'kana_tile_r7'):
            continue
        raw_after = bytes.fromhex(r['after']).rstrip(b'\x00')
        assert len(raw_after) % 2 == 0
        for c, (n,) in zip(r['target'], struct.iter_unpack('>H', raw_after)):
            z = code_to_tile(n)
            if c in report['tiles']:
                assert int(report['tiles'][c], 16) == n
            else:
                assert z not in cells and n.to_bytes(2, 'big').decode('cp932') == c
        counts['tile_fields'] += 1

    counts['r7_extra_small_fields'] = len(R7_EXTRA_SMALL)
    counts['r7_extra_kanji_fields'] = len(R7_EXTRA_KANJI)
    counts['r6_frozen_large_glyphs_verified'] = 651
    counts['indexed_text_table_metadata_sha256'] = b.sha256_file(meta_path)
    counts['bin_sha256'] = report['bin']
    (root / 'readback.json').write_text(json.dumps(counts, indent=2), encoding='utf8')
    print(json.dumps(counts, indent=2))


if __name__ == '__main__':
    audit(sys.argv[1] if len(sys.argv) > 1 else 'r7')
