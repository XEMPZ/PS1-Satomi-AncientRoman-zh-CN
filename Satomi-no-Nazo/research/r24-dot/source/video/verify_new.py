from pathlib import Path as P
import subprocess,json,hashlib,cv2
from PIL import Image,ImageDraw
p=next(P('.').glob('*.mp4'))
j=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
v=next(x for x in j['streams'] if x['codec_type']=='video'); a=next(x for x in j['streams'] if x['codec_type']=='audio')
assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1440,1080,'60/1',18000)
assert abs(float(j['format']['duration'])-300)<0.1 and a['channels']==2
c=cv2.VideoCapture(str(p)); times=[1,10,20,26,40,55,70,85,100,115,125,136,145,155,170,185,190,197,203,206,215,223,230,233,235,238,240,241,242,243,246,251,258,259,260,267,270,276,288,291,293,295,297,299]
im=Image.new('RGB',(320*4,260*((len(times)+3)//4)),(15,15,15));d=ImageDraw.Draw(im)
for i,t in enumerate(times):
 c.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,f=c.read();assert ok
 x=(i%4)*320;y=(i//4)*260;im.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f,(320,240),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)),(x,y));d.text((x+4,y+242),f'{t//60:02d}:{t%60:02d}',fill='white')
c.release();im.save('DOT_new_video_contact.jpg',quality=93)
with open('DOT_decode.log','wb') as log:
 proc=subprocess.run(['ffmpeg','-v','info','-nostdin','-i',str(p),'-vf','blackdetect=d=1:pix_th=.10,freezedetect=n=-50dB:d=3','-af','volumedetect','-f','null','-'],stdout=log,stderr=log)
assert proc.returncode==0
j['sha256']=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
P('DOT_new_video_verify.json').write_text(json.dumps(j,indent=2))
print(p,j['sha256'],j['format']['duration'])
