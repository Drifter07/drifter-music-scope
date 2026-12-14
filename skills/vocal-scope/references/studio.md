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

Start in a fresh working directory. Set `S` to the absolute skill path. For real work replace the demo generation step by setting `SRC` to your own video. Set `VOCAL_SCOPE_PYTHON` if needed. Use Python 3.10+, FFmpeg and ffprobe with NumPy and SciPy. Rendering and MIDI also use Pillow and OpenCV. Activate a virtual environment and run `python3 -m pip install -r "$S/requirements.txt"` first. The launcher uses the active python3 unless overridden, and installs nothing. FFmpeg needs libx264 and AAC, plus showwaves for the demo. Set `VOCAL_SCOPE_FONT` to a suitable local TTF/OTF if glyphs are missing. Check Chinese, punctuation, digits and sharps in each preview. Direct Python invocation of the matching .py file also works.

请在新的工作目录中运行。S 指向技能的绝对路径。在虚拟环境中安装 requirements.txt 所列的依赖，再检查 FFmpeg 和 ffprobe 是否可用。Linux 中文输出建议安装 Noto Sans CJK。真实录音用自己的 SRC 替换合成示例。每次选择新目录或新文件名。脚本不会覆盖母版。下面的数值仅对应示例，其他原片需重新听辨和标注。

```sh
SRC=demo.mp4
sh "$S/scripts/run.sh" demo "$SRC"
cp "$S/assets/phrase.json" take.json
sh "$S/scripts/run.sh" measure "$SRC" --start 0 --end 7 --low 180 --high 400 --out analysis
sh "$S/scripts/run.sh" render "$SRC" analysis/frames.csv take.json check.png --lang en --shape square --preview 5.96
sh "$S/scripts/run.sh" render "$SRC" analysis/frames.csv take.json zh.mp4 --lang zh --shape wide
sh "$S/scripts/run.sh" render "$SRC" analysis/frames.csv take.json en.mp4 --lang en --shape wide
sh "$S/scripts/run.sh" midi "$SRC" analysis/frames.csv take.json lead.mid
sh "$S/scripts/run.sh" verify "$SRC" zh.mp4 en.mp4 --start 0 --duration 7 --size 1920x1080 > check.json
```

Use a fresh path and `--shape square` for 1920×1920. The 25 fps renderer accepts 0.4–600 seconds in whole frames, with the first video and first audio stream. Confirm square pixels and SDR. Prepare a separately verified working copy for unusual timestamps, rotated sources, multiple competing tracks, HDR or unsupported formats. Use the [continuous workflow](long-form.md) for full songs. The encoding path copies AAC packets and encodes other audio as AAC. Verify the result before making claims about sync.

方形用 square，横版用 wide。通用模板输出 25 fps，单段 0.4–600 秒，时长取整帧。检查方形像素、标准动态范围和音轨选择。异常时间戳、旋转画面、多声轨等先制作并核对工作副本。AAC 原轨直拷，其他编码转 AAC。整首按[连续制片](long-form.md)在同一时间轴上制作。

## 标注字段 · Cue sheet

| Field | 中文 | English |
| --- | --- | --- |
| start, duration | 原片起点秒数与片长。其他时间全部从片头零秒算。 | Source offset and duration in seconds. All other cue times are clip-relative. |
| id, title, artist, lane | 短编号。标题、歌手、唱词轨各有 zh 和 en。 | Short ID and localized title, artist and lyric-lane name. |
| lyrics | 每行填起、止、中文显示、英文显示。 | Each row holds onset, end, Chinese and English display text. |
| notes | 复核过的起点、终点、MIDI 整数。滑音和尾颤不反复触发音符。 | Reviewed onset, end and integer MIDI key. Keep one center through bends or vibrato. |
| breaths, mute_pitch | 只标有证据的吸气。混音抢占基频时另填隐藏区间。两者均用起止秒数。 | Pairs of times for audible inhalations or excluded pitch spans. Both suppress pitch. |
| tension, peak, points | 听感锚点从 0 秒覆盖到片尾。数值 0–1 表示片内相对高度。峰值可省略。若标峰值，最高点唯一且为 1，时间对齐帧，落在唱字内。其余提示为时间、中、英。 | Hand-place relative heights from 0 to 1 over the entire clip. Omit peak if unjustified. A marked peak is the sole 1, on a frame inside a sung word. Points contain time and two labels. |
| cards | 第一张从零开始。可填 until 使文字提前退场。每张的 zh 和 en 依次填标题、两行短句、声区听感、共鸣色彩。存疑填破折号。 | Begin at zero. Each language has a heading, two short lines, perceived register and tone quality. Use an em dash for unknowns. |
| focus, detail | 每张卡可给画面中心 x、y。局部特写另加占原宽比例。坐标归一化，左上为零。遮挡时移除特写。 | Optional normalized center [x,y] and inset [x,y,width fraction] per card. Upper left is zero. Omit detail if obscured. |

## 判断与验收 · Review

- 测量用 64 毫秒窗、5 毫秒步长。CSV 的 source_s 是原片秒数。F0 是候选值，检查串音、八度和空白。用听过的较窄频带复查疑点。不要用新频带强行命中预期音。分母是 H1–H8 匹配峰的功率和。CSV 为逐帧原值，成片先平滑功率再相除。模板用 160 毫秒窗计算混音电平，68 毫秒窗画声谱。蓝线、音块、歌词、金色张力、电平、声谱须共用游标。MIDI 以 120 BPM 计时，弯音范围 ±4 半音，力度固定为 80。
- Measure in 64 ms windows at 5 ms intervals. CSV source_s stays in source seconds. Inspect F0 candidates for bleed, octave jumps and missing values. Revisit ambiguous regions with a range grounded in the recording. H3 uses matched H1–H8 peak powers as its denominator. CSV values are unsmoothed. The film smooths power before dividing. Mix level uses a 160 ms window and spectrum uses 68 ms. Follow one cursor across pitch, notes, words, perceived tension, level and spectrum. MIDI uses a 120 BPM clock, ±4 semitone bends and fixed velocity 80.
- 检查导出的首尾、音符交界、吸气、换镜和张力峰。按手机尺寸查看双语文案，确认特写、升号和文字没有裁切。检查声音、时间戳、帧数、尺寸和语言对应关系。批量核对需要分别判断卡片内容和画面，脚本不能代替回听。
- Inspect decoded first and last frames, crossings, breaths, cuts and peaks at phone size. Confirm glyphs, crops, card dwell and language parity. The verifier samples stereo alignment and checks timing, duplicates and geometry. Review silent or ambiguous windows separately. It cannot validate a performance judgment. Package only requested variants, a useful listening cue, verification results and limitations. Keep personal source media local.
