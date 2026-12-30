# 里见之谜 PS1 简体中文 r24-dot

用 **satomi-cn-r24-dot.cue** 启动，保持同名 BIN 与 CUE 在同一目录。CUE 同时描述数据轨和音频轨。使用独立记忆卡可先验证新游戏和继续。旧版 r22 保留在原处。

这一版调整了选人、装备和候选、道具对象与说明、持金、商店买入、战斗提示、起名和读写档提示。顶部角色卡的短姓名、职业改用原生 12 像素字，四位 H/M 数值、色条及密集记录仍用原布局。开场两条路线沿用已有中文字幕和日语原声。

## 从日版双轨制作

需要 Python 3.11 或更高版本和 xdelta3 命令。解压补丁包，在包目录执行，按实际位置替换两个路径。第二个路径必须是尚未创建的输出目录。

```powershell
python -X utf8 .\apply_patch.py "D:\Satomi no Nazo (Japan)" "D:\Satomi-CN-r24-dot"
```

|原始文件或输出|SHA-256|
|---|---|
|Satomi no Nazo (Japan) (Track 1).bin|6fae755c9baf8266e838f37c2d990b2302a6decdd600f5c262538ffacd744ee8|
|Satomi no Nazo (Japan) (Track 2).bin|7d97afd3daa5ce8bb77adcdb1f88baff8f52f4b838d6c4570bdd0f9cfe9dd54b|
|源轨顺序合并|8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889|
|satomi-cn-r24-dot.bin|0c88c1ff567a59873fb86f8cd41e56f54b0fff323540337aa05409f5c20c05e3|

应用脚本会验证轨道、合并源、CUE、补丁和目标。直接补丁使用原始 2352 字节扇区，不能套在单轨、ISO 或旧汉化镜像上。补丁包省略镜像、录像、截图、字体和开发环境。

## 已有完整工程时

在版本目录可用下列命令按编辑日志从已知 r22 独立重建，脚本只用 Python 标准库。不要加 -O。

```powershell
python -X utf8 .\rebuild_from_r22.py "..\r22-dot\satomi-cn-r22-dot.bin" "D:\Satomi-r24-log-replay"
```

[技术说明](PROGRESS.md) 记录了回退条件和验收范围。[已知问题](KNOWN_ISSUES.md) 记录了仍保留小字及未验证的内容。
