# 里见之谜 SLPS-00613 简体中文 r7（保留 r6 只读）

2026-12-26 的最新本地实验候选。原盘、handoff、r6 及其补丁包均保持只读未改。r7 在严格冻结 r6 **651 个大字映射（494+157）与 102 个小字字块**的前提下，仅增补 11 个空白小字槽位，修复实机曝光的战斗 UI、通用选择框、全灭提示、道场/图书馆/家信 BPC 缺陷与高优先误译（地之卷轴、希哈）。

## 2026-12-26 最终实验版验收补记

本次只做 r7 验收。包、CUE、xdelta、映射及轨道未改。详细哈希、局限与图片索引见 [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md)。下列命令仅核对本次已有证据，输出校验摘要。

```powershell
python -B -X utf8 check_accept_card.py
python -B -X utf8 check_accept_win.py
```

- 真实卡用核心 shared 模式，文件 131072 字节，保存和加载为不同进程。空卡变动 899 字节。存档完成、选档和地图记录、物品槽 0xC9 回读通过。卡 SHA-256 为 dbaba0a71bfa26cd3d5a7cf6815689392fce3ae751ae852f0ecaa743db5f6b26。
- 战斗用 accept_win.py 从帧 0 至 28036，禁卡、无即时存档。BG08 三敌 HP 清零后体 8→11、HP 上限 70→103、MP 上限 10→20，返回野外可移动并开状态页。104 个采样，98 个有同版分段参考的 PNG 全部一致。成长提示与新生业仍有日文。
- 以下复建命令属于旧构建记录。验收复跑请用 FINAL_ACCEPTANCE.md 中的新目录命令，避免覆盖冻结产物。

## r7 使用补丁

[r7 本地补丁包](build/Satomi-SLPS00613-r7.zip) 仅含 xdelta、合并 CUE、apply_r7.py 和 README。解压后进入解压目录，执行：

```powershell
python -B apply_r7.py "原始两轨 BIN 所在目录"
```

| 文件 | SHA-256 |
|---|---|
| 两轨顺序拼接源 | 8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889 |
| r7 BIN | 25f8cebc7e1020474c12c7eb995fd952799ffa64dd7542efa14845458c319a6e |
| r7 CUE | 1cecf8b3a85c4ab6cb34cd39d5dde9f33c07e9524e0c8be0d549f1d9a057ce0d |
| r7 xdelta · 120,636 字节 | 7a8aec7d0ec67d987fc734994f900807d5e63fbf71de2765689932e2aad25ebf |
| r7 补丁 ZIP | 60d4b92a56a815a8096fd25f2e80f90ca8f03d0f6ba23fd1dfb598b41061683c |

## r7 复建与验收命令

```powershell
$env:TEMP=$PWD.Path; $env:TMP=$PWD.Path; $env:PYTHONDONTWRITEBYTECODE='1'
python -X utf8 build_r7.py
python -X utf8 build_r7.py --recheck
python -X utf8 audit_r7.py r7
python -X utf8 run_r7_final_verify.py
python -X utf8 package_r7.py
```

## r7 改动依据与证据边界

1. **大字与小字冻结不变量**：`audit_r7.py` 逐项验证 r7 的 651 个大字映射（字符、carrier、偏移、22 字节位图）及 102 个 r6 小字字块与 `build/r6` 逐字节相等。
2. **新增 11 个空白小字槽位**（SimSun2 8px 全部 ≤7×7 像素，原 `SYSTEM0.TPC` 全 `0x55` 空白，经 `sub_8001C488` 精确反汇编确认映射，4 个扩展槽位 `0x817f`/`0x837f`/`0x8147`/`0x8159` 在 EXE 与 BPC 中均 0 命中）：`濒:82f9`、`死:82fa`、`空:82fb`、`手:82fc`、`待:82fd`、`机:82fe`、`拾:82ff`、`物:817f`、`普:837f`、`通:8147`、`人:8159`。空白槽 `0x5d` (`817d`) 仍空闲。
3. **EXE 小字新增（10 处，全部经 JAL/表反汇编确认走 `sub_8001C3C4`）**：`0x14f4` 濒死（以全角空格补齐 10 字节覆盖原`普通人`第 3 字，修复首轮实机捕获的`濒死人`残字）、`0x1534` 攻击、`0x1544` 空手、`0x1554` 法术、`0x1570` 未装备、`0x1580` 无法用、`0x158c` 道具、`0x1598` 待机、`0x2b78` 拾取物（说明表 `0x80095068`）、`0x7d256` 普通人（职业表 `0x8008ca50`）。
4. **EXE 大字新增（3 处，全部经反汇编确认走 `sub_8001FA4C`）**：`0x0b9c` `是　　　否　　`（保留原左右高亮列 0 与 4）、`0x83382` `倒下了……`、`0x8339e` `等人全灭了……`（均保留前导 `20 ff` 动态姓名占位符）。所有 MIPS 指令段 `0x4d92:0x6a494` 与 `0x6a494:0x6d350` 假名/符号区逐字节未改；动态默认名 `ゆめわか` (`0x82c88`)、`ラブリー` (`0x82da8`) 逐字节未改。
5. **BPC 修订（15 个 ID，全部复用 r6 既有大字映射，无新增大字）**：ID2283/1031（家信 `、齐心协力` / `前进哦！`，保留动态犬名）、ID606/1106（图书馆门禁 `「还没输入密码` / `无法进去」`）、ID651（道场 `“来吧！”`）、`ちのまきもの`→`地之卷轴`（ID2175×2/438/2176×2/2177/2178/3039/381，共 9 处）、`ヒハ`→`希哈`/`希哈茶`（ID787×2/1165/3145×2，共 5 处）。
6. **刻意未改的关键发现（双渲染器冲突）**：物品名表 `0x80093544`（stride `0x18`，含 `おむすび` `0x2a20` 与 `つぼ` `0x1db0`）在原始代码中同时被大字拾取 `0x80053358`（`jal 0x8001e034`）与 22+ 处小字菜单/战斗/商店（`jal 0x8001c3c4`）调用。r7 未将 `おむすび` 改为大字载体，实机已确认其在背包菜单（`runs/r7_final_live/out/chest_bag/1207.png`）正常可读，不会变成空白；彻底汉化物品名表需未来 r8 在 `0x80053358` 引入双表/动态路由补丁。
7. **实机验证与证据**：
   - 静态：214 个改动扇区白名单 + Form1 EDC/ECC、72 BPC 6486 跨度、`3453+1258+889` 表项（保留 38 个未确认流尾边界）、第二轨 92,614,704 字节全等、`xdelta3` 回环与独立 ZIP 回解全通过。
   - 冷启：`runs/r7_final_gate` 18 组 73 字逐像素通过；`runs/r7_final_live` 从帧 0 冷启无旧 state，目视确认家信（`16400.png`）、背包 `おむすび`（`1207.png`）、道场 `是/否`（`115.png`）、`“来吧！”`（`175.png`）、战斗四模式与 `普通人/濒死/空手/未装备/无法用`（`300/600/660/700.png`）、命中火花（`800.png`，双跑 SHA-256 `b655619f3d22bdf219713e36aa4d84ca69f96dcb85123ce1c0a658be3eb2f5db`）、全灭（`920.png`）与干净返回标题画面。
   - 最终补验见 [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md)。首卡首档与普通战胜利、体成长及生业变化已通过。其余未覆盖项包括图书馆密码门打开、`←拾取物` 实屏触发（已静态与字段验证，未在当前无钥匙背包触发显示）、`まひ/どく/ＭＰがたりない`（未在道场暴露且仅余 1 个空白小字槽位）、图片文字与视频、全流程通关。

---

# 历史记录 · r6 阶段（保持只读）

# 里见之谜 SLPS-00613 简体中文 r6

2026-12-26 的本地实验候选。原盘和 handoff 保持只读。r6 取代前文旧的验证状态。PCSX-ReARMed 可用。旧表 494 条字节一致仅证明复用了同一份记录，后续实屏检查发现位图取位错误，已在 r4 至 r6 修正。

## 使用补丁

[本地补丁包](build/Satomi-SLPS00613-r6.zip) 只含 xdelta、合并 CUE、apply_r6.py 和 README。解压后进入解压目录，用 Python 3.11+ 和 PATH 中的 xdelta3 执行以下命令。请把参数换成原版两轨的目录。已有可直接加载的 [r6 CUE](build/r6/satomi-cn-r6.cue)，与同目录 BIN 配对。

```powershell
python -B apply_r6.py "原始两轨 BIN 所在目录"
```

按 Track 1、Track 2 顺序拼接作为 xdelta 源。脚本验证两轨、合并源、补丁、CUE 与输出，在脚本所在目录新建 applied，不覆盖已有目录。CUE 的 INDEX 00 为 18:26:56，即 LBA 83006，INDEX 01 为 18:28:56，即 LBA 83156。审计从 83006 开始覆盖整个第二轨 92,614,704 字节，包括前 150 扇区。

| 文件 | SHA-256 |
|---|---|
| Track 1 | 6fae755c9baf8266e838f37c2d990b2302a6decdd600f5c262538ffacd744ee8 |
| Track 2 | 7d97afd3daa5ce8bb77adcdb1f88baff8f52f4b838d6c4570bdd0f9cfe9dd54b |
| 两轨顺序拼接 | 8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889 |
| r6 BIN | f50fa2510cab6d25ae634f16e6c227bac97267a6180fdee59225cf5fcd4cd57f |
| r6 CUE | cebf2f3750796976212d21943e991a64a12b6d05a7bf33c3f897dab2b714083e |
| r6 xdelta · 118,927 字节 | 73f99bf0b154106bd4a3d7a5ea39ac24b43af05ca6af8343cba4b1e93b4d06f4 |
| 补丁 ZIP | 65a0b09c2563f491cdb320b62fbc6a72a31dc35176eb34501926940df6076ae4 |

## 工作副本复建

本次使用 Windows Python 3.13.7、Pillow 12.3.0、NumPy 2.3.4 和本机 xdelta3。以下命令从 Satomi 目录执行。构建目录和运行 ID 要用空闲名称，已存在时脚本停止。这里的 r6 和 r6-recheck 都已生成，复建时可在全新的接管副本用同一相对目录布局。已有副本无需重建即可重复静态与像素验收。

```powershell
$env:TEMP=$PWD.Path
$env:TMP=$PWD.Path
$env:PYTHONDONTWRITEBYTECODE='1'
python -X utf8 build_release.py r6
python -X utf8 build_release.py r6 --recheck
python -X utf8 audit_release.py r6
python -X utf8 run_route.py r6 build/r6/satomi-cn-r6.bin fresh-r6
python -X utf8 verify_frames.py fresh-r6 r6
python -X utf8 run_route.py r6exit build/r6/satomi-cn-r6.bin fresh-home
```

- build_release.py 从 ../../Satomi no Nazo (Japan) 的原始 BIN 取数。restored/original-concat.bin 仅作 xdelta 的已核对源。沿用 build_candidate.py 的原始扇区读写、LBA 及 EDC/ECC 逻辑，依赖 handoff 内 FROZEN_MAP、MANIFEST_5408 和 LBA_REPORT。新构建不依赖旧候选镜像。不要用 Python -O 跳过断言。
- type-source.csv 固化 699d80 的八项人物描述，menu-source.csv 固化 OpenCode 的 EXE 菜单清单。translation.py 维护逐 ID 译文调整。menu_tiles.py 读取 ../../../../汉化常用字体及说明 下的融合像素体简体 12px 和 SimSun2.TTC，field_menu.py 维护随身菜单。字体 SHA-256、改动扇区和小字码表见 [revision.json](build/r6/revision.json)。
- audit_release.py 读取 ../OpenCode_Satomi/out/text-table-streams.json 对照原盘和新盘的已知表项。没有重扫 hi==FE。独立审计在其解析到的实际流中报告 0 个间接命中。没有把未知表或原清单中 38 个未确认流尾推定为已验证。
- run_route.py 从 routes.json 取输入，replay.py 只读复制 ../Satomi_validation 的同一脚本、core 和 BIOS 到 runs/新运行名。先检查三者哈希，再复制新 BIN、生成相对路径 test.cue。每次从帧 0 启动，不加载 state。具体帧参数、脚本哈希和 BIN 见各次 context.json，逐帧文件哈希见 work/D1/cold/hashes.json。
- 已完成两次原盘构建。r6-recheck 与 r6 的构建阶段文件逐项同哈希。package_r6.py 仅生成本地测试包。work/package-test-r6 已实际解压、回解。runs/package-r6 与 runs/r6 的同路线 717 个采样 PNG 哈希完全相等。evidence.py 生成 [实屏索引](build/r6/screens.html) 及 SHA256SUMS.txt，浏览时保持 runs 与 build 的目录关系。

## 修订依据与可复核边界

1. r2 只修标题。build_candidate.py 原有描述循环没有独立标题字段。按 build_satomi_typemenu.py 的 0x4B80 读取 7ea131 和 699d80 两份 EXE 并逐字节比对，30 字节换为“你喜欢哪种类型？”及零填充。保留后续双零，只有 LBA 32 改动。r2 BIN 为 3acb1b1a78747992975304599c7ad2afc24695f7251ae842a6e99cf5ed26b33e。
2. 5408 和 ad767f 的第 10200 帧缺字相同。原版 1_A/BG00.BPC 的 0x2C09A 为 ID2515，旧译“罐”使用 E3A3，超出游戏索引范围。r3 以 8A76“壶”替换，保留 22 字节跨度，独立复建哈希与 OpenCode 静态候选相同。第 10240 帧的 EXE 0x1DB0 道具名和 0x43EC 后缀是另一条路径。build_revision.py r2 / r3 / r4 保留这些中间构建，报告见 build 下同名目录。
3. r4 保留旧 494 个汉字编码和偏移，按实际绘制顺序更换位图。0x8001D574 按每行首字节 bit7 到 bit0、次字节 bit7 往下取点。旧小端低 12 位预览会漏笔画。当前为大端高 11 位，融合像素体 11×11 有效区，原手绘“你”也用推荐字体重绘。原 EXE 0x6A648 至 0x6D350 前的假名和符号池不变。
4. r5 从原版重写 6486 个已知日文跨度，170 处译文与 5408 不同，包括全角化半角英数、修正日中混排和统一“壶”等。此前 287 种异常码中有半角字节误配。按真实字符和修订译文增补 157 个编码，共 651 个自定义字模。扩展槽排除了旧映射、已索引日中用字和旧审计范围的 EXE 非字库字节对。仍存在未索引数据引用同码的风险。ID782 白滨名城、ID778/3121 努族用语仅静态验收。
5. 0x8001C3C4 和 0x8001C488 调用的小字路径跳过普通汉字。VRAM 与 SYSTEM0.TPC 的 0x41200 起 16,384 字节匹配。r6 借 102 个原空白字块，8×8 格中用最多 7×7 点绘字。97 处小字字段、17 处大字字段纳入 EXE 清单。独立复核确认字块以外没有改动，未更换模拟器或原游戏绘制指令。
6. ID2229 的原程序 0x8001DEDC 至 0x8001DEEC 执行列号左移 1 位、加列号、左移 2 位、加 16，得 X=16+12×列号。0x8001D6DC 的精灵宽 11、高 12。第 9760 帧第二行 y=177，“壶”在 x=52，“嘛”在 x=64，5 字各 11×11 前景点阵与实屏相同。未套用旧模拟器 X=63/62 的实验。仅证实该画面，不能推出所有场景间距正常。

## 证据分类

- 静态核验见 [readback.json](build/r6/readback.json)。对照 72 个已索引 BPC，6486 处源字节与目标译文逐条回读，6071 处实际有差异。3453 个 text_tables、1258 个 scene_tables、889 个 tables60 目录项保持原样。共 74 个文件、207 个扇区存在差异。比较全盘改动与白名单和 Form1 EDC/ECC。xdelta 解码字节完全相同。
- [text-map.csv](build/r6/text-map.csv) 保存原文、译文、旧译、地址和目标十六进制。[glyph-map.csv](build/r6/glyph-map.csv) 保存 651 个分配与点阵，[glyph-check.csv](build/r6/glyph-check.csv) 保存文本使用的 1526 种大字路径字符及目标字形。[whitelist.csv](build/r6/whitelist.csv) 保存改动范围及前后字节。静态非空和编码一致无法替代逐字校对。
- [像素检查](runs/r6/frame-check.json) 共 18 组、73 字。1500 无卡开局、2200 姓名标签、3800 类型和确认提示、9760 ID2229、9900 对白、10200 和 10240 两种拾取、13850 随身菜单、14000 无卡存档。小字同时核对 RAM 字块编号及 VRAM。抽查帧以外的显示不在该结论内。
- 冷启动目视到达 11200 森林，11800 移动触发对白。独立 r6exit 走上台阶，13500 到家，16400 家中对白。r6stairs 方向走偏，仅留诊断。姓名池保持假名，未统计随机结果分布。
- 仍未核验实际存卡、读档、战斗、后期和全通。职业名等可见日文尚存，图片文字和 STR 视频未做完整汉化。原有译文仍需逐场校对，部分短句因等长补空有明显间隔。实验版仅作本地验证，未发布。



---

## 历史记录 · ad767f 阶段（已由上文更新）


## 2026-12-26 增量工具链与冻结映射

- 官方源码：`work/tools/mkpsxiso`，commit `a6b11ea86e67c189137ac50a4066044b3fdb0525`。
- Windows 编译：MinGW 16.2.0 + CMake 4.4.2 + Ninja，`MKPSXISO_NO_LIBFLAC=ON`。
- 产物：`work/tools/mkpsxiso/build-windows/mkpsxiso.exe`、`dumpsxiso.exe`。
- EDC/ECC：按官方 `src/mkpsxiso/edcecc.cpp` 移植；本盘 Form1 ECC 使用 zero-address 模式。
- 复现证明：`7ea131` + 8 个类型描述 span + LBA32 校验重算 = `699d80`，SHA-256 `699d80fa4c627d584435fe27ad0cb976d77187fedb43771e594d89a608094135`。
- 冻结映射：`5408` / `699d80` 494/494；`41be` 493/494，仅“嘛”字形缺失。

## 正式增量候选

- 构建入口：`python build_candidate.py --rebuild`
- 输出目录：`build/satomi-cn-merged-20261226/`
- BIN：`satomi-cn-merged.bin`，287,844,816 bytes，SHA-256 `ad767f0933fc70be463ccfcc6065de8ea192d1d1f6734cb9d15a36c282ca1be1`
- CUE：`satomi-cn-merged.cue`，SHA-256 `1618cf2d803f985ec5129b4c86a96f561d710c4fe83cd9643f61fbf2c7f0e871`
- xdelta：`satomi-cn-merged.xdelta`，111,147 bytes，SHA-256 `6ca7030949354bcd8bfa2f4013012b708a2c842508d589f140e4f3622ee3c283`
- 静态审计：
  - 494/494 字形记录与位图匹配，非空，且无 carrier 冲突。
  - 6486/6486 BPC 索引位置匹配；其中 6482 条与 `5408` 基线一致，4 条为 ID782 / Nu ID778 / ID3121 有意修订。
  - 18/18 受影响文件经官方 Windows `dumpsxiso` 解包后哈希一致。
  - xdelta roundtrip 精确一致；Track 2 CDDA 字节完全一致。
- 运行边界：未运行冷启动、姓名/类型、拾取、常见对白、战斗、存档、系统菜单或 hi==FE 间接文本；本候选不构成完整通关验收。
