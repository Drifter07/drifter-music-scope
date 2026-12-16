"""Assemble evidence for a replayable portrait. All times refer to the input clock."""
import math
import numpy as np


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def words(record, *keys):
    for key in keys:
        ensure(isinstance(record.get(key), str) and record[key].strip(), "Supply text for " + key)


def validate_pair(radar, region):
    words(radar, 'detail')
    ensure(len(radar['labels']) == len(radar['ranges']) == 2, 'Use a pair of replay ranges.')
    for label, span in zip(radar['labels'], radar['ranges']):
        ensure(isinstance(label, str) and label.strip(), 'Give both sounds a name.')
        region(span)
    (a, b), (c, d) = sorted(radar['ranges'])
    ensure(b <= c, 'Compare distinct, non-overlapping sounds.')
    axes = radar['axes']
    ensure(len(axes) == 5, 'Use five supported measurements or omit the plot.')
    for axis in axes:
        words(axis, 'name', 'unit', 'method')
        if 'ranges' in axis:
            ensure(len(axis['ranges']) == 2, 'Give two subranges for replay.')
            for sub, parent in zip(axis['ranges'], radar['ranges']):
                region(sub)
                ensure(parent[0] <= sub[0] and sub[1] <= parent[1], 'A subrange must be inside its source sound.')
        ensure(all(finite(axis[k]) for k in ('a','b','max')), 'Use finite axis values.')
        ensure(axis['max'] > 0 and all(0 <= axis[k] <= axis['max'] for k in ('a','b')),
               'Each measurement must lie between zero and the declared display limit.')
    ensure(len({x['name'] for x in axes}) == 5, 'Name each axis separately.')


def measure_pair(spec, pitch, rows, levels, region):
    """Compute five physical descriptors of two reviewed, comparable sustained sounds."""
    words(spec, 'detail')
    target = spec['reference_hz']
    ensure(finite(target) and 30 < target < 2200, 'Supply a common reference_hz.')
    midi = 69 + 12 * math.log2(target / 440)
    readings = []
    for span in spec['ranges']:
        region(span)
        a, b = span
        ensure(.25-1e-9 <= b-a <= 12+1e-9, 'Choose individual sounds 0.25 to 12 s long.')
        keys = range(math.ceil(a*100-1e-6), math.ceil(b*100-1e-6))
        reviewed = [pitch[2*k] for k in keys if 2*k in pitch]
        ensure(len(reviewed) >= .75*len(keys), 'Pair requires reviewed F0 on 75% of the 10 ms grid.')
        ensure(abs(np.median(reviewed)-midi) < 1, 'Choose two sounds on the same reference note.')
        matched = []
        for k in keys:
            if 2*k not in pitch or not rows[k]['candidate_hz'] or not rows[k]['candidate_H3_pct']:
                continue
            detected = 69 + 12*math.log2(float(rows[k]['candidate_hz'])/440)
            if abs(detected - pitch[2*k]) <= .40:
                matched.append(float(rows[k]['candidate_H3_pct']))
        ensure(len(matched) >= .60*len(keys), 'Insufficient matched harmonics. Drop measured_pair and compare by ear.')
        vals = (100*abs(np.median(reviewed)-midi), (b-a)*1000,
                np.ptp(np.percentile(levels[list(keys)], [10,90])), np.median(matched),
                100*np.ptp(np.percentile(reviewed, [5,95])))
        readings.append([round(float(v), 2) for v in vals])
    ensure(len(readings) == 2, 'Choose two comparable sustained sounds.')
    axes = []
    fields = [
        ('音高中心', 'cent', 10, f'相对 {target:g} Hz 的中位音高绝对距离。参照音由审听者指定。'),
        ('持续时间', 'ms', 100, '选中区间的长度，边界由审听者标注。'),
        ('强弱变化', 'dB', 2, '区间内录音电平的第 90 与第 10 百分位之差，包含伴奏。'),
        ('第三谐波', '%', 5, '取 H3 在 H1–8 匹配峰功率中的份额中位数。仅用候选与复核音高相差不超过 40 音分的帧。'),
        ('音高起伏', 'cent', 25, '复核音高的第 95 和第 5 百分位之差，包含滑音和颤音。')]
    for i,(name,unit,step,method) in enumerate(fields):
        a,b = readings[0][i],readings[1][i]
        bound = max(1, math.ceil(max(a,b)/step))*step
        axes.append(dict(name=name,unit=unit,max=bound,a=a,b=b,method=method))
    return dict(labels=spec['labels'],ranges=spec['ranges'],axes=axes,detail=spec['detail'])


def enrich(c, info, pitch, rows, levels, region):
    for group in ['moments','traits']:
        for entry in c.get(group, []):
            words(entry,'name','listen','reason')
            region([entry['start'],entry['end']])
    prev = -1
    for t,v in c.get('tension', []):
        ensure(finite(t) and finite(v) and prev < t <= info['duration'] and t >= 0 and 0 <= v <= 1,
               'Use increasing, in-range timestamps and editorial values between 0 and 1.')
        prev = t
    if c.get('tension'):
        ensure(c.get('expression') and len(c['tension'])>=2, 'Supply an interpretation for the tension trace.')
    if c.get('measured_pair'):
        ensure(not c.get('radar'), 'Use measured_pair or radar, never both.')
        c['radar'] = measure_pair(c.pop('measured_pair'), pitch, rows, levels, region)
    if c.get('radar'):
        validate_pair(c['radar'],region)
    if 'methods' in c:
        words(c,'methods')
    stride = 1 if any(i%2 for i in pitch) else 2
    if pitch and c.get('study',{}).get('review',{}).get('step_ms') == 5:
        stride = 1
    c['pitch_step'] = stride/200
    c['pitch_MIDI'] = [pitch.get(i) for i in range(0,math.ceil(info['duration']*200),stride)] if pitch else []
    c['mix'] = levels.tolist()
    method = ('电平取自完整录音，64 ms 分析窗，10 ms 步长。'
              '所有图形和回听共用原片时间。')
    if pitch:
        method += f' 音高仅用审核轨迹，A4 = 440 Hz，网格 {stride*5} ms，缺测处留空。'
    else:
        method += ' 未提供复核旋律，自动候选仅用于定位。'
    if c.get('tension'):
        method += ' 张力线为审听者解读。'
    if c.get('radar'):
        method += ' 五维图从零到各轴标示上限线性缩放，仅供这两段对照。面积不表示表现分数。'
    c['methods'] = (c.get('methods','')+' '+method).strip()
