"""Package untouched PNG callbacks, per-process logs and inputs into an offline index."""
from pathlib import Path as P
import shutil,sys,json,hashlib
v=sys.argv[1];disk=P(v);dest=disk/'QA';card=P(v+'-card')
dest.mkdir(exist_ok=True)
rd=lambda f:json.loads(f.read_text(encoding='utf8'))
live=rd(disk/'live.json')
items=[];sections=[]
def section(key,title,lead):
 sections.append((key,title,lead,[]))
def show(group,ids,labels=''):
 cardtest=group in ['write','read']
 tag=group if group.startswith('old') else v+group
 src=card/'work/D1'/group if cardtest else P('takes')/tag
 out=dest/group
 out.mkdir(exist_ok=True)
 for file in ('run.json','hashes.json' if cardtest else 'inputs.json'):
  shutil.copyfile(src/file,out/file)
 if type(labels)==str:labels=labels.split('|') if labels else [group]*len(ids)
 assert len(labels)==len(ids)
 for i,title in zip(ids,labels):
  f=src/f'{i}.png';p=out/f.name
  shutil.copyfile(f,p)
  assert f.read_bytes()==p.read_bytes()
  path=p.relative_to(dest).as_posix()
  items.append(dict(path=path,original=f.as_posix(),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),title=title))
  sections[-1][3].append(f'<figure><a href="{path}"><img width="256" height="240" src="{path}" alt="{title}" loading="lazy"></a><figcaption>{title}<small>{group} · {i}</small></figcaption></figure>')
section('pair','同帧对照','每对先看 r10，再看 '+v+'。同一组按键，两次冷启。点击图片可查看原始 PNG。')
for k,ch in [('full','泉'),('saya','千夜')]:
 for j in [0,len(live[k]['rows'])//2,-1]:
  i=live[k]['rows'][j]['sampled_frame']
  show('ref'+k,[i],'r10 · '+ch);show(k,[i],v+' · '+ch)
section('main','主线冷启','从标题连续运行到山路。帧号取自 60 Hz 模拟器回调，完整按键与启动参数见 full 目录。')
show('full',[1350,1530,1800,2160,2520,2790,8329,8552,9000,9450,13000,13950,15840,20640,25080,25200,27973,28093,28273,28693,28813,29503,29743,29863,30388],'标题|新游戏|梦若|洋介|拉布莉|分支选择|字幕已结束|首段对白|海滩对话|得到壶|家中|母亲对话|得到金币|便利店|装备槽|武器列表|第一战|战斗中|体力提升|梦若状态|拉布莉状态|第二战|战后结算|职业变更|返回山路')
for k,ch in [('full','泉'),('saya','千夜')]:
 r=live[k]['rows']
 section(k,ch+' · '+str(len(r))+' 句','独立冷启。每句按时间段中点取一帧。下方数字为预计起句时间，按对应 XA 通道起点计算。')
 show(k,[x['sampled_frame'] for x in r],[f"第 {i+1:02d} 句 · {x['start_XA']:.2f} 秒"for i,x in enumerate(r)])
 if k=='saya':show(k,[2790,8329,8552,9000,10400],'人物选择|字幕已结束|首段对白|对话继续|离开海滩')
section('paths','菜单和支线','使用本版主线冷启过程保存的现场分支操作。帧号从载入现场后重新计数。')
show('name',[240,360,440,500,700],'默认名|删除末字|切换片假名|输入符号|确认到洋介')
show('town',[780,960,1110],'镇民对话一|镇民对话二|镇民对话三')
show('pickup',[780,1140,1320],'饭团入手|选择使用对象|返回菜单')
show('counter',[420,540,720,780,840],'便利店问候|类别|气枪价格|买入确认|金币扣减')
show('combat',[1310,1340,1370,1400,1430],'攻击|法术未装备|道具未装备|待机|切回攻击')
section('card','独立记忆卡存读','全新独立 128 KiB 虚拟记忆卡，存档和读档分别启动进程。未使用模拟器即时存档。')
show('write',[13699,14500,14700],'海岸小道|写入中|存档完成')
show('read',[2300,3000,7300],'选档页|读回位置|读回道具')
section('ref','r10 复现','沿相同路线核对旧版。假名输入表仍可使用，留意默认人名、装备栏和转职消息。')
show('old',[1350,1800,2160,2520,4200,6030,8100,8550,25200],'标题|主人公|朋友|爱犬|海面|海面与署名|海岸|对白|装备')
show('oldcounter',[420,720],'便利店|武器')
show('oldpickup',[780],'拾取')
show('oldtown',[780,960],'镇民一|镇民二')
show('oldnorth',[1320,2040,2160,3240],'战斗|角色状态|爱犬状态|职业变更')
section('rebuild','补丁回解冷启','原盘两轨回解到独立新目录，再以生成的 CUE 启动。')
show('rebuilt',[1350,1800,3196,5462,8193,8329,8552,9450],'标题|起名|开头|中段|末句|字幕结束|对白|剧情继续')
for f in ['sessions.json','checks.json']:shutil.copyfile(card/f,dest/f)
(dest/'frames.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
head="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>里见之谜 · 模拟器画面核对</title>
<style>*{box-sizing:border-box}body{max-width:1250px;margin:auto;padding:2rem 4%;background:#10171e;color:#e9f1f3;font:16px/1.65 system-ui,sans-serif}h1,h2{line-height:1.3}h2{margin:2.8rem 0 0}p,small{color:#afc2cf}small{display:block;font-variant-numeric:tabular-nums}a{color:#70ddc1}nav{display:flex;flex-wrap:wrap;gap:1rem}article{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(256px,100%),1fr))}#pair article{grid-template-columns:repeat(2,minmax(0,1fr))}figure{margin:0;background:#1b2732;border-radius:5px;overflow:hidden}img{width:100%;height:auto;image-rendering:pixelated;display:block}figcaption{padding:9px 14px}</style><body id="top">"""
nav=''.join(f'<a href="#{key}">{title}</a>' for key,title,_,_ in sections)
html=head+f'<h1>里见之谜 · {v} 验收画面</h1><p>PCSX-ReARMed ／ 256 × 240 ／ 原始帧。图片下方为测试说明，游戏画面内的文字来自镜像。</p><nav>{nav}</nav>'
for key,title,lead,content in sections:
 html+=f'<section id="{key}"><h2>{title}</h2><p>{lead}</p><article>'+''.join(content)+'</article><p><a href="#top">回到目录 ↑</a></p></section>'
(dest/'index.html').write_text(html+'</body></html>',encoding='utf8')
print(len(items),'entries',len(list(dest.rglob('*.png'))),'files')

