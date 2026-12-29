# PS1 日式 RPG 简体中文汉化合集：里见之谜 / 远古浪漫：黑暗之力

两款 PS1 日版 RPG 的实验性简体中文汉化项目，统一发布补丁、完整攻略、汉化工具、技术报告与中间研究成果。

| 游戏 | 版本 | 项目及补丁使用 | 攻略 | 已知问题 |
|---|---|---|---|---|
| 里见之谜（Satomi no Nazo） | r10 | [项目说明](Satomi-no-Nazo/README.md) | [详细攻略](Satomi-no-Nazo/guide/walkthrough.html) | [已知问题](Satomi-no-Nazo/KNOWN_ISSUES.md) |
| 远古浪漫：黑暗之力（Ancient Roman: Power of Dark Side） | v13（双盘） | [项目说明](Ancient-Roman/README.md) | [详细攻略](Ancient-Roman/guide/walkthrough.html) | [已知问题](Ancient-Roman/KNOWN_ISSUES.md) |

## 下载

请从 [Releases](https://github.com/XEMPZ/PS1-Satomi-AncientRoman-zh-CN/releases) 获取各自的补丁包或合集包。需要自行准备与校验值一致的日版原盘，按照各项目说明使用 Python 与 xdelta3 应用补丁。使用模拟器加载生成的 CUE，不要单独加载 BIN。远古浪漫两张盘须用同一版本。

## 项目状态

两款均为实验性汉化版；已完成模拟器动态测试、部分真实游戏流程及 MiSTer FPGA 标题冷启动短测（并非原机或完整通关认证）。部分过场文字、语音字幕、字库及遗漏翻译仍可能需要完善，欢迎有兴趣的玩家利用源码及技术交接资料继续研究。

本合集保留两作原始工程结构、独立许可说明、校验清单与 Git 提交历史。旧仓库仅作历史归档：[里见之谜](https://github.com/XEMPZ/Satomi-no-Nazo-zh-CN) / [远古浪漫](https://github.com/XEMPZ/Ancient-Roman-zh-CN)。

## 许可

自有原创代码及资料采用 [MITNC-1.0](LICENSE)，详细范围见 [LICENSE-SCOPE.md](LICENSE-SCOPE.md)；第三方许可及先前版本许可不受影响。原游戏及其音视频、BIOS、字体等权属原权利人。本仓库不提供游戏镜像、原始音轨或 BIOS。
