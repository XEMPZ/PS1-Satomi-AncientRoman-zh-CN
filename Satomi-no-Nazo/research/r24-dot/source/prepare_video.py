from pathlib import Path as P
import json,shutil
root=P('recordings/r24');root.mkdir()
old=P('../../../汉化发布视频新版_20261230/Satomi_r22')
v=P('r24-dot-rebuilt')
sha=json.loads(P('r24-dot/patch.json').read_text())['target']
for p in ['takes','inputs','work']:(root/p).mkdir()
for p in [*P('work').glob('*'),*v.glob('*.bin'),*v.glob('*.cue')]:shutil.copy2(p,root/'work'/p.name)
for name in ('story','town','counter','r19sound','north'):
 shutil.copy2(old/'inputs'/f'{name}.json',root/'inputs'/f'{name}.json')
for src,dst in [('inspect23','pickup'),('combat','combat')]:
 shutil.copy2(P('inputs')/f'{src}.json',root/'inputs'/f'{dst}.json')
for n in ['capture','edit','preview','sheet','verify_new','av_check','record_new']:
 s=(old/(n+'.py')).read_text(encoding='utf8').replace('r22-dot','r24-dot').replace('r22_av','r24_av').replace('6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6',sha)
 if n=='record_new':
  s=s.replace("d={'story':","d={'sound':(2300,None,[]),'combat':(1540,26652,[]),'story':").replace("f'inputs/{n}.json'","'inputs/r19sound.json' if n=='sound' else f'inputs/{n}.json'").replace("('story','pickup','town','counter','north')","('story','sound','pickup','town','counter','combat','north')")
 if n=='edit':
  s=s.replace("12055,14145","12055,14025").replace("('north',570,3735,'装备后过桥出城，首战击退两敌","('north',570,1282,'装备后过桥出城，接近山路上的敌人'),\n ('combat',1282,1440,'同一次出城的指令分支，切换法术、道具、待机和攻击，展示无法用提示'),\n ('north',1320,3735,'切回主线，首战击退两敌")
  s=s.replace('https://github.com/XEMPZ/PS1-Satomi-AncientRoman-zh-CN','角色卡　·　装备　·　商店　·　战斗').replace("'segoeui.ttf',38","'msyh.ttc',38").replace('版本与 GitHub 地址','版本与界面主题').replace('森林宝箱、村民对白','森林宝箱、村民对白、战斗指令切换').replace('；只剪辑','。只剪辑')
 if n=='verify_new':s=s.replace("times=[0,4,10,20,30,40,50,60,70,80,90,100,110,120,130,140,150,160,170,180,190,200,210,220,230,240,250,260,270,280,290,298]","times=[1,10,20,26,40,55,70,85,100,115,125,136,145,155,170,185,190,197,203,206,215,223,230,233,235,238,240,241,242,243,246,251,258,259,260,267,270,276,288,291,293,295,297,299]")
 (root/(n+'.py')).write_text(s,encoding='utf8')
print(root)

