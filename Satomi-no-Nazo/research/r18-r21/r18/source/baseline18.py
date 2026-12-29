from inspect13 import *
from collections import Counter
import re
d=P(sys.argv[1])
x=b.extract_file((R/'satomi-cn-r10.bin').read_bytes(),*files[EXE])
inv={int(r['code'],16):r['character'] for r in b.read_csv(R/'glyph-check.csv')}
def old(a,n):
 out=''
 for i, in struct.iter_unpack('>H',x[a:a+n]):
  if not i:break
  out+=inv[i] if i in inv else i.to_bytes(2,'big').decode('cp932')
 return out.strip()
rows=b.read_csv(d/'names.csv')
for r in rows:
 r['r10']=old(int(r['offset'],16),{'items':14,'jobs':10,'spells':12,'party':12}[r['table']])
 r['changed']=int(r['r10']!=r['target'])
 r['r10_kana']=int(bool(re.search('[ぁ-ヺ]',r['r10'])))
b.write_csv(d/'name-comparison.csv',rows,list(rows[0]))
for field in ['changed','r10_kana']:
 print(field,Counter(r['table']for r in rows if r[field]))
print('r10 buttons',[old(a,6) for i in [0x4518,0x46a8] for a in range(i,i+160,40)])
