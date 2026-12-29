"""Final clean cold-boot runtime verification suite for polished r7 (25f8cebc...)."""
import json
import shutil
import subprocess
import sys
import run_r7_verify as rv

ROOT = rv.ROOT
VAL = rv.VAL
r7_bin = ROOT / 'build/r7/satomi-cn-r7.bin'
r7_rep = json.loads((ROOT / 'build/r7/revision.json').read_text('utf8'))
assert rv.sha(r7_bin) == r7_rep['bin']

# 1. Standard r6 cold-boot gate on final r7 + 18-group/73-glyph pixel check
gate = ROOT / 'runs/r7_final_gate'
if not gate.exists():
    subprocess.run([sys.executable, '-X', 'utf8', 'run_route.py', 'r6', str(r7_bin), 'r7_final_gate'], check=True)
subprocess.run([sys.executable, '-X', 'utf8', 'verify_frames_r7.py', 'r7_final_gate', 'r7'], check=True)

# 2. Clean isolated live dir (ZERO old states from draft or r6!)
live = ROOT / 'runs/r7_final_live'
if live.exists():
    raise FileExistsError(live)
(live / 'refs/pcsx').mkdir(parents=True)
(live / 'work').mkdir(parents=True)
shutil.copyfile(VAL / 'refs/pcsx/pcsx_rearmed_libretro.dll', live / 'refs/pcsx/pcsx_rearmed_libretro.dll')
shutil.copyfile(VAL / 'work/scph5500.bin', live / 'work/scph5500.bin')
shutil.copyfile(r7_bin, live / 'test.bin')
cue = (ROOT / 'build/r7/satomi-cn-r7.cue').read_bytes().replace(b'satomi-cn-r7.bin', b'test.bin')
(live / 'test.cue').write_bytes(cue)
assert rv.sha(live / 'test.bin') == r7_rep['bin']

ctx = dict(
    bin_sha256=rv.sha(live / 'test.bin'),
    cue_sha256=rv.sha(live / 'test.cue'),
    core_sha256=rv.sha(live / 'refs/pcsx/pcsx_rearmed_libretro.dll'),
    bios_sha256=rv.sha(live / 'work/scph5500.bin'),
    note='Final polished r7 clean cold boot from frame 0; zero old candidate/draft save states.',
)
(live / 'context.json').write_text(json.dumps(ctx, indent=2), encoding='utf8')

# 2a. Cold boot -> home letter (16400) -> finish letter (18900)
routes = json.loads((ROOT / 'routes.json').read_text('utf8'))
r6exit_keys = routes['r6exit']['cmd'][routes['r6exit']['cmd'].index('--keys') + 1]
st_home = live / 'home_letter.state'
rv.run_pcsx(live, 'cold_home', 16400, rv.parse_keys_fmt(r6exit_keys), snaps=[16400], save_state_out=st_home)

st_post = live / 'post_letter.state'
t0, s0 = rv.parse_dsl('A*5@20:2500')
rv.run_pcsx(live, 'post_letter', t0, s0, snaps=[2500], state_in=st_home, save_state_out=st_post)

# 2b. Field menu + chest omusubi bag check
t1, s1 = rv.parse_dsl('A*4@20:80,wait:10,right:60,up:180,right:120,up:120,down:35,right:300,left:22,up:20,A*4@20:80,wait:40,A:10,wait:40,X:10,wait:40,A:10,wait:40')
rv.run_pcsx(live, 'chest_bag', t1, s1, snaps=[1207], state_in=st_post)

# 2c. Walk to dojo interior in ONE continuous DSL (exact verified coordinates from v2+v3!)
dsl_dojo_walk = (
    'A*4@20:80,wait:10,right:60,up:180,right:120,up:120,'
    'down:15,left:350,right:15,up:300,left:40,up:400,'
    'right:20,up:500,down:15,right:250,up:250,'
    'down:25,right:210,down:220,left:85,up:45'  # Wait: v2 had right:20,down:250,left:80,up:40 to postbox, then v3!
)
# Exact concatenation of v2_walk_to_dojo + v3_enter_dojo (accounting for 1-frame drive boundary)
dsl_to_dojo = (
    'A*4@20:80,wait:10,right:60,up:180,right:120,up:120,'
    'down:15,left:350,right:15,up:300,left:40,up:400,'
    'right:20,up:500,down:15,right:250,up:250,'
    'right:20,down:250,left:80,up:40,'
    'wait:1,down:25,right:210,down:220,left:85,up:45'
)
t2, s2 = rv.parse_dsl(dsl_to_dojo)
st_dojo = live / 'dojo.state'
rv.run_pcsx(live, 'walk_to_dojo', t2, s2, snaps=[t2], state_in=st_post, save_state_out=st_dojo)

# 2d. Dojo dialog (是/否 + 来吧！) -> battle (空手/攻击/法术/道具/待机/未装备/无法用/濒死/普通人) -> hit spark -> defeat -> title
dsl_btl = (
    'left:25,up:45,A*5@20:200,wait:61,'
    'right:8,down:20,A*5@15:181,'
    'wait:50,B:10,wait:40,B:10,wait:40,B:10,wait:40,B:10,wait:40,'
    'X:10,wait:40,X*5@15:180,wait:300'
)
t3, s3 = rv.parse_dsl(dsl_btl)
snaps_b = [105, 110, 115, 118, 120, 125, 130, 165, 170, 175, 178, 180, 300, 600, 660, 700, 800, 920, 1200]
h1 = rv.run_pcsx(live, 'dojo_battle_1', t3, s3, snaps=snaps_b, state_in=st_dojo)
h2 = rv.run_pcsx(live, 'dojo_battle_2', t3, s3, snaps=[600, 800], state_in=st_dojo)
assert h1['600.png'] == h2['600.png'] and h1['800.png'] == h2['800.png']
print('FINAL DETERMINISM OK: 600=', h1['600.png'], '800=', h1['800.png'], flush=True)
