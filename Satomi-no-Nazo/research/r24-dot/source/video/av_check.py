from pathlib import Path as P
import numpy as np,subprocess,json,hashlib
p=next(P('.').glob('*.mp4'))
r=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vn','-f','s16le','-ac','2','-ar','44100','pipe:1'],stdout=subprocess.PIPE,check=True)
a=np.frombuffer(r.stdout,dtype='<i2').reshape(-1,2); b=np.memmap('master.s16le',dtype='<i2',mode='r').reshape(-1,2)
assert len(b)==13230000; assert abs(len(a)-len(b))<2048
edl=json.loads(P('edl.json').read_text(encoding='utf8')); checks=[]
for clip in edl['clips']:
 start=clip['out_in']*735;end=clip['out_end']*735;src=clip['take']
 # Compare decoded stereo mix to exact native PCM slice (AAC lossy).
 n=min(len(a),end)-start
 aa=a[start:start+n:6].astype('float64');bb=b[start:start+n:6].astype('float64')
 rms=lambda x:float(np.sqrt(np.mean(x*x)))
 corr=float(np.corrcoef(aa.ravel(),bb.ravel())[0,1])
 checks.append({'take':src,'frames':clip['out_end']-clip['out_in'],'decoded_rms':rms(aa),'original_rms':rms(bb),'correlation':corr,'difference_rms':rms(aa-bb)})
 assert corr>0.95,(clip,corr)
run={x.parent.name:json.loads(x.read_text(encoding='utf8')) for x in P('takes').glob('*/run.json')}
assert all(meta['hashes']['satomi-cn-r24-dot.bin']=='0c88c1ff567a59873fb86f8cd41e56f54b0fff323540337aa05409f5c20c05e3' for meta in run.values())
assert run['story']['state'] is None and run['sound']['state'] is None
assert all(meta['state'] is None or (P(meta['state']).exists() and int(P(meta['state']).stem)in run['story']['saves']) for meta in run.values())
# Distinct emulator refresh buffers for each output clip, not artwork/stills.
import csv
for clip,check in zip(edl['clips'],checks):
 rows=list(csv.DictReader((P('takes')/clip['take']/'frames.csv').open()))
 selected=rows[clip['source_in']:clip['source_out']]
 unique=len(set(r['offset'] for r in selected))
 check['distinct_source_buffers']=unique
 check['input_frames']=sum(bool(r['pad']) for r in selected)
 assert unique>30
P('r24_av_provenance.json').write_text(json.dumps({'audio_samples':len(a),'original_samples':len(b),'clip_checks':checks,'capture_metadata':run},ensure_ascii=False,indent=2),encoding='utf8')
print(checks)

