from inspect13 import *
import shutil,subprocess
if not __debug__:raise ValueError
v=sys.argv[1]
root=P(v+'-card')
root.mkdir()
for path in ('work','refs/pcsx'):(root/path).mkdir(parents=True)
for src,dst in [('work/scph5500.bin','work'),('work/pcsx_rearmed_libretro.dll','refs/pcsx'),(D/'runs/mcprobe_save_b/play_satomi.py','play_satomi.py')]:
 shutil.copyfile(src,(root/dst/P(src).name) if (root/dst).is_dir() else root/dst)
stem=f'satomi-cn-{v}'
for ext in ('cue','bin'):shutil.copyfile(P(v)/(stem+'.'+ext),root/(stem+'.'+ext))
BIN=json.loads((P(v)/'build.json').read_text())['bin']
assert b.sha256_file(root/(stem+'.bin'))==BIN
card=root/'work/pcsx-card1.mcd'
rec=dict(bin=BIN,stages={})
def run(name,end,keys,snaps):
 args=[sys.executable,'-B','play_satomi.py','1',name,str(end),'--every','500','--keys',keys,'--bin',stem+'.cue','--snap',','.join(map(str,snaps))]
 before=b.sha256_file(card) if card.exists() else None
 with (root/(name+'.log')).open('wb') as f:
  pr=subprocess.Popen(args,cwd=root,stdout=f,stderr=subprocess.STDOUT,env=dict(__import__('os').environ,TEMP=str(root.resolve()),TMP=str(root.resolve())))
  assert pr.wait()==0
 assert card.stat().st_size==131072 and not list(root.rglob('*.state'))
 shutil.copyfile(card,root/(name+'.mcd'))
 rec['stages'][name]=dict(pid=pr.pid,status=pr.returncode,before=before,after=b.sha256_file(card),cmd=args[1:])
 (root/'sessions.json').write_text(json.dumps(rec,indent=2))
 print(name,pr.pid,b.sha256_file(card),flush=True)
run('blank',0,'',[])
args=json.loads((D/'routes.json').read_text())['r6']['cmd']
run('write',14700,args[args.index('--keys')+1]+',A/14100/14110/20/5,A/14400/14410/20/5',[3800,9760,10200,10240,13699,13850,14000,14100,14300,14400,14500,14700])
run('read',7300,'start/300/1600/80/5,down/1500/1510/20/4,A/1600/1610/20/5,A/2100/2110/20/5,A/2400/2410/20/5,X/7050/7060/20/5,A/7160/7170/20/5',[1500,1600,2000,2100,2300,2400,2600,3000,7000,7150,7300])
check=(D/'check_accept_card.py').read_text()
check=check[:check.index('from accept_card')] + """
from pathlib import Path
ROOT=Path(r'"""+str(D)+"""')
root=Path('"""+str(root)+"""')
BIN='"""+BIN+"""'
import build_candidate as rv
rv.sha=rv.sha256_file
rv.BIOS_SHA='9c0421858e217805f4abe18698afea8d5aa36ff0727eb8484944e00eb5e7eadb'
rv.CORE_SHA='111c15c26e01b9ae989f23d176c8bbb604969ece8a53bc4de85dd0503faed1be'
def save_json(p,obj):p.write_text(json.dumps(obj,indent=2))
"""+check[check.index('sessions=json'):].replace("root/'test.bin'","root/'"+stem+".bin'").replace('min(x),min(y),max(x),max(y)','x.min(initial=256),y.min(initial=240),x.max(initial=0),y.max(initial=0)')
P('check'+v+'.py').write_text(check)
exec(check)
