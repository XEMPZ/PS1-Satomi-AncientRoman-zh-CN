# Roman 本机构建

从 Roman 根目录运行。handoff、原盘目录、字体目录只读。工具和输出置于当前目录。使用 Python 原生解析 ISO9660 与 Mode 2，按需抽取文件，旧版 xdelta 用 stdout 流式解码。不会把旧 EXE 当作可靠补丁基线。
## v06 本地工程复现

已验证工具为 Windows Python 3.13.7、NumPy 2.3.4、Pillow 12.3.0、fontTools 4.61.1、xdelta3 3.3.0。所有命令都从 Roman 根目录执行，不用 Python -O。当前工程不需要下载、重装或全量重编译。

### 一次复现

    python rebuild.py check07
    python verify.py

check07 是未使用的轮次名，每次换一个。第一条复核已有 recover.json 和源文件，重建正文、字表、图块、菜单和扇区，在内存中计算整个镜像摘要，校验 delivery/D1.json、D2.json，不新建整盘。已实际执行 python rebuild.py reproduce06，两盘均复现。第二条核对工作 BIN、音视频范围、原文和显存证据，需要已有 work/D1、D2/accept06 采样。

如需重新生成 BIN 和补丁，执行 python rebuild.py image07 --images。它会在已归档上轮补丁且现有镜像哈希相符时刷新 work/D1、work/D2 下各自唯一的工作 BIN，写入配套 CUE，每轮 xdelta 与 disc.json 独立保存。已存在的轮次目录不会复用。交付包位于 delivery。只做补丁应用请用其中的 apply.py。

### 输入

- 日版原盘来自 ../../ 下的同名文件夹。D1 源 SHA-256 为 0aa14007783baae369811fc306651359c0055c4c44382285f3e7ecc0b61ab5e5，D2 为 4333032347d737da6bbd8d0eb490a0d4ab19bdf2ff5829c93ef63c596b774303。字体来自 ../../../../汉化常用字体及说明。各字体文件的 SHA-256 见 stage.json。
- handoff/project/roman/patches 下两份旧 xdelta 和审计、static-text-stage/text-pointer-audit.csv、font-expansion/glyph_manifest_expanded.csv 均只读。缺少原始 expanded PO 时用旧补丁流式复原译文，保留原字节。不需要原来的 Linux ELF 工具、完整 dump、mcs 或 polib。脚本与 edits 目录、delivery 下两份 Dn.json、原盘、字体和 handoff 是独立重建需要的输入。
- 上游 Eight-Mansions/Ancient-Roman 固定提交 691e1a85fde69d160ca09031720e834cc780fa7d，选定文件位于 refs/upstream。libretro/pcsx_rearmed 固定提交 e18c57469424764a191275868fa292da5899cb42，源码及本机 .o 缓存在 refs/pcsx。没有复用英化的固定文本基址。动态验证读取本地 SCPH-5500 ZIP 到 work/scph5500.bin，交付包不含 BIOS、游戏镜像或模拟器。
- 交接文档中早期 BIN 使用新增 CODE.DAT 和调色板覆盖的方式。本版直接从日版 EXE 和 BASE.FBS 起步，保留四份按审计验证过的旧译 TIM。未修改存档或模拟器系统设置。

### 脚本和已执行步骤

1. python recover.py 1 2 可从两盘重建 jp、r4、iso.json、text.json 和 recover.json。已分盘执行。恢复脚本比对原盘及旧版整盘哈希，按需抽取文件。丢失缓存时 rebuild.py 也会调用。每盘保留一组工作缓存。
2. python align.py 定位说话人错位，reconcile.py 拆分 D1 S001 的合句，按去首尾半角空格的日文原字节查找另一盘同句，优先同文件、近偏移。resolve_text.py 读取 edits/repaired.json 和 edits/extra.json 中固定的修订。前者来自 553 种待修日文，后者含追加补译、跨盘恢复和用语调整。无需重新生成这两份表。work/Dn/v06/dialogue.csv 按源文件和字节偏移保留日文、原译、最终文字、来源、存放方式及新位置。review.csv 是复核清单，其中包含主动重排换行的句子。匹配同句无法自动判断人物语气。
3. python stage.py 1 v06 和 python stage.py 2 v06 已执行。D1 5021 条相对引用、212 条原长、178 条原位尾部填空。D2 分别为 5001、211、0。菜单及姓名每盘 500 个审计写入位置。新源字段用 FA 至 FC 表示窗口高度，后两字节各存 7 位非零编码的相对距离。实际目标由调用者的源指针加该距离得到，不向前取字节。每条原版首个 NUL 的位置不变，译文池仅写入同一 EVFH 内的零区。两盘复制入口分别在 0x8001F268 与 0x8001F120，商店标题为 0x8001B2F8 与 0x8001B1B0。新增指令位于 EXE 原字表的连续 FFFF 区，编码分配跳过该区。原有 0x80017D64 / 0x80017C1C 文件加载器保持原状。
4. glyphs.py 以原正文和菜单两张表的空项重新分配编码，默认名为凯。12 像素融合字体用于正文，7 像素 ChillBitmap 用于小菜单，缺字用本地宋体回退。字模写入第 9 至 11 页全空格和第 13 页独立空位面。避开第 15 页和调色板。菜单第二个选择值指向现有第 3 位面颜色表。没有重写 CLUT。glyphs.json 中的 code 对应 EXE 表索引 code 减 0x8140，token 记录实际贴图页、位置、选择位。新增字形另有逐字像素摘要。
5. python disc.py 1 v06 和 python disc.py 2 v06 已执行。只在原 LBA 上写回同长文件改变的 Mode 2 Form 1 数据扇区，重新计算 EDC、ECC P、Q。所有原扇区写前也要求校验正确。每个结果回读 ISO，再用 xdelta3 -e -9 -A -s 和 xdelta3 -d -c -s 编码、流式验证。重复编码与交付补丁逐字节一致。无音轨或媒体重建。
6. python verify.py 复查原盘与镜像的所有扇区、运行日志、图块与字形。D1 659 个和 D2 641 个扇区发生变化，均属于限定文件，原有 LBA 与盘长一致。两盘第 446 帧原版以及 v06 的两个 RECT 都精确还原。后续采样第 15 页有 16761 字节动态差异，使用的第 9 至 14 页与文件一致。观察仅适用于所采样的场景。

### 模拟器与运行证据

现成 DLL 可直接用。仅在需要恢复本机代码修改时对上述固定提交运行下列命令。build-core.ps1 设定进程内的相对临时目录，增量编译解释器及 GPU，使用缓存。此前构建默认 cc 不存在，中文绝对临时路径导致汇编器失败，改用 gcc 和相对目录解决。当前 DLL 的 SHA-256 在每轮 run.json。

    python instrument.py
    python eval-core.py
    ./build-core.ps1

以下冷启动脚本已跑过，重跑需换未使用的输出目录，或用 python replay.py replay07。输入项依次是按钮、起始帧、终止帧、周期和保持帧数。A 对应圆圈，Y 对应方块。使用解释器版 PCSX-ReARMed，关闭音频输出，不保存卡片。完整记录见 work/Dn/accept06/run.json、trace.jsonl、hashes.json 和同级 accept06-audit.json。

    python play.py 1 accept06 8850 --bin work/D1/Roman-CN-D1.bin --keys start/300/1450/80/5,A/1460/1500/45/4,A/1501/2500/60/5,start/1700/2650/160/5,left/2720/2725/60/6,up/2760/2765/60/6,A/2820/6850/70/4,Y/7850/7855/10/6,A/8130/8135/10/6,A/8280/8285/10/6,B/8450/8620/100/6,down/8670/8675/10/6,A/8730/8735/10/6 --every 200 --snap 446,2700,2870,3500,3790,4700,6700,8100,8800 --save 2700,6800 --watch 83b78 --evaluate v06
    python play.py 2 accept06 2400 --bin work/D2/Roman-CN-D2.bin --keys start/300/1450/80/5,A/1460/1500/45/4,A/1501/2500/60/5,start/1700/2650/160/5,left/2720/2725/60/6,up/2760/2765/60/6,A/2820/6500/70/4 --every 200 --snap 446,1600 --watch 83b78 --evaluate v06

D1 原版 jp01、jp03 建立路径。control、toggle 两组从相同 2700.state 开始。只改 VRAM 中日文「ジ」一位面，画面差限于首字，恢复后再比一致。v06 第 2650 帧 EVFH 位于 0x8011D3C4，源地址 0x8011D580 对应 S000.DAT 0x20C。按实测地址对照了 31 次复制。第 2870 帧“乔纳森：呀！”每字 13×13 区域与显存位面逐像素相符。第 6417 帧加载后续场景。第 6700 帧村庄，8100 帧菜单，8800 帧装备。另有 name06 改名回显和 D2 load06 从 CUE 进入继续菜单的测试。

engine.py 在正常重放结束后，独立调用模拟器解释器里的两盘原机函数。用镜像读出每个 EVFH，轮换三个测试基址，运行字符串拼接、改名和分行代码，核对缓冲区、窗口行数和每行有效字符。D1 5411、D2 5212 条，均无不匹配。此后不再恢复游戏。该测试不执行整段剧情，也没有用 D1 存档冒充 D2 实玩。

### 仍需实玩或校审

D2 缺能进入后半程的实际换盘存档。只确认到原版与中文标题、继续、读卡及换盘提示。未验证真机、完整战斗、全部商店、存读档、换盘、结局或其他模拟器。动态贴图覆写风险不能由开场排除。小菜单字偏小、标题旧图有黑框、姓名键盘为日文，自定义长名可能影响断行。非 S00 资源和未登记文本没有穷尽。沿用的旧译可能有语义、术语、断句问题。附带独立字幕文件，未接入游戏内语音或视频渲染。
## 2026-12-26 v07 字表边界修正

事实：AGY 交接确认 D1 物理表为 `mt[0x169d]` 与 `dt[0x1733]`，`dt` 尾部 15 个汉字是原版正文表，不属于菜单表。先执行只读 `python ..\AGY_Roman\scripts\fbs_codec.py audit-tables ...`，v06 两盘全部碰撞为 0、保护区不变；因此源码修正不要求重写已确认镜像。

修改：`glyphs.py` 分开读取两张表；候选池对 `i>=len(mt)` 只检查 `dt`；native 集合不再用同一个长度读 `mt`。新增 `audit_fbs.py`，复现 11 项碰撞、FBS 保护区和 `dt` 尾部 15 字检查；`rebuild.py` 在 staging 后强制执行该审计。

执行：`python stage.py 1 v07`、`python stage.py 2 v07`、`python audit_fbs.py v07`、`python rebuild.py v08`。v07 与 v06 的共同产物逐文件零差异；v08 干跑 D1 输出 `376d4a4df32163dda881aa08f23cd9cb87733758abf6c7482b63d7980cb93446`、659 扇区，D2 输出 `fd75cb9e9af52507de7c851b375691c2172bd036a96c221cb3ff143ead232628`、641 扇区。为避免无意义完整 BIN，未在 v07/v08 生成镜像。

失败与处理：初次写 `dry.json` 的一行 Python 把字符串传给 `dict()` 位置参数而失败，已改为显式键值；`audit_fbs.py` 首版把 `cleared_original_bits=0` 当布尔项导致 `all_clear=false`，已改为显式要求布尔保护区为 true 且清零数为 0。case-init 首次用不存在的原盘 EXE 路径失败，后改用本地提取副本完成离线授权记录。

## 2026-12-26 sweep01 动态对白复核

事实：`work/D1/sweep01` 从 `walk01/14000.state` 继续，输入为固定 A 连按加 12 段折线走位，运行到 20000 帧正常结束。trace 在 16803、16907、17603、17707、17903、18007、18603、18707 帧进入 `0x8001F208`；四个源地址映射到 `S000.DAT` 静态条目 151、152、160、161。源串开头的 `FA` 与两个 7 位编码字节是 v06 hook 的相对指针，不是新发现的日文缺陷。

验证：`python detect_text.py 1 v06 work/D1/sweep01 ... --kind dialog` 扫描全部采样 PNG，命中 8 帧。16900/18700 匹配“男人：把大家召集起来，/到底想干什么？”，17000/18800 匹配“不、不可能吧……/难道要把我们一网打”，17700/18000 匹配“少女：听说北边有一座叫赫尔盖斯特的/森林。”，17800/18100 匹配“听说那是非常危险的森林……”。每个命中都在 100/160/220 三个阈值重复成立。

边界：该轮只证明从当前状态触发的 4 条 NPC 对白渲染正确，不证明矿山村全剧情、首战、保存或换盘。截图仍按 100 帧采样，未使用图像工具人工读图。`run.json` SHA-256 `78bc0f94febb197b8cfb09a109ed0c29e72967995140de8ca749845b4105765a`，`trace.jsonl` `df9aefe629186f197cb26fc76043b80662a57f827aadcd57e7d4014f3dd5acb9`，`text-detection.json` `e2c17ee644494fe2a45287a6d95fb0b900b22192e4376fad3b33ac984240bf41`。

## 2026-12-26 四向 NPC 探针

事实：四个探针均从同一 `sweep01/20000.state` 加载，输入为 A 每 100 帧 5 帧，并分别持续按上/下/左/右 1500 帧；额外监听 `0x80026880`、`0x80026950`、`0x800855E4`。向上在 20740 进入地图包加载函数，`0x80017D64` 以 `a1=0x80165A9C`、`a2=0x112000` 装载 `S00/S000.DAT`，随后触发条目 172–174（食堂女人）。向右触发条目 139–141（男人）。向下与向左均无 `0x8001F208`。

验证：`npc-up-01` 的 21300/21400/21500 分别匹配“食堂女人：你饿了吗？”、“不过，这食堂可没有多余的食物给你。”、“还是回宿舍睡觉最好。”；`npc-right-01` 的 20500/20600/20700 与 20900/21000/21100 匹配“男人：喂，听说了吗？”、“听说昨天在矿山里发现了一颗发着/诡异光芒的球。”、“听说是颗黑得发亮、怪吓人的球？”。全部命中在 100/160/220 三个阈值重复成立。

边界：向上路线已进入室内并触发食堂女人，但她是否属于假期事件必需的 4 名广场 NPC 仍未证明；向右男人应为广场 NPC 之一。当前已实证广场路线中的男人 139–141、151–152 与少女 160–161，尚需定位第 4 名必需 NPC 或假期事件触发。未把室内 NPC 对话计入“4 名广场 NPC 全部完成”。

## 2026-12-26 青年对象定位实验

事实：`0x80025078` 以玩家坐标与各对象尾段坐标计算距离并按朝向选择对象；`0x800201C8` 调 `0x800223F4(index)`，对象编号加 2 后作为脚本编号进入 `0x8001FC14`。RAM 解析确认对象 0 为玩家，1/2/3/4 为四个广场 NPC，其中 2 是青年。映射：1→3（少女）、2→4（青年）、3→5（男人）、4→6（旧男人）。

执行：

    python play.py 1 youth-hit-03 7200 --bin work/D1/Roman-CN-D1.bin --start 6801 --keys right/6801/6850/50/50,up/6901/6910/10/10,A/7000/7200/100/5 --every 100 --snap 6850,6900,6910,7000,7100,7200 --save 6910,7000,7100,7200 --state work/D1/accept06/6800.state --watch 201c8 223f4 1fc14 1fd04 1ab88 1f208
    python detect_text.py 1 v06 work/D1/youth-hit-03 "青年：呜呜……搞什么啊，" "害得我难受得不得了。" --kind dialog

结果：7000 触发对象 2/脚本 4，7000 与 7104 进入文本例程；7100/7200 像素模板三阈值命中中文。`trace.jsonl` SHA-256 `bfaeae3217597d58ffceaf9b35430ca0fbca268824af7575b925d80854a64092`。失败输入保留为 `youth-hit-01/02` 证据，不作为重复测试路线。

## 2026-12-26 青年后连续触发少女

事实：从 `youth-hit-03/7200.state` 继续并按屏幕相对坐标迭代。`route-girl-05/9490` 时少女距离约 532，主要在右方；右向 10 帧后 9512 立即按 A 成功触发对象 1/脚本 3。随后 `route-girl-finish-01` 于 9608 触发第二句并关闭对白。

验证：`route-girl-07/9600` 三阈值命中“少女：听说北边有一座叫赫尔盖斯特的”；`route-girl-finish-01/9700` 三阈值命中“听说那是非常危险的森林……”。`route-girl-01` 曾触发脚本 10 的食堂环境提示，不是 NPC 对话，已从 NPC 计数排除。

## 2026-12-26 旧人对象定位与触发

事实：从 `route-girl-finish-01/9900.state` 起做无输入冷却、四向探针与两次追击，确认对象 4 持续移动。最终在 `route-old-intercept-01/11600.state` 附近，右+下 12 帧后立即按 A，11616 触发对象 4、脚本 6；`0x8001F208` 源缓冲解码为条目 151 的日文原句 `男：みんなを集めていったい何をするつもりなんじゃ？`。

验证：`route-old-hit-01` 在 11660/11680/11700 帧三阈值命中“男人：把大家召集起来，”和“到底想干什么？”。关键哈希：run `88f891a32f472a85a9b0c3a0caabe8ca3c6c61fbdcbd438e2b140e66619ffd58`，trace `49c34af2b7cb0c0c620591a09985cdcfc2570ea74df6edf87b92b2cd2b49701a`，text-detection `1746910980083cd95a20dea03195b70301eaa4fda7fe679262d0781391237095`。

边界：当前只完成对象 4 的首句动态验证，尚未证明第二句 152、假期事件或后续流程。

## 2026-12-26 旧人第二句

事实：从 `route-old-hit-01/11700.state` 继续按 A，11708 进入 `0x8001F208`，源缓冲对应条目 152；11780/11800 帧三阈值命中“不、不可能吧……难道要把我们一网打”和“尽……”。

验证：`route-old-finish-01` 证明对象 4 的两句均正常渲染。关键哈希：run `dc8f73ae0e5c8153050100ab8f8519d86a96b07f9fb0481e2caa79ad11450571`，trace `150214567300d4fc40e82e022599883f39e4366aac22b1c34fd50ba959e638a1`，text-detection `0a3a30208311179fd8b182ef76232bad5b3f8a92ba7a0d007e8ef757371c81e9`。

边界：旧人两句已通过，当前仍未证明假期事件、MAP1-1/MAP1-2、首战、保存或换盘。

## 2026-12-26 v09/v10 菜单字体统一与 UV 回卷修复构建说明

- **脚本扩展（向后兼容 v06）**：
  - `glyphs.py`：`raster()` 新增 `menu_font='muzai'`（使用 `MuzaiPixelFix.ttf @12` 直接绘制进 8×12 画布并断言 16×16 无裁切）；`generate()` 新增 `fresh_menu_carriers=False`（开启时对 27 个中日共有菜单字从 `pool` 分配新载体，保持原版 `mt`/`dt` 不变，且 `menuslots()` 限制 `col in range(31)` 避开 `u1=(248+8)&0xFF=0` 溢出）。
  - `stage.py`：支持可选 `--muzai` 参数（默认仍复现 v06）。
  - `disc.py`：支持可选 `--isolated` 参数，将 BIN/CUE/xdelta 写入 `work/Dn/<ver>/`，不覆盖 `work/Dn/Roman-CN-Dn.bin` 或 `active.json`，不自动改写 `PROGRESS.md`。
  - `audit_fbs.py`：新增 `mt_u_wrap` 检查（`col * 8 + 8 >= 256`），默认严格失败；新增 `allow_legacy_u_wrap=False` 供 `rebuild.py` 兼容复现历史 v06。
  - `verify.py`：自动优先读取 `work/Dn/<ver>/Roman-CN-Dn.bin`。
  - 新增 `rebuild_v10.py`（从源码与原盘内存中复现 v10 并强校验 `mt_u_wrap == 0`）与 `pack_v10.py`（打包独立 `delivery-v10/` 与 `Roman-CN-v10-local.zip`，绝不覆盖 v06）。
- **AGY 存读/换盘/首战接口说明**：
  - `play.py` 尚未合并 `RETRO_ENVIRONMENT_GET_VARIABLE (cmd 15)`；隔离测试在 `work/v10-test/` 复用 `AGY_Roman_Runtime/harness.py` 副本（`pcsx_rearmed_memcard1=shared`，`--swap-wait 2.5`，纯 ASCII `Roman-CN-v10.m3u`）。
  - Round 1/2 已证反向换盘（D2 读 D1 卡提示换回 D1）、真实存读卡与首战普迦（v06）；正向剧情换盘 D1→D2 仍待后续到达诺特拉斯港节点验证。
