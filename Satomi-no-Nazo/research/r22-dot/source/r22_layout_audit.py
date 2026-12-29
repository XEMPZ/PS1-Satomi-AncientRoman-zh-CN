from inspect13 import *
from collections import Counter
j=json.loads(P('r21-dot/build.json').read_text());x=b.extract_file(P('r21-dot/satomi-cn-r21-dot.bin').read_bytes(),*files[EXE]);V=0x8000f800
inv={v:k for k,v in j['codes'].items()}
def txt(ptr):
 off=ptr-V
 if not 0<=off<len(x)-24:return None
 raw=x[off:off+32];code=[]
 for k in range(0,len(raw),2):
  n=int.from_bytes(raw[k:k+2],'big')
  if not n:break
  if n<0x8140 or n>0x9872:return None
  code.append(n)
 else:return None
 while code and code[-1]==0x8140:code.pop()
 return ''.join(inv.get(n,n.to_bytes(2,'big').decode('cp932',errors='replace'))for n in code),len(code)
rows=[]
for i in range(256):
 a=0x80093544-V+24*i
 ptr=struct.unpack_from('<I',x,a)[0];v=txt(ptr)
 if v:
  price=struct.unpack_from('<I',x,a+20)[0]
  rows.append((i,*v,price))
print('valid',len(rows),'lengths',Counter(r[2]for r in rows),'maxprice',max(r[3]for r in rows))
print('longest',sorted(rows,key=lambda r:r[2],reverse=True)[:15])
print('maxprices',sorted(rows,key=lambda r:r[3],reverse=True)[:10])
