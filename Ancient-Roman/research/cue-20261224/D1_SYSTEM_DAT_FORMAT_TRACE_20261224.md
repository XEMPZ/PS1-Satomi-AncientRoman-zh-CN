# D1 DATA0004 SYSTEM DAT 静态路径与格式跟踪（2026-12-24）

## 结论

当前原版 D1 EXE 没有可复核的路径引用把 `DATA0004/SYSTEM00.DAT`、`SYSTEM10.DAT`、`SYSTEM11.DAT` 或 `SYSTEM12.DAT` 绑定到文件读取器或解析器。EXE 的 175 个静态 `\DATAxxxx\…;1` 路径常量覆盖：DATA0000=14, DATA0001=21, DATA0002=2, DATA0003=24, DATA0005=28, DATA0006=13, DATA0007=28, DATA0008=28, DATA0009=17；`DATA0004` 缺席。四个文件的头部虽分别以 `pBAV` 或 `MZ` 字节开头，但 EXE 没有这些文件名/头签名的静态字面量，也没有已确认读取这些内部字段的调用链。**没有可证实的字符串表或进入已知 LoadText/renderer 的 payload 范围**，所以本轮未做 CP932 扫描，四个文件继续 `NOT_SCANNED`。

## EXE 路径与通用读取器

- EXE：`/workspace/ps1_work/continued/roman_font/d1/SLPS_011.08`，大小 `1,347,584` bytes，SHA-256 `7f8cb8111045a109ce0303166db19c1df1e8b4616212c2954c2aae2004f700cb`；PS-X load `0x80010000`，text size `0x148800`，VA 映射 `file = 0x800 + (VA - 0x80010000)`。
- 对 `DATA0004`、四个 SYSTEM 文件名、`pBAV`、`MZ` 做了 EXE 原始字节精确查找，命中均为 0。动态拼接或外部数据提供路径的可能性不由此排除，但当前没有静态链可追踪。
- EXE 中可明确引用的相邻资源路径包括 `\S%02d\S%03d.DAT;1`、`\C%02d\C%03d.DAT;1` 与 `\C05\FACETIM.DAT;1`。C 模板的已知读取点为 `0x80021F00`，FACETIM 为 `0x80029894`；这些路径不是四个 SYSTEM 文件。
- 通用文件读取器 `0x80017A00` 将 `a0` 保存为路径指针、`a1` 保存为输出指针，检查路径首字节，调用文件查找/读盘与内存分配辅助函数；成功时把缓冲区地址写入 `*a1`，并将文件长度返回在 `v0`。其直接 JAL 调用点共有 11 个：`0x80015f5c, 0x8001695c, 0x800169c8, 0x80016b98, 0x8001f464, 0x8001f4a8, 0x80021f00, 0x80029894, 0x8003fb3c, 0x8003fb78, 0x8003fbc4`。读取器本身不解析文件内容，也不调用已知文本入口。
- 读取器的直接子调用为 `0x8006b2e8, 0x8006885c, 0x80067618, 0x8006a280, 0x80017788, 0x8006b57c, 0x8006b150, 0x800177d0`；没有直接进入 `0x8001F208/0x8001F268`、`0x80083B78`、`0x8003E238` 或 S00 event 入口的调用边。

## 四个文件头部

本脚本每个文件只读取前 16 字节，并与此前样本头记录核对；SHA-256 是此前清单中的既有值，本轮不重算、不读取剩余载荷。

| 文件 | 大小 | 首 16 字节 little-endian u32 | 既有 SHA-256 |
|---|---:|---|---|
| `DATA0004/SYSTEM00.DAT` | 53,257,344 | `0x56414270;0x00000007;0x00000000;0x00058b50` | `e7268fc113bfde37517241d6b47a2a2e2e53dcd057089383e3c2d7b9a34bfa51` |
| `DATA0004/SYSTEM10.DAT` | 44,950,284 | `0x00905a4d;0x00000003;0x00000004;0x0000ffff` | `48c29b6ef8a673dad004fc4630fbcf54e018d27755144ae29a6a93ab933db119` |
| `DATA0004/SYSTEM11.DAT` | 10,111,789 | `0x013d5a4d;0x0007001a;0x00b50020;0x032cffff` | `9b9324f4481055e38a6b11891e5667fd738cca89e5b25617c42184c0e6753416` |
| `DATA0004/SYSTEM12.DAT` | 3,395,272 | `0x01d95a4d;0x0007001e;0x00b50020;0x03b6ffff` | `f2a8aa6d816275c34d454b86946042a7dd3bf399ea0d48fcaf4165c8cdb385e3` |

这些数值目前只是原始头字段。没有 EXE 路径引用或字段读取指令能为它们赋予表偏移、字符串计数、长度、压缩方式或 CP932 编码等语义。`pBAV`/`MZ` 签名本身不能证明是文本格式。

## 证据断点与扫描状态

路径链在“EXE 中无 DATA0004/SYSTEM 静态名称或引用”处断开；因此无法把四个头字段和任何解析入口对应起来。未读取任何文件的 16-byte 头之后内容，未将可读字节当文本，未扫描 CP932 码元，也未改动 EXE、DAT、候选映射或译文。相关已知文本锚点包括 LoadText `0x8001F208`（内部 CopyString 调用点 `0x8001F268`）、CopyString `0x80083B78`、renderer `0x8003E238`；当前 SYSTEM 文件证据没有到达这些入口。

## 复跑

```bash
python3 /workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/audit_d1_system_dat_static_trace_20261224.py
```

脚本读取整个 EXE 以核验哈希、静态路径常量、MIPS 直接调用与字符串 xref；读取四个 SYSTEM 文件各自的前 16 字节，并读取此前头部 CSV。输出：`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_SYSTEM_DAT_HEADER_FIELDS_20261224.csv`、`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_SYSTEM_DAT_EXE_LINKS_20261224.csv`、`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_SYSTEM_DAT_FORMAT_TRACE_20261224.md`。
