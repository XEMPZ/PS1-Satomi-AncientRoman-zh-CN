from preview import *
from PIL import ImageFont
import subprocess as sp
from capture import dump,sha
from functools import lru_cache
get=lru_cache(None)(Take)
OUT='Satomi-no-Nazo_zh-CN_r24-dot_发布演示.mp4'
EDL=[
 ('sound',1153,1920,'原始标题、免记忆卡新游戏、主菜单及声音设置大字，切换立体声/单声道并返回'),
 ('story',1530,9919,'主菜单、新游戏、三名角色起名与类型选择、完整海面开场日语原声及中文字幕、海滩交谈与获得壶'),
 ('story',12055,14025,'山脚上阶回家，和母亲谈到异变与壶，推进多轮对话'),
 ('pickup',80,1495,'自宅后门出发，森林岔路向东，打开宝箱获得饭团，切换使用对象并查看壶'),
 ('town',638,1352,'从南门进城，向右与村民交谈，三页对白后沿街北上'),
 ('counter',90,1021,'便利店与店员交谈，移动光标选择，展示新版大字商品名、价格及角色比较栏，购气枪'),
 ('story',24792,25321,'补给后离柜，移动菜单光标，选择主角与气枪，查看攻击数值'),
 ('north',570,1282,'装备后过桥出城，接近山路上的敌人'),
 ('combat',1282,1440,'同一次出城的指令分支，切换法术、道具、待机和攻击，展示无法用提示'),
 ('north',1320,3735,'切回主线，首战击退两敌，体成长，切换主角与同伴状态页，再遇三敌并逐个击退，体成长与职业变化，向北上山')]
def tc(i):return f'{i//216000:02}:{i//3600%60:02}:{i//60%60:02}:{i%60:02}'
def make_text():
 im=Image.new('RGBA',(1440,216))
 d=ImageDraw.Draw(im)
 d.rectangle((0,0,1439,215),fill=(8,16,30,223))
 d.rectangle((0,0,1439,3),fill=(241,203,125,245))
 def txt(y,s,f,size,c):
  font=ImageFont.truetype('C:/Windows/Fonts/'+f,size)
  assert d.textlength(s,font=font)<1360
  d.text((720,y),s,font=font,fill=c,anchor='mm')
 txt(66,'里见之谜   /   r24-dot 汉化实验版   ·   前期模拟器实录片段','msyhbd.ttc',47,'#f4d38d')
 txt(145,'角色卡　·　装备　·　商店　·　战斗','msyh.ttc',38,'#ffffff')
 im.save('credits.png')
def prepare():
 make_text()
 cur=0
 clips=[]
 with open('master.s16le','wb') as audio,open('timeline.csv','w',newline='',encoding='utf-8-sig') as timeline:
  table=csv.writer(timeline)
  table.writerow(['output_frame','source','source_frame','buttons','samples_end_in_take','new_buffer'])
  for n,(src,a,b,desc) in enumerate(EDL):
   t=get(src)
   run=json.loads((t.d/'run.json').read_text(encoding='utf8'))
   assert run['av']['fps']==60 and run['av']['rate']==44100
   inputs=list(csv.reader((t.d/'frames.csv').open()))[1:]
   offset=t.rows[0][4]-735
   s=t.rows[a-1][4] if a else offset
   count=(b-a)*735
   assert abs(t.rows[b-1][4]-s-count)<=2
   with (t.d/'sound.s16le').open('rb') as f:
    f.seek(s*4)
    x=np.frombuffer(f.read(count*4),'<i2').reshape(-1,2).astype(float)
    assert len(x)==count
    fade=round(44100*(.48 if n==len(EDL)-1 else .012))
    x[:529]*=np.linspace(0,1,529)[:,None]
    x[-fade:]*=np.linspace(1,0,fade)[:,None]
    audio.write(np.rint(x).astype('<i2').tobytes())
   for i in range(a,b):
    assert t.rows[i][1:4]==(256,240,2)
    assert abs(t.rows[i][4]-s-(i-a+1)*735)<=20
    table.writerow([cur+i-a,src,i,inputs[i][-1],t.rows[i][4],t.rows[i][5]])
   clips.append(dict(take=src,video=f'takes/{src}/video.raw',audio=f'takes/{src}/sound.s16le',source_in=a,source_out=b,source_tc=[tc(a),tc(b)],source_pcm=[s,s+count],out_in=cur,out_end=cur+b-a,out_tc=[tc(cur),tc(cur+b-a)],description=desc,from_state=run['state']))
   cur+=b-a
 assert cur==18000,cur
 dump('edl.json',dict(output=OUT,fps=60,sample_rate=44100,frames=cur,range='[in,out) / HH:MM:SS:FF',credits_frames=[17820,18000],clips=clips))
 with open('剪辑清单.md','w',encoding='utf8') as f:
  print('# 《里见之谜》r24-dot 汉化实验版发布演示\n\n以 60 帧/秒计，时码末两位为帧。帧号从 0 起，出点不含在内。每段视频与声音同取自对应目录，精确 PCM 位置见 edl.json。\n\n|成片时码|采集目录|原录像帧|原录像时码|内容|\n|---|---|---|---|---|',file=f)
  for k in clips:print('|'+ '|'.join([' – '.join(k['out_tc']), 'takes/'+k['take'],f"{k['source_in']} – {k['source_out']}",' – '.join(k['source_tc']),k['description']])+'|',file=f)
  print('\n最后 3 秒在山路行走画面上叠加版本与界面主题。仅为前期模拟器实录选段，未通关。片段之间跳过部分剧情、补给与装备操作。声音设置是独立 r24-dot 冷启动实录，随后切到同一版本的另一条主线路线。森林宝箱、村民对白、战斗指令切换为主线路线现场生成的独立分支，物品栏与持金不跨分支继承。开场语音完整保留。只剪辑原游戏音视频，未添加音乐。',file=f)
def encode():
 graph='[0:v]scale=1536:1200:flags=neighbor,scale=1440:1080:flags=area:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[v];[2:v]format=yuva420p[ad];[v][ad]overlay=0:H-h:enable=gte(n\\,17820):repeatlast=1,format=yuv420p[out]'
 cmd=['ffmpeg','-y','-hide_banner','-filter_complex_threads','3','-f','rawvideo','-pix_fmt','rgb24','-s','256x240','-r','60','-i','pipe:0','-f','s16le','-ar','44100','-ac','2','-i','master.s16le','-i','credits.png','-filter_complex',graph,'-map','[out]','-map','1:a','-c:v','libx264','-threads:v','6','-preset','veryfast','-crf','16','-g','180','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-movflags','+faststart','-metadata','title=里见之谜 · r24-dot 汉化实验版 | 前期模拟器实录演示','-progress','encode.progress',OUT]
 dump('encoder.json',cmd)
 with open('encode.log','wb') as log:
  p=sp.Popen(cmd,stdin=sp.PIPE,stderr=log)
  for src,a,b,_ in EDL:
   t=get(src)
   prev=-1
   for i in range(a,b):
    pos=t.rows[i][0]
    if pos!=prev:
     t.f.seek(pos)
     pixels=lut[np.frombuffer(t.f.read(256*240*2),'<u2')].tobytes()
     prev=pos
    p.stdin.write(pixels)
  p.stdin.close()
  assert p.wait()==0
 with open('ffprobe.json','wb') as f:sp.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',OUT],stdout=f,check=True)
if __name__=='__main__':
 prepare()
 if len(sys.argv)==1:encode()



