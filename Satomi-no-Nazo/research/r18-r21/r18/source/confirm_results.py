"""Corroborate the disk, XA file used for timing, temp-free patch and rerun captures."""
from pathlib import Path as P
import hashlib,json,zipfile
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
sat=P.cwd().parents[1]/'Satomi'
d=P('r18');target=read(d/'patch.json')['target']
for key in ('r18','confirm18'):
 for suffix in ('','-rebuilt'):
  assert digest(P(key+suffix)/('satomi-cn-'+key+'.bin'))==target
disk=next(d.glob('*.bin')).read_bytes()
xa=sat/'r8_gateai_20261228/r9_followup/media/SATOMI.XA'
with xa.open('rb') as f:
 for lba in range(1551,42799):
  assert f.read(2336)==disk[2352*lba+16:2352*(lba+1)]
 assert f.read(1)==b''
zipfile_path=P('satomi-cn-r18-patch.zip')
with zipfile.ZipFile(zipfile_path) as z:
 assert len(z.namelist())==6
 for name in z.namelist():assert z.read(name)==(d/name).read_bytes()
stats={}
for group in ('full','saya','name','town','pickup','counter','combat','reffull','refsaya','rebuilt','write','read'):
 def folder(key):
  if group in ('write','read'):return P(key+'-card')/'work/D1'/group
  return P('takes')/(key+group)
 a,b=map(folder,['r18','confirm18'])
 fs=sorted(a.glob('*.png'))
 assert fs and [p.name for p in fs]==[p.name for p in sorted(b.glob('*.png'))]
 for src in fs:assert digest(src)==digest(b/src.name),src
 stats[group]=len(fs)
sessions=[read(P(k+'-card')/'sessions.json') for k in ['r18','confirm18']]
hashes={t['stages'][mode]['after']for t in sessions for mode in ('write','read')}
assert len(hashes)==1
report=dict(sha256=target,patch_zip_sha256=digest(zipfile_path),xa_2336_sha256=digest(xa),all_xa_sectors_matched=42799-1551,matched_pngs_by_run=stats,total=sum(stats.values()),card_sha256=hashes.pop())
print(report)
(d/'rerun.json').write_text(json.dumps(report,indent=2))

