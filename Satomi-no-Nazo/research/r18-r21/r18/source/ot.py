from pathlib import Path as P
import struct,sys,collections
def packets(r):
 rd=lambda a:struct.unpack_from('<I',r,a&0x1fffff)[0]
 base=rd(0x1b5d9c)&0x1fffff
 for start in (0xd5200,0xee214):
  a=rd(start+16)
  k=[]
  for _ in range(12000):
   if a&0xffffff==0xffffff:break
   h=rd(a)
   if h>>24:
    z=struct.unpack_from('<%dI'%(h>>24),r,(a&0x1fffff)+4)
    k.append((a&0xffffff,z))
   a=h&0xffffff
  yield start==base,start,k
if __name__=='__main__':
 for n in sys.argv[1:]:
  r=P('takes/'+n+'.ram').read_bytes()
  print(n,'scene',r[0x1b68dc:0x1b68e0].hex(),'bg',r[0x80000-0x6376:0x80000-0x6374].hex())
  for sel,start,k in packets(r):
   print(sel,hex(start),len(k),collections.Counter(z[0]>>24 for a,z in k))
   if not sel:continue
   for a,z in k[:4]+k[-15:]:print('%06x'%a,' '.join('%08x'%x for x in z[:10]))
