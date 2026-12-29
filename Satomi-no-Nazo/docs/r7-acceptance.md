# 里见之谜 SLPS-00613 简体中文 r7 最终实验版验收

2026-12-26。本地研究版以 [r7 补丁包](build/Satomi-SLPS00613-r7.zip) 收尾。新确认首卡首档正常读回、普通战胜利、角色成长、返回野外移动和打开状态页。战后仍有日文，未做全流程通关验收。未构建 r8，r6、r7 包及原始材料均未更改。

## 产物与证据来源

| 产物 | SHA-256 |
|---|---|
| 两轨顺序拼接源，沿用构建记录 | `8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889` |
| r7 BIN，运行副本逐一锁定 | `25f8cebc7e1020474c12c7eb995fd952799ffa64dd7542efa14845458c319a6e` |
| [ZIP](build/Satomi-SLPS00613-r7.zip) | `60d4b92a56a815a8096fd25f2e80f90ca8f03d0f6ba23fd1dfb598b41061683c` |
| [xdelta](build/r7/satomi-cn-r7.xdelta) | `7a8aec7d0ec67d987fc734994f900807d5e63fbf71de2765689932e2aad25ebf` |
| [CUE](build/r7/satomi-cn-r7.cue) | `1cecf8b3a85c4ab6cb34cd39d5dde9f33c07e9524e0c8be0d549f1d9a057ce0d` |
| 静音 PCSX-ReARMed 核心 | `111c15c26e01b9ae989f23d176c8bbb604969ece8a53bc4de85dd0503faed1be` |
| 本地 scph5500.bin | `9c0421858e217805f4abe18698afea8d5aa36ff0727eb8484944e00eb5e7eadb` |

既有证据见 [BUILD_NOTES.md](BUILD_NOTES.md) 和 [PROGRESS.md](PROGRESS.md)。沿用原盘回环、Dot 独立解码、第二轨 92,614,704 字节不变、214 扇区白名单及 Form1 EDC/ECC、6486 索引、651 大字与 102+11 小字审计结论。38 个未确认流尾仍保留边界。以前的道场四模式、命中和全灭回标题目验见 `runs/r7_final_live/out/dojo_battle_1/`。本轮没有重跑整套静态审计。

新增证据来自同版核心实际输出的 PNG、RAM 快照、卡文件和输入日志。采用本地字块匹配与数值断言，没有人工看图、改血、写入模拟内存或播放音频。以下所有帧号均从 0 起算。

## 复现

在 Satomi 工作目录内执行。使用已有 Python、numpy、Pillow 和构建模块依赖。已有运行只需两条检查命令。脚本写回各自的检查摘要。

```powershell
python -B -X utf8 check_accept_card.py
python -B -X utf8 check_accept_win.py
```

从零重放用新的目录名。两条线路各自独立，胜利路线从新游戏开始，不依赖写卡结果。保留 `runs/r7_final_live` 内的 test.bin、test.cue、核心和 BIOS，以及 `runs/mcprobe_save_b/play_satomi.py`。仅复制程序与上述运行输入，不复制卡或即时存档。test.cue 仅 BIN 文件名与分发 CUE 不同。新目录已存在时脚本拒绝覆盖。

```powershell
python -B -X utf8 accept_card.py r7_card_again
python -B -X utf8 check_accept_card.py r7_card_again
python -B -X utf8 accept_win.py r7_win_again
python -B -X utf8 check_accept_win.py r7_win_again r7_card_again
```

## 真实记忆卡

[三次进程与完整键表](runs/r7_accept_card/sessions.json) · [像素差与 PNG 哈希](runs/r7_accept_card/checks.json)

核心以 shared 模式生成 128 KiB 原始卡文件 `work/pcsx-card1.mcd`。三个进程均从帧 0 启动，state、save 参数为空，正常卸载、反初始化并以 0 退出。原始快照在 `runs/r7_accept_card/{blank,write,read}.mcd`。

| 进程 | 动作 | SHA-256 |
|---|---|---|
| 40152 | 新卡 | `78b6d4ac9ab4d23caf7e5f04f83539bf5d994cccfb0a709d14ac53d05c8e21ef` |
| 8812 | 沿 routes.json 的 r6 按键表存档，追加 A@14100、14400 | `dbaba0a71bfa26cd3d5a7cf6815689392fce3ae751ae852f0ecaa743db5f6b26` |
| 51940 | 标题下选@1500，A@1600、2100、2400，加载后开菜单 | 与写后逐字节相同 |

- MC 卡头与目录异或校验通过。第 0 块改变 26 字节，第 1 块改变 873 字节，余下 14 块不变。首目录标志 0xA0→0x51，记录 `BISLPS-00613SATOMI00`，SC 数据长 8192 字节。
- [写前森林](runs/r7_accept_card/work/D1/write/13699.png) · [存档完成](runs/r7_accept_card/work/D1/write/14700.png) · [第一档](runs/r7_accept_card/work/D1/read/2300.png) · [读回森林](runs/r7_accept_card/work/D1/read/3000.png) · [停留至 7000](runs/r7_accept_card/work/D1/read/7000.png) · [读后菜单](runs/r7_accept_card/work/D1/read/7150.png)
- 档名含 `かいがんぞい　ゆめわか`。卡偏移 0x26E7 与写前、读后 RAM 偏移 0x1BFC50 同为 `0800b0000a00b0000a00`。13699 与 3000 帧相差 137/61440 像素，全部位于 x179–186、y34–59。与 7000 帧差 273 像素。
- 卡内 0x2628 与 RAM 0x1C19F8 首槽均为 0xC9，拾取前 9760 帧与载入前 2400 帧均为 FF。按 0x80093544 + 0xC9 × 0x18 取指针，得到 0x800115B0，码 8A76 对应[字形表](build/r7/glyph-map.csv)的“壶”。这是物品持有证据。读后 7300 帧的道具列表没有核到可见的“壶”字，不能证明背包名称显示正常。
- 写卡线姓名为 `ゆめわか`，下方无卡路线为 `ゆめわかあ`。两次新游戏分别核验，不能混用人物记录。

## 胜利与成长

[分段 DSL](r7_win.json) · [绝对帧按键](runs/r7_accept_win/inputs.json) · [帧号索引](runs/r7_accept_win/frames.json) · [PNG 与 RAM 哈希](runs/r7_accept_win/result.json) · [断言结果](runs/r7_accept_win/verified.json) · [轨迹](runs/r7_accept_win/out/cold/track.tsv)

三条策略均使用正常操作。探索阶段仅使用 `r7_final_live` 同版存档点和其正常后继，`runs/r7_accept_walk/*.json` 记录分段按键和父子哈希。道场开局连按 △ 仍[全灭](runs/r7_accept_walk/out/rush/500.png)。北行至 BG08 后空手同时攻击三目标，敌 HP 下降很慢，约 250 帧我方两人 HP 均为零，见 [轨迹](runs/r7_accept_walk/out/skirmish/track.tsv)。第三条路线在便利店买装备，依次攻击单个敌人。

最终证据为同一进程帧 0–28036 连续运行，全程禁卡、零 state。先按 `routes.json` 的 r6exit 输入至 16400，再 `A*5@20:2500` 读完家信，依次执行 r7_win.json。每段末尾保留一个无输入边界帧。绝对帧输入为左闭右开，SHA-256 为 `5bf67fe9989295044ecd0e9ffe1ad91e584f05dab194b056d020aafa2f1eea7f`。104 个 PNG 与 RAM 采样，98 个有分段参照的 PNG 逐字节一致，含旧 r7 两帧及本次 96 帧。

| 阶段 | 关键 PNG 与结果 |
|---|---|
| 类型与拾取 | [3800](runs/r7_accept_win/out/cold/3800.png)、[10200](runs/r7_accept_win/out/cold/10200.png)、[10240](runs/r7_accept_win/out/cold/10240.png) 匹配标题和两处壶提示 |
| 补给 | [商店](runs/r7_accept_win/out/cold/21595.png)、[饭团](runs/r7_accept_win/out/cold/22047.png)、[零用钱](runs/r7_accept_win/out/cold/22425.png)、[气枪](runs/r7_accept_win/out/cold/24997.png)、[鼠牙](runs/r7_accept_win/out/cold/25512.png)。利用游戏内低持金对话补给 |
| 地图 | 自宅后门→城镇 BG04 北桥→BG05 北口→[BG08](runs/r7_accept_win/out/cold/26620.png) 西行北上。触发普通战，无需先打师范代或解图书馆密码 |
| 战斗 | [26955](runs/r7_accept_win/out/cold/26955.png) 三敌 36/32/32。依次 △、○、□，即 X、A、Y。[27000](runs/r7_accept_win/out/cold/27000.png) 36/0/32 → [27120](runs/r7_accept_win/out/cold/27120.png) 36/0/0 → [27215](runs/r7_accept_win/out/cold/27215.png) 0/0/0。我方剩 60/73 |
| 成长 | [27321](runs/r7_accept_win/out/cold/27321.png) 体增加 3，[27437](runs/r7_accept_win/out/cold/27437.png) 生业从普通人变为 `てつだい`。两处提示仍为日文 |
| 恢复操作 | [返回野外](runs/r7_accept_win/out/cold/27846.png) 后下行 22 帧，[27913](runs/r7_accept_win/out/cold/27913.png) 坐标由 (62,176) 变为 (62,220)。[菜单](runs/r7_accept_win/out/cold/27967.png) 与 [28036 状态页](runs/r7_accept_win/out/cold/28036.png) 可打开 |

RAM 偏移以 2 MiB 主存起点为零。敌 HP 位于 0x1B5A70、0x1B5AD0、0x1B5B30，指针对应 BG08 的魔地藏与两只咿嘻。主角 0x1B5DAE 起七个小端半字由 `70,10,70,10,8,8,8` 变为 `60,10,103,20,8,8,11`。确认 HP/MP 上限 70/10→103/20、体 8→11 和生业变化。0x92610 持金仍 181，物品槽也未变，未证实战后金币或掉落。轨迹 TSV 无表头，列为帧号、0x1BFC50 六个半字、0xB70E8 两个半字、0x1B5DAE 四个半字、0x1B5ECC 四个半字。战斗敌 HP 和野外移动使用对应帧 RAM 单独取值。

## 留给维护者

- [战后体成长](runs/r7_accept_win/out/cold/27321.png) 和 [生业变化](runs/r7_accept_win/out/cold/27437.png) 的日文已用大字模板定位。候选 EXE 文件偏移为 0x1378、0x138A、0x13C6。生业名 `てつだい` 位于 0x7D278，战斗栏和状态页均出现。保留动态姓名、数值和换行控制，先核实调用路径再改。小字校验同时检查 RAM 字块号和 PNG 对应调色板的前景像素，详见 check_accept_win.py。
- [金钱不足](runs/r7_accept_win/out/cold/21746.png) 和 [未装备](runs/r7_accept_win/out/cold/24608.png) 仍有假名，候选字段为 0x4D94 和 0x2A50。饭团 `おむすび` 0x2A20 涉及大小字库共用，MP 不足等小字仅剩一个已知安全空槽 0x5D。没有验证出低风险的全部替换方案，保留 r7。
- 未测其他档位、覆盖/坏卡、战后再存读、毒与麻痹、MP 不足、图书馆 0613 开门、后续章节、图像视频文字和结局。实验版仅在上述固定核心和 BIOS 上核验。RAM、BIOS、整盘、卡和即时存档均留在本地，不随补丁分发。
