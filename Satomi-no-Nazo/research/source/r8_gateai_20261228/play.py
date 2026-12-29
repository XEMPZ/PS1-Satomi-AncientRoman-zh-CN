import os,sys,inspect,shutil,json
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
import accept_card as ac,accept_walk as aw,accept_win as win
src=base/sys.argv[1] if sys.argv[1]!='final' else base.parent/'build/r8'
ac.BIN=json.loads((src/'revision.json').read_text('utf8'))['bin']
def init(path):
    path.mkdir()
    for name in ('refs/pcsx/pcsx_rearmed_libretro.dll','work/scph5500.bin','test.cue'):
        (path/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(ac.LIVE/name,path/name)
    shutil.copyfile(src/'satomi-cn-r8.bin',path/'test.bin')
    assert (path/'test.cue').read_bytes()==(src/'satomi-cn-r8.cue').read_bytes().replace(b'satomi-cn-r8.bin',b'test.bin')
    assert ac.rv.sha(path/'test.bin')==ac.BIN
tag=sys.argv[2]
assert tag.isascii() and tag.isalnum()
dest=base/tag
if tag.startswith('card'):
    ac.init=init
    exec(inspect.getsource(ac.main).replace("ROOT/'runs'/tag","ROOT/'r8_gateai_20261228'/tag"),vars(ac))
    ac.main(tag)
elif tag=='card':
    import subprocess
    import run_r7_verify as rv
    from accept_card import save_json
    init(dest)
    shutil.copyfile(ac.LIVE/'play_satomi.py',dest/'play_satomi.py')
    runner=dest/'play_satomi.py'
    text=runner.read_text('utf8').replace('b"shared"','b"shared"')
    runner.write_text(text,encoding='utf8')
    card=dest/'work/pcsx-card1.mcd'
    keys=json.loads((base.parent/'routes.json').read_text('utf8'))['r6']['cmd']
    spec=keys[keys.index('--keys')+1]
    sessions={'bin':ac.BIN,'stages':{}}
    for name,end,seq,snaps in [('blank',0,'',[]),('write',14700,spec+',A/14100/14110/20/5,A/14400/14410/20/5',[3800,9760,10200,10240,13699,13850,14000,14100,14300,14400,14500,14700]),('read',7300,'start/300/1600/80/5,down/1500/1510/20/4,A/1600/1610/20/5,A/2100/2110/20/5,A/2400/2410/20/5,X/7050/7060/20/5,A/7160/7170/20/5',[1500,1600,2000,2100,2300,2400,2600,3000,7000,7150,7300])]:
        cmd=[sys.executable,'-B','play_satomi.py','1',name,str(end),'--every','500','--keys',seq,'--bin','test.cue','--snap',','.join(map(str,snaps))]
        with (dest/(name+'.log')).open('wb') as f:subprocess.run(cmd,cwd=dest,stdout=f,stderr=subprocess.STDOUT,check=True)
        assert card.exists() and card.stat().st_size==131072 and card.read_bytes()[:2]==b'MC'
        shutil.copyfile(card,dest/(name+'.mcd'))
        sessions['stages'][name]=dict(cmd=cmd[1:],sha=rv.sha(card))
        save_json(dest/'sessions.json',sessions)
    assert (dest/'blank.mcd').read_bytes()!=(dest/'write.mcd').read_bytes()==(dest/'read.mcd').read_bytes()
else:
    init(dest)
    end,seg,shots=win.route()
    shots.update({str(i):i for i in [1300,1500,2200,2590,2720,3200,3300,4300,5300,7300,9000,9760,9900,17300,18000,18500]})
    ac.save_json(dest/'frames.json',shots)
    ac.save_json(dest/'inputs.json',[[a,b,sorted(s)] for a,b,s in seg])
    step=aw.log_step
    def log(lib,out,i,total,snaps):
        step(lib,out,i,total,snaps)
        if i in snaps:(out/f'{i}.vram').write_bytes(aw.c.string_at(lib.roman_vram(),1048576))
    aw.log_step=log
    os.chdir(dest)
    aw.run_pcsx(Path('.'),'cold',end,seg,snaps=list(shots.values()))
