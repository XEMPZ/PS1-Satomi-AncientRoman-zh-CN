# D1 非 S00 加载路径与边界跟进审计（2026-12-24）

## 结论

本轮沿原版 D1 EXE 资源路径模板做只读交叉引用检查，确认 `S%02d/S%03d.DAT`、`C%02d/C%03d.DAT` 和 `C05/FACETIM.DAT` 是不同的静态路径。S 路径可落到已知脚本加载分支；C 路径则进入单独的偏移容器/资源解析分支。现有代码证据尚未把 C 容器的任一子区间绑定到文本解码或事件文本绘制，因此非 S00 候选码仍保持未扫描。

## 可复核证据

- D1 EXE：`/workspace/ps1_work/continued/roman_font/d1/SLPS_011.08`；大小 1,347,584 bytes；SHA-256 `7f8cb8111045a109ce0303166db19c1df1e8b4616212c2954c2aae2004f700cb`；PS-X EXE load address `0x80010000`，text size `0x148800`。
- 路径模板及引用：
  - `\S%02d\S%03d.DAT;1`：文件偏移 `0x10bc`，加载地址 `0x800108bc`；LUI/ADDIU 引用 `0xb5a8/0xb5ac (r5,ADDIU)`；随后近邻 JAL 目标 `0xb5dc->0x80084510;0xb5f4->0x8006a280`。
  - `\C%02d\C%03d.DAT;1`：文件偏移 `0x119c`，加载地址 `0x8001099c`；LUI/ADDIU 引用 `0x126d0/0x126d4 (r5,ADDIU)`；随后近邻 JAL 目标 `0x126f4->0x80084510;0x12700->0x80017a00`。
  - `\C05\FACETIM.DAT;1`：文件偏移 `0x13c8`，加载地址 `0x80010bc8`；LUI/ADDIU 引用 `0x1a07c/0x1a080 (r4,ADDIU)`；随后近邻 JAL 目标 `0x1a094->0x80017a00;0x1a0c8->0x8002dbdc;0x1a0e0->0x800177d0`。
- S 路径引用处后续可见格式化调用目标 `0x80084510`，并接到 `0x8006A280`；该分支与既有 S00 脚本数据证据相符，但不能推广到 C DAT。
- C 路径引用处先调用 `0x80084510`，再调用通用文件读取目标 `0x80017A00`；随后从已加载数据头部 `+4/+8/+12` 读取 32 位字段，并把由此得到的地址交给 `0x8002DB00`、`0x8002E970`、`0x8002EC88` 等解析目标。这证明 C DAT 有独立的偏移驱动容器路径；没有证据表明这些子区间是文本。
- `C00/C000.DAT` 与 `C00/C001.DAT` 的头字段可与上述偏移读取对照；见样本头表。字段落在文件范围内，但不能据此标注文本载荷。
- `FACETIM.DAT` 路径也进入 `0x80017A00`；样本首字段为 22，且调用路径读取首字段作为循环计数。这里只能确认表/记录遍历形态，未确认文本。
- `SYSTEM00.DAT` 起始字节为 `pBAV`；`SYSTEM10/11/12.DAT` 起始字节为 `MZ`。这些是格式线索，不构成文本边界证明。

## 覆盖状态与边界

- 前一轮 144 个非 S00 DAT 清单的候选扫描状态：NOT_SCANNED=144。本轮没有扫描候选码元，也没有把原始子串计为字符命中。
- 既有 EVFH 筛查的 0/144 只表示未发现 S00 已知 EVFH 标记，不排除其他容器格式；本轮静态路径证据也未提供完整 payload 边界。
- `safe_empty_slot_proven=false` 必须保持。未改动原盘、解包资源、候选映射、译文或正式候选。

## 尚缺的最小证据

要扫描 C DAT，需静态/运行时证明某个 C 容器子区间进入文本解码器或事件文本渲染器，并给出字段解释、起止边界及控制参数排除规则。要扫描 SYSTEM/root DAT，则需先识别其实际加载器和内部表，再验证文本载荷边界。仅有文件路径、可读字节片段或 CP932 原始 byte-substring 均不够。

## 复跑

```bash
python3 /workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/audit_d1_non_s00_loader_paths_20261224.py
```

输出：`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_NON_S00_LOADER_PATHS_20261224.csv`、`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_NON_S00_SAMPLE_HEADERS_20261224.csv`、`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_NON_S00_LOADER_FOLLOWUP_20261224.md`。路径引用 CSV 额外记录 EXE 字符串偏移、加载地址、LUI/ADDIU 引用与近邻 JAL 目标；样本头 CSV 记录大小、SHA-256 与原始头字段。

## 相关既有审计

- 非 S00 文件与 EVFH 筛查：`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_NON_S00_PAYLOAD_AUDIT_20261224.md`、`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_NON_S00_PAYLOAD_INVENTORY_20261224.csv`。
- S00 正例结构范围：`/workspace/ps1_work/project/evidence/runtime-regression/roman-d1-index-zero-trigger-20261224/roman_d1_index_zero_dispatch_trace_20261224.md`。
