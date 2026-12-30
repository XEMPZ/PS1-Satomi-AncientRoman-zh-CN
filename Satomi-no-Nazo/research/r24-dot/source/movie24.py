from pathlib import Path as P
import json,hashlib,cv2,numpy as np,csv,subprocess
from PIL import Image,ImageDraw,ImageFont
root=P('recordings/r24')
def load(n):return json.loads((root/n).read_text(encoding='utf8'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
prov=load('r24_av_provenance.json');edl=load('edl.json');probe=load('ffprobe.json')
mp=root/edl['output'];assert sha(mp)==load('DOT_new_video_verify.json')['sha256']
video,audio=probe['streams']
assert [video['width'],video['height'],video['avg_frame_rate'],video['nb_frames'],video['display_aspect_ratio']]==[1440,1080,'60/1','18000','4:3']
assert all(float(i['duration'])==300 for i in (video,audio,probe['format']))
assert audio['channels']==2 and audio['sample_rate']=='44100'
assert prov['original_samples']==13230000 and all(r['distinct_source_buffers']>30 for r in prov['clip_checks'])
raw={}
for k,meta in prov['capture_metadata'].items():
 assert meta['hashes']['satomi-cn-r24-dot.bin']==load(P.cwd()/'r24-dot/patch.json')['target']
 path=root/'takes'/k
 raw[k]=list(csv.DictReader((path/'frames.csv').open()))
 assert len(raw[k])==meta['end']+1
timeline=list(csv.DictReader((root/'timeline.csv').open(encoding='utf-8-sig')))
assert len(timeline)==18000
for clip in edl['clips']:
 for i in range(clip['out_in'],clip['out_end']):
  r=timeline[i];assert int(r['output_frame'])==i and r['source']==clip['take'] and int(r['source_frame'])==clip['source_in']+i-clip['out_in']
  assert r['buttons']==raw[r['source']][int(r['source_frame'])]['pad']
flags=[]
for x,y in [(0,180),(13812,14090),(16612,16831)]:
 seg=timeline[x:y];src=seg[0]['source']
 offsets={raw[src][int(r['source_frame'])]['offset']for r in seg}
 assert len(offsets)>1
 flags.append(dict(out=[x,y],take=src,distinct_offsets=len(offsets),buttons=sorted(set(r['buttons']for r in seg if r['buttons']))))
# Include margin before and after the full opening. It lies inside one uncut take.
c=edl['clips'][1];a=2900;z=8500;assert c['take']=='story' and c['source_in']<a<z<c['source_out']
start=c['out_in']+a-c['source_in'];stop=start+z-a;src_sample=c['source_pcm'][0]+(a-c['source_in'])*735
with (root/'takes/story/sound.s16le').open('rb') as f:
 f.seek(4*src_sample);sound=f.read((stop-start)*735*4)
with (root/'master.s16le').open('rb') as f:
 f.seek(start*735*4);assert f.read(len(sound))==sound
op=dict(source_frames=[a,z],output_frames=[start,stop],pre_AAC_identical=True,stereo_pcm_sha256=hashlib.sha256(sound).hexdigest())
for i in [3196,5462,8193]:
 row=raw['story'][i]
 with (root/'takes/story/video.raw').open('rb')as f:
  f.seek(int(row['offset']));u=np.frombuffer(f.read(256*240*2),'<u2').reshape(240,256)
 rgb=np.stack([(u>>11)*255//31,(u>>5&63)*255//63,(u&31)*255//31],2).astype('uint8')
 assert np.array_equal(rgb,np.array(Image.open(f'takes/r24-full/{i}.png')))
frames=[('标题',0,1200),('起名',1,2160),('开场',1,3196),('字幕',1,8193),('对话',2,13000),('宝箱',3,780),('给谁',3,1140),('道具说明',3,1280),('店铺',5,800),('角色选择',6,25020),('装备',6,25080),('候选',6,25200),('无法用',8,1330),('状态',9,2040),('同伴',9,2160),('职业变更',9,3210)]
sheet=Image.new('RGB',(1440,1192),'#141d29');draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
cap=cv2.VideoCapture(str(mp))
checks=[]
for j,(label,idx,n)in enumerate(frames):
 k=edl['clips'][idx];i=k['out_in']+n-k['source_in'];assert k['out_in']<=i<k['out_end']
 cap.set(cv2.CAP_PROP_POS_FRAMES,i);ok,f=cap.read();assert ok
 pic=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)).resize((360,270),Image.Resampling.LANCZOS)
 l=j%4*360;t=j//4*298;sheet.paste(pic,(l,t+28));draw.text((l+8,t+2),f'{i//3600:02d}:{i//60%60:02d}.{i%60:02d}   {label}',font=font,fill='#f9db96')
 checks.append(dict(content=label,out=i,take=k['take'],frame=n))
cap.release();sheet.save(root/'video-focus.jpg',quality=96)
with (root/'strict-decode.log').open('wb')as log:
 subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(mp),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],stdout=log,stderr=log,check=True)
s=(root/'strict-decode.log').read_text();assert 'frame=18000'in s and 'progress=end'in s
out=dict(file=mp.name,sha256=sha(mp),frames=18000,seconds=300,dimensions=[1440,1080],fps=60,DAR='4:3',codec=video['codec_name'],stereo_rate=44100,source_samples=13230000,strict_full_decode='pass',min_AAC_correlation=min(z['correlation']for z in prov['clip_checks']),opening=op,caption_matches=[3196,5462,8193],low_motion=flags,focus=checks)
(root/'video-QA.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8');print(op)

