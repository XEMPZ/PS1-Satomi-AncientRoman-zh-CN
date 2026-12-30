# 汉化测试流程（三级）

默认先跑离线回归；只有行为必须在游戏里观察时才运行模拟器。完整重封与冷启动留给模块集成或候选验收，不随每个小改动重复。

## Level 1：离线回归

从 `project/` 目录运行：

```bash
python3 tools/tests/test_offline.py --game all --suite all
python3 tools/tests/test_offline.py --game roman --suite text
python3 tools/tests/test_offline.py --game satomi --suite font
```

脚本只读已生成的映射、审计报告和候选文件，核对文本/指针统计、已审计字形回读、LBA/xdelta 结果，以及 Satomi 候选 BIN 的大小与 SHA-256；不会重建镜像、改写候选或启动模拟器。退出码 `0` 表示已检查项通过，`1` 表示回归失败，`2` 表示测试输入或报告不完整。

## Level 2：模拟器最小路线

Roman 路线会在临时目录里以原盘副本为基线应用现有 D1/D2 xdelta，不改原盘或正式候选；另起临时 Mednafen HOME 和独立 Xvfb 显示，回放保存的输入序列并截取固定节点：

```bash
python3 tools/tests/test_runtime.py --game roman --disc 1 --scene title-name
python3 tools/tests/test_runtime.py --game roman --disc 1 --scene first-dialogue
```

第一条采集标题及固定输入后的画面；第二条继续按记录的姓名确认序列并采集后续画面。每次的 xdelta 日志、Mednafen 日志、PNG 与 `run-result.json` 写入 `evidence/runtime-regression/`，结果同时记录耗时。Roman 返回 `CAPTURED_PENDING_UI_ASSERTION`，只确认脚本重放和截图链路完成，不等于游戏目标场景通过。

2026-12-24 D1 历史探针（隔离前状态）：`KP_6` / SDL scancode 94 是 Circle 映射。`roman-d1-20261224-115417/` 临时加入一次 Circle 后，画面出现红绿碎裂区域，但未到姓名页或对白；该临时动作随后从标准 `menu_name` 序列移除，`roman-d1-20261224-115254/` 是无 Circle 对照。此记录只是旧探针，不是当前停点；固定回放及最新逐变量 A/B 结论见 `evidence/runtime-regression/roman-d1-isolation-summary-20261224.md`。

Satomi 的既有海滩→壶→森林路线已有运行验收，不为重复证明而重跑；下列命令核对候选基线 SHA、验收记录和关键截图是否仍在：

```bash
python3 tools/tests/test_runtime.py --game satomi --scene accepted-opening-evidence
```

该命令不会启动游戏。另一次从姓名页检查点副本进行的隔离运行已实际看见未覆盖菜单“あなたの好みのタイプはどっち？”、选择 イズミ 后进入海滩对白并回到无对白画面；详见 `continued/satomi_terms_runtime/runtime_acceptance_20261224.md` 及 `replay-isolated-20261224-1146/screenshots/`。这里只记菜单/对白分支的局部运行，未校对白全文、未证明恢复控制，也未覆盖更多章节。

## Level 3：正式候选/集成验收

在关键模块集成或准备发布新候选时，执行构建器对应的完整光盘结构与 LBA 审计、xdelta 往返、哈希对照、冷启动、双碟换盘/音轨和多章节路线。`test_offline.py --suite build` 只复核已有审计产物与现存候选哈希，不等同于重新执行 Level 3。精选研究包不含 Roman 完整改造 BIN，因此不要把报告复核误写成全盘重建或最终验收。

## 当前回归读数

此前报告的 1,269 条“未译”来自过时基础 JSON 的 `untranslated_entries` 元数据，不是构建器最终生效映射或实际 DAT 插入结果。构建器读取预生成 DAT/FONT/TIM 与 expanded PO stage，不读取 `translation_maps/*.po.json`。当前最终 DAT 回归插入完整：D1 5,411/5,411，D2 5,212/5,212；`python3 tools/tests/test_offline.py` 最近结果为 7 PASS / 0 FAIL。

Roman 当前固定回放与 A/B 隔离结论见 `evidence/runtime-regression/roman-d1-isolation-summary-20261224.md`：仅恢复 `0x4BF8` 与 `0x4C04` 两条标题标签的原版 CP932 字节（共 14 字节）后，菜单恢复可读，Circle/KP_6 进入确认框布局；确认框正文仍然碎裂。早期标题探针仅为历史记录，不代表当前停点。
