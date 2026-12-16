"""Build a complete, fictitious two-phrase listening essay in a new private folder."""
import json
from pathlib import Path
import subprocess
import sys

import profile_demo


def run(out):
    profile_demo.main(out)
    work = out/'work'
    old = json.loads((out/'profile.json').read_text(encoding='utf8'))
    book = json.loads((work/'interpretation.draft.json').read_text(encoding='utf8'))
    book.update(artist='合成音',title='同一个长音的两次收尾',edition='示例',version='无真人演唱',
        question='多唱一点，下一音就来晚了吗？',
        reading='长音变长，原先等下一音的时间少了。把手指放在桌上，试着敲出两次进入的位置。',
        track=old['track'], limits='时值由合成程序指定，演示音中没有真实歌词、呼吸或舞台动作。',
        alternative='两段的尾音也往不同方向走。急着向前的感觉有可能来自旋律上行。',
        test='可以先遮住最后两个音，听听注意力能不能停在那个短空隙上。')
    def clip(label,a,b):
        return dict(label=label,span=[a,b])
    book['sections']=[
        dict(section='听两遍',range=[0,8],clips=[clip('原段一',0,3.95),clip('原段二',4,7.95)],
            paragraphs=[['先数拍','两次长音从第 1 秒与第 5 秒开始。下一音都在起点的 1.70 秒之后到达。'],
                        ['听中间','前一遍留出 0.60 秒空隙，后一遍只剩 0.15 秒。第二遍像在催下一句。']],
            figures=[dict(type='overview',tick=1,marks=[[1,'第一遍'],[5,'第二遍']],title='两个乐句',
                          caption='标注取自合成器。空白处不补音。灰线是混音大小。')],
            closing='把最后两个音遮住，听余音和安静各占多久。'),
        dict(section='听尾音',title='上行也会让人觉得急',lead='第二遍的音色、波动和旋律都变了。',
            range=[0,8],clips=[clip('回到前后两句',0,8),dict(label='比较起音',match=[[1.1,1.4],[5.1,5.4]]),
                dict(label='缩短空隙',span=[0,3.9],cut=[2.18,2.57]),
                dict(label='向上',tones=[[0,.4,57],[.6,1.,59]]),
                dict(label='向下',tones=[[0,.4,57],[.6,1.,55]])],
            paragraphs=[['分开试','剪辑把第一句的停顿拿掉一部分。两条示意音保持时间不动，只更改第二音的音高。'],
                        ['保留两种听法','若只在向上走的示意音里听见催促，旋律的方向比空隙长度更值得留意。']],
            figures=[dict(type='endings',labels=['先','后','相差半音'],title='主音与下一音',
                caption='越过空隙以后，一句向下，一句向上。盲听只截取长音的开头，已匹配电平。',
                rows=[[['长音',1.1,1.4],['长音',5.1,5.4]],[['后音',2.74,2.94],['后音',6.74,6.94]]])],
            closing='试着保留上行旋律，把空隙加长，判断哪种语气更适合你。')]
    spec=out/'interpretation.json'
    spec.write_text(json.dumps(book,ensure_ascii=False,indent=2),encoding='utf8')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report.py')),'build',str(work),
        str(spec),str(out/'interpretation.html'),'--layout','interpretation','--check-source',str(out/'demo.wav')],check=True)


if __name__=='__main__':
    run(Path(sys.argv[1]))
