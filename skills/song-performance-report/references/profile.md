# 从一段值得重听的演唱开始

首屏让读者知道这是谁、哪次演出、为什么值得听第二遍。长图里给出全程的声音变化、具体证据和一次容易尝试的练习。交互页可以把字和乐句连起来听。录音与任何能播放它的文件留在私人工作区。

## 第一次使用

从仓库根目录运行，使用本分支的源码。需要 Python 3.10+、requirements.txt 中的依赖、带 AAC 和 H.264 的 FFmpeg、ffprobe 以及可显示中文的本地字体。静态导出另需 Python Playwright、Chromium 和 PyMuPDF。已有 Chromium 时可跳过浏览器安装，在导出命令中指定 `--chromium` 和可执行文件路径。

```sh
S="$PWD/skills/song-performance-report"
PY="${VOCAL_SCOPE_PYTHON:-python3}"
D="$(mktemp -d)"
"$PY" -m pip install -r "$S/requirements.txt" playwright pymupdf
"$PY" -m playwright install chromium
"$PY" "$S/scripts/profile_demo.py" "$D/example"
"$PY" "$S/scripts/export_profile.py" "$D/example/profile.html" "$D/check"
```

打开 example/profile.html 看示范，对照 example/profile.json 了解字段。检查 check 中的长图。两段合成音都在长音开头 1.70 秒后进入下一音，第二次多唱 0.45 秒，间隔从 0.60 降到 0.15 秒。这个测试校验时间和渲染。实际报告里的听感、数字和标签都要重新取得。

## 第一轮 · 每个版本独立核对原片

把 SRC 设为本次录音的绝对路径。以下假设是供欣赏的混音，自己的清唱可用 `--role self --kind solo`。每次录音用新的工作目录。确定是完整演唱还是节选，记录剔除了什么。回听原片，先记一句直觉和一处可能与它相反的处理。

```sh
W="$D/work"
"$PY" "$S/scripts/report.py" scan "$SRC" "$W" --role reference --kind mix
cp "$W/profile.draft.json" "$D/profile.json"
```

扫描得到的候选音高不能直接当主唱。已有可信扫描时可复用同一份 work。旧数据没有 profile.draft.json 时，新建空白编辑稿，source_id 取 analysis.json 的 id，时长取 duration。所有区间均为该文件的秒数，含起点不含终点。只有连贯且已经复核的剪辑可以直接转换时间。截取起点只加一次。

需要视频时，按[制片说明](../../vocal-scope/references/studio.md)用同一输入制作，分别保存原件、测量目录、cue.json、回听记录和成片。复核伴奏、和声、八度、混响和切镜。把可用区间、排除依据和文件校验值写入 approval.json。具体格式见[核对区间与转交](study.md)。交接脚本在 work 中产生 reviewed.csv 和 reviewed.json。

```sh
"$PY" "$S/scripts/bridge.py" "$D/film" "$D/cue.json" "$W" "$D/approval.json"
```

若原有同版标注可用，先确认录音与标注的原点、结束、重要字头相符，注明“沿用标注”以及未核实部分。没有可核准的独唱旋律就去掉相关字段，保留声音与有依据的时长比较。不要仅凭声画同现推断某个姿势导致了音色变化。

## 第二轮 · 针对这个人写

重新听一遍。先写简短的判断和原句回听位置，再决定哪张图有必要。不要沿用另一首歌的讲法。结构示例见[合成音源码](../scripts/profile_demo.py)。第一轮的视频用什么版式与本轮无关。

| 编辑字段 | 读者得到什么 |
| --- | --- |
| artist、title、version、edition | 歌者、曲名、演出或节选、编号。均为文字。视频可选 cover，time 为选帧秒，x 为 0 到 1 的水平位置。 |
| judgment、why、highlight | 先给一句感受和一个可以听见的依据。highlight 为原句起止秒。需要顺次对照时，把前一句写进 lead_in。 |
| chapters | 按音乐划分全程，依次写 name、range、hear。包括前奏、间奏和结尾。名称简短，指明本段听哪里。 |
| traits | 一到四项。每项写 aspect、title、body、range。可加 also 让读者再听另一处。 |
| discoveries | 可选的听辨问题。前两项上图，更多问题放在展开区。用法见下。 |
| highlights | 可选的按字回听。每项有 title、hear、range 原句和 focus 整字。列出完整落在字内的音符及其中最长一个，跨边界的音需要先另行核对。 |
| experiment、try、listen_for | 一个能做到的实验、具体做法、最后听什么。可选 practice 原句。只做赏析时可以让读者换一种顺序再听。 |
| scope | 来源、版本差异及局限。标明混音、工作副本、原标注或直接复听，不能把一种听法写成歌手本人意图。 |

每组 discoveries 用 question、hint、answer、limit 和 view。examples 给两个可比样本，每个有短 label、range 原句与其中的 focus 细节。回听原句先于解读曲线。四种图只选最有帮助的一种。

- `gap` 比较发声时间和到下一字之间的间隔。next 为实听核对过的下一字开口秒，必须落在原句中。空隙里可能有伴奏，不能直接称作吸气。
- `duration` 只比标注时长。若边界不足以区分这点差异，改成听辨提示。
- `pitch` 用同一时间与纵向比例比较音高起伏。各自按平均值居中，不比较绝对高度。每段至少 0.10 秒的可用数据，覆盖率至少 75%。缺口不连接。
- `level` 比较录音相对自身平均电平的变化。整条录音里可能含乐队、环境声、麦距变化和后期处理，不用于判断歌手本人用力程度。

### 可选的音高资料

- track 需要 source_id、file、sha256、step_ms 和 basis。前一轮核准后，取 reviewed.json 中的 source_id、sha256、step_ms，file 写 reviewed.csv，basis 写核对方式和局限。独立报告可用 work 中已复核的两列 CSV，列名严格为 source_s,f0_hz。按原时间递增，步长 5 或 10 毫秒。只留确定的值。空白不参与统计。分析方法见[扫描说明](run.md)。
- notes 是按时间排序且不重叠的 [起点,终点,MIDI整数] 数组。添加 note_info 说明边界和出处。可选 labels.high、labels.long、labels.common 给读者认得的字词，marks 以 title 和 range 在图上标出有音符依据的关键字。长期特质与歌手极限不能从单次表演推断。
- high_midi 可选。先按音乐需要定义本次高音的下限，再用最近半音归类。分母是所有可辨认的高音点，分子是其中落在最集中乐段的点。不能用这个比例代表整段歌曲里唱高音的时间占比。只标了一处高音或其他段缺失严重时不要比较分布。
- 整字时长依赖字头和字尾，最长单音依据持续的音符标注，最常唱的音依据逐点归类后的累计时间，三者不混用。读者可以下载页面实际使用的数据。来源信息避免写入本机路径或私人审稿记录。

## 导出与验收

```sh
"$PY" "$S/scripts/report.py" build "$W" "$D/profile.json" "$D/profile.html" --layout profile
"$PY" "$S/scripts/export_profile.py" "$D/profile.html" "$D/print"
```

仅对自己刚构建的本地网页运行导出。报告和输出目录不会覆盖已有结果。检查 profile.html、print/profile.png 和 print/profile.pdf。

1. 把数字遮住，能否说清哪个字发生了什么、为什么值得再听？把歌手姓名替换掉，若多数评语仍然适用，重写。
2. 同一段分别按顺序和反序播放。核对头尾、停顿、慢放、按字与按音回听。没有可用证据时去掉对应比较，说明仍能听什么。
3. 在手机和电脑上检查标题、角标、琴键、时间轴、长字词换行、末段练习和底部播放器。看完整张长图，不允许文字被截断，PDF 应为一页。
4. 在仓库根目录运行 `python3 -m unittest discover -s tests -v`。完整套件还需要视频工具的依赖。用新素材复测一次再判断能否推广，合成音通过只说明实现符合测试。
