from nav import *
from pathlib import Path as P
import struct,sys,json,collections
mode=sys.argv[1] if len(sys.argv)>1 else 'magic'
out=(P('trace_help3')/mode).resolve()
out.mkdir(parents=True,exist_ok=False)
state=P('qa17-intro-audit/play/44700_before_save.state')
g=GameRunner(out,disc=1,save_dir=out/'card',content=P('v17-intro-audit/Roman-CN-D1.cue'),state_path=state,start_frame=44700)
for pc in (0x4da68,0x56388,0x56400,0x56694,0x5669c,0x403b4,0x3dc00,0x3dda8,0x3e0d8):
    g.lib.roman_watch(pc)
# Select the menu using actually recorded gameplay state then ordinary inputs.
seq=[(180,()),(6,('Y',)),(38,())]
if mode=='magic':seq+=[(6,('A',)),(120,())]
elif mode=='equip':seq+=[(6,('down',)),(20,())]*3+[(6,('A',)),(30,()),(6,('A',)),(30,()),(6,('A',)),(100,())]
elif mode=='status':seq+=[(6,('down',)),(20,()),(6,('A',)),(120,())]
else:raise ValueError(mode)
events=[];found={}
def mem(addr,n):
    if 0x80000000<=addr<0x80200000 and (addr&0x1fffff)+n<0x200000:return g.ram_bytes(addr,n)
    return b''
def text(addr):
    return mem(addr,128).split(b'\0',1)[0].hex()
try:
 for dur,hold in seq:
    g.keys={BTN_IDX[k] for k in hold}
    for _ in range(dur):
      g.tick()
      ptr=g.lib.roman_read(c.byref(g.n_buf))
      if ptr and g.n_buf.value:
        a=np.frombuffer(c.string_at(ptr,g.n_buf.value*196),dtype='<u4').reshape(-1,49)
        for row in a:
          pc=int(row[0])&0x1fffff
          if pc not in (0x4da68,0x56388,0x56400,0x56694,0x5669c,0x403b4,0x3dc00,0x3dda8,0x3e0d8):continue
          regs=list(map(int,row[1:33]));a0,a1,a2,a3=regs[4:8];ra=regs[31]
          if pc==0x403b4 and not 0x80013900<=a3<=0x80013e00:continue
          if pc in (0x3dc00,0x3dda8) and ra not in (0x800403e8,0x800403f8):continue
          rec=dict(frame=g.frame,pc=f'{pc:x}',ra=f'{ra:08x}',args=[f'{x:08x}' for x in (a0,a1,a2,a3)],text_a3=text(a3),text_a1=text(a1),descriptor=mem(a2,12).hex(),packet=mem(a1,512).hex(),packet_a0=mem(a0,512).hex())
          # Save a few first representative distinct call sites as concrete packet audit.
          key=(rec['pc'],rec['args'][1],rec['args'][2],rec['args'][3],rec['ra'])
          if key not in found:found[key]=rec;events.append(rec)
    if g.pix[2]:
       w,h,raw=g.pix;a=np.frombuffer(raw,'<u2').reshape(h,w)
       Image.fromarray(np.stack([a>>11<<3,(a>>5&63)<<2,(a&31)<<3],2).astype('uint8')).save(out/f'{g.frame:05d}.png')
 finally_dummy=1
finally:
 g.close()
 (out/'calls.json').write_text(json.dumps(events,indent=2),encoding='utf-8')
 print(len(events))
 for r in events:
  if r['pc'] in ('56694','56388'):print({k:v for k,v in r.items() if k not in ('packet','packet_a0')})


