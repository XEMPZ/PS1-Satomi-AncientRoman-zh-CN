# 里见之谜 PS1 简体中文 r21-dot

本地验收候选。r21-dot 在 r20-dot-b 基础上进一步将装备选择页右侧六项类别、声音设置的立体声/单声道、继续游戏的请选择记忆卡改用原生 12 像素大字。保留 r19 标题、大字及全部改善的 SimSun2 小字；保留 r20-dot-b 的现场主菜单与状态装备类别大字。游戏入口为 **satomi-cn-r21-dot.cue**。完整镜像的 CUE 与 BIN 应留在同一目录。使用新的记忆卡，从标题选择开始游戏。按原版流程先起名，再在两位角色中选择其一。海面开场会按所选角色显示中文，保留日语原声和画面署名。字幕在游戏程序内绘制，无需额外文件或播放器。

## 从日版原盘制作

单独的补丁包只含补丁、目标 CUE、校验清单、脚本及说明。解压后使用 Python 3.11 或以上版本，将 xdelta3 加入 PATH。准备以下两个原始 BIN，不需要 r10 或其他中文镜像。

|文件|SHA-256|
|---|---|
|Satomi no Nazo (Japan) (Track 1).bin|6fae755c9baf8266e838f37c2d990b2302a6decdd600f5c262538ffacd744ee8|
|Satomi no Nazo (Japan) (Track 2).bin|7d97afd3daa5ce8bb77adcdb1f88baff8f52f4b838d6c4570bdd0f9cfe9dd54b|
|原轨依次合并|8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889|
|satomi-cn-r21-dot.bin|3637297095b0f5e9dafafdb186e69c3841bac25308096df72fb6d915072a64bc|

在解压目录执行以下命令，将路径替换为原盘文件夹和一个尚不存在的输出目录。

```powershell
python -X utf8 .\apply_patch.py "D:\Satomi no Nazo (Japan)" "D:\Satomi-CN-r21-dot"
```

脚本在新目录中按轨号拼接，逐步检查轨道、补丁、合并源、目标和 CUE 哈希。成功后用输出目录中的 CUE 启动。补丁针对 2352 字节原始扇区，不能直接套在单独的第一轨、ISO 或旧汉化版上。完整校验值见 patch.json。

## 验收材料

完整工程含 [before-after.png](before-after.png)、QA 原始截图和 r21-audit.json。详情见 PROGRESS.md，未覆盖内容见 [KNOWN_ISSUES.md](KNOWN_ISSUES.md)。独立补丁包省略截图和工程文件。

