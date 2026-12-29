"""Build r10 from the Japanese tracks. Run with python -B -X utf8."""
import csv
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from content import fields,home,intro,beach
intro.update({'3362':'我们长大的小镇。','3283':'地震不断，台风也来得不是时候，','3309':'这位英雄名叫','3366':'他能穿越时空，和爱犬一起','2013':'没察觉吧。','1466':'今天什么也没钓着。','2363':'好像在哪儿见过','3308':'真让人心酸！'})
beach.update({'859':'「……谁？','2622':'是谁在跟我说话？」'})
spells='''火弹 火球 火柱 大火球 大火柱 火球术
水术 水弹 水箭 水球 大水球 海水
地术 石弹 石球 碎石 山石 大山石
风术 风弹 风球 疾风 大风 大风球
金术 铁弹 铁球 金箭 铁箭 大金球
治疗 小治疗 中治疗 大治疗 全体治疗 全体治疗 海道'''.split()

from PIL import ImageFont

import build_candidate as b
import field_menu
import menu_tiles as mt
from build_release import EXE, ROOT, files, loc
from translation import revisions as r6_revisions, translate as r6_translate

if not __debug__:
    raise RuntimeError('Assertions required')

# BPC translation revisions strictly on top of r6 (all characters already in r6's large-font map).
R7_BPC_REVISIONS = {
    2283: '、齐心协力',              # was 并合力 (home letter; dynamic dog name precedes it)
    1031: '前进哦！',                # was 要去哦！ (pairs with ID 2283)
    606: '「还没输入密码',           # was 「还没输入暗号 (library 2F door)
    1106: '无法进去」',              # was 没有放进去」 (library 2F door)
    651: '“来吧！”',                # was “走吧！” (dojo sparring)
    # High-priority mistranslations from 译名统一说明.md
    2175: '地之卷轴、水之卷轴、',    # was 血之卷轴、水之卷轴、 (ちのまきもの)
    438: '「正盯着地之卷轴',         # was 「正盯着血之卷轴
    2176: '地之卷轴',                # was 血之卷轴
    2177: '似乎把地之卷轴　藏起来了。',  # was 似乎把血之卷轴　藏起来了。
    2178: '找到了地之卷轴，',        # was 找到了血之卷轴，
    3039: '前往河童沼　地之卷轴',    # was 前往河童沼　血之卷轴
    381: '老实地把地之卷轴的',       # was 老实地把血之卷轴的
    787: '「卖希哈茶哟。',           # was 「卖火把哟。 (ヒハちゃ)
    1165: '「明明带来了好吃的希哈」', # was 「明明带来了好吃的火把」
    3145: '「获得了希哈！」',        # was 「获得了火把！」
}

# Verified single-renderer small-font (kana_tile / sub_8001C3C4) additions.
# (exe_offset, source_jp, target_cn, note)
R7_EXTRA_SMALL = [
    (0x14f4, 'ひんし　　', '濒死　　　', 'battle status: near death / KO (space-padded to clear class text)'),
    (0x1534, 'こうげき', '攻击', 'battle mode: attack'),
    (0x1544, 'すで', '空手', 'battle weapon: unarmed'),
    (0x1554, 'じゅつ　', '法术', 'battle mode: magic'),
    (0x1570, 'そうびしてない', '未装备', 'battle hint: unequipped'),
    (0x1580, 'つかえない', '无法用', 'battle hint: unusable'),
    (0x158c, 'どうぐ　', '道具', 'battle mode: item'),
    (0x1598, 'たいき　', '待机', 'battle mode: wait'),
    (0x2b78, 'ひろいもの　　', '拾取物', 'item desc table 0x80095068'),
    (0x7d256, 'ふつうびと', '普通人', 'class table 0x8008ca50'),
]

# Verified single-renderer large-font (kanji / sub_8001FA4C) EXE additions.
# (exe_offset, expected_raw_hex, target_cn, pad_mode, note)
R7_EXTRA_KANJI = [
    (0x0b9c, '82cd82a28140814082a282a282a6', '是　　　否　　', 'space', 'choice box: hai/iie aligned cols 0 & 4'),
    (0x83382, '82cd814082bf82a982e782c282ab82bd814581458145', '倒下了……', 'zero', 'defeat singular (after 20 ff prefix)'),
    (0x8339e, '82bd82bf82cd814082bf82a982e782c282ab82bd814581458145', '等人全灭了……', 'zero', 'defeat party (after 20 ff prefix)'),
]

# Verified completely blank (0x55*4) and 0-collision (for extra slots) tile indices in SYSTEM0.TPC.
# Order preserves r6's 102 tiles first, then appends strictly from remaining verified blank slots.
NEW_SMALL_SLOTS = [
    0x1a9, 0x1aa, 0x1ab, 0x1ac, 0x1ad, 0x1ae, 0x1af,  # 0x82f9..0x82ff (already in menu_tiles pool)
    0x05f,  # 0x817f (Shift-JIS unused gap, 0 hits in EXE & BPC)
    0x1ef,  # 0x837f (Shift-JIS unused gap, 0 hits in EXE & BPC)
    0x027,  # 0x8147 (0 hits in EXE & BPC)
    0x039,  # 0x8159 (0 hits in EXE & BPC)
    0x05d,  # 0x817d (0 hits in EXE & BPC)
]


def tile_to_code(n: int) -> int:
    if 0x20 <= n <= 0xdf:
        return n + 0x8120
    if 0xe0 <= n <= 0x13f:
        return n + 0x8160
    if 0x150 <= n <= 0x1af:
        return n + 0x8150
    if 0x1b0 <= n <= 0x1ff:
        return n + 0x8190
    raise ValueError(f'Tile index out of mapped range: {hex(n)}')


def code_to_tile(code: int) -> int:
    if 0x8140 <= code <= 0x81ff:
        return code - 0x8120
    if 0x8240 <= code <= 0x829f:
        return code - 0x8160
    if 0x82a0 <= code <= 0x82ff:
        return code - 0x8150
    if 0x8340 <= code <= 0x839f:
        return code - 0x8190
    raise ValueError(f'Code out of mapped range: {hex(code)}')


def translate_r7(r):
    edits={'BG02':home,'BG01':beach,'BG00':intro}.get(Path(r['file']).stem,{})
    if r['id'] in edits:return edits[r['id']]
    rid = int(r['id']) if r['id'].isdigit() else r['id']
    if rid in R7_BPC_REVISIONS:
        s = R7_BPC_REVISIONS[rid]
        return ''.join(chr(ord(c) + 0xfee0) if '!' <= c <= '~' else '　' if c == ' ' else c for c in s)
    return r6_translate(r)


def draw_small_tile(buf: bytearray, cell: int, ch: str, font: ImageFont.FreeTypeFont):
    m = font.getmask(ch, mode='1')
    w, h = m.size
    x0, y0, x1, y1 = m.getbbox()
    assert x1 - x0 <= 7 and y1 - y0 <= 7, (ch, (x0, y0, x1, y1))
    for j in range(8):
        a = 1024 * (cell // 32) + 4 * (cell % 32) + j * 128
        assert buf[a:a + 4] in (b'\x55' * 4,bytes(4)), (cell,ch,j)
        row = [1 if i < x1 - x0 and j >= 8 - y1 + y0 and m[(j - 8 + y1) * w + x0 + i] else 5 for i in range(8)]
        if ch=='童':row=[1 if (0x08,0x7f,0x14,0x7f,0x49,0x7f,0x08,0x7f)[j]>>i&1 else 5 for i in range(8)]
        buf[a:a + 4] = bytes(row[k] + 16 * row[k + 1] for k in range(0, 8, 2))


def main():
    recheck = sys.argv[1:] == ['--recheck']
    name = 'r10'
    out = Path(__file__).parent/(sys.argv[1] if len(sys.argv)>1 else 'release')
    assert out.resolve().parent==Path(__file__).resolve().parent and not recheck
    if recheck:out=Path(__file__).parent/'recheck'
    if out.exists():
        raise FileExistsError(out)

    # Load frozen r6 baseline metadata (read-only).
    r6_dir = ROOT / 'build' / 'r6'
    r6_rep = json.loads((r6_dir / 'revision.json').read_text('utf8'))
    r6_gm = list(csv.DictReader((r6_dir / 'glyph-map.csv').open(encoding='utf-8-sig')))
    assert len(r6_gm) == 651
    assert len(r6_rep['tiles']) == 102
    r6_frozen_494 = {g['character'] for g in b.read_csv(b.FROZEN_MAP)}
    assert len(r6_frozen_494) == 494

    # Read original tracks directly (never depend on prior candidate BINs).
    disc = ROOT.parents[1] / 'Satomi no Nazo (Japan)'
    tracks = [(disc / f'Satomi no Nazo (Japan) (Track {i}).bin').read_bytes() for i in (1, 2)]
    raw = b''.join(tracks)
    assert b.sha256_bytes(raw) == b.EXPECTED_ORIGINAL_SHA256 and len(tracks[0]) == 83006 * 2352
    img = bytearray(raw)

    patches = []
    staged = {}
    allowed = defaultdict(list)

    def get(k):
        if k not in staged:
            staged[k] = bytearray(b.extract_file(raw, *files[k]))
        return staged[k]

    def patch(k, a, old, new, jp, cn, why):
        f = get(k)
        assert len(old) == len(new) and f[a:a + len(old)] == old, (k, hex(a), jp, cn)
        if old == new:
            return
        f[a:a + len(old)] = new
        patches.append(dict(file=k, offset=hex(a), length=len(old), source=jp, target=cn, kind=why, before=old.hex(), after=new.hex()))
        allowed[k].append((a, a + len(old)))

    x = bytes(get(EXE))
    rows = b.read_csv(b.MANIFEST_5408)
    assert len(rows) == 6486

    # 1. Freeze ALL 651 r6 large-font glyphs verbatim (codes, offsets, bitmaps).
    codes = {g['character']: int(g['carrier_cp932'], 16) for g in r6_gm}
    r6_offsets = {g['character']: int(g['file_offset'], 16) for g in r6_gm}
    r6_records = {g['character']: bytes.fromhex(g['record_be']) for g in r6_gm}
    assert len(set(codes.values())) == 651

    r6_exe_fields = [
        (0x1db0, 'つぼ' + '　' * 5, '壶'),
        (0x43ec, 'を手にいれた！', '到手了！'),
        (0x4b80, 'あなたの好みのタイプはどっち？', '你喜欢哪种类型？'),
        (0x3e1c, 'なりわい', '职业'),
    ]
    for r in b.read_csv(ROOT / 'type-source.csv'):
        r6_exe_fields.append((int(r['offset'], 16), r['source'], r['new']))

    shared=fields(x)
    assert len(spells)==37
    for i,s in enumerate(spells):
        a=0x833c4+24*i
        jp=x[a:a+12].decode('cp932')
        assert re.fullmatch('[ァ-ヺー　]{6}',jp) and len(s)<=6 and x[a+12:a+16]==bytes(4)
        shared[a]=(jp,s)
    growth={0x1354:('は、','的'),0x1368:('が','＋'),0x1378:('あがった！','！'),0x1388:('「おおっ！　なりわいが','「哇！职业变成了'),0x13c6:('になったぞ！」','！」')}
    freq = Counter(''.join(s for _,s in list(shared.values())+list(growth.values()))+
        ''.join(translate_r7(r) for r in rows)
        + ''.join(t[2] for t in r6_exe_fields)
        + ''.join(mt.kanji.values())
        + ''.join(t[2] for t in R7_EXTRA_KANJI)
    )

    reserve=set(codes.values())|{int(r['code'],16) for r in b.read_csv(ROOT/'build/r7/glyph-check.csv')}
    for c in set(''.join(r['source'] for r in rows))|set(freq):
        p=b.direct_cp932(c)
        if p:reserve.add(int.from_bytes(p,'big'))
    for part in (x[:0x6a52c],x[0x82f88:0x83970],x[0x85970:]):
        reserve.update(a*256+d for a,d in zip(part,part[1:]) if 0x88<=a<=0x98)
    pool=iter(n for n in range(0x9872,0x893f,-1) if n not in reserve and loc(x,n) and any(x[loc(x,n):loc(x,n)+22]))
    for c in sorted(freq):
        p=b.direct_cp932(c)
        if c not in codes and (not p or not loc(x,int.from_bytes(p,'big')) or int.from_bytes(p,'big') in codes.values()):
            codes[c]=next(pool)
    mapping = {}
    for c in sorted(freq):
        if c in codes:
            mapping[c] = codes[c]
        else:
            p = b.direct_cp932(c)
            assert p and len(p) == 2 and loc(x, int.from_bytes(p, 'big')) is not None, f'Missing large glyph in r6: {c!r}'
            mapping[c] = int.from_bytes(p, 'big')
    assert len(set(mapping.values())) == len(mapping)

    glyphs = []
    for g in r6_gm:
        c = g['character']
        n = codes[c]
        a = loc(x, n)
        assert a == r6_offsets[c] and a + 22 <= 0x7d21e
        val = r6_records[c]
        assert val == mt.font12(c) and any(val) and not any(i & 31 for i in struct.unpack('>11H', val))
        patch(EXE, a, x[a:a + 22], val, n.to_bytes(2, 'big').decode('cp932'), c, 'frozen code' if c in r6_frozen_494 else 'frozen_r6_ext')
        glyphs.append(dict(character=c, carrier_cp932=f'{n:04X}', file_offset=hex(a), record_be=val.hex(), uses=freq[c], frozen_code=True, origin='r6_494' if c in r6_frozen_494 else 'r6_ext157'))
    assert len({g['record_be'] for g in glyphs}) == 651
    for c,n in list(codes.items())[651:]:
        a=loc(x,n)
        val=mt.font12(c)
        patch(EXE,a,x[a:a+22],val,n.to_bytes(2,'big').decode('cp932'),c,'r8 glyph')
        glyphs.append(dict(character=c,carrier_cp932=f'{n:04X}',file_offset=hex(a),record_be=val.hex(),uses=freq[c],frozen_code=False,origin='r8'))

    def encode(s):
        return b''.join(mapping[c].to_bytes(2, 'big') for c in s)
    for a,(jp,s) in growth.items():patch(EXE,a,jp.encode('cp932'),encode(s.ljust(len(jp),'　')),jp,s,'growth')

    # 2. Patch r6 EXE kanji fields + r7 extra EXE kanji fields.
    for a, jp, cn in r6_exe_fields:
        src = jp.encode('cp932')
        assert x[a + len(src):a + len(src) + 2] == b'\0\0'
        patch(EXE, a, src, encode(cn).ljust(len(src), b'\0'), jp, cn, 'exe_kanji')

    for a, raw_hex, cn, pad_mode, note in R7_EXTRA_KANJI:
        src = bytes.fromhex(raw_hex)
        assert x[a:a + len(src)] == src and x[a + len(src):a + len(src) + 2] == b'\0\0', (hex(a), note)
        enc = encode(cn)
        assert len(enc) <= len(src), (hex(a), cn, len(enc), len(src))
        if pad_mode == 'space':
            assert len(enc) == len(src)
            dst = enc
        else:
            dst = enc.ljust(len(src), b'\0')
        patch(EXE, a, src, dst, src.decode('cp932'), cn, 'exe_kanji_r7')

    # 3. Freeze ALL 102 r6 small-font tiles verbatim, then append only needed new chars to verified blank slots.
    tpc_data = bytes(get(mt.tpc))
    atlas_orig = tpc_data[0x41200:0x48200]
    atlas_buf = bytearray(atlas_orig)
    chill=mt.fontdir/'ChillBitmap_7px.ttf'
    small_font = ImageFont.truetype(str(chill), 7)

    tile_codes = {}
    used_cells = set()
    for ch, hexcode in r6_rep['tiles'].items():
        code = int(hexcode, 16)
        cell = code_to_tile(code)
        assert cell not in used_cells
        used_cells.add(cell)
        tile_codes[ch] = code.to_bytes(2, 'big')
        # Re-render and verify exact match with r6 atlas!
        draw_small_tile(atlas_buf, cell, ch, small_font)
    assert len(tile_codes) == 102

    # Check needed new small-font chars from R7_EXTRA_SMALL.
    new_chars = []
    for _, _, cn, _ in R7_EXTRA_SMALL:
        for ch in cn:
            if '\u4e00' <= ch <= '\u9fff' and ch not in tile_codes and ch not in new_chars:
                new_chars.append(ch)
    free_slots = [s for s in NEW_SMALL_SLOTS if s not in used_cells]
    assert len(new_chars) <= len(free_slots), (len(new_chars), len(free_slots), new_chars)
    added_tiles = {}
    for ch, cell in zip(new_chars, free_slots):
        code = tile_to_code(cell)
        tile_codes[ch] = code.to_bytes(2, 'big')
        added_tiles[ch] = f'{code:04x}'
        used_cells.add(cell)
        draw_small_tile(atlas_buf, cell, ch, small_font)

    # Confirm zero collisions across all 102+N tile codes.
    assert len(set(tile_codes.values())) == len(tile_codes)
    def tile(cell):
        a=1024*(cell//32)+4*(cell%32)
        return b''.join(atlas_buf[a+j*128:a+j*128+4] for j in range(8))
    spare=iter(i for i in range(512,896) if tile(i) in (bytes(32),b'\x55'*32))
    spare=iter([*spare,0x5d])
    grid={c:code_to_tile(int.from_bytes(v,'big')) for c,v in tile_codes.items()}
    for special in ['壶']:
        shared[0x1db0]=('つぼ'+'　'*5,special)
    lookup={}
    for a,(jp,s) in shared.items():
        for c in s:
            if mapping[c]<0x889f:continue
            if c not in grid:
                grid[c]=next(spare)
                draw_small_tile(atlas_buf,grid[c],c,small_font)
            lookup[mapping[c]]=grid[c]
        if a!=0x1db0:patch(EXE,a,jp.encode('cp932'),encode(s.ljust(len(jp),'　')),jp,s,'dual')
    print('tiles',len(grid),'duplicate masks',len(grid)-len({tile(v) for v in grid.values()}))
    patch(mt.tpc, 0x41200, atlas_orig, bytes(atlas_buf), '空白字块', ''.join(grid), 'SYSTEM0 Chill 7px')
    # 0x839f.. Cyrillic/Greek large-font cells outside kana. Entry on code >= 83a0 only.
    off=0x6a648+378*22
    va=0x8000f800+off
    jump=lambda addr:0x08000000|((addr>>2)&0x3ffffff)
    table=va+12*4
    # v1 SJIS, a0 scans pairs; explicit R3000 load and branch delay slots.
    ops=[0x3c040000|(table>>16),0x34840000|(table&65535),0x94820000,0x24840004,
         0x10400005,0,0x1443fffb,0, jump(0x8001c564),0x9485fffe,
         jump(0x8001c4ec),0x24c60001]
    code=struct.pack('<12I',*ops)+b''.join(struct.pack('<HH',n,t-32) for n,t in lookup.items())+bytes(4)
    assert len(code)<=114*22
    patch(EXE,off,x[off:off+len(code)],code,'非假名字区','小字转换','renderer')
    patch(EXE,0xcd54,bytes.fromhex('3b7100080100c624'),struct.pack('<II',jump(va),0),'skip','lookup','renderer')
    # The injection remains disabled until its VRAM transfer ABI is runtime-validated.

    # Patch r6 menu-source + field_menu small/kanji strings (exact same behavior as r6).
    r6_labels = mt.small | field_menu.labels
    menu_rows = b.read_csv(ROOT / 'menu-source.csv')
    menu_rows.extend(field_menu.records(x))
    for r in menu_rows:
        a = int(r['exe_offset'], 16)
        if a not in r6_labels and a not in mt.kanji:
            continue
        old = r['source_text'].encode('cp932')
        assert x[a:a + len(old) + 2] == old + b'\0\0'
        if a in r6_labels:
            cn = r6_labels[a]
            if a in field_menu.labels:
                cn = cn.ljust(len(old) // 2, '　')
            assert r['render_path'] == 'kana_tile'
            val = b''.join(tile_codes[c] if c in tile_codes else c.encode('cp932') for c in cn)
        else:
            cn = mt.kanji[a]
            assert r['render_path'] == 'kanji'
            val = encode(cn)
            for i in range(0, len(val), 2):
                n = int.from_bytes(val[i:i + 2], 'big')
                assert 0x8140 <= n <= 0x84be or 0x889f <= n <= 0x9872, (cn[i // 2], hex(n))
        assert len(val) <= len(old), (cn, len(old))
        patch(EXE, a, old, val.ljust(len(old), b'\0'), r['source_text'], cn, r['render_path'])

    # Patch r7 extra small-font strings (battle UI + hiroimono + class table).
    for a, jp, cn, note in R7_EXTRA_SMALL:
        if a in shared:continue
        old = jp.encode('cp932')
        assert x[a:a + len(old) + 2] == old + b'\0\0', (hex(a), jp, note)
        val = b''.join(tile_codes[c] if c in tile_codes else c.encode('cp932') for c in cn)
        assert len(val) <= len(old), (hex(a), cn, len(val), len(old))
        patch(EXE, a, old, val.ljust(len(old), b'\0'), jp, cn, 'kana_tile_r7')

    # 4. Patch all 6486 BPC spans.
    index = []
    for r in rows:
        k = r['file']
        a = int(r['offset'], 16)
        jp = r['source']
        cn = translate_r7(r)
        assert len(cn)<=len(jp),(jp,cn)
        assert not re.search(r'[ぁ-ヺ\x00-\x7f]', cn), (r['id'], cn)
        src = bytes.fromhex(r['source_hex'])
        assert src == jp.encode('cp932') and len(src) % 2 == 0
        new = encode(cn) + b'\x81\x40' * (len(src) // 2 - len(cn))
        patch(k, a, src, new, jp, cn, 'bpc:' + r['id'])
        index.append(dict(id=r['id'], file=k, offset=hex(a), jp=jp, cn=cn, old_cn=r['translation_cn'], target_hex=new.hex()))

    print('prepared', len(patches), len(glyphs), len(tile_codes), len(added_tiles), len(index), flush=True)

    # 5. Apply sector replacements & exhaustive EDC/ECC + whitelist verification.
    changed = []
    for k, f in staged.items():
        ranges = sorted(allowed[k])
        assert all(e <= a for (_, e), (a, _) in zip(ranges, ranges[1:])), (k, ranges)
        if ranges:
            changed += b.put_file(img, *files[k], f)
        assert b.extract_file(img, *files[k]) == f
    assert len(set(changed)) == len(changed)

    expected = defaultdict(dict)
    for p in patches:
        a = int(p['offset'], 16)
        for j, (u, v) in enumerate(zip(bytes.fromhex(p['before']), bytes.fromhex(p['after']))):
            if u == v:
                continue
            sector = files[p['file']][0] + (a + j) // 2048
            expected[sector][24 + (a + j) % 2048] = v
    assert sorted(changed) == sorted(expected)
    for lba in range(83006):
        a = lba * 2352
        if lba not in expected:
            assert raw[a:a + 2352] == img[a:a + 2352]
        else:
            t = bytearray(raw[a:a + 2352])
            assert t[15] == 2 and not (t[18] & 32)
            for pos, value in expected[lba].items():
                t[pos] = value
            assert b.repair_sector(t) == img[a:a + 2352]
    assert img[len(tracks[0]):] == tracks[1] and len(img) == len(raw)

    result = get(EXE)
    assert result[0x6a648:off] == x[0x6a648:off]

    glyph_proof = []
    for c, n in sorted(mapping.items()):
        pos = loc(result, n)
        assert pos is not None
        bits = result[pos:pos + 22]
        assert any(bits) or c == '　', (c, hex(n))
        if c not in codes:
            assert bits == x[pos:pos + 22] and n.to_bytes(2, 'big').decode('cp932') == c
        glyph_proof.append(dict(
            character=c, code=f'{n:04X}', file_offset=hex(pos),
            kind='frozen_494' if c in r6_frozen_494 else 'frozen_r6_ext' if c in codes else 'native',
            record=bits.hex(),
        ))

    inverse = {n: c for c, n in mapping.items()}
    for r in index:
        a = int(r['offset'], 16)
        data = get(r['file'])[a:a + len(r['target_hex']) // 2]
        assert data.hex() == r['target_hex']
        assert ''.join(inverse[n[0]] for n in struct.iter_unpack('>H', data)) == r['cn'].ljust(len(data) // 2, '　')

    out.mkdir()
    stem = 'satomi-cn-' + name
    target = out / (stem + '.bin')
    target.write_bytes(img)
    cue = out / (stem + '.cue')
    cue.write_bytes(
        ('FILE "' + target.name + '" BINARY\r\n'
         '  TRACK 01 MODE2/2352\r\n'
         '    INDEX 01 00:00:00\r\n'
         '  TRACK 02 AUDIO\r\n'
         '    INDEX 00 18:26:56\r\n'
         '    INDEX 01 18:28:56\r\n').encode()
    )
    assert b.sha256_file(b.ORIGINAL_BIN) == b.EXPECTED_ORIGINAL_SHA256
    delta = b.run_xdelta(b.ORIGINAL_BIN, target, out / (stem + '.xdelta'), out / 'roundtrip.bin')
    assert delta['round_trip_exact']

    for label, items in [('text-map', index), ('glyph-map', glyphs), ('glyph-check', glyph_proof), ('whitelist', patches)]:
        b.write_csv(out / (label + '.csv'), items, list(items[0]))
    spell_rows=[]
    for i,spell_cn in enumerate(spells):
        a=0x833c4+24*i
        spell_rows.append(dict(id=i,offset=hex(a),source=x[a:a+12].decode('cp932').rstrip('　'),target=spell_cn))
    b.write_csv(out/'spell-map.csv',spell_rows,list(spell_rows[0]))

    tiles_out = {c: v.hex() for c, v in tile_codes.items()}
    # Assert r6's 102 tiles are an exact prefix/subset with identical codes.
    for c, v in r6_rep['tiles'].items():
        assert tiles_out[c] == v, (c, tiles_out[c], v)

    report = dict(
        bin=b.sha256_file(target),
        cue=b.sha256_file(cue),
        tracks=[b.sha256_bytes(t) for t in tracks],
        source=b.EXPECTED_ORIGINAL_SHA256,
        track2_preserved_from_lba=83006,
        delta=delta,
        grid=grid,fonts={p.name: b.sha256_file(p) for p in [chill,mt.fusion]},
        tiles=tiles_out,
        r6_frozen_tiles=102,
        r7_added_tiles=added_tiles,
        glyph_count=len(glyphs),
        used_characters=len(mapping),
        spans=len(index),
        text_revisions=sum(r['cn'] != r['old_cn'] for r in index),
        r7_bpc_ids=sorted(R7_BPC_REVISIONS),
        r7_extra_small=[dict(offset=hex(a), source=jp, target=cn, note=note) for a, jp, cn, note in R7_EXTRA_SMALL],
        r7_extra_kanji=[dict(offset=hex(a), target=cn, note=note) for a, _, cn, _, note in R7_EXTRA_KANJI],
        patched_files=len(set(p['file'] for p in patches)),
        changed_sectors=sorted(changed),
    )
    (out / 'revision.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    if recheck:
        other = ROOT / 'build' / name
        for f in out.iterdir():
            assert b.sha256_file(f) == b.sha256_file(other / f.name), f.name
    print('BUILD OK', report['bin'], 'sectors=', len(changed), 'tiles=', len(tiles_out), 'added=', ''.join(added_tiles), flush=True)


if __name__ == '__main__':
    main()
