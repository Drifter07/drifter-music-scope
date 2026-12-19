# 成片制作 · Making a film

## 从原片到成片

先用听觉确认乐句、原词和音域，查看原片前后、帧率、音画起点、机位、切镜和可用人声。保留前后变化。以音乐事件决定时长，短片通常只讲一个核心对照。录音可单独做测量和教学。带画面的成片需要真实视频。已有用户工程时优先复用经核准的原始分析与分镜，通用脚本用于新片和独立复核。

制作时复制[示例标注](../assets/phrase.json)到项目，换掉片名、剪辑时间、歌词、音符、张力和镜头。随附脚本生成 7 秒的合成示例，曲线来自合成信号，张力为演示标注。使用真实演唱前请全部换成自己的标注。两份语言共用同一时间表。英语讲解配原声拼音，旋律与延音仍跟随原词。英语原唱可保留英文歌词。无法分开的短字合并标，跨多个音的一个字只设一个持续区间。

## From source to edit

Listen before selecting pitch bounds. Check the exact take, words, adjacent phrases, source timestamps, camera cuts and voice isolation. A short film benefits from one question with supporting moments. Audio-only sources support measurement and coaching. The film script needs a local video with audio. Reuse the approved project for exact reissues. The portable renderer is for new takes and independent checks.

Copy the [example sheet](../assets/phrase.json) into the working project and replace all clip-specific choices. The demo script generates a seven-second synthetic pattern. The cues and relative tension values serve only as examples. Use the same time intervals for both languages. Write English coaching copy independently. For Mandarin vocals, pinyin keeps the sung sound aligned. Keep original words for English vocals. Group inseparable syllables and keep one label across a melisma.

## 金色细线版 · Gold layout

上方优先留出演唱动作。右侧音名、MIDI 编号、基频和谐波负责读数，口型或话筒特写只指出一件事。下方金色音块代表估计主音，冰蓝线跟踪实唱。唱词、张力曲线上沿、录音电平和声谱沿同一竖线读。菱形只标选定的听感峰值。金色内线是填充。背景保持暗色，缩小后也要能读出正在唱的字。方形与横版分别取景。镜头中口型或手势移动时，逐段调焦点，必要时在项目内添加跟踪或原片定帧，避免用错误局部图填空。

Keep the performance visible above the tracks. Separate the note name and MIDI key from instantaneous F0 and harmonic levels. The inset carries one coaching idea. Gold blocks indicate note centers and ice blue traces observed pitch. Read syllables, the upper edge of the tension curve, mix level and spectrum at one vertical cursor. The inner gold lines are fill. Use a diamond only for a defensible listening peak. Reframe square and landscape separately. Check moving subjects, adapt the crop or incorporate a verified still in the project when a fixed detail drifts.

## 本地脚本 · Local scripts

Start in a fresh working directory. Set `S` to the absolute skill path. For real work replace the demo generation step by setting `SRC` to your own video. Set `VOCAL_SCOPE_PYTHON` if needed. Use Python 3.10+, FFmpeg and ffprobe with NumPy and SciPy. Rendering and MIDI also use Pillow and OpenCV. Activate a virtual environment and run `python3 -m pip install -r "$S/requirements.txt"` first. Use VOCAL_SCOPE_PYTHON to override the interpreter. Otherwise the launcher respects an active virtual environment, then ~/.local/share/vocal-scope/venv if present, then python3. It installs nothing. FFmpeg needs libx264 and AAC, plus showwaves for the demo. Set `VOCAL_SCOPE_FONT` to a suitable local TTF/OTF if glyphs are missing. Check Chinese, punctuation, digits and sharps in each preview. Direct Python invocation of the matching .py file also works.

请在新的工作目录中运行。S 指向技能的绝对路径。在虚拟环境中安装 requirements.txt 所列的依赖，再检查 FFmpeg 和 ffprobe 是否可用。Linux 中文输出建议安装 Noto Sans CJK。真实录音用自己的 SRC 替换合成示例。每次选择新目录或新文件名。脚本不会覆盖母版。下面的数值仅对应示例，其他原片需重新听辨和标注。

```sh
SRC=demo.mp4
sh "$S/scripts/run.sh" demo "$SRC"
cp "$S/assets/phrase.json" take.json
sh "$S/scripts/run.sh" measure "$SRC" --start 0 --end 7 --low 180 --high 400 --out analysis
sh "$S/scripts/run.sh" review analysis/frames.csv take.json --out reviewed
sh "$S/scripts/run.sh" compare reviewed/track.csv 1.85 5.05 0.5 --source "$SRC"
sh "$S/scripts/run.sh" render "$SRC" reviewed/track.csv take.json check.png --lang en --shape wide --preview 5.96
sh "$S/scripts/run.sh" render "$SRC" reviewed/track.csv take.json zh.mp4 --lang zh --shape wide
sh "$S/scripts/run.sh" render "$SRC" reviewed/track.csv take.json en.mp4 --lang en --shape wide
sh "$S/scripts/run.sh" midi "$SRC" reviewed/track.csv take.json lead.mid
sh "$S/scripts/run.sh" verify "$SRC" zh.mp4 en.mp4 --start 0 --duration 7 --size 1920x1080 > check.json
sh "$S/scripts/run.sh" proof "$SRC" reviewed/track.csv take.json zh.mp4 --lang zh --shape wide > proof-zh.json
sh "$S/scripts/run.sh" proof "$SRC" reviewed/track.csv take.json en.mp4 --lang en --shape wide > proof-en.json
```

Use a fresh path and `--shape square` for 1920×1920. The 25 fps renderer accepts 0.4–600 seconds in whole frames, with the first video and first audio stream. Confirm square pixels and SDR. Prepare a separately verified working copy for unusual timestamps, rotated sources, multiple competing tracks, HDR or unsupported formats. Use the [continuous workflow](long-form.md) for full songs. With no audio adjustments, AAC is copied. Other codecs and processed audio are encoded as AAC. Verify the result before making claims about sync.

方形用 square，横版用 wide。通用模板输出 25 fps，单段 0.4–600 秒，时长取整帧。检查方形像素、标准动态范围和音轨选择。异常时间戳、旋转画面、多声轨等先制作并核对工作副本。未调音时 AAC 原轨直拷，其他编码或调音时转 AAC。整首按[连续制片](long-form.md)在同一时间轴上制作。

## 从混音核对主唱 · Reviewing the lead

先读[选段与复听方法](highlights.md)。measure 输出候选读数。review 按复核过的音块、气口和排除区间筛选，生成 reviewed/track.csv 和 reviewed/review.json。逐区间看覆盖率与拒绝原因，返回原声查可疑断点。频带和容差只能筛除不合理候选，不能认出主唱。表格沿用原片秒 source_s，片内 relative_s 从零起算。后续视频、对照、MIDI 和封面统一使用审过的表。

If an independently prepared stem begins at source second 135 and the cut covers seconds 140–160, set start to 140 and duration to 20 in the cue sheet. Measure the stem on its own clock. A full-length, aligned stem normally uses origin 0. Check drift first. The following example assumes matching bounds verified by ear.

```sh
sh "$S/scripts/run.sh" measure "$SRC" --start 140 --end 160 --low 120 --high 600 --out mix
sh "$S/scripts/run.sh" measure vocals.wav --start 5 --end 25 --low 120 --high 600 --out stem
sh "$S/scripts/run.sh" review mix/frames.csv edit.json --stem stem/frames.csv --stem-origin 135 --out lead
```

分轨零点对原片 135 秒，片内起点对原片 140 秒，分轨从第 5 秒开始量。只有反复确认混音更清楚的片内区间才写 mix_windows。其余分轨空洞保留。默认容差 3.15 个半音，可通过 --tolerance 调整。默认不设电平门限。仅在确认底噪后使用 --floor-db，特别检查弱起和长音末端。

Use reviewed notes and listen through every flagged interval. With a stem, mix_windows selects explicit exceptions in edit seconds. The stem is supplied by the user or prepared separately. This command does no source separation. A tolerance in semitones and an optional level floor can reject candidates. Neither establishes speaker identity.

compare 的三个数是片内两个起点和相同的窗长，单位秒。比较同音同元音时避开字头和换音，先看有效帧数、音高中位数和分布。各谐波在窗内累加功率，再除以本窗 H1–H8 功率和。--source 按同一候选频率复测原混音。时间对齐 5 毫秒网格。合成示例中 1.85 和 5.05 秒开始的两个半秒窗都在起伏前，可把后窗移到 5.85 秒复查波动。

Pass two edit-relative starts and an equal duration to compare. Check coverage, median pitch and spread before interpreting timbre. The optional source checks the mix at the same candidate frequencies. A difference in harmonic balance is a cue for listening, especially when the accompaniment, vowel or microphone distance changes.

## 标注字段 · Cue sheet

| Field | 中文 | English |
| --- | --- | --- |
| start, duration | 原片起点秒数与片长。其他时间全部从片头零秒算。 | Source offset and duration in seconds. All other cue times are clip-relative. |
| id, title, artist, lane | 短编号。标题、歌手、唱词轨各有 zh 和 en。 | Short ID and localized title, artist and lyric-lane name. |
| lyrics | 每行填起、止、中文显示、英文显示。 | Each row holds onset, end, Chinese and English display text. |
| notes | 复核过的起点、终点、MIDI 整数。滑音和尾颤不反复触发音符。 | Reviewed onset, end and integer MIDI key. Keep one center through bends or vibrato. |
| breaths, mute_pitch, overlap | 只标有证据的吸气。混音抢占基频时另填隐藏区间。声部混叠填 overlap，渲染和 MIDI 也会切断该段音符。三者均用起止秒数。 | Pairs of times for audible inhalations or excluded pitch spans. Use overlap for competing voices. All three exclude F0. Overlap also breaks note blocks and MIDI. |
| mix_windows | 仅在提供人声分轨时用，指定改取混音的片内区间。 | Explicit intervals to take from the mix when reviewing a stem. |
| tension, peak, points | 无法判断时填空数组 tension 并省略 peak 和 points。听感锚点从 0 秒覆盖到片尾。数值 0–1 表示片内相对高度。峰值可省略。若标峰值，最高点唯一且为 1，时间对齐帧，落在唱字内。其余提示为时间、中、英。 | For no judgment set tension to [] and omit peak and points. Hand-place relative heights from 0 to 1 over the entire clip. Omit peak if unjustified. A marked peak is the sole 1, on a frame inside a sung word. Points contain time and two labels. |
| cards | 第一张从零开始。可填 until 使文字提前退场。有 tones 时每种语言填标题和两行短句。省略 tones 则用五项卡片，末两项填声区、共鸣听感。 | Begin at zero. With tones use a heading and two short lines. Without tones append register and resonance to each card. |
| focus, detail | 每张卡可给画面中心 x、y。局部特写另加占原宽比例。坐标归一化，左上为零。遮挡时移除特写。 | Optional normalized center [x,y] and inset [x,y,width fraction] per card. Upper left is zero. Omit detail if obscured. |
| tones | 片内独立声区、共鸣时间表。空数组表示不作判断。 | Independent register and resonance intervals. Use [] when unknown. |
| cards[].lead | 当前主唱的分语言署名。 | Localized lead identification at a change of singer. |
| cards[].compare, legend | 两段片内区间按相同时间与音高比例显示。可用双语短标签。 | Two passages on shared axes. Optional localized pair of labels. |
| cards[].hold | 指定单个唱字内的起止，显示已过时长。 | Elapsed time within one lyric interval. Use only one of detail, compare or hold per card. |
| camera | 从零秒开始填时间、中心 x、y、画宽占比。切镜行末加 "cut"。 | Starting at zero, interpolate normalized center and width. A cut holds the previous crop until the new shot. Overrides card focus. |
| freezes | 起、止、片内取帧秒数。取帧不晚于起点。 | Labeled still from an earlier or current frame. Analysis and audio keep running. |
| audio | 选填增益 dB、首尾淡化秒数。 | Optional gain in dB and fade lengths in seconds. |

以下片段用于理解字段，按实况选用。合成演示保留空的声区与共鸣。The following snippets illustrate independent settings. Replace all listening judgments and times for each performance.

```json
{
  "camera": [[0, 0.5, 0.45, 0.9], [1.6, 0.6, 0.5, 0.74], [2, 0.5, 0.45, 0.9, "cut"]],
  "freezes": [[2.4, 2.8, 2.32]],
  "audio": {"gain_db": -1.5, "fade_in": 0.04, "fade_out": 0.25},
  "tones": [{"at": 5, "until": 6.6, "zh": ["轻混感", "逐渐明亮"], "en": ["Light mix", "Brightening"]}]
}
```

For the timer on the example sheet remove compare and legend from the second card and set "hold" to [5, 6.6]. To identify a singer use a localized lead such as {"zh":"主唱","en":"Lead"} on the relevant card. Follow the onset, sustained vowel and release independently of the writing. Leave unsupported labels as an em dash. Perceived weight and brightness can change on the same note. Confirm vowel, harmony, mic distance and processing before attributing a change to the singer.

同一张卡的 detail、compare、hold 三选一。声区听轻重、换音衔接和漏气感。共鸣听同一元音的明暗、集中度与空间感。两栏分开判断，哪一项不清楚就填“—”。鼻韵尾、麦距、伴奏和分轨处理都可能改变听感。不要用歌手姓名或旋律走向代替这两栏。

## 判断与验收 · Review

- 测量用 64 毫秒窗、5 毫秒步长。CSV 的 source_s 是原片秒数。F0 是候选值，检查串音、八度和空白。用听过的较窄频带复查疑点。不要用新频带强行命中预期音。分母是 H1–H8 匹配峰的功率和。CSV 为逐帧原值，成片先平滑功率再相除。模板用 160 毫秒窗计算混音电平，68 毫秒窗画声谱。蓝线、音块、歌词、金色张力、电平、声谱须共用游标。MIDI 以 120 BPM 计时，弯音范围 ±4 半音，力度固定为 80。
- Measure in 64 ms windows at 5 ms intervals. CSV source_s stays in source seconds. Inspect F0 candidates for bleed, octave jumps and missing values. Revisit ambiguous regions with a range grounded in the recording. H3 uses matched H1–H8 peak powers as its denominator. CSV values are unsmoothed. The film smooths power before dividing. Mix level uses a 160 ms window and spectrum uses 68 ms. Follow one cursor across pitch, notes, words, perceived tension, level and spectrum. MIDI uses a 120 BPM clock, ±4 semitone bends and fixed velocity 80.
- 检查导出的首尾、音符交界、吸气、换镜和张力峰。按手机尺寸查看双语文案，确认特写、升号和文字没有裁切。检查声音、时间戳、帧数、尺寸和语言对应关系。批量核对需要分别判断卡片内容和画面，脚本不能代替回听。
- Inspect decoded first and last frames, crossings, breaths, cuts and peaks at phone size. Confirm glyphs, crops, card dwell and language parity. The verifier samples stereo alignment and checks timing, duplicates and geometry. Review silent or ambiguous windows separately. It cannot validate a performance judgment. Package only requested variants, a useful listening cue, verification results and limitations. Keep personal source media local.

### 返修核验 · Picture-only revisions

旧片只需局部打码时，直接使用已经剪好的母版。保留原布局，逐镜记录需要遮挡的区域。不要用通用 render 重做旧片。只对获准处理的本地素材操作。先确认片长、画幅、角标出现与消失的帧。以下 masks.json 演示 7 秒 25 fps 横版母版上两个位置。每行依次为片内起秒、止秒、左上角 x、y、宽、高。按起点排序，时间含起不含止，取整帧，像素用偶数。使用起点为零、无旋转的 25 fps SDR MP4，输出目录需支持硬链接。随镜头变化分段设置，四角、字幕与场景内标识另行复查。坐标仅作示范。

For a picture-only revision of a 25 fps master, use the actual cut and provide explicit rectangles in masks.json. Each row contains start and exclusive end in edit seconds followed by even pixel x, y, width and height. Sort by start time. Use a zero-based, unrotated 25 fps SDR MP4 and an output directory supporting hard links. Keep the existing layout. Split moving marks into shot-specific intervals. Inspect the result, including transitions. The example coordinates are illustrative.

```json
{"size":[1920,1080],"masks":[[0,7,24,16,128,56],[3.4,6.8,1700,980,180,64]]}
```

```sh
sh "$S/scripts/run.sh" mask approved.mp4 masks.json revised.mp4
sh "$S/scripts/run.sh" verify approved.mp4 revised.mp4 --start 0 --duration 7 --size 1920x1080 --audio-copy approved.mp4 > revision.json
```

时长换成已剪母版片长。mask 按指定时段局部打码并直拷音频。原声必须保留时如遇不兼容的容器，改用兼容封装并核验，不自动转码。--audio-copy 比较第一音轨的编码参数、数据包哈希和时间戳。调过音的版本改用已知处理后的参考音轨核验，不启用此项。proof 对照同一套字体、工作视频、标注和测量表逐帧重绘，与解码成片分区比较。报告列出舞台、分析区和谱面的首个异常时间。只改画面局部的旧片需另核对修改区与区外画面。

Use the approved cut as the packet reference, with the actual running time. For an intentional mix change verify against an aligned processed reference and omit --audio-copy. Run proof in the rendering environment on films made with this renderer. It checks decoded frames against the expected picture at quarter resolution using luma error and correlation. Recheck low-contrast shots and small text by eye. These tests cannot detect a mistaken cue shared by both renders or certify a logo is absent.
