# 远古浪漫：黑暗之力 — 简体中文实验版 v13
PS1 日版双盘（SLPS-011.08/第二盘）。爱好者实验补丁，未完整通关。请从自己持有的原盘应用补丁；本项目不提供游戏镜像、BIOS、原始音视频或资源包。
**v06 的旧记忆卡存档不兼容 v10/v13；建议新游戏。** 两盘必须使用同一版本，不要混用不同版本即时存档。原始片头及对白字体仍有已知限制。
## 应用
需要 Python 3.11+ 和 PATH 上的 xdelta3。将原始日版的两盘 BIN 分别作为参数运行：
```powershell
python apply_patch.py 1 "原始Disc1.bin"
python apply_patch.py 2 "原始Disc2.bin"
```
脚本验证原盘、补丁和结果 SHA-256，不覆盖已有不同的结果。按 D1/D2 的 CUE 加载；双盘共用记忆卡；如模拟器支持 M3U，创建文本文件两行写入 Roman-CN-D1.cue、Roman-CN-D2.cue，以 M3U 启动。
只校验时添加 --verify，无需写出镜像。精确原盘大小与 SHA-256 见 [D1.json](D1.json)、[D2.json](D2.json)。
## 资料
- [详细攻略](guide/walkthrough.html)（[Markdown](guide/walkthrough.md)）
- [已知问题](KNOWN_ISSUES.md)
- [工程交接](PROJECT_MAP.md)
- [最终修复验收](docs/v13-status-final.md)
- [历史构建笔记](docs/v10-build-notes.md)
- [片头视频研发交接](docs/v14-str-research.md)
原作知识产权归原权利人。仓库仅提供差分修改和项目技术资料；不授予第三方工具、字体或原作数据的额外许可。

## 硬件测试

[MiSTer FPGA 短测](docs/mister-smoke-test.md)：实测冷启动至游戏标题通过，非完整通关或 Sony 原机验证。

## 源代码许可范围

项目有权许可的原创成果采用 [MITNC-1.0（MIT + NO CLAUDE）许可证](LICENSE)，适用范围及历史版本说明见 [LICENSE-SCOPE.md](LICENSE-SCOPE.md)。原作游戏、游戏画面、音视频、字体、外部项目及第三方资料仍归各自权利人；差分补丁和研究资料不代表原作授权。
