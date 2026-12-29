"""Instrument existing muted r7 replay at frame boundaries. No emulated memory writes."""
from accept_card import *
import inspect,ctypes as c
from run_r7_verify import *
import struct
base=ROOT/'runs/r7_accept_walk'
known={'post_letter':'39b285e1b8d60effb854007c21545802378ecbd7228a80ff2c791174e1b25dfd','dojo':'62a52e0a2fd9ed1ed2811173908c5dd8ec5273e21184cebe8b4ad3204172f0d0'}
def log_step(lib,out,i,total,snaps):
    if not i%10 or i==total or i in snaps:
        ram=lib.retro_get_memory_data(2)
        with (out/'track.tsv').open('a') as f:
            fields=[*struct.unpack('<6H',c.string_at(ram+0x1bfc50,12)),*struct.unpack('<2H',c.string_at(ram+0xb70e8,4)),*struct.unpack('<4H',c.string_at(ram+0x1b5dae,8)),*struct.unpack('<4H',c.string_at(ram+0x1b5ecc,8))]
            f.write('\t'.join(map(str,[i]+fields))+'\n')
        if i in snaps or i==total:
            (out/f'{i}.ram').write_bytes(c.string_at(ram,2097152))
src=inspect.getsource(rv.run_pcsx)
assert src.count('lib.retro_run()')==1
exec(src.replace('lib.retro_run()', 'lib.retro_run(); log_step(lib,out,i,total,snap_set)'))
def play(name,prev,dsl,snap='',every='0'):
    assert all(re.fullmatch('[a-zA-Z0-9_-]+',s) for s in (name,prev))
    if not base.exists():init(base)
    assert sha(base/'test.bin')==BIN and sha(base/'test.cue')==sha(LIVE/'test.cue')
    st=(LIVE if prev in known else base)/(prev+'.state')
    assert sha(st)==(known[prev] if prev in known else json.loads((base/(prev+'.json')).read_text('utf8'))['output_sha'])
    dest=base/(name+'.state')
    assert not dest.exists()
    t,s=rv.parse_dsl(dsl)
    frames=list(map(int,filter(None,snap.split(','))))
    h=run_pcsx(base,name,t,s,snaps=frames,every=int(every),state_in=st,save_state_out=dest)
    save_json(base/(name+'.json'),dict(bin=BIN,input_sha=sha(st),output_sha=sha(dest),args=[name,prev,dsl,snap,every],total=t))
    log=np.loadtxt(base/'out'/name/'track.tsv',dtype=int)
    print(log[::max(len(log)//9,1),:10],log[-1])
if __name__=='__main__':play(*sys.argv[1:])
