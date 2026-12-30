# r24-dot 开发交接

基于 r22-dot 的独立构建，r23 发现战斗角色名纹理擦除而淘汰，r24 完成独立纹理隔离。81 处绘字调用、133 条布局记录；相较 r22 只变更 44 个扇区。请读 [PROGRESS.md](PROGRESS.md)、[KNOWN_ISSUES.md](KNOWN_ISSUES.md) 与 [独立原盘直补](../../releases/r24-dot/README.md)。

- `audit.json`、`tests.json`、`tables.json` 分别记录媒体一致性与扇区校验、实测路线/极限值、物品法术职业枚举。压力测试含专门的 RAM 注入，不是自然通关。
- `build.json` 与 `edits.csv`、`rebuild_from_r22.py`、`patch.json` 和 CUE 可从哈希相符 r22 镜像独立重建。r22 镜像也可从日版两轨与历史差分取得。
- `source/` 为原研发、回放和录制脚本，原项目路径改为示例相对路径，其他历史依赖须自行按实际工程布局复建；不是开箱即用环境。需要用户合法自备日版原盘、BIOS、模拟器核心、字体等，均未分发。视频报告、输入脚本和剪辑表仅作可复查索引；不分发游戏视频、音频或录制素材。
- 三个模拟器核心验证通过，未自然通关或测试新版 MiSTer、实体 PS1。
