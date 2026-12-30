# D1 242 个局部候选源索引使用情况（只读）

**结论：** 在核验的 D1 原始 S00 对话文本与两份登记的原版菜单源 PO 中，候选码作为 CP932 字符码元的命中均为 **0**。原始字节中确有同值双字节子串，但它们在从字符串起点进行 CP932 解码时都不构成候选字符，而是跨字符边界的重叠；不能把这类子串算作源文本请求。242 个对应 EXE 表项当前全都非 `0xFFFF`，这说明表项有现值，不等于这些来源文本请求了该索引。全局标记仍为 **`safe_empty_slot_proven=false`**。

## 对话 DAT：按源偏移与原始码元核验

- 原始 D1 S00 DAT 共 26 个文件，SHA-256 全部 26/26 与静态文本审计基线一致。26 份原日文 PO 共 5,411 个非空 `msgid`；其中 5,410 条有且仅有一个 `#:` DAT 偏移，5,410 个偏移在文件范围内且 5,410 个能定位到 NUL 终止字符串。
- 有 1 条 PO 文本缺少 `#:` 偏移；其 CP932 编码在原始 `S012.DAT` 的 `0x19D734` 找到唯一 NUL 边界匹配（前后字节均为 `00`），因此可纳入扫描。合计扫描 5,411 个唯一源字符串负载。按 CP932 重编码，5,361 条直接偏移条目的 `msgid` 与原始负载前缀吻合；另有 49 条存在 PO 字符表示与资源字节的转换差异，候选检验对这些条目仍直接读取 DAT 字节。
- 原始负载中候选码的 CP932 双字节子串共 938 次，但按 CP932 字符边界解析命中 **0** 次，Unicode `msgid` 字符编码复核也为 **0**。这些未对齐子串不属于输入码元。

## 菜单源与共享表窗别名

- 两份原版菜单源 PO 共 486 条非空 `msgid`，全部 486/486 条可按 CP932 编码；候选码元命中 **0** 次，Unicode `msgid` 字符编码复核为 **0**。字节子串检查出现 18 次，但全部未对齐到 CP932 码元。
- 例如，菜单 PO 中「浅瀬」字节为 `90 F3 90 A3`，候选 `F390` 只会以 `F3 90` 跨过「浅」的尾字节与「瀬」的首字节；日文「を」后接下一日文字符也可产生跨边界 `F0 82`（候选 `F082`）。这些是字节重叠，不是候选字符。
- 正文索引与菜单表窗共享 backing 的物理 alias 按 `menu_alias_index = source_index + 0x16A2` 核对。反算输入码为 `menu_alias_index - 0x7EC0`；242 个 alias 中 CP932 有效单字符码为 **0** 个。例如 `0x0A22`、`0x06E2` 不构成 CP932 双字节字符。因此物理字节 alias 已确认，但这 242 个 alias 不是标准 CP932 菜单文字可输入的字符索引。

## 242 行诊断映射

[逐候选 CSV 清单](D1_SOURCE_INDEX_USAGE_20261224.csv) 列出候选 CP932 输入码、source index、EXE 当前 token、renderer selector-0 公式推导的候选 token、对话/菜单的 CP932 码元命中与未对齐子串计数、以及菜单 alias 字段。242/242 个 EXE 表项当前非 `0xFFFF`；source index 唯一 242/242，候选 token 唯一 242/242；候选输入码 CP932 有效 242/242，菜单 alias 输入码 CP932 有效 0/242。CSV 是审计对照，不是补丁或改表指令。

## 仍未证明全局安全

此结果只证明已核对的 D1 S00 原始 DAT/源 PO 与两份菜单源 PO 中没有候选 CP932 字符码元命中。它不能排除 PO/DAT 清单以外的运行时生成文本、其他资源、非标准控制流或非 CP932 输入路径。尤其每个候选 source index 的 EXE 表项原本都有非 `0xFFFF` token；重定向任何一个索引，都可能改变未审计路径上既有字符映射。当前资料不足以给出“不会覆盖任何原版使用映射”的改表方案，**`safe_empty_slot_proven=false`** 必须保持。

## 复核输入

- 候选来源：`d1_plan_renderer_candidate_mapping.csv`（只读；含 source index、当前表值、selector-0 推导 token、共享 alias 字段）。
- 原始 DAT：`continued/roman_font/d1/S00/S000.DAT` 至 `S025.DAT`；哈希基线：`project/roman/static-text-stage/text-dat-stage-audit.json`。
- 对话 PO：`refs/ancient-roman-en/trans/en/D1_S00/`，用 `#:` 偏移定位 DAT 原始字符串；唯一无偏移条目经 CP932 字节和 NUL 边界精确定位到 `S012.DAT@0x19D734`。
- 菜单 PO：`refs/ancient-roman-en/trans/en/SLPS_011.08.po`、`SLPS_011.08_000818A4.po`。
- 复跑脚本：`audit_d1_source_index_usage.py`。脚本只读上述输入，只写本报告与同目录 CSV。
