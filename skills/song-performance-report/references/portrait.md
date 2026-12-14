# 深度版 · Vocal Portrait

运行 [扫描和审核流程](run.md)，把审核结果写入 review.json。构建命令默认选 deep。激活 Python 环境后，可先用合成信号看一遍从音频到网页的全过程。demo-out 必须是新目录。

```sh
python "$S/scripts/demo.py" demo-out
sh "$S/scripts/run.sh" build demo-out/work demo-out/review.json brief.html --layout compact
```

打开 demo-out/report.html。用文末的打印按钮另存 PDF。打印预览选择保留背景、关闭浏览器页眉页脚，检查较长的说明。HTML 含可播放的媒体。PDF 保留图文。导出的 JSON 保留分析和轨迹。三者的分享范围都应由录音者确认。

## 八个阅读入口

| 入口 | 回答的问题 | 审核字段 |
|---|---|---|
| 总览与声音轨道 | 最值得复听的处理是什么？ | headline、summary、scope、anchor |
| 声音地形 | 这件事在整首里出现几次，下一句发生了什么？ | sections、contour、实测录音电平 |
| 技巧图谱与局部放大 | 音头、持续段、尾音分别做了什么？ | lenses、comparisons |
| 表达和现场表现 | 听感拐点发生在歌手、乐队还是镜头？ | expression、tension、stage |
| 声音画像 | 哪种声音选择在本次录音里有辨识度？ | traits |
| 五维对照 | 相似条件下，哪些测量有助于听出差别？ | measured_pair 或 radar |
| 标志性瞬间 | 听者愿意回去听哪里？ | moments 或从比较窗口选取 |
| 试唱与听记 | 改动一个变量后，自己更喜欢哪种唱法？ | keep、try_once、check、practice |

## 从判断到回听

- 骨架先行。先比较音程与拍位，再听局部滑入、连音、尾颤和收弱。相同字的音高相近时，可把注意力转向谐波结构、明暗、下一音方向与留白。
- 给身体动作单独核对时间。注明麦距、口型、机位及其变化。视频和原声只能支持看得见或听得到的结论。
- 复听张力变化的前后，找出编配与录音的另一种解释。不要由能量生成情绪分值。没有现场画面、可靠节拍或经复核的主旋律时，省略相应判断。
- 用 comparisons 的两条原句检验局部差异。写清焦点区间，也说明谁更适合保留第一种处理。若用音分，先注明参照音，区分中心偏移与起伏宽度。把反例或不确定性写进 reason 或 detail。
- 在普通浏览器复核原声、分段放大、首尾定位、手机排版、真空缺和 PDF 分页。回听的入口要能验证紧邻它的文字。

## 可选数据

在 [基础字段](run.md) 上增加。演唱者名称、范围、标题、实测边界全部使用本次输入。额外的工作笔记不要放进 review.json，整份记录将写入 HTML。完整可复现的示例见 [demo.py](../scripts/demo.py)。

- `traits` 和 `moments` 为数组，元素含 name、start、end、listen、reason。前者区分音色、质感、旋律走向、时间和表达习惯，后者选少量能代表不同选择的瞬间。单次观察不应被描述为永久特征。
- `tension` 为至少两个按时间递增的 [秒, 0 到 1 的相对听感]，同时用 expression 解释峰值的来源与可能的另一种解读。图上独立绘制实测电平。
- `methods` 是文本。写清轨迹复核依据、其他参考或指标定义。无复核旋律时只画电平。明示的 5 ms 或 10 ms 旋律网格均保留缺口。
- `measured_pair` 要求两个音段来自相同音名、相似元音和可比较的录音条件。仅在复核后启用。可按下例填写，时间必须换成本次录音的区间。

```json
{
  "measured_pair": {
    "labels": ["A", "B"],
    "ranges": [[1.0, 2.1], [5.0, 6.55]],
    "reference_hz": 220,
    "detail": "先比较两处长音的开始，再听后半段。"
  }
}
```

每段 0.25 至 12 秒，彼此不重叠。用经过审核的 10 ms 采样点。每段覆盖率至少 75%，中位音偏离参照不到一个半音。候选与复核轨迹相差不超过 40 音分的 H3 读数需覆盖至少 60% 的时刻。数值仅用于决定能否绘图。即使满足这些条件，仍需检查谐波归属和伴奏遮盖。无法确认时删去此项，改用原声对听。

| 维度 | 自动读数 |
| --- | --- |
| 音高控制 | 中位音高距共同参照的绝对音分差 |
| 时间组织 | 选定区间的长度，毫秒 |
| 强弱组织 | 各选中区间内全混音短时电平 P90 减 P10，dB |
| 音色塑造 | H3 占匹配的前八阶谐波峰功率之和的百分比中位数 |
| 乐句修饰 | 复核音高 P95 减 P5 的音分宽度，含滑音和摆动 |

如另有经核准的五个读数，可改填 `radar`，保留 labels、ranges、detail，去掉 reference_hz，提供恰好五个互异的 axes。每一项含 name、unit、method、a、b、max。方法中要写清计算窗口、尺度和依据。每项可附一对更窄的 ranges，分别位于对应总窗口内。轴从零画到 max，不跨图比较面积。不能填写主观的天赋、唱功、情绪或共鸣比例分数。

## English

Build a continuous section map, then select an audible contrast in context. Describe what a listener might hear, the musical effect and an alternative explanation. Use reviewed contours only. The demo generates an editable review file that documents the main optional fields. The radar compares the two chosen windows only. It uses pitch distance, duration, recorded dynamic range, third-harmonic share and pitch excursion. Printed pages omit playback. The interactive file embeds the recording. Keep both exports private unless the performer has agreed to share them.
