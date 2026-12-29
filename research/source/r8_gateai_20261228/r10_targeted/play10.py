import sys,os,inspect,shutil,json
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]))
import accept_walk as aw,accept_card as ac,accept_win as win
src,tag,end=sys.argv[1:4]
assert src.isalnum() and tag.isalnum()
d=base/tag
d.mkdir()
for name in ('refs/pcsx/pcsx_rearmed_libretro.dll','work/scph5500.bin','test.cue'):
    (d/name).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(ac.LIVE/name,d/name)
shutil.copyfile(base/src/'satomi-cn-r10.bin',d/'test.bin')
assert aw.sha(d/'test.bin')==json.loads((base/src/'revision.json').read_text('utf8'))['bin']
_,seg,shots=win.route()
os.chdir(d)
with open('sound.raw','wb') as sound,open('clock.tsv','w') as clock:
    aw.sound=sound
    aw.clock=clock
    code=aw.src.replace('return n\n','sound.write(c.string_at(data,n*4)); return n\n').replace('lib.retro_run()',"lib.retro_run();print(i,sound.tell()//4,file=clock);log_step(lib,out,i,total,snap_set)")
    exec(code,vars(aw))
    aw.run_pcsx(Path('.'),'cold',int(end),seg,snaps=list(shots.values())+list(range(1500,7000,300)),every=100)
