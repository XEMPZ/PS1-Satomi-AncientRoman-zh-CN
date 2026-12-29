from pathlib import Path as P
import sys,shutil,subprocess,json,hashlib
root=P(__file__).resolve().parent
v=root.parent/'Satomi_validation'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def replay(src,name,end,snaps,every='100',custom_keys=None):
    d=root/'runs'/name
    d.mkdir(parents=True,exist_ok=False)
    refs=['refs/pcsx/pcsx_rearmed_libretro.dll','work/scph5500.bin','play_satomi.py']
    for p in refs:
        (d/p).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(v/p,d/p)
    hashes={p:sha(d/p) for p in refs}
    assert hashes[refs[0]]=='111c15c26e01b9ae989f23d176c8bbb604969ece8a53bc4de85dd0503faed1be'
    shutil.copyfile(src,d/'test.bin')
    cue=(root/'build/satomi-cn-merged-20261226/satomi-cn-merged.cue').read_bytes()
    (d/'test.cue').write_bytes(cue.replace(b'satomi-cn-merged.bin',b'test.bin'))
    hashes.update({p:sha(d/p) for p in ('test.bin','test.cue')})
    keys='start/300/1600/80/5,A/1600/2200/70/5,down/2250/2395/20/4,right/2450/2595/20/4,A/2660/2670/80/5,down/2800/2945/20/4,right/3000/3145/20/4,A/3220/3230/80/5,down/3350/3495/20/4,right/3550/3695/20/4,A/3780/3790/80/5,A/3900/'+str(max(end,6000))+'/70/5'
    cmd=['play_satomi.py','1','cold',str(end),'--every','100','--keys',keys,'--bin','test.cue','--snap',snaps]
    cmd[cmd.index('--every')+1]=str(every)
    if custom_keys:cmd[cmd.index('--keys')+1]=custom_keys
    (d/'context.json').write_text(json.dumps(dict(sha256=hashes,cmd=cmd),indent=2))
    with (d/'run.log').open('wb') as f:subprocess.run([sys.executable,'-B',*cmd],cwd=d,stdout=f,stderr=subprocess.STDOUT,check=True)
    assert sha(d/'test.bin')==hashes['test.bin']
    print(name,hashes['test.bin'],end)
if __name__=='__main__': replay(P(sys.argv[1]),sys.argv[2],int(sys.argv[3]),sys.argv[4],*sys.argv[5:])
