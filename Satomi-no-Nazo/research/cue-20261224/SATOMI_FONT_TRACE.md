# 里見の謎字库定向追踪（只读）

## 结论摘要

- 运行时字库资源在 `SLPS_006.13` EXE 内，不在 `BG*.BPC`。已知 `KANJI_TABLE_VA=0x8007CB50`、`KANJI_INDEX_TABLE_VA=0x80079D2C`，按 PS-X EXE 头 `load=0x80010000`、头长 `0x800` 换算：`file = 0x800 + VA - 0x80010000`。
- 每条记录固定 **22 bytes = 11 行 × 16-bit little-endian**。实际字形是 **12×11**：每行仅 bit 0..11 有效，bit 12..15 是填充/未使用。实机校准结果修正了旧文档的位序描述：游戏画面相对按 bit 0→11 左到右解码的原记录呈水平镜像，即 bit 0 对应屏幕右端。已知字「中」在 Mednafen 中按 3×屏幕像素对照原记录时与该水平镜像完全匹配（局部 IoU 1.0）；因此写入意图为左到右的字形时，应反转每行低 12 位。v2/v3 位序修正版按此方向写入。
- `sub_8001EA50` 按 `sub_8001EB00` 返回的记录索引取 `base + 22*index`：`0x81–0x87` 选 `dword_80079E48`（假名/符号池），`0x88–0x98` 选 `dword_8007CB50`（汉字池）；越界/非法码会打印 `bad sjis code` 或返回 `-1`。
- 汉字池是 4052 条记录；索引表 33 个 CP932 分段，常规段步长 94，索引从 0 到 2914，末段 `989F` 的 base index 为 0，是表尾/边界哨兵性质，不能当作普通连续段使用。

## 自动命名池：准确范围与逻辑

自动命名使用的是同一解码器的 `0x81–0x87` 路径和 `0x80079E48` 假名/符号记录池，不是菜单的重映射表。原始索引表位于 `VA 0x80079C94`，共 28 个 `(base_cp932, base_index)` 对；按 CP932 trail 分段后做 `index = code - base + base_index`。完整分段和每段记录范围见 [`work/satomi_analysis/cp932_pool_ranges.csv`](../work/satomi_analysis/cp932_pool_ranges.csv)，机器可读副本见 [`work/satomi_analysis/font_layout.json`](../work/satomi_analysis/font_layout.json)。

该池的物理范围是 **524 条记录，file `0x6A648..0x6D34F`**（下一个汉字表正好从 `0x6D350` 开始）。因此安全策略是：不要重排/扩展该池，不要把新增简体字写入其记录；保留自动命名的所有 0x81–0x87 CP932 符号、假名和濁点/半角相关段。POC4/POC5 把若干 0x81 符号记录改成汉字，虽能验证 alias 思路，但会破坏命名池，不能作为最终方案。

## 22 字节 bitmap 证据

原始记录：

- `中` CP932 `9286`，file `0x772BA`，汉字 index 1855；
- `文` CP932 `95B6`，file `0x7A752`，汉字 index 2467；
- `国` CP932 `8D91`，file `0x722E4`，汉字 index 926。

三者都能按 11 个 little-endian words、每行 12 个低位像素还原成可辨识的 12×11 点阵。原始 bytes、行字符串、hash 和边界均在 `font_layout.json`。

## 运行覆盖与现有 PoC 解读

现有 `build/satomi_poc4`、`poc5` 的构建日志显示只重打包 EXE 所在数据轨，Track 2 CDDA 位于 LBA 83156、PCM 92261904 bytes 且与 WAV 精确一致；没有对任何 BPC 做字体写入。Poc4/Poc5 的 3 字 alias 报告也明确记录：每个目的记录 22 bytes，且 emulator-visible verification 仍缺失。既有菜单 `sub_8001C488` 只把 `8140–81FF`、`8240–82FF`、`8340–839F` 映射到菜单槽位，因此把菜单字符替换成其他 CP932 汉字不会自动让菜单映射变化；正文路径应优先走 `sub_8001EA50` 的真实 CP932 字库查找。

Mednafen 已用于三字剧情 PoC 的实际验收：v1/v2 均未能可靠显示为「你好呀」；v3 的 Noto 字形也未通过。v4 改用手工 12×11 点阵并按校准结果反转每行低 12 位；静态镜像、EXE 字模白名单、Track 2 PCM、BPC 提取和 xdelta 往返均通过。Mednafen 1.29.0 的原生 960×720 海滩对白帧清晰读作「你好呀」，后续日文保持可读；实机帧与首行 5×裁切见 `build/satomi_cn/poc_story_newglyph_bg00_handpixel_v4_retry1/runtime/target-beach-dialogue-step-v4.png`、`build/satomi_cn/poc_story_newglyph_bg00_handpixel_v4_retry1/runtime/target-firstline-v4-5x.png`。该通过仅覆盖三字与 BG00 PoC；按项目顺序 Ancient Roman 仍未完成，Satomi 全量构建尚未开始。

## 安全新增简体字 PoC（建议）

1. **不修改 `KANA_TABLE`、不修改 `KANA_INDEX_TABLE`、不改 `BPC`、不改模拟器输入路径。** 自动命名池保持原样。
2. 从正文/剧情的 22-byte 记录可控 CP932 slot 做 PoC：选择 `0x88–0x98` 中当前已有但正文测试不依赖的 slot，或先确认一个明确的未使用/空白汉字记录；把简体字 bitmap 写入该 22-byte 汉字记录，文本只使用对应的两字节 CP932 code。不要把新增字形绑定到 `0x81` 命名池。
3. 首个安全测试建议仍使用现有 `9286/95B6/8D91` 三个真实汉字做正文替换（只改剧情 22-byte 记录和等长文本），先证明剧情路径覆盖；之后再以独立的 CP932 汉字 slot + 12×11 bitmap 做单字 PoC。每次输出前计算允许 diff 白名单、EXE hash、重抽取 hash，并检查 Track 2 音频精确匹配。
4. 这是“复用 CP932 slots”的方案，不等于可无条件新增任意 Unicode：必须为每个简体字分配唯一 CP932 双字节 code，并审计正文、菜单、自动命名的交叉使用。若没有空闲汉字 slot，下一步应做代码/运行时扩容或复用确认不再出现的汉字，而不是侵入假名池。

## 缺口与限制

- v4 三个新增汉字已在实机剧情对白中清晰通过「你好呀」验收；这只证明隔离 PoC 中三个字模和目标文本有效，不代表 Satomi 全量汉化或自动命名池改动通过。全量构建仍待 Ancient Roman 完成并遵循既定顺序。
- `sub_8001D6DC` 已确认调用 `sub_8001EA50` 后将结果交给 `sub_8001D574`，但剧情 22-byte 记录的字段语义（除固定记录长度外）尚未通过运行时观测完全命名。
- 自动命名“哪些具体名字字符被业务层枚举”需要继续追踪上层输入/光标逻辑；本次已确认其字库池物理范围和 CP932 解码分段，不把整个 0x81 池误称为业务字符串集合。
