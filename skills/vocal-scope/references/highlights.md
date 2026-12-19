# 高光选段、演唱分析与交付 · A performance in one passage

## 先决定听什么

1. 对照最近核准的母版和交付目录，记下画幅、期号、语言、声画处理和要保留的风格。每首单独记录文件、版本、原片起点与片长。固定机位、测量阈值、峰值秒数和上一期文案都要重新判断。
2. 原速听完整首，再找两个以上可比的候选段。可以分别选高音最突出、情绪变化最大或前后句反差最清楚的地方。回听每段的前后两拍。记下起词、最值得重听的动作、落点、可以推翻判断的线索，以及舍弃另一段的原因。只有一个完整乐句时直接检验它。
3. 高音只有瞬间、和声盖过主唱、画面一直被遮挡、结尾须切掉韵尾，都会削弱候选。若另一段有蓄势、展开和收束，能听到主唱如何改变同一个音，通常选后者。先让听众记住原来的唱法，等变化出现才揭示差别。也可以跟一个字一直走到收口。
4. 系列横版短片优先 20–25 秒，可在 17–25 秒内顺着呼吸和余韵落剪。检查切入没有截辅音，切出没有带入下句。将整段长度对齐 25 fps 的整数帧。锁定原片起点后，所有标注只减一次起点。长片沿用[整曲工作流](long-form.md)。返修沿用原时间线。

## 先确认是谁在唱

- 把原混音、人声分轨、连续画面放在同一时间轴。以起音和收尾检查首、中、尾是否漂移。分轨也可能带入和声，切掉气声或把鼓点当作子音。字幕可能跟着伴唱。先圈主唱实际发声，再按唱字、韵母、换气和休止分段。
- 比对候选基频与成组谐波的移动。若最高峰接近两倍频，检查三、五次等奇数倍频和前后滑向再判断八度。对照乐器独奏时仍在的线。若主唱停了而曲线还在，检查和声、乐器、混响。两条轨都无法确认就断开。合唱难分的区间用片内秒写入 overlap，同步断开主唱音高、音块、MIDI 和听感判断。检查该处卡片、歌词、封面也没有错误归给个人。只需屏蔽乐器抢占的频率时用 mute_pitch。
- 先按耳朵和上下文标主音，再用 [review 和 compare](studio.md) 回查。查看被排除的区间及原因。整段突然缺失时，检查分轨零点、音符表、调音偏差、弱音和滑音，再决定是否重测。只有局部原混音更可靠时才写入 mix_windows。不可为让线好看而吸附到主音或补齐空白。
- 同一字唱过多个音，保留一条歌词跨度，按稳定落点拆音块。倚音、滑行和尾颤依走势保留，重复音只有重新起音才重新计数。同一韵母换到多个可听清的落点，讲一字多音。围绕一个中心规律起伏，讲直音转颤。两者同在时挑原速最容易复听、最能解释收句的一处。只滑过一折时不报颤速。吸气要听到气流或有同步动作等依据。停顿、抬头或剪切本身不够。

## 按音乐问题选画法

| 要验证的差别 | 复听与画法 | 容易误判的地方 |
| --- | --- | --- |
| 同一个音为何听来更亮 | 同音同韵母，先对齐元音起点，比相等时长的稳定段，再听整句。用 compare 展示两段真实长短，横纵同比例。 | H3 占比会受元音、麦距、伴奏和分轨影响。不同来源的两个百分比不宜直接解释为发声变化。 |
| 长音的情绪何时打开 | 先标元音起止，分清直音、渐强、开始起伏和释放。用 hold 在一个唱字内累计时间，若要讲单一音高再限到对应音块。 | 一个字跨了三个音，不能把整个字的时长算作最高音。数颤音用相邻波峰间完整周期，六个峰是五个周期。 |
| 为何最后几个字听着更急 | 对齐重拍，逐次标起音，复核相邻间隔及每组所占拍数，再听尾字留白。 | 三组分别唱四、四、三个字，可能只是最后一组少一个字。没有间隔缩短的证据就不写加速。 |
| 为什么高点过后更动人 | 比最高音、最长音和听感最紧的位置，再听下一字如何变轻或推迟收口。给听感曲线独立锚点。 | 最大电平、最高音、表情和情绪峰可落在四处。没有依据就省略峰值或整条听感曲线。 |

每张卡只做一件事。用能听见的动作替换抽象评价。比如“第二遍先把音停稳，等最后一秒才放开”。先给听点，再给音乐作用。文字按语义换行，给尾音留空。声区与共鸣另按主唱变化更新，保留“听来更轻、更亮”等限定。禁止将图形推导成人体占比。批次间轮换切入角度，逐句核对原词、音名、署名和中英文阅读速度。

## 让画面和声音都能复核

- 做原片缩略图，逐镜看四角、台标、舞台屏、字幕条、麦标、赞助商和随镜头移动的图案。旧片只遮标识时保持原画幅和分析区位置，用[局部打码](studio.md)另存，逐镜检查边缘。新片需要处理标识时，优先在保住口型、手势和构图的前提下重新取景。切镜单独落点，避免从上一机位扫过去。仍有露出时在授权素材工作副本上逐镜跟踪，局部遮挡或柔化。复查叠化和遮挡进出前后每一帧。脚本没有自动商标识别。保留应有署名。
- 口型看不清时撤掉局部特写，改用可验证的对照或计时。遇到短暂遮挡，必要时使用片内已核对的定帧，明确标注，原声与分析继续。定帧不能作为同步口型证据。只改画面的返修从已批准的剪辑直拷音轨，保留原版另存，使用 verify --audio-copy 核对音频包与时间戳。
- 用原混音交付，分轨用于核实。返听耳机和小扬声器，检查起音、释放、切口与失真。先量母版再调增益。若本系列已有约 −13 LUFS、真峰值不高于 −1 dBTP 的参考，可据实对齐并复测编码成品，避免牺牲动态。淡入淡出不得吞字。单纯画面修订不调音。
- 按[制片流程](studio.md)先验帧数、时间戳、声画偏移和文件，再逐帧比原片、分析区与谱面。逐帧一致仍可能有错误标注。静音查画面、切镜、遮挡、语言、缺字和图文重叠，再关屏听声音，最后回到原片交叉核对。检查手机缩略图和实际交付副本。记录实际验过的时段、校验值及未解决项。
- 每首单独归档标注、核验结果和交付清单。只交指定的尺寸和语言。未明确授权不删原片。明确要求清理时，在全部请求的成品验收和副本校验通过后，逐个复核原片路径与身份，只处理本批指定原片，记录结果。失败、未交付、同名不明或唯一母版均保留。脚本不会自动清理。外发只用获准公开的内容。

## English field guide

1. Review the last approved editions for typography, sound and framing. Listen through this take. Compare a pitch peak with a passage whose emotional direction changes. Listen two beats either side. Log the word, setup, turn, landing, alternative explanation and reason for passing over the other candidate. For DRIFTER highlights prefer 20–25 s, allowing 17–25 s around a complete phrase. Preserve approved edits and full songs. Convert source time to edit time once.
2. Align the mix and optional vocal stem at the beginning, middle and end. Confirm the lead against vowels, releases, odd harmonics and gestures. An apparent octave jump can be a strong second harmonic. A line continuing through a pause may belong to the band. Check each exclusion in the review log. Accept a mix exception only after listening. Use overlap for ambiguous voices so notes, MIDI, pitch and listening labels drop out together. A missing F0 estimate alone does not remove a reviewed note. Use one lyric across a melisma and one note per stable center.
3. Compare equal windows on like vowels at like pitch before considering the full endings. Keep both axes fixed and let the longer trace run on. Separate sustain length from time on the highest pitch. Use distinct landings to explain a melisma or oscillation around one center to explain vibrato. Count complete cycles between crests. Check onset spacing against the beat before calling a shorter group faster. Listen for the choice after the high note. Pitch, level, duration and perceived tension can peak separately.
4. Use one observation per card. Keep register and resonance on their own listening clock. Give a replay cue, then explain the musical effect. Skip unsupported judgments. Inspect corners, stage screens and moving marks at each cut. For authorized cleanup, reframe first or track a local mask in a working copy. Review every transition. No automatic logo detection is provided. Label any still and keep the music running.
5. Keep the original mix. Check gain and true peak against the approved master. For picture-only changes copy the cut master's audio and verify packet equality. Check timing and decoded frames, then listen without the screen and inspect the film muted at phone size. Record limitations and hashes for each delivered file. Keep revisions separate. For an approved film, mask selected areas in place without moving the analysis lanes. Only clean up specifically identified originals on explicit instruction after all deliveries pass. Never publish working media by default.
