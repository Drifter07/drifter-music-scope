"""Make a known-signal A/B listening demo in a NEW directory. No personal recordings."""
import csv
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RATE = 32000


def generate(folder):
    signal = np.zeros(8*RATE)
    track = []
    for offset in (0, 4):
        # Start on the same two notes. Delay the vibrato on the second held tone.
        notes = [(.25, .60, 164.81), (.68, .98, 196.0), (1., 2.55 if offset else 2.1, 220.),
                 (2.70, 3.03, 246.94 if offset else 196.), (3.08, 3.73, 261.63 if offset else 164.81)]
        for a, b, f0 in notes:
            i, j = round((a + offset)*RATE), round((b + offset)*RATE)
            t = np.arange(j-i)/RATE
            long = f0 == 220.
            swing = (33 if offset else 4) * np.clip((t-.55)/.18, 0, 1) if long else 0
            freq = f0 * 2**((swing*np.sin(2*np.pi*5*t))/1200)
            phase = 2*np.pi*np.cumsum(freq)/RATE
            env = np.minimum(1,t/.035)*np.clip((b-a-t)/.07,0,1)
            if long:
                env *= np.exp(-t*(.09 if offset else .61))
            h3 = .55 if offset and long else .12
            signal[i:j] = .29*env*(np.sin(phase)+.32*np.sin(2*phase)+h3*np.sin(3*phase))
            for n in range(0, len(t), RATE//200):
                if env[n] > .05:
                    track.append([(i+n)/RATE,round(freq[n],4)])
    with wave.open(str(folder/'demo.wav'),'wb') as wav:
        wav.setparams((1,2,RATE,0,'NONE','NONE'))
        wav.writeframes((signal*32767).astype('<i2').tobytes())
    return track


def observation(name, start, end, what, why):
    return dict(name=name, start=start,end=end,listen=what,reason=why)


def main(folder):
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    track=generate(folder)
    work=folder/'work'
    cmd=[sys.executable,str(HERE/'report.py')]
    subprocess.run(cmd+['scan',str(folder/'demo.wav'),str(work),'--kind','unknown','--role','reference'],check=True)
    with (work/'known.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['source_s','f0_hz'])
        w.writerows(track)
    r=json.loads((work/'draft.json').read_text(encoding='utf8'))
    r.update(title='同一个 A3',artist='DRIFTER　/　合成声音实验',scope='两组人工合成的短句，共 8 秒。无真人演唱。',
        headline='为什么第二声听起来更亮？',summary='两次长音都从 220 Hz 开始。第二遍先让第三谐波更突出，过半秒才让音高开始摆动。试试在尾音波动以前分辨两者。',
        sections=[dict(name='回落',start=0,end=4,listen='第一遍唱到长音后，旋律往下走。'),
                  dict(name='上行',start=4,end=8,listen='第二遍在长音后再向上走两步。')],
        comparisons=[],contour='known.csv',anchor=[4.6,7.82],practice=[.2,3.8],
        keep='两次使用相同的起音高度，便于分辨后面各自的变化。',
        try_once='在舒适的调上哼三声。第二遍仅延长中间的音。',check='下一音是否仍能自然进入？',
        limits='合成示范仅用于验证数据和交互。没有真人或伴奏。两处同时改变了音色、时长和强弱，不能判断单一成因。',
        methods='音高来自合成时的瞬时频率。声级与 H3 来自对生成 WAV 的实测。五维图用两个长音的标注区间比较。')
    for mode,tab,question,prompt,detail in [
            ('pitch','旋律','长音之后往哪走？','听两个长音之后的两步。','第一遍从 A3 下行，第二遍从同一音上行。'),
            ('level','强弱','哪一声收得更缓？','把注意力放在元音中间。','第一遍电平持续下降，第二遍大部分时间保留了音量。')]:
        items = [dict(start=.2,end=3.8,focus=[1,2.1],label='A · 回落',insight='长音较短，随后留出空隙。'),
                 dict(start=4.2,end=7.8,focus=[5,6.55],label='B · 上行',insight='长音延伸，下一音更早接上。')]
        r['comparisons'].append(dict(mode=mode,tab=tab,question=question,prompt=prompt,detail=detail,items=items))
    r['measured_pair']=dict(labels=['第一声','第二声'],ranges=[[1.,2.1],[5.,6.55]],reference_hz=220,
        detail='对照两处 A3。亮度在起音时已经变化，明显的音高摆动随后才出现。')
    rows=[
        ('音高与走向',1,2.1,'长音先停在 A3。','把它当作下一遍的参照。'),
        ('时间与咬字',4.9,7.,'第二处长音多留 0.45 秒。','与下一音之间的空隙缩短。合成声音没有咬字。'),
        ('强弱组织',.9,2.3,'第一段的长音逐渐减弱。','尾部和下一音之间的分界更清晰。'),
        ('音色与质感',5.,5.5,'第二遍一开始就增加第三谐波。','无需抬高基频也能改变音色。'),
        ('乐句与技巧',5.4,6.5,'约 5.55 秒起，频率开始规律起伏。','先听平直的部分，再听周期变化。')]
    r['lenses']=[dict(axis=k,start=a,end=b,listen=u,reason=v) for k,a,b,u,v in rows]
    r['traits']=[observation(k,a,b,u,v) for k,a,b,u,v in rows[3:]]
    r['moments']=[observation('第一处长音',.98,2.22,'先记住收尾的速度。','再和第二处对照。'),
                  observation('直音转起伏',5.15,6.5,'音高由平到动。','听听它从哪里开始摆动。')]
    r['expression']=observation('推进感',4,7.8,'第二段在长音后向上走。','长音占的时间和后续走向都可能影响期待感。')
    r['tension']=[[0,.15],[1.1,.61],[2.2,.31],[3.7,.12],[4,.15],[5.2,.6],[6.5,.75],[7.25,.87],[8,.08]]
    doc=folder/'review.json'
    doc.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    subprocess.run(cmd+['build',str(work),str(doc),str(folder/'report.html')],check=True)


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python scripts/demo.py NEW_DIRECTORY')
    main(Path(sys.argv[1]).resolve())
