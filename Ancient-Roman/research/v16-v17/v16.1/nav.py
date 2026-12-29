import ctypes as c
import hashlib
import json
import struct
from pathlib import Path as P
import numpy as np
from PIL import Image

BUTTONS = 'B Y select start up down left right A X L R'.split()
BTN_IDX = {k: i for i, k in enumerate(BUTTONS)}

ROMAN_ROOT = P('../../Roman')
VERIFY_ROOT = P(__file__).resolve().parent

class Info(c.Structure):
    _fields_ = [('path', c.c_char_p), ('data', c.c_void_p), ('size', c.c_size_t), ('meta', c.c_void_p)]

class RetroVariable(c.Structure):
    _fields_ = [('key', c.c_char_p), ('value', c.c_char_p)]

class GameRunner:
    def __init__(self, out_dir, state_path=None, save_dir=None, content=None, disc=1, start_frame=0):
        self.out = P(out_dir)
        assert self.out.resolve().is_relative_to(VERIFY_ROOT.resolve()), f'Out dir must be inside {VERIFY_ROOT}'
        self.out.mkdir(parents=True, exist_ok=True)
        self.save_dir = P(save_dir) if save_dir else (VERIFY_ROOT / 'mc_run')
        self.save_dir.mkdir(parents=True, exist_ok=True)
        if content is None:
            content = P(f'v15/Roman-CN-D{disc}.cue')
        self.content = P(content)
        self.frame = start_frame
        self.off = (disc - 1) * 0x148
        self.keys = set()
        self.last_img = None
        self.want_img = False
        self.seen_trace = set()
        self.trace_log = []
        self.events = []

        dll = ROMAN_ROOT / 'refs/pcsx/pcsx_rearmed_libretro.dll'
        self.core_sha256 = hashlib.file_digest(dll.open('rb'), 'sha256').hexdigest()
        self.lib = c.CDLL(str(dll.resolve()))
        self.lib.roman_read.restype = self.lib.roman_vram.restype = self.lib.retro_get_memory_data.restype = c.c_void_p
        self.lib.retro_get_memory_size.restype = c.c_size_t
        self.lib.retro_serialize_size.restype = c.c_size_t
        self.lib.retro_load_game.restype = self.lib.retro_serialize.restype = self.lib.retro_unserialize.restype = c.c_bool

        sys_dir_b = c.c_char_p(b'../../Roman/work')
        save_dir_b = c.c_char_p(self.save_dir.relative_to(VERIFY_ROOT).as_posix().encode('ascii'))
        content_rel = self.content.as_posix().encode('ascii')
        self.offset = start_frame
        self.pcm = hashlib.sha256()
        self.raw = None
        self.index = open(self.out/'timeline.csv','w')
        self.index.write('frame,offset,width,height,samples_before,samples_after,buttons,null,callback_count\n')
        self.ns = self.nulls = self.ncb = 0
        self.prev = None
        self.pix = (0,0,None)
        self.vidpos = -1
        self.geom = []
        variables = {
            b'pcsx_rearmed_memcard1': b'shared',
            b'pcsx_rearmed_memcard2': b'none',
        }

        @c.CFUNCTYPE(c.c_bool, c.c_uint, c.c_void_p)
        def env(cmd, data):
            if cmd == 9:
                c.cast(data, c.POINTER(c.c_char_p))[0] = sys_dir_b; return True
            if cmd == 31:
                c.cast(data, c.POINTER(c.c_char_p))[0] = save_dir_b; return True
            if cmd == 15:
                v = c.cast(data, c.POINTER(RetroVariable)).contents
                val = variables.get(v.key)
                c.cast(data, c.POINTER(RetroVariable))[0].value = val
                return val is not None
            if cmd == 10:
                return c.c_uint.from_address(data).value == 2
            if cmd in (11, 16, 18, 32, 35, 37):
                return True
            return False

        @c.CFUNCTYPE(None, c.c_void_p, c.c_uint, c.c_uint, c.c_size_t)
        def video(data, w, h, pitch):
            self.ncb+=1
            if data:
                raw=c.string_at(data,h*pitch)
                if pitch!=2*w:
                    raw=np.frombuffer(raw,np.uint8).reshape(h,pitch)[:,:2*w].tobytes()
                self.pix=(w,h,raw)
            else: self.nulls+=1

        @c.CFUNCTYPE(c.c_size_t, c.c_void_p, c.c_size_t)
        def batch(data,n):
            if n: self.pcm.update(c.string_at(data,4*n))
            self.ns+=n
            return n
        @c.CFUNCTYPE(None,c.c_int16,c.c_int16)
        def single(l,r):
            self.pcm.update(struct.pack('<hh',l,r))
            self.ns+=1
        @c.CFUNCTYPE(None)
        def poll(): pass
        @c.CFUNCTYPE(c.c_int16, c.c_uint, c.c_uint, c.c_uint, c.c_uint)
        def pad(port, dev, index, i):
            return int(port == 0 and i in self.keys)

        self._cbs = [env, video, batch, single, poll, pad]
        for func, cb in zip(['environment', 'video_refresh', 'audio_sample_batch', 'audio_sample', 'input_poll', 'input_state'], self._cbs):
            getattr(self.lib, 'retro_set_' + func)(cb)

        self.lib.retro_init()
        ok = bool(self.lib.retro_load_game(c.byref(Info(content_rel, None, 0, None))))
        assert ok, f'load failed: {content_rel}'
        self.ram_ptr = self.lib.retro_get_memory_data(2)

        for addr in [0x17d64, 0x1f208, 0x1f268, 0x1b2f8, 0x3fdbc, 0x201c8, 0x223f4, 0x1fc14, 0x26880]:
            self.lib.roman_watch(addr - self.off)

        if state_path:
            st = P(state_path).read_bytes()
            assert self.lib.retro_unserialize(st, c.c_size_t(len(st)))
        self.n_buf = c.c_uint()

        class AV(c.Structure):
            _fields_=[('geometry',c.c_uint*4),('aspect',c.c_float),('fps',c.c_double),('rate',c.c_double)]
        av=AV()
        self.lib.retro_get_system_av_info(c.byref(av))
        self.meta=dict(fps=av.fps,rate=av.rate,geometry=list(av.geometry),aspect=av.aspect,core=self.core_sha256,source=str(self.content),state=str(state_path),start=start_frame,format='RGB565LE',audio='stereo s16le')
        print(self.meta,flush=True)
        self.report()
    def report(self):
        self.meta.update(end=self.frame,ns=self.ns,changes=self.geom)
        (self.out/'av.json').write_text(json.dumps(self.meta,indent=1))
        self.index.flush()
    def tick(self):
        old=self.ns
        self.nulls=self.ncb=0
        self.lib.retro_run()
        w,h,raw=self.pix
        if self.pix!=self.prev:
            if self.prev is None or self.pix[:2]!=self.prev[:2]:self.geom.append([self.frame,w,h])
            if raw:
                self.vidpos=self.frame
            self.prev=self.pix
        keys='+'.join(BUTTONS[k] for k in sorted(self.keys))
        self.index.write(f'{self.frame},{self.vidpos},{w},{h},{old},{self.ns},{keys},{self.nulls},{self.ncb}\n')
        self.frame+=1
        if self.frame%600==0:self.report()
    def ram_bytes(self, addr, sz):
        return c.string_at(self.ram_ptr + (addr & 0x1fffff), sz)

    def read_u32(self, addr):
        return struct.unpack('<I', self.ram_bytes(addr, 4))[0]

    def read_i32(self, addr):
        return struct.unpack('<i', self.ram_bytes(addr, 4))[0]

    def read_i16(self, addr):
        return struct.unpack('<h', self.ram_bytes(addr, 2))[0]

    def read_u16(self, addr):
        return struct.unpack('<H', self.ram_bytes(addr, 2))[0]

    def player_state(self):
        x, y, z = struct.unpack('<iii', self.ram_bytes(0x123E00, 12))
        sx, sy = struct.unpack('<hh', self.ram_bytes(0x10E9EC, 4))
        tile = self.read_i32(0x0C71C0)
        mode = self.read_i16(0x0BD9BC)
        ang = self.read_i16(0x1222E8)
        fac = self.read_i16(0x1222C8)
        return {'f': self.frame, 'x': x, 'y': y, 'z': z, 'sx': sx, 'sy': sy, 'tile': tile, 'mode': mode, 'ang': ang, 'fac': fac}

    def obj_pos(self, idx):
        flag = self.read_i16(0x1222B4 + idx * 0x1B8C)
        x, y, z = struct.unpack('<iii', self.ram_bytes(0x123E00 + idx * 0x1B8C, 12))
        return flag, x, y, z

    def dump_objs(self, tag='objs'):
        print(f'[{tag}] f={self.frame} player={self.player_state()}')
        for i in range(12):
            flag, x, y, z = self.obj_pos(i)
            if flag != 0 or x != 0 or z != 0:
                print(f'  obj[{i:2d}] flag={flag} pos=({x},{y},{z})')

    def get_mask_grid(self):
        mask_ptr = self.read_u32(0x10E9E8)
        if not (0x80000000 <= mask_ptr < 0x80200000):
            return None, None
        raw = np.frombuffer(self.ram_bytes(mask_ptr, 240 * 160), dtype='<u2').reshape(240, 80)
        grid = np.zeros((240, 320), dtype=np.uint8)
        for b in range(4):
            grid[:, b::4] = (raw >> (b * 4)) & 0xF
        clut_ptr = self.read_u32(0x10E9E4)
        clut = struct.unpack('<16H', self.ram_bytes(clut_ptr, 32))
        ref_tbl = struct.unpack('<16H', self.ram_bytes(0x9B9E8, 32))
        lut = [ref_tbl.index(x) if x in ref_tbl else -1 for x in clut]
        tid_grid = np.array([lut[v] for v in range(16)], dtype=np.int16)[grid]
        return tid_grid, grid

    def dump_map_info(self, tag='map'):
        tid_grid, _ = self.get_mask_grid()
        if tid_grid is None:
            print(f'[{tag}] no mask grid')
            return
        vals = np.unique(tid_grid)
        print(f'[{tag}] f={self.frame} player={self.player_state()}')
        for v in sorted(vals.tolist()):
            if v in (0, 1):
                continue
            ys, xs = np.where(tid_grid == v)
            print(f'  tile_id={v:2d}: n={len(xs):4d} x=[{xs.min():3d},{xs.max():3d}] y=[{ys.min():3d},{ys.max():3d}] center=({int(xs.mean()):3d},{int(ys.mean()):3d})')

    def step(self, frames=1, hold=(), snap=False, tag=''):
        self.keys = {BTN_IDX[k] for k in hold}
        hits = []
        for i in range(frames):
            self.want_img = (snap and i == frames - 1)
            self.tick()
            ptr = self.lib.roman_read(c.byref(self.n_buf))
            if ptr and self.n_buf.value:
                a = np.frombuffer(c.string_at(ptr, self.n_buf.value * 196), dtype='<u4').reshape(-1, 49)
                for row in a:
                    pc = (int(row[0]) & 0x1fffff) + self.off
                    a0, a1, a2 = int(row[5]), int(row[6]), int(row[7])
                    rec = {'f': self.frame, 'pc': hex(pc), 'a0': hex(a0), 'a1': hex(a1), 'a2': hex(a2), 'ra': hex(int(row[32]))}
                    if pc == 0x17d64 and 0x80000000 <= a0 < 0x80200000:
                        rec['file'] = self.ram_bytes(a0, 48).split(b'\x00', 1)[0].decode('ascii', errors='replace')
                    if pc in (0x17d64, 0x1f208, 0x1fc14, 0x26880):
                        hits.append(rec)
                        self.trace_log.append(rec)
        if snap and self.last_img is not None:
            name = f'{self.frame}_{tag}.png' if tag else f'{self.frame}.png'
            self.last_img.save(self.out / name)
        return hits

    def snap_now(self,tag=''):
        self.step(1,hold=[BUTTONS[k] for k in self.keys])
    def save_state(self, tag=''):
        sz = self.lib.retro_serialize_size()
        buf = c.create_string_buffer(sz)
        assert self.lib.retro_serialize(buf, sz)
        name = f'{self.frame}_{tag}.state' if tag else f'{self.frame}.state'
        p = self.out / name
        p.write_bytes(buf.raw)
        return p

    def close(self):
        self.report()
        self.index.close()
        (self.out/'pcm.sha256').write_text(self.pcm.hexdigest())
        print(self.meta,flush=True)
        if self.trace_log:
            (self.out / 'trace.jsonl').write_text('\n'.join(json.dumps(x, ensure_ascii=False) for x in self.trace_log), encoding='utf-8')
        self.lib.retro_unload_game()
        self.lib.retro_deinit()
