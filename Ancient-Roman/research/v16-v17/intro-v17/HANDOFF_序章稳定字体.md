# 远古浪漫 v17 序章字体与稳定运动方案（2026-12-30 00:32）

用户反馈：v16.1序章中文字体太粗，滚动文字抖动；希望接近日版纤细、横向较宽的字形。
- 原版比较：orig-v-current.jpg、font-preview.jpg、decoded-comparison.jpg。选择思源宋体 SC Light，并在100px源字形上补2px笔画（最终约0.4px），接近日文原版字重而不丢失笔画。并非原日文字体同款。字体官方来源 https://github.com/adobe-fonts/source-han-serif ，OFL 1.1：
  https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/OTF/SimplifiedChinese/SourceHanSerifSC-Light.otf
  SHA256 b1bdb1a3581ae143ba3c7a27fc351ec66d2161b057262936e2c65348b0b058fa
  LICENSE https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/LICENSE.txt
  SHA256 9ff5bb567e1b92c801fc1069e5fbf992ff8efccacb9db94e5959a5b3ba9bb903
  发布时保存许可证、来源和下载步骤；不必附原字体文件。字幕内容沿用v16.1，不增加新配乐或变更原声。
- 旧方法逐帧以 round() 取宽高，随后以整数中心重新resize；纵向位置也每帧取整。日版实际第一行 n60—230 的35点最小二乘拟合为 y=237.899926-1.46935423z+0.00124309183z²，z=n-42，RMS=0.353px；实测第一行宽231→193、字高19→13。新方案保留透视缩小，固定一次高分辨率字形，连续中心与连续亚像素位置，4倍超采样后LANCZOS。宽度依据日版调整，较旧版舒展。静态星空仍采用已验证v16.1方案。
- intro_stable.py 预览或 python -X utf8 DOT_intro_style_20261230/intro_stable.py 2 生成 render-w2；须从Roman工程父级运行，既有intro.py、StrCodec.java与jPSXdec库。render-w2未覆盖任何旧文件，542帧每帧码流在原扇区预算之内。
- motion_audit.py 对75–225帧首行亮度差进行几何归一化、连续150对帧对比：旧MDEC解码后平均shape-change 0.105648，新0.065398（下降38.1%）；垂直质心二阶差RMS 0.57317→0.10821像素（下降81.1%），横向0.31703→0.34171、宽度0.6941→0.74457未改善。阈值和字体变化会影响指标，仅证明这一测量下纵向与形状稳定性改善，不能宣称所有人感觉完全不抖；仍需实际模拟器连续视频复核。
- apply_intro.py 在同结构D1镜像上仅替换第42–583帧，保持每帧LBA、原XA交错、原帧大小预算和EDC/ECC。当前 candidate/Roman-CN-D1.bin 基于 v17-glyph 独立两字节魔防修复；SHA256 136c3712458c1861343424190c85be0c80cc8d95d78cfeb413a67660c2b81dc7。改写5086扇区，实际改变5077；365 XA完全不变，除这些扇区外逐字节不变，42–583全码流回读验证。D2是已验收glyph版硬链接，不在原v16.1上写。
- 当前仍需真实两核心完整冷启动、序章连续帧播放、宽框提示大字与其他菜单/数值/保存读盘回归。通过后续同结构候选继续增量操作，绝不覆盖此版本。
- 中间原盘解码图片、重编码的完整原版派生帧/码流和镜像仅本机研究，不上传GitHub。公开补丁和可复建脚本、外部字体许可、概要统计及报告，不上传原游戏媒体、原镜像或BIOS。
