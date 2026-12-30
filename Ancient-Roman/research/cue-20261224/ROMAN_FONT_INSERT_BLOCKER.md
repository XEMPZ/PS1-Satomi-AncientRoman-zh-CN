# Ancient Roman 当前日版 FBS 扩字写入硬阻断

## 结论

双碟 S00 DAT 静态文字阶段 r4 已通过，但当前日版对白字库扩展的 FBS 写入与回读未通过。此阶段未产出可用镜像，不能以离线字形预览或 DAT 静态报告代替。按用户原始验收提示，将本作判为核心硬阻断并转入《里見の謎》；不重复执行同一套 TIMmer 插入流程。

## 精确现场

- 仅对 D1 隔离树的 `DATA0000/BASE.FBS` 插入对白新字；参数为 `timmer -p 8 -c 0x5308 -b 4 -m 14`。D2 的 `BASE.FBS` 没有运行插入，仍与原日版 dump 一致。
- 原日版 FBS 长度 249,872 字节，SHA-256：`1376cd592c2b0a262ee79c055a720f1215f2c5b5ed79d4de71c332fbaf0f1d10`。失败写入仍为 249,872 字节，SHA-256：`07614410b7b7cfd7ca14b6d859c4622c8a0e8156d11ac975fa141bd833078c3c`；相对原件有 45,859 个字节不同，差异首末偏移 `0xF6`–`0x37A69`。
- CLUT `0x5308` 被 TIMmer 改写；基线中反复出现的 `0x0000/0x7FFF` 变为如 `0x7EEE/0x0011` 的颜色值。回读图集为 1792×256；相对当前日版 FBS1 基线，RGB 差异框为 `(0,0,1536,255)`，改变 102,608 个 RGB 像素，alpha 改变 3,351 个像素。字体阶段严格对计划图形做回读比较时，分配格内有 58,598 个 alpha-mask 像素不符，格外另有 19,825 个不符。将新增字模黑底设为透明后重试仍未通过。
- 对未修改图集执行同参数的原样回写，FBS 字节与回读像素均零差异；这只证明无修改往返，不覆盖新增字模插入行为。FBS2 修改插入未在本次失败运行中触发；此前仅通过无修改往返。

## 证据与保护状态

- 失败 D1 树：`work/ancient_roman_cn/roman-current-font-stage-20261223-r1/D1/root/DATA0000/BASE.FBS`
- 未改 D2 树：`work/ancient_roman_cn/roman-current-font-stage-20261223-r1/D2/root/DATA0000/BASE.FBS`
- 基线：`work/ancient_roman/dump_disc1/DATA0000/BASE.FBS` 与 `work/ancient_roman/dump_disc2/DATA0000/BASE.FBS`
- 基线/回读图：`work/ancient_roman_cn/fbs-current-dump-probe-20261223/D1_BASE.FBS.1.png`、`D1_poc_after_insert_extract.png`
- 失败运行的预览：`build/ancient_roman_cn/roman-current-font-stage-20261223-r1/previews/`
- 代码防线：`work/ancient_roman_cn/build_roman_current_font_stage.py` 会在回读不符时失败退出；本次未生成 PASS 审计。
- 原始上传归档、原始日版 dump、BIOS 未修改。`work/ancient_roman_cn/roman-current-font-stage-20261223-r1/` 和对应 `build/` 均为诊断材料，禁止用于重封/交付。

## Roman 可独立复用的已通过材料

`build/ancient_roman_cn/roman-current-raw-text-stage-20261223-r4/text-dat-stage-audit.json` 报告 D1 5,411/5,411、D2 5,212/5,212 共 10,623 条文本指针/载荷静态检查通过；该结果只覆盖文本 DAT，不含 FBS、EXE、ISO、xdelta 或运行时验证。扩字坐标计划仍在 `build/ancient_roman_cn/roman-scene-expansion-20261223/code-token-coordinate.csv`，不得当作可用字体。

## 下一步

按用户原始提示立即推进 Task 2《里見の謎》：保留 Track 2 CDDA、避免覆盖自动命名假名池，优先核对菜单字库实际来源、文本和重封可复现性。Roman 只有在找到不同且可静态/运行时复核的安全字库写入路径时，才可另行恢复；不得将本次失败副本作为最终构建。
