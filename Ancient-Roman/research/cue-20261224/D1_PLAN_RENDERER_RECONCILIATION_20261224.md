# D1 扩字计划 token / atlas 公式重核

## 结论

**可以按原版正文绘制公式纠正坐标关联，但只有部分行能留下局部候选。** 1,040 行计划的 `csv_xy` 全部唯一、16 像素对齐且位于 block 0 atlas 内；按正文 renderer 的 token 字段公式从坐标反推，1,040 行都能精确往返到原坐标。旧 `planned_token` 则 0/1,040 行匹配计划坐标。

重新从原始 EXE/FBS 复核并排除正文引用、已知 CLUT 字节相交，以及当前菜单 65,536 索引域中命中的 sampling cell 后，**242 行可列为局部候选映射**；798 行未通过至少一项局部筛选。242 个派生 token 在 D1 正文表中均无引用，其四种 CLUT selector 变体也都无引用。候选只表示“公式可指到该局部 cell”，不是全局安全写槽、运行时证明或写入许可。

## 怎么重算，结果是什么

正文 token 到 atlas 的核验公式为：页号 `p=(token>>12)&0xF`；U=`((token&0x1F)<<4)&0xFF`；V=`((token&0x03E0)>>1)&0xFF`。在 block 0 页 `p=9..15` 时，atlas 坐标为 `x=(p−9)×256+U, y=V`。反推坐标时，本候选清单固定 selector 0：`token=(p<<12)|((x%256)//16)|((y//16)<<5)`，其中 `p=9+x//256`。

此前筛出的 356 个局部 cell 候选仍通过原始 FBS 字节重验；其中 305 个出现在 1,040 行计划坐标里。菜单 renderer 的完整 16 位索引重扫发现 63 个这些 cell 已被当前菜单采样足迹碰到，全部排除：4 个有有效 CP932 菜单输入命中，另外 59 个只有非 CP932 逆向输入命中。最终余下 242 个候选坐标。清单仍附有旧计划 token、原表 token、派生 selector-0 token、坐标复解、正文引用数、菜单命中和冲突原因，可逐行复核。例：计划的 `(80,0)` 按实际公式应为 token `0x9005`，而不是旧计划的 `0x1001`。

旧计划使用的 token 本身也不能沿用：313 个旧计划 token 已被 D1 正文表引用，合计 1,519 次。242 个新派生候选 token 均未被正文表引用。与此同时，1,040 个计划输入索引在当前 EXE 中全已有非 `0xFFFF` 值，所以候选映射若要生效，仍需另行重定向查表项；本审计没有修改这些项。

## 0xFFFF、无效输入与共享表窗边界

1,040 个计划源索引中，原表值为 `0xFFFF` 的有 0 个；计划 PUA 编码的 CP932 单字节/双字节输入有效的有 1,040 个、无效的有 0 个（它们在标准 CP932 中解为用户区码位，实际译文字符由项目映射表定义）。派生候选 token 也没有 `0xFFFF`。

菜单 overlap CSV 的 243 条候选相交记录中，232 条逆向输入不是有效的单字符 CP932 码，不能当成有效菜单文本证据；为保守起见，凡其 sampling 足迹碰到的 cell 仍一并排除。`0xFFFF` sentinel 单独列在边界表：菜单 renderer 直接解码为 TPAGE `0x1F`、UV `(248,116)`，碰到正文 cell `(1776,112)`；正文 token 字段若假设收到 `0xFFFF`，公式坐标为 `(1776,240)`，这只是字段解码，不证明 sentinel 会被绘制。

还有一项共享存储冲突：计划的 1,040 个正文索引全都落在菜单/正文查表窗口的物理重叠区；正文索引 `i` 对应菜单窗索引 `i+0x16A2`。这些菜单别名的逆向输入目前都不是有效的单字符 CP932 码，但若未来重定向正文表项，仍会改写同一组 EXE 字节。结合动态 RECT 上传与 palette 路径尚未闭合，结论继续是 **`safe_empty_slot_proven=false`**。

## 输出文件

- [242 行局部候选 token 映射](d1_plan_renderer_candidate_mapping.csv)
- [798 行未通过局部候选筛选的冲突清单](d1_plan_renderer_conflicts.csv)
- [完整 1,040 行公式重核表](d1_plan_renderer_reconciliation.csv)
- [0xFFFF、有效/无效输入与菜单命中边界表](d1_plan_renderer_boundaries.csv)
- [机器可读摘要](d1_plan_renderer_summary.json)
- [可复现只读脚本](audit_d1_plan_renderer_mapping.py)

对照依据：[正文 token / atlas 审计](D1_TOKEN_ATLAS_AUDIT_20261224.md)；[菜单 sampling overlap 审计](D1_MENU_ATLAS_AUDIT_20261224.md)。脚本复核 D1 EXE/FBS 哈希、正文表引用、原始 FBS cell 字节和菜单 full-index 公式，并只写以上独立审计文件；原扩字计划及 EXE、FBS、DAT、ISO、MCS、正式候选均未修改。
