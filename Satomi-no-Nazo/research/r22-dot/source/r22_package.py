from pathlib import Path as P
from shutil import copy2
import json,hashlib,zipfile
d=P('r22-dot');old=P('r21-dot')
readme=(old/'README.md').read_text(encoding='utf8').replace('r21-dot','r22-dot').replace('3637297095b0f5e9dafafdb186e69c3841bac25308096df72fb6d915072a64bc','6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6').replace('r21-audit.json','r22-audit.json')
a=readme.index('本地验收候选。');z=readme.index('游戏入口',a)
readme=readme[:a]+'''本地验收候选。r22-dot 保留 r21-dot 的原生12像素标题、菜单、状态类别、装备类别、声音设置、记忆卡选择字号改良；追加原生12像素动态状态装备名及属性、战斗底栏武器名/行动/角色名/敌怪名/数值、商店商品名/类别/价格/角色比较栏等。在固定列宽内才扩大，过长自动沿用SimSun2小字；不扩大密集角色卡的HP/MP、职业、姓名等。'''+readme[z:]
(d/'README.md').write_text(readme,encoding='utf8')
issues=(old/'KNOWN_ISSUES.md').read_text(encoding='utf8').replace('r21-dot','r22-dot')
a=issues.index('- **字形**');z=issues.index('- **翻译范围**',a)
issues=issues[:a]+'''- **字形**　保留 r19 全部602个SimSun2小字槽。r22 新的12px字只用于已追踪的特定调用点：战斗底栏、状态装备详细、商店商品及比较栏。状态装备名和属性长度在固定宽度内才放大。战斗武器最多5字、敌名最多6字、角色名按独立框宽；数值组合最多符号+3位，高位/其他尚未转换的提示保留小字。商店商品最多4字变大；全库最长5字的3个商品自动保持8px，价格1–3位原生12px并右对齐，4–5位保持8px，比较栏正负值1–2位大字，3位以上小字。左侧货币单位、上方紧密HP/MP/姓名/职业卡、密集动态列表、存档格、起名假名仍保留8px，强制12px会碰到边框或邻列。个别日文自定义名字字形和日文原画仍保留。60个存档地名受原卡槽宽和BIOS编码限制，部分简称。
'''+issues[z:]
(d/'KNOWN_ISSUES.md').write_text(issues,encoding='utf8')
(d/'PROGRESS.md').write_text('''# r22-dot：三类动态UI大字安全升级

## 范围
基线 r21-dot。依照用户实录反馈：状态页下半部的武器/法术/道具/装备详细名称、攻击防御及数值；战斗下方的武器/空手/未装备/角色名称、攻击/法术/道具/待机、敌怪名、带符号攻击数值；商店左占八行的商品列表、类别标题、价格、右侧名称/攻击防御、角色名及带符号比较数值。保留所有早期字幕、翻译和 r21 原生标题、菜单、声音、读卡修复。上方角色卡、装备选择页狭窄动态行、道具和存档密集列表保持原有SimSun2 8px，不全局扩大。

## 逆向及技术实现
- PCSX-ReARMed 检测原小字 0x8001C3C4/0x8001C488，记录(RA,x,y,source,色)。状态调用 4C274..4C6E0，属性/未装备共享调用必须按x7或x17分别处理；战斗 263A8/263D8/263F0/26648/26978/26A80、26BA0、26B10；商店5C6F0（八行）及5C060选中重绘、5C744价格、5BC10/5BC48表头、5C858人名、5CA7C符号及5CB04数值。具体调用及新载体见build.json。
- 道具、角色及怪物数据主要为原生CP932大字编码；固定使用人工合成的小字号别名需转回已审核的原生大字代码。r22借用原生glyph lookup 0x8001EA50、raster 0x8001D574、sprite 0x80065D4C，与r21共用96B上传/124B绘制函数，不调整原格系统、光标、颜色、背景窗口恢复。
- r22 动态descriptor按窗口区分类，状态、战斗、商店使用各自窗格哨兵，marker为[38,32]交替、区别r21的[38,38]；独立缓存避免旧场景复用VRAM、逐项检查标记并在inactive时重置。实际文本以原生12px两字一组绘制，超长有条件保留原8px。奇数字补透明空白，验证过的两字格布局仍保留。每帧比较实际marker，窗口关闭时不再画。状态属性共享调用区分 x7 未装备固定语句及 x17 实际属性。商店比较与战斗数值读取真正符号，pending仅消耗一次；长度或编码不符合就走原调用。商店金额由原函数的右对齐返回长度 A0=14-长度 决定，1–3位价格显示在x76..111，货币单位仍原x112；4–5位原始8px保持。
- 256个物品表完整枚举：长度1/2/3/4/5字分别5/88/114/46/3，最高价格99999；5字项飞毛腿足袋17800、顺风耳头巾17000、老婆婆之杖3000。左商品名限制4×12，保证5位价格起始x72无重叠；属性表全256条最大7字、64个法术属性最长5字，可容纳8个12px。右比较栏最大三字符（含符号）36px，三位数以上回退；战斗数值最大四字符（含符号）48px。装备动态值窄行保留原小字。
- r22-dot-a 首次动态试验奇数字拷贝偏移、marker冲突致残字，仅保留失败证据；b修复场景隔离和奇数，c新增动态比较值和短价格，d进一步支持3位价格、八个商品行、真实符号有效标志和其他战斗动作。最终r22-dot与d的BIN逐字节完全相同。所有新载体按照原CP932数据引用、r21/r18保留的字形和代码筛选空闲字形槽，不改游戏原始资源区。潜在中后期未知载体冲突无法保证为零。

## 验收
- 195条EXE白名单编辑，30个物理Mode2 Form1扇区相对r21改变，头24字节和EDC/ECC通过，原LOGO.STR、XA与第二音轨完全未改变。原日版两轨直接xdelta解码成功，目标BIN SHA256：
  6ad9d5ea0a9eddbda51d29015c20c8ee3ef741cc7a38cfb8abba537bba431ed6。
- PCSX-ReARMed 真实冷启30388帧（最终d同一BIN）：67张共通截图，50张逐像素相等。新增商店/战斗/状态文本范围变动，其他差异为背景角色、流水动画相位；目视对照见regression-contact.jpg。两开场分支各三张字幕帧逐像素一致；声音10帧完全相同；真实商店购枪、装备、两场战斗、职业变化、拾取物品、商店分支均实测。combat分支实测B切换法术、道具、待机、攻击；未习得法术无法施放，未完全通关。
- QA-only压力测试从同版真实冷启产生的状态，临时在本次模拟器内存把店铺品名指针换成原有最长5字名称，价格替换99999、9999、999、1、比较+999。实拍显示5字和4/5位保持8px、999和1清楚12px且对齐、+999保留8px。没有改最终镜像或用户存档，截图明确注明QA-only。原有游戏真实价格80/130/400/420均大字，+20也大字，实际购物正常。
- 独立空卡->正常写存档->冷启读取，128KiB卡写、读及r19 SHA均为3578d2a0874e96f2c3ac47f2b615b028b5ce482395114857aeb838cb92941d78。Steam RetroArch实际安装的Beetle PSX和SwanStation软件核心独立冷启，读取由r19游戏正常写出的独立测试卡并进入真实游戏、状态菜单，未装备文本和运动鞋/防御数值正常。未使用用户正在运行的前端、私人存档或真机；未宣称实机/全通关。
- 见QA/、r22-audit.json、before-after.png、regression-contact.jpg、MODE-contact.png、stress.png。两种用户实际核心仅测试读卡及早期状态菜单，商店和战斗完整路线用PCSX-ReARMed验证。

## 复建
在原开发目录Satomi（包含r21-dot、原始日版、历史开发依赖与字体）运行：
```
python -B -X utf8 r22_dynamic_d.py r22-dot
python -B -X utf8 patch15.py r22-dot
python -B -X utf8 r22_audit.py
python -B -X utf8 r22_layout_audit.py
```
source保存相关构建和测试脚本，需还原到原开发目录运行。补丁包只含直接从原盘二轨回解的差分、CUE、应用脚本和使用说明，不含原版镜像、游戏影音和字体文件。
''',encoding='utf8')
src=d/'source';src.mkdir(exist_ok=True)
for name in ['r22_dynamic_d.py','r22_carriers.py','r22_layout_audit.py','r22_audit.py','r22_stress_qa.py','r21_dot_b.py','qa.py','card15.py','patch15.py','r20_beetle.py','r21_swan.py']:
 copy2(name,src/name)
for name in ['full','saya','r19sound','pickup','counter','combat','mode','r22beetlestatus']:
 copy2(P('inputs')/(name+'.json'),src/(name+'.json'))
qa=d/'QA';qa.mkdir(exist_ok=True)
groups={'d-full':[1530,2160,3196,5462,8193,8552,17811,18382,20022,20550,20620,20650,21000,24000,25080,25200,26652,27941,28000,28050,28100,28200,28693,28813,29503,29863,30388],'saya':[3714,5790,8154,9450,10400],'sound':[1530,1590,1650,1710,1770,1830,1920,2070,2130,2250],'pickup':[780,1140,1495],'counter':[600,680,735,875],'beetle-status':[2420,2600,4100,4400,4600,4800,4900,5200,5500,5600,5750],'swan-status':[2420,2600,4100,4400,4600,4800,4900,5200,5500,5600,5750],'d-combat':[1280,1330,1360,1390,1420,1450,1540],'d-stress':[600,640,680,700,735]}
for tag,frames in groups.items():
 t=P('takes')/('r22-dot-'+tag)
 for i in frames:
  f=t/f'{i}.png'
  if f.exists():copy2(f,qa/f'{tag}-{i}.png')
 copy2(t/'run.json',qa/f'{tag}-run.json')
copy2('takes/r22-dot-d-stress/QA_ONLY_RAM_INJECTION.json',qa/'QA_ONLY_RAM_INJECTION.json')
copy2('r22-dot-card/sessions.json',qa/'card-sessions.json')
copy2('r22-dot-card/checks.json',qa/'card-checks.json')
for i in (3000,7000):copy2(P('r22-dot-card/work/D1/read')/f'{i}.png',qa/f'card-read-{i}.png')
copy2('r22-regression-contact.jpg',d/'regression-contact.jpg');copy2('r22-mode-contact.png',d/'MODE-contact.png');copy2('takes/r22-dot-d-stress/680.png',d/'stress.png')
def sha(p):
 with P(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
files=['README.md','KNOWN_ISSUES.md','apply_patch.py','patch.json','satomi-cn-r22-dot.cue','satomi-cn-r22-dot.xdelta']
(d/'SHA256SUMS').write_text(''.join(sha(d/p)+'  '+p+'\n'for p in files),encoding='utf8')
z=P('satomi-cn-r22-dot-patch.zip')
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED)as a:
 for p in files+['SHA256SUMS']:a.write(d/p,p)
with zipfile.ZipFile(z)as a:assert a.testzip()is None;print(a.namelist())
P(str(z)+'.sha256').write_text(sha(z)+'  '+z.name+'\n',encoding='utf8')
print(z.stat().st_size,sha(z))
