from layout import *
import numpy as np,collections
for d in (1,2):
 a=exe(d)
 o=0x866b4-0x148*(d-1)
 t=np.frombuffer(a,dtype='<u2',count=0x16a2,offset=o)
 print('table',hex(o),collections.Counter(int(i>>12) for i in t if i!=65535),len(set(t)),hex(max(i for i,x in enumerate(t) if x!=65535)))
 print('sample',[(hex(c),hex(t[c-0x8140])) for c in (0x8140,0x8141,0x834a,0x8357,0x889f,0x91aa,0x9600,0x97e0)])
 print('tail',a[o+0x2d10:o+0x2d80].hex())
 r=read(W/f'D{d}/text.json')
 print('counts',len(r),len(set(''.join(x['zh'] for x in r))),max(len(x['zh']) for x in r),max(x['target']-x['field'] for x in r),min(x['target']-x['field'] for x in r))
 print('short',[(x['original'],x['zh']) for x in r if len(x['original'])<=4][:20],len([x for x in r if len(x['original'])<=4]))
 print('bad',[(x['zh'],x['raw'][:45]) for x in r if any(c in x['zh'] for c in '\x00\ufffd')][:5])
 print('ctrl',collections.Counter(c for x in r for c in x['zh'] if 0xe000<=ord(c)<0xf900))
 print('length',collections.Counter(len(x['zh'].splitlines()) for x in r),max(len(l) for x in r for l in x['zh'].splitlines()))
 print('long',max(r,key=lambda x:len(x['zh']))['zh'])
 if d==1:
    b=np.frombuffer((W/'D1/jp/DATA0000/BASE.FBS').read_bytes(),dtype='uint8',offset=8,count=896*256).reshape(256,896)
    for f in ('jp01/1600','jp03/3000','jp03/3500'):
        v=np.frombuffer((W/f'D1/{f}.vram').read_bytes(),dtype='uint8').reshape(512,2048)[256:,1152:]
        print(f,[int((x!=y).sum()) for x,y in zip(np.hsplit(v,7),np.hsplit(b,7))],[(hex(i),int((v[:,i:i+32]!=b[:,i:i+32]).sum())) for i in range(0,896,32) if (v[:,i:i+32]!=b[:,i:i+32]).any()])
