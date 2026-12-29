"""Isolated PCSX-ReARMed capture. Derived from play_satomi.py and run_r7_verify.py.
Each retro_run has exactly one indexed frame. Repeated buffers share storage only.
"""
from pathlib import Path as P
import csv,json,ctypes as c,hashlib,struct,time,sys,os
def sha(f):
 with P(f).open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def dump(f,obj):P(f).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
buttons='B Y select start up down left right A X L R'.split()
u,p,b,z=c.c_uint,c.c_void_p,c.c_bool,c.c_size_t
class Info(c.Structure):_fields_=[('path',c.c_char_p),('data',p),('size',z),('meta',p)]
class AV(c.Structure):_fields_=[('w',u),('h',u),('maxw',u),('maxh',u),('aspect',c.c_float),('fps',c.c_double),('rate',c.c_double)]
def capture(name,end,seq=(),start=0,st=None,saves=()):
 out=P('takes')/name
 out.mkdir(exist_ok=False)
 hashes={str(f):sha(f) for f in [P(cue),P(cue).with_suffix('.bin'),*P("work").iterdir()] if f.is_file()}
 dump(out/'inputs.json',seq)
 dll=P('work/pcsx_rearmed_libretro.dll')
 lib=c.CDLL(str(dll.resolve()))
 lib.retro_serialize_size.restype=z
 lib.retro_load_game.restype=lib.retro_serialize.restype=lib.retro_unserialize.restype=b
 directory=c.c_char_p(b'work')
 savepath=c.c_char_p(out.as_posix().encode())
 variables={b'pcsx_rearmed_memcard1':b'none',b'pcsx_rearmed_memcard2':b'none'}
 fmt=0
 last=None
 from PIL import Image
 import numpy as np
 idx=(out/'trace.txt').open('w')
 lib.roman_read.restype=lib.roman_vram.restype=lib.retro_get_memory_data.restype=p
 @c.CFUNCTYPE(b,u,p)
 def env(cmd,data):
  nonlocal fmt
  if cmd in (9,31):
   c.cast(data,c.POINTER(c.c_char_p))[0]=directory if cmd==9 else savepath
   return True
  if cmd==15:
   ptr=c.cast(data,c.POINTER(c.c_char_p))
   ptr[1]=variables.get(ptr[0])
   return True
  if cmd==10:
   fmt=u.from_address(data).value
   return fmt in (0,1,2)
  if cmd==3:
   b.from_address(data).value=True
   return True
  return cmd in (11,16,18,32,35,37)
 current=None
 @c.CFUNCTYPE(None,p,u,u,z)
 def video(data,w,h,pitch):
  nonlocal current
  if data:
   line=w*(4 if fmt==1 else 2)
   a=c.string_at(data,h*pitch)
   if line!=pitch:a=b''.join(a[j:j+line] for j in range(0,len(a),pitch))
   current=(w,h,fmt,a)
 @c.CFUNCTYPE(z,p,z)
 def batch(data,n):
  if witness:audio.extend(c.string_at(data,4*n))
  return n
 @c.CFUNCTYPE(None,c.c_int16,c.c_int16)
 def sample(l,r):
  if witness:audio.extend(struct.pack("<hh",l,r))
 @c.CFUNCTYPE(None)
 def poll():pass
 @c.CFUNCTYPE(c.c_int16,u,u,u,u)
 def pad(port,dev,index,k):return int(port==0 and k in keys)
 audio=bytearray();witness=False
 keys=set()
 for func,cb in zip(['environment','video_refresh','audio_sample_batch','audio_sample','input_poll','input_state'],[env,video,batch,sample,poll,pad]):getattr(lib,'retro_set_'+func)(cb)
 lib.retro_init()
 assert lib.retro_load_game(c.byref(Info(cue.encode(),None,0,None)))
 av=AV()
 lib.retro_get_system_av_info(c.byref(av))
 meta=dict(pid=os.getpid(),options=vars(o),start=start,end=end,state=st,hashes=hashes,av={k:getattr(av,k) for k,_ in av._fields_},saves=saves)
 print(meta,flush=True)
 dump(out/'run.json',meta)
 if st:
  state=P(st).read_bytes()
  assert lib.retro_unserialize(state,z(len(state)))
 events={}
 for a,e,ks in seq:
  for j in range(a,e):events.setdefault(j,set()).update(buttons.index(k) for k in ks)
 ram=lib.retro_get_memory_data(2)
 n=u()
 for addr in watches:lib.roman_watch(addr)
 then=time.time()
 for i in range(start,end+1):
  keys=events.get(i,())
  current=None
  witness=o.audio and (3001<=i<=3060 or 5901<=i<=5960 or 8151<=i<=8210)
  if i==570:
   # QA-only RAM injection. Reuse genuine longest item names and valid maximum
   # prices from the original table; do not modify final BIN or publish save.
   import ctypes as ct
   vals=[(69,176,99999,9999),(71,195,9999,999),(75,116,999,99),(178,178,1,9)]
   for dst,src,price,attack in vals:
    base=0x93544+dst*24;source=0x93544+src*24
    name=ct.c_uint32.from_address(ram+source).value
    ct.c_uint32.from_address(ram+base).value=name
    ct.c_uint32.from_address(ram+base+20).value=price
    ct.c_uint16.from_address(ram+base+12).value=attack
   dump(out/'QA_ONLY_RAM_INJECTION.json',{'frame':i,'items':vals,'note':'stress rendering, NOT natural play or final image change'})
  lib.retro_run()
  if witness and i in (3060,5960,8210):
   (out/f'{i-60}.pcm').write_bytes(audio)
   audio.clear()
  refresh=int(current is not None)
  if not current and not last:current=(av.w,av.h,fmt,bytes(av.w*av.h*(4 if fmt==1 else 2)))
  if current and current!=last:
   last=current
   w,h,f,a=current
  ptr=lib.roman_read(c.byref(n))
  if n.value:
   for row in np.frombuffer(c.string_at(ptr,n.value*196),dtype='<u4').reshape(-1,49):
    if int(row[0])==0x8001d574 and i>8500 and i<8570:
     print(i,'stack',c.string_at(ram+(int(row[30])&0x1fffff),64).hex(),file=idx)
    print(i,*('%08x'%x for x in row[:33]),row[33:].tobytes().hex(),file=idx)
  if i in o.photo or i in snaps or i%every==0 or i==end or i in saves:
   assert f==2
   arr=np.frombuffer(a,dtype='<u2').reshape(h,w)
   Image.fromarray(np.stack([((arr>>11)*255//31),((arr>>5&63)*255//63),((arr&31)*255//31)],2).astype('uint8')).save(out/f'{i}.png')
  if i in snaps:
   (out/f'{i}.ram').write_bytes(c.string_at(ram,2097152))
   (out/f'{i}.vram').write_bytes(c.string_at(lib.roman_vram(),1048576))
  if not i%30:print(i,'timer',u.from_address(ram+0x1c737c).value,file=idx)
  if i in saves:
   sz=lib.retro_serialize_size()
   buf=c.create_string_buffer(sz)
   assert lib.retro_serialize(buf,z(sz))
   (out/f'{i}.state').write_bytes(buf.raw)
  if not i%1000 or i==end:
   idx.flush()
   print(i,w,h,f,round(time.time()-then,2),flush=True)
 idx.close()
 lib.retro_unload_game()
 lib.retro_deinit()
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser()
 ap.add_argument('--audio',action='store_true')
 ap.add_argument('--photo',nargs='*',type=int,default=[])
 ap.add_argument('disc')
 ap.add_argument('tag')
 ap.add_argument('end',type=int)
 ap.add_argument('--state')
 ap.add_argument('--seq',default='story')
 ap.add_argument('--every',type=int,default=120)
 ap.add_argument('--watch',nargs='*',default=[])
 ap.add_argument('--snap',nargs='*',type=int,default=[])
 ap.add_argument('--save',nargs='*',type=int,default=[])
 o=ap.parse_args()
 cue=next(P(o.disc).glob('*.cue')).as_posix()
 every=o.every
 snaps=set(o.snap)
 watches=[int(x,16) for x in o.watch]
 seq=json.loads((P('inputs')/(o.seq+'.json')).read_text(encoding='utf-8-sig'))
 capture(o.tag,o.end,seq,st=o.state,saves=o.save)
