# D1 S00 以外文本载荷边界审计（只读）

## 结论

当前解包树中只有 `S00/` 一个 `Sxx` 目录；S00 以外的 **144 个 `.DAT` 文件**均没有出现已由现有证据确认的 `EVFH` 事件容器标记（0 个文件、0 处标记）。因此本轮没有在这些文件中发现可安全按既有格式识别的 CP932 文本有效载荷；候选码扫描结果应记为 **未扫描/数据不足**，不能表述为“0 次使用”。本轮没有对未知结构或原始 byte-substring 扫描候选码。

## 已确认范围与结构正例

- 工程静态文本阶段 `text-dat-stage-audit.json` 明确写明：`Uses only current Japanese dump_disc1/dump_disc2 S00 DAT as script data inputs; English orig/ins DAT content is not used. The D2 S019 current dump differs from refs/ancient-roman-en/orig by one byte in split block 0008; the current dump remains the baseline. Seven malformed PO occurrence offsets are corrected only in the isolated working copies, keyed by PO context and verified against exact encoded source bytes in the current raw DAT. This stage does not patch EXE dialogue/menu tables or FBS textures, rebuild ISO/xdelta, or pass runtime validation.`。其中 D1 登记的源 DAT 只有 S000–S025 共 26 个，文本条目 5,411 条；这正是上一轮审计对象，不含 Cxx 或 DATA0004。
- 可复现的 D1 dispatch 追踪把 EVFH/EVIDTBL/EVTOFS/EVTEXT 边界落实到原始 `S000.DAT` 的一个具体 slice/event record。此为 S00 专用的已验证正例，不自动推广到其他资源格式。
- S00 正例校验：26/26 个 DAT 哈希匹配静态文本基线；已知 ASCII `EVFH` 标记合计 361 处。非 S00 所有 144 个 DAT 以同一标记作结构筛查，结果为 0 个文件、0 处。

## 已解包的非 S00 DAT 清单

本目录中非 S00 DAT 共 144 个，合计 144,348,178 字节；按解包目录计数如下（仅是文件分组，不代表已确认其语义）：

- `C00`：28 个
- `C01`：28 个
- `C02`：28 个
- `C03`：28 个
- `C04`：24 个
- `C05`：1 个
- `DATA0004`：4 个
- `DISK1.DAT`：1 个
- `PSX_DMY.DAT`：1 个
- `license_data.dat`：1 个

逐文件 SHA-256、大小和 EVFH 标记位置见 [清单 CSV](D1_NON_S00_PAYLOAD_INVENTORY_20261224.csv)。每一行的 `candidate_CP932_payload_scan=NOT_SCANNED` 是有意的：目前没有可复核的文本起止偏移、字符串表或已验证 EVTOFS 目录，因此未把未知区域当作文本输入。

## 仍需保留的缺口

- `C00`–`C04` 下 136 个 `Cnnn.DAT`、`C05/FACETIM.DAT`、`DATA0004/SYSTEM00/10/11/12.DAT`、根目录 `DISK1.DAT`、`PSX_DMY.DAT` 与 `license_data.dat` 均未被现有静态文本阶段登记为文本资源；除 EVFH 标记筛查外未解析其内部表或字符串。
- S00 以外没有已解包的 Sxx 目录；可用的 `D1*.po` 源文本目录递归清点为 26 个，均属于 S00 脚本 PO；另有此前审计的两份菜单 PO。没有 Cnnn/SYSTEM 的 PO 偏移映射。
- `M0/M1/*.SEQ`、`ZA0/ZA1/*.STR`、`DATA000x` 下模型/纹理等其他资源，以及 EXE 运行时拼接/生成文本，均不在本轮 `.DAT` 清单内，也没有已验证的文字负载边界。
- EVFH 标记筛查只排除“以已知 S00 EVFH 签名出现的结构”这一种可直接识别形式；不能证明其他资源没有不同格式的事件/文本容器。若要继续扩大覆盖，需要先获得相应格式的加载器/解析器证据、资源字段映射或已验证 PO/偏移索引，然后仅在确认的 payload 范围按 CP932 码元边界扫描。

本轮对 242 个候选 source index 与 token 不作安全性推断；原表项状态仍按既有清单记录，**`safe_empty_slot_proven=false`** 保持不变。

## 复核路径

- 候选清单：`d1_plan_renderer_candidate_mapping.csv`（只读）。
- D1 解包根目录：`continued/roman_font/d1/`。
- S00 文本阶段基线：`project/roman/static-text-stage/text-dat-stage-audit.json`。
- EVFH 正例追踪：`project/evidence/runtime-regression/roman-d1-index-zero-trigger-20261224/roman_d1_index_zero_dispatch_trace_20261224.md`。
- 复跑脚本：`audit_d1_non_s00_payloads.py`。脚本只读源文件，只写本报告和同目录 CSV。
