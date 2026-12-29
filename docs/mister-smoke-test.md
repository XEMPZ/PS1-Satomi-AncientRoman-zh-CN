# MiSTer FPGA 硬件启动短测

- 时间：2026-12-29
- 核心：PSX_20260807.rbf；控制工具：MiSTerClaw v0.8.1。
- 测试实际镜像：satomi-cn-r10.bin；设备端传输完成后 SHA-256：`c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61`（与发行目标一致）。
- 使用 CUE 启动并等候 BIOS、游戏片头及标题：实际启动原版标题画面，显示 PUSH START；标题本身仍为原日版。尝试 Enter，画面未变化。
- [真机标题截图](evidence/mister-title.png) SHA-256 `ac37a83476a557d364fd99f2cf8323dfd32425cc24d03f49a355d8c369e5921d`。
- 结论：FPGA 冷启动到游戏标题通过。模拟器的剧情、战斗及存取档结果另见验收文档。远程键盘没有确认有效游戏内输入；此前虚拟手柄存在导致 MiSTer Main 退出的兼容问题，本轮未重试该故障路径。因此不宣称 FPGA 深入游玩、通关或 Sony PS1 原机验证。
- 测试结束已回到 MENU，没有覆盖已有游戏或存档、关闭这次仅回环监听的临时服务。
