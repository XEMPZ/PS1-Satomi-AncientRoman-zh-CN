# 工程交接
## 验收及复现
根目录的 apply_patch.py、D1/D2.json、两组 xdelta/CUE 为独立最终补丁交付，能逐字节重建 v13 并验证哈希。research/D1、D2 中的 stage.json、lba.json 记录修改文件哈希、实际扇区，glyph-index.json 保存自定义字符编码及 VRAM 载体位置，menu/dialogue/review-index 记录字符串位置及待审计标记，不带完整原始文本表、字形图像或原始资源。
## 源码和数据流程
```mermaid
flowchart TD
  A[原盘与早期补丁] --> B[recover 提取和映射]
  B --> C[stage 字符与文本重建]
  C --> D[disc Mode2 Form1 EDC/ECC]
  D --> E[独立 xdelta 回解]
  E --> F[冷启动与记忆卡验收]
```
research/scripts 是历史工具链的参考源代码；按 [构建笔记](docs/v10-build-notes.md) 理解原始结构、英化参考固定提交、字体来源与依赖。源码需要自行准备原盘，以及与本地历史项目结构相容的早期翻译工程、字体和记录。公开版不包含完整原盘、历史私有资源表、字体位图及相关压缩包，因此不声称只靠历史脚本能从零复建 v13；精确版本可由根目录差分补丁复现。
- restore_original_title_v12.py：从 v10 还原原标题 TIM。
- build_status_v13.py：增加独立状态标签载体，不修改对白纹理平面。
- v11 未接受的自制 MDEC 编码器不发布。不重复采用该路线；jPSXdec v2.1-beta 已验证原帧替换，下一步需可靠的 PS1 MDEC/BS 编码工具、每帧预算、保持 XA 扇区、首中末帧及实际启动验收。
- 待修对白字体须先核验所有被引用的字符、独立位平面及真实冷启动，避免旧即时存档掩盖错误。
