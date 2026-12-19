# 整首演唱 · Continuous performance

一条母版使用一份时间表。脚本支持 0.4 至 600 秒的连续视频，25 fps 整帧。先核对录音起止、帧率、声道、旋转、像素宽高比及演唱是否完整。只收到片段就标明片段。保留前奏、间奏、尾音和自然停顿。长篇人物视频按换镜检查构图，必要时在工作副本中按原时间等比例适配。只有音频时可以测量或做歌曲报告，视频模板另需有效的画面轨。

## 先读整首，再选几个值得听的地方

- 先按乐段记时间。对照同一句重复时的元音、起音、长度、上行或下行、伴奏和后字，找真正改变乐句走向的处理。把发现分别写在第一次出现和再次出现的时刻。不要在片尾打断音乐插入复盘。
- 按[统一标注格式](studio.md)制作全曲 JSON。start 用原文件秒数，其他事件都从成片零秒计。歌词只在唱词段出现。相同字的再次出现用独立区间。不要让一条人声线越过间奏、换声部或伴奏盖过主唱的地方。这些区间放入 mute_pitch，省略对应的主唱音符。
- 卡片可加 until，表示在下一张卡之前淡出文字和特写，声区、共鸣独立按 tones 区间更新。比如 at 为 46.2、until 为 49.9，下一卡在 60.0 秒出现，中间让观众安静听歌。没有 camera 轨时沿用卡片焦点。没有可靠依据的读数留空。张力全曲同尺度，演绎最高点无法确定时省略 peak。
- 滚动图层按整曲位置绘制。声谱、歌词、旋律、张力、电平和游标共用一套时间坐标。测量每 20 秒读取一块并带上边缘上下文，频谱和钢琴卷帘缓存至多 18 秒，在视窗之外切换。成片只编码一次，没有分段拼接。测量的 5 毫秒网格和 MIDI 计时都从片头连续到片尾。

## 复跑示例

下面假设 SRC 是一段正好 192 秒的测试片，S 为技能目录。真实工作替换开始、时长、听过并核查的候选频带与整曲标注。先准备未使用的输出路径。

```sh
sh "$S/scripts/run.sh" measure "$SRC" --start 0 --end 192 --low 175 --high 550 --out analysis
sh "$S/scripts/run.sh" review analysis/frames.csv take.json --out reviewed
sh "$S/scripts/run.sh" render "$SRC" reviewed/track.csv take.json check.png --lang en --shape square --preview 191.96
sh "$S/scripts/run.sh" render "$SRC" reviewed/track.csv take.json out.mp4 --lang zh --shape wide
sh "$S/scripts/run.sh" midi "$SRC" reviewed/track.csv take.json check.mid
sh "$S/scripts/run.sh" verify "$SRC" out.mp4 --start 0 --duration 192 --size 1920x1080 > check.json
```

检查解码后的第一帧、最后一帧、每次卡片切入和退出、重复句、长间奏及关键字。长片额外按不超过 10 秒的间隔检查左右声道相关偏移，静音和周期信号可能无法唯一对齐，要另听整句。判别音符归属、听感与演唱处理还需原片复核。封面截取有意义的短窗，时间与期号沿用整首母版。

## English

Use one continuous 25 fps master and one cue sheet, up to 600 seconds. Keep introductions, instrumental breaks, releases and natural space. Position a musical comparison where each phrase occurs. Use optional card key **until** to retire a point while retaining the crop. Mask unreliable lead estimates with **mute_pitch** and omit unsupported notes. The rolling plot cache and chunked audio reader keep a common clock across the performance. Verify full frame timing and inspect audio alignment, especially after cuts and near the last phrase. Treat the example frequencies as fixture-specific. Never infer a singer’s limits from a test tone or partial source.
