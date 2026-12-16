"""One known signal, two falsifiable comparisons. No singer data."""
import json
from pathlib import Path
import subprocess
import sys
from demo import main as portrait
from study import digest


def example(folder):
    portrait(folder)
    work = folder/'work'
    r = json.loads((folder/'review.json').read_text(encoding='utf8'))
    r['artist'] = 'DRIFTER 声音实验室'
    r['scope'] = '8 秒合成音，两个等长乐句。没有人声或伴奏。'
    r['headline'] = '长音多了 450 毫秒，下一音仍在原处。'
    r['summary'] = '两遍都从 E3 走到 A3。第一遍让长音停下，空出一段再往下走。第二遍把这段空白的大半接进长音里，随即上行。跟着第一遍轻敲下一音，第二遍手指仍能落在同一刻。'
    r['study'] = dict(edition='合成音示范 · 研究样张 01',
        basis='同一程序生成两个四秒乐句。音符边界和基频来自合成参数，电平与谐波来自 WAV 实测。两遍采用相同增益。',
        counter='第二遍即使截去最后新增的 450 毫秒，保留区间里仍有明显的音高摆动。延长时值不足以解释两遍的全部差异。',
        test='做两遍等长的哼唱，用手指把下一音的位置固定。只改变前一个音在哪里停。录下两遍，闭眼判断哪一遍更像一句完整的话。',
        review=dict(source_id=r['source_id'],sha256=digest(work/'known.csv'),step_ms=5,
                    spans=[dict(range=[0,8],basis='逐样本生成的已知频率，包络低于阈值的点留空。')]))
    r['sections']=[dict(name='A　回落',start=0,end=4,status='music',listen='A3 收住，留白后回到 G3、E3。'),
                   dict(name='B　上行',start=4,end=8,status='music',listen='A3 延长，再向上经过 B3 到 C4。')]
    q,r2 = r['comparisons']
    q.update(tab='时值与留白',question='多出来的时间，从哪里来？',prompt='先听长音在哪里停。再听停下以后，还要等多久，下一音才进来。',
             match='以两次 A3 的起点为零。两句的前两个音与进入 A3 的时刻相同，保留原速，不拉伸。',
             alternative='两句后续旋律的方向也变了。向上走本身就可能带来推进感，因此不能仅凭留白解释这种感受。',
             detail='长音起点到下一音起点，两次都是 1.70 秒。第二遍把留白从 600 毫秒缩到 150 毫秒，刚好腾出 450 毫秒给了 A3。')
    for i, item in enumerate(q['items']):
        item.update(label=['回落','上行'][i],next=[2.7,6.7][i],
                    insight=['长音在 2.10 秒收住，下一音在 2.70 秒进入。','长音延伸到 6.55 秒，下一音在 6.70 秒进入。'][i])
    r2.update(tab='音高细节',question='这条长音，从一开始就在摆动吗？',
              mode='pitch',prompt='只听第二遍。把长音的前后两小段分别放在耳边，试着跟着它哼。',
              match='同一个 A3 内两个等长窗口，各 450 毫秒。放大图以各自窗口的起点对齐。纵轴使用相同的音分刻度。',
              alternative='尾部电平也在变化，可能影响摆动的显著程度。这里能证明频率发生了变化，无法证明听者一定感到更强烈。',
              detail='合成参数在 5.55 秒才引入摆动，经过 180 毫秒逐渐展开。后窗音高围绕同一中心上下运动，听起来更活跃，中心音仍接近 A3。',
              items=[dict(label='前段',start=4.68,end=5.55,focus=[5.05,5.5],insight='音高维持在 220 Hz，先记住这个平直的声音。'),
                     dict(label='后段',start=5.55,end=6.7,focus=[5.85,6.3],insight='持续摆动已经展开，试着分辨两次完整的起落。')])
    r.pop('tension')
    r['limits']='两遍同时改变了时值、旋律方向、衰减和谐波。合成音可验证图表和计时，无法检验歌手声部识别、咬字或现场动作判断。'
    r['methods']='已知频率按 5 毫秒采样，合成包络不高于 0.05 时省略。'
    r['lenses']=[dict(axis=k,start=a,end=b,listen=u,reason=v) for k,a,b,u,v in [
        ('音高与走向',2.7,3.74,'A3 之后下行到 G3，再回到 E3。','第一次回到起点，第二次在更高的位置结束。'),
        ('强弱组织',1.05,2.0,'第一遍持续段的电平逐步降低。','与第二遍相比，长音更早让出空间。'),
        ('音色与质感',5.05,5.5,'第二遍在摆动出现之前，第三谐波已经增强。','只听开头，检验自己能否分辨音色。')]]
    r['traits']=[dict(name='长音的两个阶段',start=5,end=6.55,listen='先平直，后摆动。',reason='第二遍的变化集中在长音后半段。第一遍同一音上的起伏很小。')]
    r['keep']='把下一音留在原处，试着改变前一个音的收尾。'
    r['anchor']=[0,8]
    r['measured_pair'].update(ranges=[[1.05,1.5],[5.05,5.5]],labels=['第一遍开头','第二遍开头'],
        detail='只取摆动之前的等长片段。两次基频都保持在 220 Hz，第三谐波的份额已经拉开。先听开头，判断自己能不能分辨这个差别。')
    r['moments']=[dict(name='同长的前缀',start=5,end=6.10,listen='把第二遍截到与第一遍同长。',reason='在多出来的时段开始之前，音高已经摆动了约 550 毫秒。'),
                  dict(name='下一音落下时',start=6.35,end=7.06,listen='只听最后一小截 A3 和紧随其后的 B3。',reason='150 毫秒的缝隙足以让你分清两个音吗？')]
    r['expression'].update(listen='第二遍接近一口气向上走完。',reason='间隔变短与音高上行同时出现，两者都可能推动这种听感。')
    r['note_study'] = dict(notes=[[.25,.60,52],[.68,.98,55],[1,2.1,57],[2.7,3.03,55],[3.08,3.73,52],
                                   [4.25,4.60,52],[4.68,4.98,55],[5,6.55,57],[6.7,7.03,59],[7.08,7.73,60]],
                           basis='音名和起止来自合成参数。没有真人演唱，标注的时长包含包络收放的时间。',
                           insight='两处长音都是 A3，后半段的起伏却不同。中心接近时，还要再看整个音的走向。')
    target=folder/'study.json'
    target.write_text(json.dumps(r,indent=2,ensure_ascii=False),encoding='utf8')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report.py')),'build',str(work),
                    str(target),str(folder/'study.html'),'--layout','study'],check=True)


if __name__=='__main__':
    example(Path(sys.argv[1]).resolve())
