# Satomi BPC 追踪与海滩三字 PoC 验证（2026-12-23）

## 结论

海滩对白中的三字剧情 PoC 已在隔离镜像中实机显示通过：`1_A/BG00.BPC@0x2BFD6` 的「**あれ？**」等长替换为「**中文国**」，对白后续日文仍可见。实机截图与报告：`build/satomi_cn/poc_story_bg00_runtime_cp932/runtime-beach-dialogue-target-2.png`、`build/satomi_cn/poc_story_bg00_runtime_cp932/poc-report.json`。

此前选择的 `BG01.BPC@0x13266` 静态候选也完成封盘，但运行到海滩时仍显示原文「あれ？」。扫描发现相同短语在 BG00 与 BG01 都有记录；对 BG00 版本的独立补丁显示中文，确认本次海滩画面使用的是 `BG00.BPC@0x2BFD6`。BG01 版本的运行截图：`build/satomi_cn/poc_story_bg01_cp932/runtime/beach-dialogue-02.png`，状态详见 `build/satomi_cn/poc_story_bg01_cp932/poc-report.json`。

这只验证了既有汉字字模在该剧情路径显示，不等同于全量字库扩展、全盘汉化或菜单 PoC 通过。旧 BG00 PoC 目标 `@0x2BBB6` 的触发条件仍未知。

## 通过的 BG00 海滩对白 PoC

- 文件与偏移：`1_A/BG00.BPC@0x2BFD6`
- 原文：`あれ？`，CP932 `82 A0 82 EA 81 48`（6 字节）
- 替换：`中文国`，CP932 `92 86 95 B6 8D 91`（6 字节）
- 只改动该 6 字节文本，BPC 长度不变；不改 EXE、字库数据或自动命名假名池。
- Mednafen 海滩对白画面清楚显示「中文国」，下一行仍显示「つぼじゃん！どっかで見たような・・・・」。这确认了本次运行资源来源与现有三字字模显示路径。
- Track 2 保留：LBA 83156；92,261,904 PCM 字节与源 WAV 逐字节一致。重封 BIN/CUE、BPC 提取和 xdelta 往返校验均通过。
- 独立构建脚本：`tools/build_satomi_bg00_runtime_beach_poc.py`；报告与校验摘要见 `build/satomi_cn/poc_story_bg00_runtime_cp932/`。

## 未命中的 BG01 候选

BG01 首条对白记录候选从 `0x13258` 的 `81 75` 开始；目标短语在 `0x13266`，后续记录候选边界为 `0x1328E`。目标前控制字节为：

```text
0x13258: 81 75                         ; 记录起始候选
0x1325A: 81 49 12 FF 81 45 81 45 81 45 10 FF
0x13266: 82 A0 82 EA 81 48             ; あれ？
0x1326C: FE FF 12 FF 81 45 ...
0x1328E: 81 75                         ; 下一条记录候选
```

`中文国` 的 CP932 为 `92 86 95 B6 8D 91`，两边都是 6 字节。BG01 变体的镜像、Track 2、BPC 提取与 xdelta 校验均通过，但该运行路径仍显示原文，因此不能把 BG01 变体标作视觉通过。独立脚本：`tools/build_satomi_bg01_beach_poc.py`；输出目录：`build/satomi_cn/poc_story_bg01_cp932/`。

## BPC 结构与边界

BPC 对白是 CP932 与双字节控制码混排。现有观察到记录起始候选 `81 75`，以及 `FE FF`、`FD FF`、`81 76` 等分隔/结束类序列。BG01 的 `0x13188–0x13222` 是 little-endian 16 位数值与偶数偏移样式的表区，随后 `0x13223–0x13257` 为零填充；表项语义尚未证明，故不直接称为指针表。

运行时所见短语在 `BG00.BPC@0x2BFD6` 和 `BG01.BPC@0x13266` 都有命中；其中 BG00 记录还接着「つぼじゃん！」「どっかで見たような」。本次 BG00 变体显示该段，构成实际资源归属证据。

此前的 BG00 PoC 在 `0x2BBB6` 把「タテヤマーナ」等长替换为「中文国中文国」，静态验证通过，但海滩实测未显示该句；它的触发条件仍未建立，不能由本次不同偏移的成功代替验证。

## 范围

两份新变体都只在隔离 `work/` 与 `build/` 副本中修改，上传原始镜像、归档与 BIOS 未改。自动起名池维持原样；尚未进行全量文本翻译、全量字库注入、完整攻略或最终镜像交付。
