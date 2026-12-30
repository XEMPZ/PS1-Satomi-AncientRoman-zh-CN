# PS1 双作汉化：技术进度总结与未完成清单

**快照时间：2026-12-24（+08）**  
**项目根目录：** `/workspace/ps1_cn_localization`  
**顺序要求：**《Ancient Roman: Power of Dark Side》优先，其后《里見の謎》。

## 总体结论

两作都**尚未完成**。Roman 已有双碟翻译数据、隔离候选补丁、字幕和多轮静态构建审计；但对白新增中文字形在正式 D1 运行路径未显示，标题/姓名 UI 仍出现严重红绿碎片，字幕 hook 尚未在目标场景观察。D1 `LoadText` 的符号字节修正与 `+0x50` 候选未通过运行验收；新静态追踪发现 `CopyString` hook 的源参数相对 staging 偏移字段疑似前进 2 字节，但运行时地址关联仍未捕获。Roman 主线仍是 r2，正式镜像与原始镜像保持未改。

Satomi 有一个有限范围的全量候选补丁，构建、Track 2 保留、重抽取和 xdelta 往返静态审计通过；候选解析并不完整，菜单/图片字、间接文本流及随机起名均未验收。独立 v4 海滩对白 PoC 的「你好呀」实机清晰通过，只证明该 PoC 的目标句和三字字模可用，不能代表全量补丁通过。按顺序要求，Roman 问题解决前不继续推进 Satomi 的实质全量工作。

原始提示还要求完整文本覆盖、双碟或单碟可复现构建、字库和排版预览、验证记录及可供用户点检的指南。当前指南仍是研究笔记，不是完整游玩攻略；项目整体不能标作交付完成。

## 一、《Ancient Roman: Power of Dark Side》（2CD）

### 已完成或已有明确产物

- 54 份 PO 翻译映射、约 11,109 条记录；术语表在 `docs/AR_GLOSSARY.md`。翻译工作覆盖剧情/若干菜单和物品数据，但不能据记录数推断全游戏文本覆盖率。
- D1/D2 的 DAT 文本静态 staging：r4 报告记载 5,411/5,411 与 5,212/5,212 个指针目标记录通过，52 个 DAT 输出与对应源文件等长，NUL/边界检查无失败。此结果不覆盖字体文件、EXE、光盘封装或运行显示。
- 正式候选 D1/D2 xdelta 已生成；构建器在 `tools/build_ar.py`。当前审计均为 `PASS_FULL_BUILD_XDELTA_ROUNDTRIP`，LBA/文件树审计与 xdelta 往返一致。原盘基线与补丁哈希如下：

| 碟 | 原盘 BIN 大小 / SHA-256 | xdelta 大小 / SHA-256 | 重建候选 BIN SHA-256 |
|---|---|---|---|
| D1 | 498,703,968 / `0aa14007783baae369811fc306651359c0055c4c44382285f3e7ecc0b61ab5e5` | 366,230 / `3c8b4ba7bfaade7c01edf1f6fe8ea547f1fe64ee6335dfef11564f8eee20eaab` | `726c0ff51bcdbbe2a3aeaa4719be5076cbca098bb57e168d11c892f69321519b` |
| D2 | 607,500,432 / `4333032347d737da6bbd8d0eb490a0d4ab19bdf2ff5829c93ef63c596b774303` | 360,291 / `3ec6b177370ab67f28a7dfe270a92df8f4f5e4d8d30cc8a27b0612048efc0bd2` | `c55122b786e2f19576f9d7fb64daf3a088c9f58dfa02aab75a24565f5f15281b` |

- D1、D2 正式候选都在 Mednafen/RetroArch 隔离运行中启动到中文标题。D2 曾有代码 stub 被启动清零覆盖的问题，已把 stub 移到空白区并验证标题启动；两盘标题选项仍可见红绿/像素碎片。
- D1/D2 普通对白翻译、菜单字形分配和字幕工作都有大量静态分析/隔离实验。独立菜单 PoC 显示过测试字，但该结果不能代替正式双碟补丁的 UI 验收。
- 已审计外置字幕包 `roman-cn-subtitles-revised.zip`：覆盖 48 段音频 STR 与 17 段视频 STR，每段有 ASS/SRT。候选包中保留外置字幕；STR 内烧录硬字幕仍未通过。
- 战斗语音字幕 overlay 静态编译并进入双碟候选补丁：每盘 CODE.DAT 为 0x8000 字节，hook 调用目标和 delay slot 静态审计通过；实际战斗/商店触发和绘制尚未观察。

### 未完成或未通过

- **对白运行验收失败：**校准后的正式 D1 路线为标题 `Right×3、X×8`，姓名页 `Down×6、Right×10、X`。确认姓名后首句仍是日文「ジョナサン：ヒャ！」，下一句仍是「いたたた・・・」，未见新增汉字；姓名/键盘界面有严重红绿碎裂。证据在 `build/ancient_roman_cn/roman-current-final-D1-audio-hook-runtime-20261223/`。
- **新增字库插入存在硬阻断：**当前日版 FBS 的旧 TIMmer 写入路径会改写 CLUT，造成大面积颜色/透明像素差异。透明底重试也失败；失败副本只在隔离目录，原始素材未动。细节在 `handoff/ROMAN_FONT_INSERT_BLOCKER.md`。需要找到独立于已失败 TIMmer/FBS 写入路径的安全字库写入办法，或修复读写模型后再进行视觉验收。
- **D1 LoadText hook 尚未解决：**LoadText 来源/偏移处理错误会同时影响文本和窗口换行/行数。D1 `+0x50` 候选曾抵达姓名页但出现碎裂，未得到确认后的对白帧；测试串「ああああ」未目视验证。隔离测试 BIN 已恢复到原始快照哈希 `459c8bc41d0e4ddf70f5b6f0e35693f59ffbc6f8c32168e86f07ec41216ed3a0`，失败候选未集成。
- **标题/UI/TIM：**中文标题可见，但最终候选选项/姓名界面仍破碎；部分 TIM 图文和完整 UI 汉化未验收。
- **字幕：**音频 overlay 只有静态通过；无战斗/商店实机触发证据。STR 硬字幕候选未在游戏内播放目标片段，最终补丁保留原视频；外置 SRT 可单独使用。
- **指南：**现有 `docs/GAMEPLAY_RESEARCH_20261223.md` 为研究笔记，不是完整逐章攻略或用户点检指南。

### D1 LoadText 静态传参追踪与诊断边界

- 日版 EXE 静态反汇编显示：`0x8001AB88` 调用 `0x8001C654`；该 helper 读两个字节，保存半字并返回源地址 `+2`。`0x8001ABA0` 使用其返回值，随后 `0x8001ABC8` 把该指针传给 `0x8001F208`。后者保存为 `s2`，在 `0x8001F268` 调用 `CopyString` 时，延迟槽 `move a1,s2` 将它作为 hook 的 `src`。
- r4 staging 把偏移写在原记录首两个字节。例如 D1 S000 `0x20C`：原始 `83 4A ...`，staged 为 `B0 23 83 43 ...`（LE 偏移 `0x23B0`）。若本次运行的 hook 源与该记录起点对应，helper 先消费 `0x23B0` 并返回 `+2`；参考 `LoadText` 再读 `src[0:2]` 就会读到 `83 43`（LE `0x4383`），而不是插入偏移。这是静态传参错位证据，尚未捕获运行时地址对应关系。
- 同一半字还在 `0x8001ABD4` 被取回并传给 `0x800263E0`。因此不能把单纯 `src-2` 视为已验证修复；需要先确认该 helper 对首半字的作用，并保护首码元处理、字符串复制与窗口行数/换行路径。
- 参考 `text.cpp` 仍将 `src[0] | src[1] << 8` 当偏移，以 `0x801F0000 + newPos` 取串，再扫描 NUL/换行并写 `NumWindowLinesPos=0x8013ACD4` 后调用 `CopyString`。`0x801F0000` 是否对应 S000 的 EVFH-relative 起点仍未证实；运行时 hook 入口 `a0/a1` 与 S000 RAM 映射都尚未捕获。`+0x50` 候选失败不决定正确基址。
- S000 文件 LBA 起点为 11116，EVFH 文件偏移为 `0x50`；记录 `0x23B0` 对应物理文件偏移 `0x2400`。文件/扇区地址不能单独证明 RAM 映射。详情见 `handoff/D1_LOADTEXT_STATIC_TRACE_20261224.md`。
- 当前没有新 overlay、ISO/BIN 或运行验收；不集成 D1 hook 变体。后续工作暂停，等待用户审阅本总结和精选研究包。

## 二、《里見の謎》（SLPS-00613）

### 已完成或已有明确产物

- 已定向分析 EXE：文本解析路径、CP932 字形索引和自动命名调用；确定假名/符号池是独立物理区，自动命名相关 pool 范围保留不改。
- 确认剧情字库位于 EXE：汉字记录每字 22 字节，实际 12×11 单色点阵；“中”校准支持按每行低 12 位水平镜像解读。原版自动起名假名/符号池在全量候选中保持 byte-identical。
- 独立 v4 海滩 PoC 已在 Mednafen 实机显示「你好呀」，后续日文也可读；Track 2 CDDA 位置和 PCM 与源音频精确匹配，BPC/EXE/xdelta 往返审计通过。该 PoC 仅证明该剧情目标和三个手工新字模。
- 当前有限范围全量候选：汇总 3,588 个独立源句，写入 6,486 处，覆盖 72 个 BPC；新建 493 个 12×11 字模，候选构建报告称 166 条逐 ID 修订请求均匹配、899 条 review notes。所有这些是候选索引范围统计，并非全游戏已审校覆盖率。
- 候选 BIN 287,844,816 字节，SHA-256 `587e1de10bb8b00919cfc5f35b6105dfc4e41f257008df1dd22b11f465407651`。Track 2 AUDIO 位于 LBA 83,156；92,261,904 字节 PCM 与原 WAV 精确匹配。xdelta 为 113,753 字节，SHA-256 `c232f94bafc4b2e49c2f5c01da5c1a01fd44f5680b65bc9d1703e21db0bc583f`。静态状态为 `BUILD_AND_STATIC_AUDIT_PASS_CANDIDATE_COVERAGE_LIMITED`，不是全量运行通过。
- 自动命名界面两次冷启动都显示预填「ゆめかわ」；这只能证明入口/预填画面，不能证明随机命名逻辑已测试。

### 未完成或未通过

- 全量 BPC 解析器为启发式索引，未覆盖 `hi==FE` 间接文本流；约 2,175 条低置信候选未逐条复核。
- 系统菜单/TIM、图像文字、所有菜单文本、视频 STR 仍未覆盖或仍为原文。菜单专用 CP932 PoC 未生效。
- 随机起名/自动起名逻辑尚未触发并验证；已确认假名池保持未改，不等于起名器行为通过。
- 全量候选没有完整冷启动、多个章节长对白、菜单、存档及起名流程的实机验收。
- `docs/SATOMI_GLOSSARY.md` 指定「ハクハマナ」译为「白滨名」，但全量候选仍有少量旧异译，需统一。
- 原提示要求可复现的一键构建及完整指南；当前存在 `tools/build_satomi.py` 和研究笔记/术语表，但包内 README 会指出构建脚本需要完整项目输入，不能凭精选检查包独立重建镜像；逐章用户攻略未完成。

## 三、可复查的重要路径

- Roman 正式候选补丁与审计：`build/ancient_roman_cn/roman-cn-final-20261223/`
- Roman D1 LoadText 隔离实验：`build/ancient_roman_cn/roman-d1-loadtext-hook-iso-poc-20261223/`
- Roman 最新 DAT staging 报告：`build/ancient_roman_cn/roman-current-raw-text-stage-20261223-r4/`
- Roman 文本映射：`work/ancient_roman_cn/translation_maps/`
- Satomi 全量候选报告、预览与补丁：`build/satomi_cn/full_20261223/`
- Satomi v4 实机 PoC：`build/satomi_cn/poc_story_newglyph_bg00_handpixel_v4_retry1/`
- Satomi 章节翻译和修订：`work/satomi_analysis/chapter_translation/`
- 术语/格式笔记：`docs/AR_GLOSSARY.md`、`docs/SATOMI_GLOSSARY.md`、`docs/SATOMI_BPC_TRACE.md`、`docs/SATOMI_FONT_TRACE.md`
- 原有状态报告与实验记录：`handoff/MORNING_REPORT.md`、`docs/LAB_LOG.md`、`docs/KNOWN_ISSUES.md`

## 四、精选研究包的边界

`PS1_CN_RESEARCH_PACKAGE_20261224.zip` 收录 xdelta（不是完整改造 BIN）、构建脚本、双碟/单碟审计、译文表、字库/格式笔记、关键运行截图和失败现场 JSON。它不含原始 ROM、BIOS 或整盘 BIN；原盘须与包内 README 给出的 SHA-256 匹配。补丁来自未完成候选，不能当作已完成汉化版。研究包内清单及逐文件 SHA-256 以包中的 `MANIFEST.sha256` 为准。
