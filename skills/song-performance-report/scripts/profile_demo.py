"""Create a private example with two synthetic phrases and an independent editorial file."""
import csv
import json
from pathlib import Path
import subprocess
import sys

from demo import generate
from study import digest


def main(out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    track = generate(out)
    work = out / 'work'
    run = [sys.executable, str(Path(__file__).with_name('report.py'))]
    subprocess.run(run + ['scan', out / 'demo.wav', work, '--role', 'reference'], check=True)
    path = work / 'known.csv'
    with path.open('x', encoding='utf8', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(['source_s', 'f0_hz'])
        writer.writerows(track)

    source = json.loads((work / 'analysis.json').read_text(encoding='utf8'))['id']
    doc = dict(source_id=source, artist='DRIFTER', title='两种停顿', version='合成音示范', edition='00',
               judgment='长音变长了，下一声却准时出现。',
               why='把手指放在桌面上，跟着两次长音各敲一下。留意下一音要等多久才到。',
               scope='两段由程序合成的声音。音色、音量、旋律也有变化，这里没有真人演唱。',
               track=dict(file=path.name, sha256=digest(path), source_id=source, step_ms=5,
                          basis='取合成时每 5 毫秒的音高，淡入淡出时很弱的点留空。'),
               high_midi=57, note_info='音名及时间来自合成程序，按每个音的起点和终点标注。',
               notes=[[.25,.60,52],[.68,.98,55],[1.,2.1,57],[2.70,3.03,55],[3.08,3.73,52],
                      [4.25,4.60,52],[4.68,4.98,55],[5.,6.55,57],[6.70,7.03,59],[7.08,7.73,60]],
               lead_in=[.2,3.81], highlight=[4.2,7.81], practice=[.68,3.6],
               chapters=[dict(name='往下走', range=[0,4], hear='长音过后，低下去两步。'),
                         dict(name='往上走', range=[4,8], hear='长音过后，再上去两步。')],
               traits=[dict(aspect='时间', title='稍晚收尾，少等一会儿', range=[.75,3.3],
                            also=[4.75,7.3], body='第二遍留给下一个音的空隙缩短了。'),
                       dict(aspect='尾音', title='先稳住，再起伏', range=[5,6.6],
                            body='第二个长音开始时很平，到后半段才有上下摆动。')],
               marks=[dict(title='长音', range=[1,2.1]), dict(title='最高音', range=[7.08,7.73])],
               discoveries=[
                   dict(view='gap', question='下一音提前了吗？', hint='用手打拍子听下一音的位置。',
                        answer='两次都过了 1.70 秒才进入下一音。第二次多响了 0.45 秒，也少停了 0.45 秒。',
                        limit='从长音开始计时。浅色是合成程序设置的静音。',
                        examples=[dict(label='第一遍', range=[.75,3.3], focus=[1,2.1], next=2.7),
                                  dict(label='第二遍', range=[4.75,7.3], focus=[5,6.55], next=6.7)]),
                   dict(view='pitch', question='哪里开始起伏？', hint='跟着第二个长音画线。',
                        answer='前半段是一条平线，后半段开始上下起伏。',
                        limit='取同一个长音内等长的两段，各自按平均高度居中。',
                        examples=[dict(label='前段', range=[5,5.55], focus=[5.05,5.50]),
                                  dict(label='后段', range=[5.8,6.5], focus=[5.85,6.3])])],
               experiment='让下一音准时到。', listen_for='下一音还是落在同一拍吗？')
    doc['try'] = '轻哼三个音。再哼一遍，把中间的音唱长一点，同时缩短停顿。'
    spec = out / 'profile.json'
    spec.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf8')
    subprocess.run(run + ['build', work, spec, out / 'profile.html', '--layout', 'profile'], check=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
