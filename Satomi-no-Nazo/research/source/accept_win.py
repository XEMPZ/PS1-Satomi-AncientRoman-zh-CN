"""Cold, continuous r7 run. No serialization, no card, original controller inputs only."""
from accept_card import ROOT,rv,BIN,save_json,init,LIVE
from accept_walk import run_pcsx
import json,re,sys

def route():
    cmd=json.loads((ROOT/'routes.json').read_text('utf8'))['r6exit']['cmd']
    keys=cmd[cmd.index('--keys')+1]
    seg=rv.parse_keys_fmt(keys)
    at=16401
    shots={str(i):i for i in (3800,10200,10240,16400)}
    spec=[dict(name='post_letter',dsl='A*5@20:2500',frames=[2500])]
    spec+=json.loads((ROOT/'r7_win.json').read_text('utf8'))
    # Each old segment ran through total inclusive. Its last frame has no button.
    for s in spec:
        total,items=rv.parse_dsl(s['dsl'])
        assert total==s['frames'][-1]
        seg.extend((at+i,at+j,k) for i,j,k in items)
        for i in s['frames']:
            shots[s['name']+'/'+str(i)]=at+i
        at+=total+1
    return at-1,seg,shots

def play(tag):
    assert re.fullmatch('[a-zA-Z0-9_-]+',tag)
    dest=ROOT/'runs'/tag
    init(dest)
    end,seg,shots=route()
    save_json(dest/'frames.json',shots)
    save_json(dest/'inputs.json',[[i,j,[rv.BUTTONS[n] for n in sorted(keys)]] for i,j,keys in seg])
    print('cold 0 ..',end,flush=True)
    hashes=run_pcsx(dest,'cold',end,seg,snaps=list(shots.values()))
    assert not list(dest.rglob('*.state')) and not list(dest.rglob('*.mcd'))
    assert rv.sha(dest/'test.bin')==BIN and len(hashes)==len(shots)
    rec=dict(bin=BIN,core=rv.CORE_SHA,bios=rv.BIOS_SHA,start=0,end=end,state=None,memcard='none',inputs=rv.sha(dest/'inputs.json'),ram={},png={})
    for name,n in shots.items():
        rec['ram'][name]=rv.sha(dest/f'out/cold/{n}.ram')
        rec['png'][name]=hashes[f'{n}.png']
    save_json(dest/'result.json',rec)
if __name__=='__main__':play(sys.argv[1] if len(sys.argv)>1 else 'r7_accept_win')
