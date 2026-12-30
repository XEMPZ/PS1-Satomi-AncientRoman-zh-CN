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
 hashes={f.name:sha(f) for f in P('work').iterdir() if f.is_file()}
 assert hashes['satomi-cn-r24-dot.bin']=='0c88c1ff567a59873fb86f8cd41e56f54b0fff323540337aa05409f5c20c05e3'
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
 raw=(out/'video.raw').open('wb',buffering=2**20)
 pcm=(out/'sound.s16le').open('wb')
 log=(out/'frames.csv').open('w',newline='')
 idx=csv.writer(log)
 idx.writerow('frame offset width height format samples_end refresh pad'.split())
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
  pcm.write(c.string_at(data,4*n))
  return n
 @c.CFUNCTYPE(None,c.c_int16,c.c_int16)
 def sample(l,r):pcm.write(struct.pack('<hh',l,r))
 @c.CFUNCTYPE(None)
 def poll():pass
 @c.CFUNCTYPE(c.c_int16,u,u,u,u)
 def pad(port,dev,index,k):return int(port==0 and k in keys)
 keys=set()
 for func,cb in zip(['environment','video_refresh','audio_sample_batch','audio_sample','input_poll','input_state'],[env,video,batch,sample,poll,pad]):getattr(lib,'retro_set_'+func)(cb)
 lib.retro_init()
 assert lib.retro_load_game(c.byref(Info(b'work/satomi-cn-r24-dot.cue',None,0,None)))
 av=AV()
 lib.retro_get_system_av_info(c.byref(av))
 meta=dict(start=start,end=end,state=st,hashes=hashes,av={k:getattr(av,k) for k,_ in av._fields_},saves=saves)
 print(meta,flush=True)
 dump(out/'run.json',meta)
 if st:
  state=P(st).read_bytes()
  assert lib.retro_unserialize(state,z(len(state)))
 events={}
 for a,e,ks in seq:
  for j in range(a,e):events.setdefault(j,set()).update(buttons.index(k) for k in ks)
 then=time.time()
 for i in range(start,end+1):
  keys=events.get(i,())
  current=None
  lib.retro_run()
  refresh=int(current is not None)
  if not current and not last:current=(av.w,av.h,fmt,bytes(av.w*av.h*(4 if fmt==1 else 2)))
  if current and current!=last:
   last=current
   w,h,f,a=current
   pos=raw.tell()
   assert len(a)==w*h*(4 if f==1 else 2)
   raw.write(a)
  idx.writerow([i,pos,w,h,f,pcm.tell()//4,refresh,'+'.join(buttons[k] for k in sorted(keys))])
  if i in saves:
   sz=lib.retro_serialize_size()
   buf=c.create_string_buffer(sz)
   assert lib.retro_serialize(buf,z(sz))
   (out/f'{i}.state').write_bytes(buf.raw)
  if not i%1000 or i==end:
   log.flush();raw.flush();pcm.flush()
   print(i,w,h,f,pcm.tell()//4,round(time.time()-then,2),flush=True)
 raw.close();pcm.close();log.close()
 lib.retro_unload_game()
 lib.retro_deinit()
if __name__=='__main__':
 if len(sys.argv)>1:capture('main',28150,json.loads(P('inputs.json').read_text()),saves=[10400,18901,19472,20502,21112,25648,27846,28150])
 else:capture('title',2200)

