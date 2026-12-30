# D1 对话 token → 4bpp atlas cell 静态审计

## 结论

已把两种表址核为同一张表：D1 renderer 使用的 VA `0x80095EB4`，按原版 EXE 的文本加载基址 `0x80010000` 和 `0x800` 字节 EXE 头换算，正好是 FO `0x866B4`。表长 65,536 项、范围 `[0x866B4,0xA66B4)`；CP932 索引为 `(code + 0x7EC0) & 0xFFFF`。例如 `0x82A2 → 0x0162 → token 0xC1A4 → atlas (832,208)`，与既有 `い` 样本一致。

块 0 内确实存在可精确界定的局部空 cell：`(80,0)` 的 256 个 4bpp texel index 全为 0，没有任何 D1 对话查表项指向它，也不与四个已知 32-byte CLUT 区间相交。按当前 renderer，要指向该 cell 的 selector-0 token 是 `0x9005`，不是扩字计划表写的 `0x1001`。因此：**FBS 文件内的单 cell 几何边界已闭合；全局“安全可写槽”仍未证明，本轮没有写入字形。**

## 实际 token 字段与 atlas 坐标

原版指令核验了查表及绘制字段：`0x8003E31C` 加 `0x7EC0`，`0x8003E330` 从表取 16-bit token；token 高 4 位与 `0x10` 组成 tpage。U/V 先按 `(token&0x1F)<<4`、`(token&0x3E0)>>1` 计算，随后以 `SB` 写入绘制命令，实际 GPU 字节值会截成低 8 位。对应 block 0 的页内坐标为：

- 页号 nibble `p=9..15` 时，`atlas_x=(p-9)*256+U_byte`；`atlas_y=V_byte`。
- `p<9` 的 tpage 不落在 block 0 的 RECT 内。
- token 的 CLUT selector bits 是 `(token&0x0C00)>>9`；实际 CLUT 还受绘制状态 `s4` 影响。

4bpp block 0 的 RECT 是 VRAM `(x=576 words,y=256,w=448 words,h=256)`，对应 FBS payload `[0x8,0x38008)`、atlas `1792×256`、packed row stride `0x380`。正确的单 cell footprint 不是连续 128 bytes，而是 16 个分散行区间：

```text
FO(r) = 0x8 + (y+r)*0x380 + x/2
span(r) = [FO(r), FO(r)+8),  r=0..15
```

对于 `(80,0)`，16 个 half-open 区间是：

```text
[0x30,0x38)   [0x3B0,0x3B8)  [0x730,0x738)  [0xAB0,0xAB8)
[0xE30,0xE38) [0x11B0,0x11B8) [0x1530,0x1538) [0x18B0,0x18B8)
[0x1C30,0x1C38) [0x1FB0,0x1FB8) [0x2330,0x2338) [0x26B0,0x26B8)
[0x2A30,0x2A38) [0x2DB0,0x2DB8) [0x3130,0x3138) [0x34B0,0x34B8)
```

每行恰为 8 bytes，16-pixel 宽度按字节对齐，所以不会与左右邻 cell 共用 byte/nibble；所有区间都在 block 0 payload 内，未触及 block 1（从 FBS FO `0x38008` 开始）。

## 全表与扩字计划对照

对 65,536 个原版 D1 对话表项逐项解码后，10,175 项落入 block 0，指向 2,529 种 token、733 个不同 cell。扫描全部 1,792 个 cell 得到：664 个 texel 全零；1,059 个没有 D1 对话表引用；其中 356 个同时全零、无对话表引用且不碰已知 CLUT 区间。该结论严格限定在 D1 对话表和当前 `BASE.FBS` block 0。

现有 `code-token-coordinate.csv` 的 D1 对话 1,040 行全部对应原版 EXE 中非 `0xFFFF` 的既有表值。按原版 renderer/FBS RECT 重算计划 token 后：506 个 token 落在 block 0 外；另 534 个虽落在 block 0，但其实际 cell 坐标与 CSV 的 `x,y` 不同；1,040 行中 **0 行**坐标吻合。计划中的 313 个 token 已在原 D1 对话表出现，合计被 1,519 个表项引用；其中 token `0x1001` 本身就被 224 个表项引用。

例：计划中的 `…` 使用 PUA `F380`，索引 `0x7240`。原版此项不是空值，而是 token `0xF57A`，按实际 byte 截断指向 `(1696,176)`；该 cell 全零但被 12 个对话表项指向。计划 token `0x1001` 则是 tpage `0x11`、U/V=`(16,0)`，不在 block 0；它不能证明计划坐标 `(80,0)`，且已有 224 个原表项也指向这个 token。在本次已核实的绘制路径下，`(80,0)` 对应 selector-0 token `0x9005`。

四个已知 CLUT byte ranges 为 `[0x5308,0x5328)`、`[0x6F08,0x6F28)`、`[0x8B08,0x8B28)`、`[0xA708,0xA728)`；每个区间各与 4 个 cell footprint 相交。示例 cell `(80,0)` 与它们均无交集。这里仅证明**写入字节不覆盖这些已知 CLUT 存储范围**，不等于验证透明 index、颜色选择或实际屏幕输出。

## 未闭合项与安全结论

菜单查表基址另为 FO `0x83970`，不与正文表混同；本审计没有用正文 renderer 公式推断菜单映射。也未排除 FBS/VRAM 上其他纹理引用、其他动态 RECT 上传对区域的覆盖；block 1 用途未知。目标对白帧没有同帧 PC/RAM/VRAM 上传序列，因此无法把 `(80,0)` 升格为对所有运行路径安全的槽。扩字计划使用的表索引现有值也不能视作空表项；其原始文本实际引用情况未由这轮 FBS 表扫描单独证明。

故保留结论：`safe_empty_slot_proven=false`。可以作为后续只读复核对象保留的仅是**局部候选 cell** `(80,0)` 与 token/byte 边界；这不是授权写入或运行时通过结论。本轮未改 EXE、FBS、DAT、ISO、MCS，也未操作 debugger GUI。

## 可复现文件

- 审计脚本：`audit_d1_token_atlas.py`（仅读 EXE/FBS/CSV；输出限制在同目录）
- 机器摘要：`d1_token_atlas_summary.json`
- 1,792 个 cell 的字节 footprint、像素和表引用清单：`d1_dialogue_cells.csv`
- 1,040 行计划 token 与原表/实际 cell 的对照：`d1_plan_reconciliation.csv`

运行：

```bash
python3 /workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/audit_d1_token_atlas.py
```

输入基线：D1 EXE SHA-256 `7f8cb8111045a109ce0303166db19c1df1e8b4616212c2954c2aae2004f700cb`；D1 `BASE.FBS` SHA-256 `1376cd592c2b0a262ee79c055a720f1215f2c5b5ed79d4de71c332fbaf0f1d10`。
