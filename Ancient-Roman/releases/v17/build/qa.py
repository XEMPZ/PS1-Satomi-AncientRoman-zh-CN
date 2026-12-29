from nav import *
import sys,csv,shutil
T=P('../../../汉化发布视频_20261229/Roman/takes')
mode=sys.argv[1]
d=2 if mode.startswith('d2') else 1
ver=sys.argv[2] if len(sys.argv)>2 else 'v15'
root=VERIFY_ROOT/('qa' if ver=='v15' else 'qa'+ver[1:])
out=root/mode
out.mkdir(parents=True,exist_ok=False)
card=out/'card'
card.mkdir()
if 'reload' in mode:shutil.copyfile(root/'play/card/pcsx-card1.mcd',card/'pcsx-card1.mcd')
g=GameRunner(out,disc=d,save_dir=card,content=P(f'../../../Roman/work/D1/v13_status_labels_candidate6/Roman-CN-D1.cue') if mode=='base' else P(f'{ver}/Roman-CN-D{d}.cue'))
def shot(name):
    w,h,raw=g.pix
    if not raw:return
    a=np.frombuffer(raw,'<u2').reshape(h,w)
    im=Image.fromarray(np.stack([a>>11<<3,(a>>5&63)<<2,(a&31)<<3],2).astype('uint8'))
    im.save(out/f'{g.frame:05}_{name}.png')
def tap(k,wait=20):
    g.step(6,(k,));g.step(wait)
def snaps(takes):
    for take in takes:
        for row in csv.DictReader(open(T/take/'timeline.csv')):
            f=int(row['frame'])
            assert f==g.frame,(f,g.frame)
            h=g.step(1,tuple(filter(None,row['buttons'].split('+'))))
            if f in [710,850,7000,7010,12190,12250,18580,18700,19020,19210,21490,21590,446,810,1120,1246,14240,14412,14710,14810,15100,15500,16100,16800,17500,2800,3150,3366,3565,3740,4040,4500,5230,6800,34425,34512,34640,34750,34993,35256,35310,35480,35874,36260,36540,44698] or (f%500==0 and take=='play') or (take=='cinema' and (f%400==0 or 1500<=f<4000 and f%80==0)) or (take=='duel' and f%120==0):
                shot(take)
            if take=='cinema' and f in (1460,3940,13780,14186):
                (out/f'{f}.audio').write_text(f'{g.ns} {g.pcm.hexdigest()}')
            if take=='cinema' and (1450<=f<4050 or 6920<=f<7250 or 12000<=f<12500) and g.vidpos==f:
                w,ht,raw=g.pix
                if w==320 and ht==240:
                    y=np.frombuffer(raw,'<u2').reshape(240,320)>>5&63
                    np.save(out/f'{f}.npy',y.astype('uint8'))
            if f in (3150,14710,34750,42500):
                v=np.frombuffer(c.string_at(g.lib.roman_vram(),1048576),np.uint8).reshape(512,2048)
                (out/f'{f}.vram').write_bytes(v[256:,1152:].tobytes())
            if f%4000==0:print(take,f,g.player_state(),flush=True)
            if mode=='base' and f>=4050:return
try:
    if mode=='cinema':snaps(['cinema'])
    elif mode=='base':snaps(['play'])
    elif mode=='d2new':
        g.step(1200);shot('title');tap('A',460);shot('new');tap('A',300);shot('prompt')
    elif mode=='play':
        snaps(['play','set1','loadout','duel'])
        g.save_state('before_save')
        g.step(180)
        tap('Y',38);shot('main')
        for i in range(5):tap('down',14)
        shot('save');tap('A',400);shot('prompt')
        tap('left',14);tap('A',600);shot('result')
    else:
        for i in [446,850,1200,1450]:
            g.step(i-g.frame);shot('boot')
        tap('right',12);shot('continue');tap('A',40)
        g.step(1750-g.frame);shot('slot')
        tap('left',12);tap('A',40)
        g.step(2400-g.frame);shot('load')
        tap('A',40);g.step(3000-g.frame);shot('village')
        g.step(10,('Y',));g.step(40);shot('menu')
        tap('down');tap('A',30);shot('stats');tap('A',30);shot('kai')
        tap('B');tap('B');tap('down');tap('down');tap('A',30);tap('A',30);shot('equip')
        (out/'loaded.vram').write_bytes(np.frombuffer(c.string_at(g.lib.roman_vram(),1048576),np.uint8).reshape(512,2048)[256:,1152:].tobytes())
finally:g.close()

