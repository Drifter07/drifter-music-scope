---
name: song-performance-report
description: "Turn a private singing take, live performance, long song or excerpt into a visual report with original phrase replay, comparisons and one small singing experiment. 适用于演唱数据报告、歌手分析、音色与节奏、演唱技巧、个人声音特点、整首歌或片段分析、可回听的声乐教学。For continuous annotated film use vocal-scope."
---

# DRIFTER · 演唱分析报告

读者关掉报告再听一遍，会多听见什么？写出这个答案，再选择能帮他听见的声音、画面和数字。默认用[一页演唱报告](references/profile.md)，显式运行 `--layout profile`。交付一张高清长图和能回听原句的离线 HTML。需要存档或打印时附单页 PDF。尊重用户指定的格式与用途。

## 先听完整段

- 确认歌手或本人、曲名、演出版本、原片区间、目标声部。每一次演唱分别建目录。完整听过开头、过渡、高潮和结尾，再挑最打动人或最令人意外的一处。没有直接听到的内容说明依据，无法核实就改成听辨邀请。看不到现场时不要写动作。
- 歌迷想知道哪一句值得再听。学唱者想知道自己能试什么。本人想保留哪一点、在哪一句遇到困难，先回应那一句。不要默认把欣赏写成纠错课。一段素材只支持当次观察。
- 视频和报告同时委托时分两轮。第一轮做音视频分析和成片，留存原片、原片秒数、复核过的标注、未确认的区段和允许使用的镜头。第二轮每位歌手单独对着原片再听一次，自己选问题。避免复制视频解说、套用另一位歌手的数值或比较排名。没有成片也能独立做报告。

## 首屏与整张图

1. 标题写作品和版本。取一帧能看清演唱的现场，无法使用镜头时用简洁图形。首屏给一句听感判断、一句具体依据和一个可回听的位置。例子要落到一个字、一次停顿或一段旋律。换个人名仍然完全成立的评语需要重写。
2. 讲清这次演唱的几个特点。先描述能听见的动作，再说听起来有什么效果。写“这一句把最后一个字放轻了，下一句听起来更近”，少用没有例子的术语。不同听法并存时留给读者自己判断。
3. 只留有用的数字。一个音唱了多久、一个字从开口到收尾用了多久、下个字之前停了多久要分开。标音名时让读者能点对应的原句。用一张全程图指出变化发生在哪里。没有可靠旋律时只留录音起伏和听辨，不补线或假设总分。
4. 选一到两组最有价值的对照。优先选同一个字、相同旋律、相邻的两种表达或同一长音的前后。每组各有具体问题、怎么听、图上能看见的差异和听感解释。确实没有可比处就省略。
5. 结尾给一次能马上尝试的选择。找个舒服的调，只改变停顿、收尾或一个字的长度，告诉读者听哪一点。只想欣赏时改成闭眼再听的实验。

## 让深度留给想继续听的人

- 最先放能复听的原句，下一层可以点字、换序、放慢速度、逐段和逐音查看。专业细节放到数据来源区。让正文里的每项发现都有可以回到的声音。
- 蓝线是已核准的旋律，青色是录音强弱。说明哪些来自混音、哪些来自人工标记，缺口保留。对一个数字写清对象、单位和比较范围。找一个可能的反例或干扰因素，在会改变解读时说清。伴奏、话筒距离和切镜都会改变印象。无参考乐谱时不报音准得分，不根据音色推算身体机能、声区百分比或情绪分值。详见[证据边界](references/research.md)。
- 在电脑和手机宽度复查成品，断网测试播放和导出。核对首尾、字头、下一字位置、曲线与听感。逐字检查图片，移除过密文字、重叠图例、无意义小数和悬空栏目。先给读者看图，再告诉他值得按哪一个播放键。
- HTML 内嵌声音，和原文件同等私密。未经明确授权，不外发、不留作未来样本，不提交到公开代码库。静态版的截图或人名也需另行检查授权。

## 其他格式

仅当需要专门的数据核验、窗口复算或旧项目复现时，参照[研究版](references/study.md)选择 `--layout study`。旧式[声音画像](references/portrait.md)和精简听辨页可通过 `--layout deep` 与 `--layout compact` 保留。普通演唱分析与演唱数据报告先走上面的新流程。若命令输出指向旧草稿，检查所用仓库分支与路径。

## Other languages

Listen to the whole supplied take. Choose one finding the listener can hear immediately, set it in the arc of the song, then offer a playable contrast and one small experiment. Use the [profile workflow](references/profile.md). The bundled UI is in Chinese. For another language, localize UI labels and editorial copy, keep the times and measurements intact and inspect the resulting layout.
