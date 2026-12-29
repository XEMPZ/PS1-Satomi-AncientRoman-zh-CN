# Opening speech transcript (experimental)

Audio source: local `SATOMI.XA`, decoded with `xa.py`; channel 1 correlates with cold-boot callback audio at 0.93-0.97. Whisper.cpp multilingual `ggml-base.bin` was run locally (SHA1 `465707469ff3a37a2b9b8d8f89f2f99de7299dac`; model reports `n_vocab=51865`, `n_langs=99`). Timestamps are relative to the decoded XA channel, not emulator frames.

Chinese below is corrected against the candidate transcript and existing opening script context. It is not certified word-for-word listening transcription.

| XA time | Simplified Chinese | Note |
|---|---|---|
| 00.00-07.84 | 这里是塔特亚马纳，是我们长大的城镇。 | Place name from in-game context |
| 07.84-13.52 | 塔特亚马纳是座海滨小镇，自然环境优美。 | ASR garbled the phrase about nature |
| 13.52-18.80 | 不过最近总觉得有些奇怪。镇上来了一群叫“努努”的人…… | Continues next line |
| 18.80-23.52 | 一群来路不明的人在传教，真让人头疼。不仅如此…… | Mixed audio; wording follows context |
| 23.52-26.00 | 地震，还有反季节的暴风雨…… | ASR segment boundary |
| 26.88-31.32 | 连大自然的平衡也不正常了。 | |
| 31.32-37.32 | 难道真像努努那群人说的那样，世纪末就要来了吗？ | ASR uncertain on “世紀末” |
| 37.32-40.16 | 世界真的要毁灭了吗？ | |
| 40.16-45.76 | 所以才有那么多人不去工作，一心只想靠努努得救…… | Verb needs original-audio review |
| 45.76-47.84 | 真叫人难过。 | |
| 48.50-53.50 | 说起来，塔特亚马纳一直流传着这样一个传说。 | |
| 53.50-59.08 | “当世界走向末日，英雄将会降临，穿越时空……” | ASR phrase timing drifts |
| 59.08-64.04 | “与爱犬一同现身！” | Join with preceding sentence |
| 64.04-70.00 | “我们的英雄，他的名字是……” | Discard overlapping ASR fragments |
| 70.00-72.00 | 说的是你吗？ | Scene turns to protagonist |
| 72.00-77.00 | 可你还没有意识到这一点。 | |
| 77.00-82.00 | 我是伊兹米。快认清自己的命运。 | Name follows existing localization |
| 82.00-85.00 | 然后踏上旅途吧！ | |
| 85.00-89.00 | 不过在那之前，先来找到我哦！ | |

Raw Japanese ASR segments are in `asr_candidates.json`. Existing game script text about the town, Nunu, the end of the century, the hero and Izumi was used only to resolve context, not as speech evidence.
