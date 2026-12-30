from pathlib import Path as P
import sys,struct,capstone,json,csv
D=P.cwd().parents[2]/'Satomi'
sys.path.insert(0,str(D))
import build_candidate as b
from build_release import loc,files,EXE
import menu_tiles as mt
R=D/'r8_gateai_20261228/r10_targeted/release9'
def dis(a,e,x):
 for i in capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32).disasm(x[a-0xf800:e-0xf800],a+0x80000000):
  print('%05x'%(i.address&0xffffff),i.mnemonic,i.op_str)
if __name__=='__main__':
 if sys.argv[1]=='init':
  for name,fn in [('jp',b.ORIGINAL_BIN),('cn',R/'satomi-cn-r10.bin')]:
   raw=fn.read_bytes()
   for ext,f in [('exe',EXE),('tpc',mt.tpc)]:P(name+'.'+ext).write_bytes(b.extract_file(raw,*files[f]))
  print(files[EXE],files[mt.tpc],[(k,v) for k,v in files.items() if k.endswith(('STR','XA'))])
  print(len(json.loads((R/'revision.json').read_text())['grid']))
 else:
  for arg in sys.argv[1:]:
   a,e=map(lambda n:int(n,16),arg.split('-'));dis(a,e,P('cn.exe').read_bytes())
