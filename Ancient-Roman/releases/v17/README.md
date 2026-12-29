# 远古浪漫：黑暗之力 v17 原生大字帮助修复技术报告

## 结论和使用方法

此隔离候选在 v16.1 原镜像基础上合并魔防缺字、改良序章，以及 12 条明确的菜单帮助文本原生大字渲染；仅修改发布候选的必要扇区，保存原始镜像不变。不是全局字号调整。两款 Steam RetroArch 核心（SwanStation 软件渲染、Beetle PSX 软件渲染）均冷启 D1 进入游戏，实际打开六个菜单分支验证；D2 均进入标题且新游戏正确要求插入 D1。完整 PCSX-ReARMed 录制路线 46,056 帧跑通并真记忆卡保存、D1冷启动读回、D2 识别同一存档并提示应使用 D1。尚未从 D1 自然剧情推进到真正 D2 内容，因此 D2 剧情中的帮助页动态呈现仍属于静态验证，不能宣称已完整通关或实机验证。

补丁使用 Python 3.12+ 及 PATH 内的 xdelta3，准备与 D1.json/D2.json 的 source SHA-256 相符的原始日版2352字节/扇区 BIN。在解压目录执行：

```powershell
python apply_patch.py 1 '原始日版D1.bin' --verify
python apply_patch.py 2 '原始日版D2.bin' --verify
python apply_patch.py 1 '原始日版D1.bin'
python apply_patch.py 2 '原始日版D2.bin'
```

加载同目录 `Roman-CN.m3u`，如路径存在编码兼容问题，将同目录移到纯 ASCII 路径。切盘注意共用记忆卡。拒绝覆盖不匹配的现有镜像和存档。

## Evidence → Finding → Path

| 编号 | 证据与复现 | 发现、可信度、状态 |
|---|---|---|
| E-001 / F-001 | D1/D2实际菜单编码和 MT token：`patch_magic_def.py`、`v17-glyph-D1-atlas.json`/D2 | 魔抗的“抗”字码8D52小字token FFFF，原字模不存在。改为已正确渲染的“防”9668，MT token D52C。已修复，高可信。 |
| E-002 / F-002 | `trace_help3/{magic,equip,status}/calls.json`；`trace_help_more.py` | 最终帮助文本独立调用点，a3 指向静态文本，可限定12条。已实际原型验证。 |
| E-003 / F-003 | `D1-code.txt`/`D2-code.txt` 及 `D1-prototype.json`/D2 | 248字节的MIPS wrapper及白名单表均位于原先FFFF且不存在映射字形的保留字码区。两个盘调用点及指令校验通过。 |
| E-004 / F-004 | `evidence/help-prototype-sheet.png`、`evidence/help-prototype-pixel-diff.json`；复现 `probe.py` / `branch_menu.py` | 两个实际安装核心、六个菜单提示正确。四个同帧对比中，全帧差分严格局限于帮助字行。高可信。 |
| E-005 / F-005 | `evidence/help-pcsx-diff.json`、`evidence/help-replay-save-sheet.png`、`evidence/d2-boot-sheet.png`；原工程输入时间线和 `qa.py` | 完整冷启路线182张共同截图，173张全帧完全相同，9张仅帮助字行变化；真卡存读档通过。D2正确请求D1。高可信；非全通关。 |
| E-006 / F-006 | `D1.json`/D2 SHA-256、`prototype-help-D1-atlas.json`/D2、补丁独立流式回解 | 镜像尺寸、文件目录、扇区头未变，ECC/EDC重算；新增改动D1 2扇区、D2 3扇区；已知菜单1712个字码引用零缺失、580小字和1802/1804大字映射一致，唯一空白是正常全角空格。|

P-001 callflow（E-002、E-003、E-004）：

```mermaid
flowchart TD
 A[菜单更新 8004da68] --> B[80056388 → 80056400]
 B --> C[最终帮助调用 80056694]
 C --> D{a2.count=22 且 a3 静态白名单?}
 D -->|是| E[13×13 POLY_FT4 坐标]
 E --> F[原生大字UV 8003e0d8]
 F --> G[原队列 8003dda8 按实际字符数提交]
 D -->|否| H[恢复22格8×12坐标]
 H --> I[原小字 800403b4]
```

## 原理与限制

原始最终帮助 call-site D1 `0x80056694` / D2 `0x8005654c`，RA 为下一条延迟槽之后，a0 为 OT，a1 为交替的40B POLY_FT4 数据，a2 指向 `<4HI>` 描述符 `(10,8,22,7,0x80013f7c)`（D1），a3 指向文本。D1 实测 magic A/B buffer `0x80106724/0x80106a94`、equip A/B `0x80109854/0x80109bc4`、status A/B `0x801081a4/0x80108514`。顶点字段 8/10、16/18、24/26、32/34，旧起点(-36,50)、8×12。宽框22×8=176像素；已知12条最多8字（实际占104px），均满足13×13布局、全字符大字字库有效。未修改其他文字绘制路径。大字选择原有 dialogue UV及CLUT，保持原来的颜色，不以纹理拉伸代替。

保留原来的密集状态、道具列表、装备分类、数值字段与名字选择8×12，避免动它们的列宽、光标与碰撞范围。原小字为用户字体库的 MuzaiPixelFix，属于原生小字布局约束，不是字体文件选错。商店等其他函数和变量格式串未经同一几何合同验证，不盲目扩大。D2 切盘提示是另一条调用路径，保持小字。白名单之外且同一22格调用点恢复全部旧坐标，防止两页切换残留先前大字几何。

| 盘 | Hook | 代码区 | 表区 | 修改扇区(LBA) |
|--|--|--|--|--|
| D1 | 80056694 | 800938f0 | 80093aec | 165,288 |
| D2 | 8005654c | 800937a8 | 800939a4 | 165,287,288 |

每盘实际EXE更改340字节。菜单字形表0x8500–0x857f与0x85fe–0x863f段原本均FFFF且清单/现有1712引用无映射；仅作为独立保留机器码/常量空间，不应被未来汉化用作字码分配。未修改序章 STR/音频（增量对比全盘扇区已校验）。

## 开发者复建

已有通过的序章+魔防基线 SHA 见 `D1.json`/`D2.json` 的 base。`build/refs/D{1,2}/v13_status_labels_candidate6/` 包含参考字码清单，可独立用此基线重新生成帮助层。构建依赖 Python、capstone，静态审查另需 NumPy；不要求使用商业模型。

```powershell
python build/patch_help_prototype.py baseline_intro_glyph output build/refs
```

输出 SHA 必须和D1/D2.json的output相同。若基础版本不同，禁止盲合并：编译入口、保留字码、字符串编码、大小、扇区类型均有正断言。原始日版到本次最终输出的 xdelta 已独立回解验证。`incremental/`为序章+魔防基线到本帮助修复的微小补丁，不可错误应用到 v16.1。

原工程 PCSX视频复现：顺序回放 `汉化发布视频_20261229/Roman/takes/{play,set1,loadout,duel}/timeline.csv` 至44700帧，此时真实已完成第一轮战斗；继续180空帧，Y6，空38，A6，空120，即会显示魔法选人“请选择使用者。”与状态栏“魔防”；再A6、空120进入“没有可用的魔法。”。可以使用原工程 `nav.py` 的 GameRunner.step()。更多实际分支见 `trace_help_more.py` 与 `branch_menu.py`。

## 验证摘要 / 时间线（2026-12-30）

- 魔防修复双盘实际8个屏幕比对，差异只在防字区域；既有菜单 1712 字码引用无缺字。
- 00:40 帮助只读分析后形成 D1 局部原型。
- 00:42 SwanStation 与 Beetle 的六菜单截图验收完成；四类同帧截图像素差分均只在帮助字行。D2构建同样通过静态条件。
- 00:44 两个原版输入补丁与增量补丁回解 SHA 通过，D2双核心冷启及46,056帧D1路线完成；使用单独测试真记忆卡。
- 00:45 D1重新冷启读回、D2正确识别卡，128KiB卡的SHA完全一致；182帧对比173完全相同、9仅帮助文字变化。未声称真D2剧情或MiSTer实机通关。
