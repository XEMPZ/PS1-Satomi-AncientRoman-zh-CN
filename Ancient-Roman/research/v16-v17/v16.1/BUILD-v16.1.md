# v16.1 本地复现

直接使用补丁请读 PATCH_README.txt。开发脚本依赖本机私有历史工程。只在 DOT接管_20261226 下另建同级深度的空白目录执行源码构建，例如 DOT接管_20261226/repro/Roman。不要在已验收目录重跑构建。

## 依赖

- Windows PowerShell，Python 3.13，Pillow 12.3.0、NumPy 2.3.4、fontTools 4.61.1、OpenCV 5.0.0、JDK 17、xdelta3。保留 Python 断言，不使用 -O。
- ../../Roman 内的历史 recover、disc、glyphs、layout、audit_fbs 和交接资料，个人原始日版双盘，v13_status_labels_candidate6 两盘文件，v14_final_20261229 中的 jPSXdec 与原始 INTRO 解码素材，handoff/project/roman/patches/subtitles/roman-cn-subtitles-revised.zip。字体目录在 intro.py，使用用户本地字体。verify.py 从本地公开项目只读复制 apply_patch.py。
- QA 依赖 ../../Roman/refs/pcsx/pcsx_rearmed_libretro.dll、本机既有 ../../Roman/work/scph5500.bin 以及 ../../汉化发布视频_20261229/Roman/takes 下的按键时间表。工具包只额外收录用于复测的按键 CSV。若历史目录不可用，可将 qa.py 内 T 指向解压目录的 inputs。没有附带 BIOS、原盘或第三方字体。

## 源码流程

在新目录展开工具包，保持历史私有目录不变。每步检查返回值。脚本会拒绝覆盖现有镜像。构建会先在新目录重建中间版，独立原盘差分包不需要这些步骤。

```powershell
$env:PYTHONUTF8 = '1'
python intro.py
python build.py
python verify.py
python cutscenes.py
python subtitles.py
python v16.py
python revision.py
python package161.py
```

intro.py 生成 v15 星空资料，StrCodec.java 通过 jPSXdec 双向处理。build.py 校验 v13 双盘并按图集位平面统一字形，verify.py 做回读、纠错码与原盘差分。cutscenes.py 拆出 16 个过场所需帧。subtitles.py 与 CaptionCodec.java 处理字卡和语音字幕。v16.py 写回原扇区。revision.py 仅追加校订字幕和文本，生成 v16.1，保留前版。package161.py 将补丁包实际解压并调用应用脚本从原盘重建、逐块比对。ZIP 的归档时间可能随环境变化，复现以镜像 SHA-256 为准。

## 验收

```powershell
python -c "import inspect16 as i, revision as v; i.FINAL=v.TARGET; i.AUD=v.LOG; i.CHECK=i.AUD/'media'; i.run();i.sheets()"
python qa.py base
python qa.py cinema
python qa.py play
python qa.py d1reload
python qa.py d2reload
python qa.py cinema v16.1
python qa.py play v16.1
python qa.py d1reload v16.1
python qa.py d2reload v16.1
python qa.py d2new v16.1
python accept161.py
```

qa.py 和 nav.py 由既有无窗口路线适配。各进程只加载 CUE，重放按键，独立记录时序、显存、抽帧及音频散列。play 写空卡，reload 用副本。任何 .state 文件均不作为输入。验收脚本对照已有 v15 运行证据，从成品镜像核对对白与码流。底层模拟器和历史资料不在工具包中。
