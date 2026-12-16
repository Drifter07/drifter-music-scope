# 扫描原片和复现旧版报告

新报告用[演唱细读](interpretation.md)与扫描后生成的 interpretation.draft.json。海报可选 [profile](profile.md)。下面的 draft.json 用于复现旧版。所有版式共用相同的原片扫描。

本地脚本使用 Python 3.10+、NumPy、SciPy、ffmpeg 和 ffprobe。可用 VOCAL_SCOPE_PYTHON 选择解释器。S 指向技能目录，SRC 是用户的本地音频或视频。

```sh
sh "$S/scripts/run.sh" scan "$SRC" work --role self --kind solo --low 80 --high 860
cp work/draft.json work/review.json
# 结合原片审核和补全 review.json 后再生成
sh "$S/scripts/run.sh" build work work/review.json report.html
```

- role 取 self 或 reference，kind 取 solo、mix、stem 或 unknown。按实际输入选择。支持竖屏和横屏、音频和 AAC/MP4、FFmpeg 能读取的其他常见文件。只需声音时加 --audio-only。清唱里的房间声同样要留意。源视频多声轨、HDR、时间戳异常、非方形像素、不同步或分开录制的音视频先准备校对过的工作副本。摄像与单独录音并存时先核对开头、中间和末尾的共同事件，时差不一致时不可直接叠合。
- 预览转为本地 AAC 或 H.264 与 AAC，原件不动。图表、回听和时间戳均以本次输入零点为原点。scan 产出整条 trace.csv、每 20 秒一行 audit.json、analysis.json 和 draft.json。末排 audit 应到实际结尾。章节按乐句及重复组织，不能直接拿等长审计块当乐段。网页内嵌预览，私密性和原录音一致。输入越长，本地预览越大。
- trace 的候选频率来自 32 kHz 分析副本，64 ms 居中 Hann 窗，10 ms 步长，H1 至 H8 峰值族，拒绝明显竞争与极短孤点。仅作为定位建议。mix_dbfs 为该窗所有声道采样平方均值的 10 log10，满幅归一。H3 是候选第三谐波的峰功率占前八阶匹配峰功率之和。没有真实分轨、旋律和演唱参照就不要自动赋予主唱或音准含义。
- 可选用人工核准的旋律轨迹。将 source_s 与 f0_hz 两列写到 work 下的 CSV，source_s 是源秒，落在 5 ms 网格，缺失和不可靠处留空。10 ms 轨迹只在实际测量点展示，绘图转换时不能补空。已有视频数据的 relative_s 加上原片偏移，反复剪辑时要按每段单独映射。对每个选中的音复核多条同时移动的谐波、分轨、前后音或其他听觉依据，记录为何接受。长音不从短时极值判断走音，曲线显示 A4 = 440 Hz、等距半音。主音时长、整字时长、处于目标音高的时间必须各自定义。

本节的旧项目使用[画像版](portrait.md)。需要精简听辨页时，在 build 命令末尾增加 `--layout compact`。换序选择的说明适用于精简版，深度版固定展示原始 A、B 次序。

## 审核制品

填写 draft 副本，保留 source_id，使用当前素材。可参照[精简示例](../assets/example.json)的字段组合。示例无音频、无真实身份或有效素材哈希，不能原样作为正式报告。

- title、artist、scope 表明歌名、用户选择的称呼或“我的录音”、实际范围。poster 是可选的视频首帧位置，单位秒。headline 是最有用的发现，summary 是全段音乐判断。limits 简短写明材料局限和特殊指标定义。
- sections 按 start 到 end 连续覆盖 0 到 analysis.duration，name 简短，listen 是这一段的回听指引。非演唱片尾也单列。所有区间左闭右开，秒数不写入视频剪辑后的相对值。
- comparisons 可空。每项有 tab、question、prompt、detail、mode 和两个 items。mode 取 pitch、level 或 listen。pitch 需要顶层 contour 提供 work 内复核过的 CSV 文件名。level 只在电平对比能帮助理解时用。listen 纯听。item 的 label、start、end、focus 两个秒数和 insight 决定整句、焦点与发现。焦点不重叠，截取整句留出上下文。问题中性，先别剧透。可选 follow 提示选择后再听哪里。
- lenses 从五个原有 axis 中选有用的写，删除无证据的行。每项 start、end、listen、reason 对应原声、发现和音乐作用。expression、stage 可为空或使用同样字段，stage 只限视频。写明声音之外的另一种解释。不要把人像当心理检测。纯音频不填 stage。
- keep 具体到本次值得保留的处理，try_once 与 check 可都留空。有练习时注明单一变量、对照听法和目标。偏好不做自动留档。
- 无法可靠定位主唱时，先提供有用的原声观察，写清不能判的对象和原因。全静音或没有可支持的音乐判断时，直接说明可补什么材料，不交虚构报告。build 检查文件对应、各段覆盖、定位和音高图证据，但不会自动挑出有艺术价值的差异。每个发现都需回听和人工审稿。

## 把选择交还给歌者

- 可在顶层用 anchor 的两个秒数圈出值得保留的一句。用 practice 的两个秒数单独选择试唱短句，需同时给出 try_once、check。原句自然唱完后网页静默等长时间，本人可用自己的调哼唱。网页不录音、不监听，不能宣称知道试唱效果。需要复核时只用本人另外提供的录音。
- 默认偏好问题只适合可替代的处理。若两个片段是同一字的前后半段，或在比较一个动作，改写 comparisons 里的 ask，配套四条 answers。依次针对原始第一项、第二项、两处都有、不确定。换序后仍按实际原片响应。每个回答都指向可以核实的声音或动作。‘不确定’也是有效回答。
- self 报告将“这像平常的你吗”交给本人回答。先让对方用「记一下」留下自己认得的声音，再读分析者选出的地方。用户的标记与偏好只在当前页面有效。未经许可不提取或长期追踪。若用户愿意分享标记，下一次先验证他的选择。音乐上的意图、听众的反应和能否再次做出相同选择是三件事。
