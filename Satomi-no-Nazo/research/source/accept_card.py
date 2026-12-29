"""Reproduce the shared 128 KiB card test in a new local folder. No states."""
import json, shutil, subprocess, sys, re
from pathlib import Path
import run_r7_verify as rv
if not __debug__: raise RuntimeError('Do not run with -O')
ROOT=rv.ROOT
BIN='25f8cebc7e1020474c12c7eb995fd952799ffa64dd7542efa14845458c319a6e'
LIVE=ROOT/'runs/r7_final_live'
def init(root):
    root.mkdir()
    for name,key in [('test.bin',BIN),('test.cue','a84858c9e3d0dfd2390dcca4665bab2ef7df02469421732f8ab332f0b977ca42'),('refs/pcsx/pcsx_rearmed_libretro.dll',rv.CORE_SHA),('work/scph5500.bin',rv.BIOS_SHA)]:
        dest=root/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(LIVE/name,dest)
        assert rv.sha(dest)==key
def save_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def main(tag):
    assert re.fullmatch('[A-Za-z0-9_-]+',tag)
    root=ROOT/'runs'/tag
    init(root)
    play=root/'play_satomi.py'
    shutil.copyfile(ROOT/'runs/mcprobe_save_b/play_satomi.py',play)
    card=root/'work/pcsx-card1.mcd'
    rec={'bin':rv.sha(root/'test.bin'),'runner':rv.sha(play),'stages':{}}
    def run(name,end,keys,snaps):
        cmd=[sys.executable,'-B','play_satomi.py','1',name,str(end),'--every','500','--keys',keys,'--bin','test.cue','--snap',','.join(map(str,snaps))]
        before=rv.sha(card) if card.exists() else None
        assert not list(root.rglob('*.state')) and rv.sha(root/'test.bin')==BIN
        with (root/(name+'.log')).open('wb') as log:
            proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT)
            if proc.wait()!=0: raise RuntimeError(f'{name} failed, inspect {name}.log')
        assert card.stat().st_size==131072 and card.read_bytes()[:2]==b'MC'
        shutil.copyfile(card,root/(name+'.mcd'))
        rec['stages'][name]=dict(pid=proc.pid,status=proc.returncode,before=before,after=rv.sha(card),cmd=cmd[1:])
        save_json(root/'sessions.json',rec)
        print(name,proc.pid,rv.sha(card),flush=True)
    run('blank',0,'',[])
    args=json.loads((ROOT/'routes.json').read_text('utf8'))['r6']['cmd']
    run('write',14700,args[args.index('--keys')+1]+',A/14100/14110/20/5,A/14400/14410/20/5',[3800,9760,10200,10240,13699,13850,14000,14100,14300,14400,14500,14700])
    run('read',7300,'start/300/1600/80/5,down/1500/1510/20/4,A/1600/1610/20/5,A/2100/2110/20/5,A/2400/2410/20/5,X/7050/7060/20/5,A/7160/7170/20/5',[1500,1600,2000,2100,2300,2400,2600,3000,7000,7150,7300])
    a,b,c=[(root/(s+'.mcd')).read_bytes() for s in ('blank','write','read')]
    assert a!=b==c
    rec['diff_per_block']=[sum(x!=y for x,y in zip(a[i:i+8192],b[i:i+8192])) for i in range(0,len(a),8192)]
    save_json(root/'sessions.json',rec)
    print(rec['diff_per_block'])
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'r7_accept_card')
