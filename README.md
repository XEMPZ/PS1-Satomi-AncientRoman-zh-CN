# PS1 日式 RPG 简体中文汉化合集：里见之谜 / 远古浪漫：黑暗之力

两款 PS1 日版 RPG 实验性汉化统一发布，提供原盘差分补丁、攻略、技术报告和开发资料。

| 游戏 | 最新 | 补丁说明 | 攻略 |
|---|---|---|---|
| 里见之谜 | r24-dot | [使用与校验](Satomi-no-Nazo/releases/r24-dot/README.md) | [攻略](Satomi-no-Nazo/guide/walkthrough.html) |
| 远古浪漫：黑暗之力 | v17 双盘 | [使用与校验](Ancient-Roman/releases/v17/README.md) | [攻略](Ancient-Roman/guide/walkthrough.html) |

从 [Releases](https://github.com/XEMPZ/PS1-Satomi-AncientRoman-zh-CN/releases) 下载补丁包，自备校验值相符日版原盘，使用 Python 与 xdelta3，加载生成的 CUE 或双盘 M3U（非裸BIN）。

本轮修复：里见之谜 r24 在既有战斗、状态与商店大字修复上，追加角色姓名与职业、选人、装备候选、道具说明、持金、起名及读写档提示等原生12px布局优化，超宽自动回退小字；远古浪漫修复魔防缺字、思源宋体序章、减少滚动抖动、宽框帮助大字。两作实测模拟器菜单、战斗和存读档。仍是实验性汉化，不宣称完整通关、原机或最新版MiSTer认证；较窄列表保留小字。各版限制及报告见项目。

开发资料：[里见之谜 r24](Satomi-no-Nazo/research/r24-dot/README.md) · [历史r22](Satomi-no-Nazo/research/r22-dot/README.md) · [历史r18–r21](Satomi-no-Nazo/research/r18-r21/README.md) · [远古浪漫 v16–v17](Ancient-Roman/research/v16-v17/README.md)。历史r10/v13保留在旧 Release 和原项目目录。

自有原创代码与资料采用 [MITNC-1.0](LICENSE)，详情 [许可范围](LICENSE-SCOPE.md)。保留第三方字体/工具及原作权利。仓库不提供游戏镜像、BIOS、原始音视频与字体本体。

结项研究归档：[CUE 早期逆向笔记、历史失败案例与布局审计](research-archive/README.md)。
