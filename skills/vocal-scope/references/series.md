# DRIFTER · VOCAL SCOPE　小红书系列

## 封面只放一个音乐发现

每首歌交付一组独立封面、可复制的标题与正文、标签、建议首评和图片描述。项目已有期号时沿用，同一首不同语言和画幅共用。新歌查系列目录取下一个空号。已有母版保留，成片里的真实演唱和口型小窗不受封面风格影响。

- **固定视觉。** 暗色底、大面积留白、米白歌名、低调金色歌手名、六环标识、DRIFTER 和小号期号。主图只画一段有解释力的真实音高。封面默认不放歌手人头、照片、人物插画或舞台拼贴，不用图像模型虚构数据。避免海报式大字问句、热搜式感叹号、装饰仪表和密集参数。
- **一曲一图。** 同字、同音或相近句尾的对照用两段同尺度轨迹，断点明确。一个字的滑音、跨音或尾颤画连续曲线。金色上沿是实唱基频估计，下面的细线只是填充。没有可信数据时，从原片测量、核查，必要时改用能验证的其他片段。只有校对过的音符时可单独排简约的音名或时值图，并交代依据。不要拿上一首曲线顶替。
- **缩小后检查。** 按手机双列预览所需尺寸。先认得出歌名和曲线轮廓，再能看清对照、时间和音名。升号、短句、期号、唱词和艺人署名要与片内一致。避免缩放或滤波把颤音夸张成换音。封面只挑一个听点，其他证据留给视频。

## 配文要像有人在旁边一起听

先写一句朋友之间会说的话，再决定哪里需要术语。开头能让人想按播放，末尾可以留一点争议、一个听觉实验或一句没说尽的感受。每期只挑一种主要写法，连续两期换节奏。

- **反差。** 一样高的音为什么听起来有高低？一句“这题最轻松的是弹钢琴的人，手指都不用挪”把 A4 讲清楚了。封面已经给出答案时，顺势承认剧透，让观众闭眼再比。
- **停顿和包袱。** 一字多音可模拟听众一路等着收尾的心理，换一次音换一行。技术信息自然出现在笑点里。笑点来自音乐处理，避免拿艺人外貌、能力或听众耳朵取笑。
- **情绪和分歧。** 选具体时刻，让读者有理由不同意。比如“如果一上来就唱得这么亮，后面那句还会这么有劲吗？”首评换个玩法。画面能看清口型时，可以请人静音，只看嘴猜换音点，再开声音验证。避免每篇都用“你觉得呢”收尾。
- **删稿。** 去掉解释腔、万能夸赞、虚构体验、硬凑的热梗和引战。念出声，像老师布置作业就再删一轮。换首歌仍能原封不动套用的句子不留。每个数字有来源，听感不替歌手读心。英文按本地口语重写，保留唱字拼音和复听位置。
- **发布信息。** 标题一句有悬念或态度的话，正文给出能回听的细节。标签围绕歌手、作品、技术、学习场景和 #DrifterVocalScope 选取。首评给一个新角度，和正文分开。每期写明实际可见的图片描述。授权与署名有待确认之处如实提示。只准备本地文件，不代发。

## 实作与复核

用本期成片的实测 CSV 和已核准的音符，复制 [issue.json](../assets/issue.json) 到工作目录再改。示例与 [phrase.json](../assets/phrase.json) 共用 7 秒合成音，默认从 reviewed/track.csv 读取测量结果。它只用于试跑，交付整片时全部换成本次时间。原 1.1 的插画配置应从当前版示例迁移，去掉 art、artType 和 headline，增加 trace、slices、notes 和每种语言的 focus。保留原稿做归档。

- 三位 episode、片长 duration 均以交付母版为准。cues 使用成片内的秒数，精确到十分之一秒。mode 为 compare 时填写两个重听时间和两个各自对应的 slices 区间，横纵轴共用单位。follow 用一个区间和两个时间，single 用一个区间和一个时间。前后区间不能重叠。图上第二个听点的菱形只定位该时间，不代表情感测量。
- trace 为相对于配置文件的 CSV。优先用片内校订的曲线，或使用 [测量脚本](studio.md) 得到的 frames.csv。时间列 relative_s 或 edit_s 必须从这次剪辑的零点计算，基频列 f0_hz 或 contour_hz 每 5 毫秒一行，不可信的值留空。同步应用制片时剔除的误判和气口。若从长片裁短，先换算所有坐标。notes 每行是起、止、MIDI 整数，只放图中相关的已核准主音。存疑时传空数组。检查图上的跨音与源视频一致。
- zh、en 至少一份。每份填 artist、song、短观察 focus、单个技术关键词 category、title、paragraphs、tags、comment、alt。正文中的 {{1}} 和 {{2}} 自动取 cues，单位写在正文里。段内可换行，标签不带井号。指定 movie 时仅复制本地已核验 MP4，ffprobe 会再查片长。不同语言用对应语言的文件。
- 在项目目录运行。S 指向技能根目录。排版需要 macOS、Swift 和 AppKit。自备测量 CSV，脚本不联网。只写配文的请求直接交文案。无排版环境时用等效的原生矢量版式重画真实轨迹。

```sh
cp "$S/assets/issue.json" issue.json
sh "$S/scripts/run.sh" series issue.json release --shape wide
```

输出在 release/期号/ZH 或 EN。示例只出横版 16:9。square 只出方形，portrait 只出竖版 3:4。省略 --shape 或填 all 沿用三种尺寸。post.txt 第一行是标题，正文和标签可单独复制。extras.txt 含首评与图片描述。已有期号换新版本目录。发布前核对文图、语言、账号、授权和平台实际裁切。自动验收不能代替试听。

## English · Series direction

The default cover is a music graphic. Keep the DRIFTER mark, song title, artist, dark field and generous space. Let the recorded phrase supply its own shape. Leave portraits, hero photos, illustrations and generated graphs off the cover. Keep original performance footage intact inside the film.

Use either two excerpts on one scale or a single unfolding phrase. Draw only reviewed data, leave gaps and distinguish the upper contour from decorative fill. Choose one quiet observation and one technique label. Test at thumbnail size. If the pitch cannot be trusted, select a better interval or use verified note durations in a clearly identified alternative layout.

Start a post with something a friend might say halfway through the song. Try a playful contradiction, a line break timed to the next note, or an opinion a listener could reasonably challenge. If the plot reveals the answer, play with that. Ground humor in the music. Leave room for an actual response. Cut lecture language, invented reactions, recycled hooks and engagement bait. Adapt each language independently. Give the first comment a new angle.

The example manifest expects reviewed/track.csv from the [synthetic demo](studio.md). Copy it to the working folder and adapt the copy for your edit. Use a 5 ms CSV with clip-relative seconds and reviewed F0 in Hz. Supply one slice for single or follow, two for compare. Keep MIDI centers in the same edit clock. Only include relevant notes. The example creates only the wide cover, post text and optional film copies. Choose square, portrait or all as needed. Omitting --shape preserves all three sizes. Review against the approved master. A local kit is distinct from a published post.
