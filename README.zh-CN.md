# DRIFTER · Music Scope

[English](README.md) · [版本发布](https://github.com/Drifter07/drifter-music-scope/releases) · [参与开发](CONTRIBUTING.md)

**再听一遍，你会多听见什么？**

两个 Skill 共用原片时间轴，可以只装其中一个。先用连续的双语视频跟着演唱听下去，想细听时，再打开报告，把两个乐句放在一起比较。

| Skill | 用途 | 独立下载 |
| --- | --- | --- |
| [Vocal Scope](skills/vocal-scope/references/guide.zh-CN.md) | 声乐分析、教学、中英文连续解析视频、MIDI、系列封面和配文 | [1.3.0 安装包](https://github.com/Drifter07/drifter-music-scope/releases/download/vocal-scope-v1.3.0/vocal-scope-v1.3.0.zip) |
| [Song Performance Report](skills/song-performance-report/SKILL.md) | 交互式深度报告、声音画像、五维实测对照、原声回听、试唱与听记、打印 PDF | [2.0.0 安装包](https://github.com/Drifter07/drifter-music-scope/releases/download/song-performance-report-v2.0.0/song-performance-report-v2.0.0.zip) |

## 同一个 E4，哪一次开始起伏？

示例里，金色音块给出音名，冰蓝线显示音高路径。唱词、听感张力、录音电平、频谱与画面共用播放位置。中英文版沿用同一份标注，解说分别编写。

**Vocal Scope 1.3.0** 把两次收尾画在相同的音高和时间刻度上。较长的那次多了 0.6 秒，起伏从哪里开始？[在官网听这七秒](https://driftersound.com/work/music-scope/#example-endings)

制作现场演唱时，先从[完整乐句里选段](skills/vocal-scope/references/highlights.md)，复核混音与可选的人声分轨，听不清主唱的地方留空。可以跟着一个字计时，让声区与共鸣听感独立变化，按镜头重新取景。交付前逐帧比对画面，单改画面还可核对音频包是否原样保留。

![连续视频的合成音练习](docs/images/film.png)

## 两次都从 220 Hz 开始，为什么第二次听起来更亮？

在第二次长音里，第三谐波先增强，过半秒音高才开始摆动。你可以只听两个开头，也可以回到完整乐句，看看后面那一步旋律有没有影响自己的判断。

![交互报告的声音轨道](docs/images/portrait.png)

两个示例均由代码生成，不含真人录音或演唱画面。

## 安装和试用

下载单项安装包，解压后把含有 `SKILL.md` 的目录放到 `~/.codex/skills/` 或其他兼容的技能目录。已有定制副本请先单独保留。重启客户端后可直接调用。脚本也能独立运行。

使用 Python 3.10 或更高版本，准备 FFmpeg 与 ffprobe，需要 libx264 和 AAC。中文视频建议安装 Noto Sans CJK。可选的系列封面排版需要 macOS、Swift 和 AppKit。以下命令在 macOS 或 Linux 终端执行。只用一个 Skill 时，安装相应目录下的依赖即可。

```sh
git clone https://github.com/Drifter07/drifter-music-scope.git
cd drifter-music-scope
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r skills/vocal-scope/requirements.txt -r skills/song-performance-report/requirements.txt
```

如果客户端另起终端，用环境变量 `VOCAL_SCOPE_PYTHON` 指定已安装依赖的 Python 绝对路径。

### 生成合成示例

从仓库根目录执行。报告在 examples-out/listening/report.html，可以直接在浏览器打开。每次运行请换一个新输出目录。

```sh
python skills/song-performance-report/scripts/demo.py examples-out/listening
S="$PWD/skills/vocal-scope"
mkdir -p examples-out/film
cd examples-out/film
sh "$S/scripts/run.sh" demo demo.mp4
sh "$S/scripts/run.sh" measure demo.mp4 --start 0 --end 7 --low 180 --high 400 --out analysis
sh "$S/scripts/run.sh" review analysis/frames.csv "$S/assets/phrase.json" --out reviewed
sh "$S/scripts/run.sh" compare reviewed/track.csv 1.85 5.05 0.5 --source demo.mp4
sh "$S/scripts/run.sh" render demo.mp4 reviewed/track.csv "$S/assets/phrase.json" film.mp4 --lang zh --shape wide
sh "$S/scripts/run.sh" verify demo.mp4 film.mp4 --start 0 --duration 7 --size 1920x1080
sh "$S/scripts/run.sh" proof demo.mp4 reviewed/track.csv "$S/assets/phrase.json" film.mp4 --lang zh --shape wide
```

## 分析自己的录音

> 用 $vocal-scope 听完这条现场视频。找到两句旋律相近、唱法却有变化的地方，把差别放在原句出现的位置，做成中英文连续视频。

> 用 $song-performance-report 对比我的两遍副歌。指出一个值得保留的声音特点，给我能回听的证据，再设计一次只改一个变量的练习。报告保存在本地。

自动扫描生成候选数据。听者或智能体仍需审听原片、复核音高归属、标注音乐结构并解释唱法。真实演唱需使用自己的标注，不沿用示例的音符、时间或判断。音视频缺失的部分不能补作完整演唱。

从仓库根目录开始，SRC 指向本人的音频或视频。把扫描生成的草稿另存为审核稿，补齐证据再构建。

```sh
R="$PWD/skills/song-performance-report"
sh "$R/scripts/run.sh" scan "$SRC" work --kind mix --role self
cp work/draft.json work/review.json
# 按下列指南填写 work/review.json
sh "$R/scripts/run.sh" build work work/review.json output/portrait.html
```

- [视频标注与制作](skills/vocal-scope/references/studio.md) · [长歌流程](skills/vocal-scope/references/long-form.md) · [小红书系列](skills/vocal-scope/references/series.md)
- [扫描与核对](skills/song-performance-report/references/run.md) · [报告八个模块和打印](skills/song-performance-report/references/portrait.md) · [研究依据与局限](skills/song-performance-report/references/research.md)

深度版按证据决定图表与篇幅。加 `--layout compact` 可生成精简听辨页。图上只画审核过的音高，五维图比较两段声音的实测量，不对歌手打分。听感张力与录音电平分开呈现。混音不能证明身体结构、共鸣腔比例或歌者的内心感受。

## 隐私与许可

脚本处理本地文件。使用其他智能体或模型时，请单独了解其数据处理方式。**交互 HTML 内嵌可播放的录音或录像。** 分享前确认演唱者授权，避免提交真实报告、听记、轨迹和录音缓存。

原创代码与文档采用 [MIT 许可](LICENSE)。随附字体 [Cormorant Garamond](skills/vocal-scope/assets/OFL-CormorantGaramond.txt) 和 [IBM Plex Mono](skills/vocal-scope/assets/OFL-IBMPlexMono.txt) 各自保留 SIL OFL 许可。请使用有权处理的素材。
