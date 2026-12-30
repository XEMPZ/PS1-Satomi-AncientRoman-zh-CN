# D1 C DAT 目标函数调用闭包静态审计（2026-12-24）

## 结论

在本次指定的三个目标及其直接调用闭包内，没有到达已知文本解码、LoadText/CopyString、通用文本 renderer 或 S00 事件处理入口的调用边。`0x8002DB00` 是偏移表/描述符处理；`0x8002E970` 委托固定结构字段复制；`0x8002EC88` 只按 `a1` 设置或清除对象标志。没有可由这些闭包证明的文本载荷范围，因此停止这三个目标的文本扫描路线。非 S00 的 144 个 DAT 继续保持 `NOT_SCANNED`，`safe_empty_slot_proven=false`。

## 输入、长度与调用链

- EXE：`/workspace/ps1_work/continued/roman_font/d1/SLPS_011.08`，大小 `1,347,584` bytes，SHA-256 `7f8cb8111045a109ce0303166db19c1df1e8b4616212c2954c2aae2004f700cb`。VA 映射仍为 `file = 0x800 + (VA - 0x80010000)`。
- `0x8002DB00` 的唯一直接调用点是 `0x80021F6C`。C loader 传入 `a0=s1`（对象/描述符），`a1=file_base+header[0x0C]`，`a2=file_base+header[0x08]`。没有显式长度参数。父加载器还读取 header `+0x04` 并形成另一偏移指针，但该指针不作为这三处目标的参数。
- `0x8002DB00 → 0x8002DC70, 0x8002DB90`。`DC70` 用 `a1` 指针读取半字字段并设置描述符指针；`DB90` 将 `file_base+header[8]+4` 交给 `0x8006FD00` 做偏移重定位，再调用 `0x8002DEF4` 初始化固定 50 项描述表。闭包中没有文本解码或绘制调用。
- 重定位器 `0x8006FD00` 从该结构读取计数，并按 `0x1C` 字节步长处理记录；对样本 `C00/C000.DAT`，header 为 `[3, 0x10, 0x12C, 0x5B58]`，EXE 所读计数字段位于文件偏移 `0x134`，值为 11，记录区间为 `[0x138, 0x26C)`。这是由代码计数/步长限定的结构表，不是文本载荷。复跑脚本只读取 C000 的 16-byte 头和该 4-byte 计数字段，没有读取或扫描记录内容。
- `0x8002E970` 的直接调用点为 `0x80021F78`、`0x800414D4`、`0x8004674C`；C loader 处 `a1=0`。目标只将固定子结构地址传给 `0x8006F1F0`；后者从全局 `0x8014A4AC` 复制 8 个固定 dword 并更新对象字段，没有文件载荷长度或字符串处理。
- `0x8002EC88` 的直接调用点为 `0x80021F84`、`0x8004122C`、`0x800414E0`、`0x80046758`。C loader 处 `a1=0`，执行清除描述符 `+0x2C` 的 `0x40` 标志；`a1=1` 的另一调用只设置该标志。该函数不接收数据区间，也没有子调用。

## 闭包交叉核对

- 闭包函数及其直接 JAL：
- `0x8002db00` → 0x8002dc70, 0x8002db90；间接 `jalr`：无；本地直接 `J`：无。
- `0x8002db90` → 0x8006fd00, 0x8002def4；间接 `jalr`：无；本地直接 `J`：无。
- `0x8002dc70` → 无 JAL；间接 `jalr`：无；本地直接 `J`：无。
- `0x8002def4` → 无 JAL；间接 `jalr`：无；本地直接 `J`：无。
- `0x8002e970` → 0x8006f1f0；间接 `jalr`：无；本地直接 `J`：无。
- `0x8002ec88` → 无 JAL；间接 `jalr`：无；本地直接 `J`：0x8002ec98->0x8002ecac。
- `0x8006f1f0` → 无 JAL；间接 `jalr`：无；本地直接 `J`：无。
- `0x8006fd00` → 无 JAL；间接 `jalr`：无；本地直接 `J`：无。
- 未见闭包内 `jalr` 或非返回型 `jr`；脚本验证直接 `J` 与条件分支目标均留在各自函数范围内，`0x8002EC88` 的本地跳转只是标志分支。
- 未命中已知锚点：LoadText 入口 `0x8001F208`（其中 CopyString 调用点 `0x8001F268`）、CopyString `0x80083B78`、通用 renderer `0x8003E238`、S00 opcode parser `0x80018808`、S00 root dispatcher `0x8001FC14`。

## 边界

本结果只覆盖这三个目标函数及其上述直接调用闭包。C loader 的其他偏移/同级后续路径不因此被排除为文本；本轮按用户要求在这三个目标均未进入已知文本链处停止。没有扫描 C000 记录区内容、其余 DAT 载荷或任何候选码元，没有启动游戏/GUI，也没有修改资源、候选或译文。既有 `D1_NON_S00_PAYLOAD_INVENTORY_20261224.csv` 的 144 项状态保持不变。

## 复跑

```bash
python3 /workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/audit_d1_c_container_targets_20261224.py
```

脚本会校验 EXE SHA-256、三个根目标的直接调用点、闭包内 JAL/JALR/JR/分支跳转、已知文本锚点，以及 C000 头/计数派生的结构表边界；重写本报告和两份 CSV。调用清单：`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_C_CONTAINER_CALLS_20261224.csv`；结构范围表：`/workspace/ps1_work/continued/roman_font/d1_static_audit_20261224/D1_C000_STRUCTURAL_RANGE_20261224.csv`。
