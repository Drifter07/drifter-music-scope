"""Evidence tables for a single performance. All intervals are half-open source seconds."""
import hashlib
import math
from pathlib import Path

import numpy as np
from deep import ensure, words, finite


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as src:
        for block in iter(lambda: src.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def grid(a, b, hz):
    return range(math.ceil(a*hz-1e-7), math.ceil(b*hz-1e-7))


def summary(a, b, pitch, levels, stride):
    """Use a single, declared 5/10 ms grid, including all missing estimates."""
    keys = grid(a, b, 200//stride)
    notes = [pitch[k*stride] for k in keys if k*stride in pitch]
    signal = levels[list(grid(a, b, 100))]
    out = dict(ms=round((b-a)*1000), valid=len(notes), total=len(keys))
    if len(signal) >= 10:
        p10, med, p90 = np.percentile(signal, [10, 50, 90])
        out.update(level=round(float(med), 2), spread=round(float(p90-p10), 2))
    # Only summarise reviewed points. Never call a missing sample a rest.
    if len(notes)*stride >= 40:
        bottom, centre, top = np.percentile(notes, [5, 50, 95])
        out.update(hz=round(float(440*2**((centre-69)/12)), 2),
                   band=[round(float(v), 3) for v in (bottom, top)],
                   width=round(float(top-bottom)*100, 1))
    return out


def validate_review(c, info, folder, pitch, region):
    study = c.get('study')
    ensure(isinstance(study, dict), 'Add the study metadata.')
    words(study, 'edition', 'basis', 'counter', 'test')
    ensure(c['comparisons'], 'A data study needs at least one within-take comparison.')
    ensure(len(c['lenses']) >= 2 or len(c['comparisons']) >= 2,
           'Add an independent observation or deliver a listening sheet.')
    ensure(c.get('anchor'), 'Choose a representative phrase.')
    ensure(not c.get('radar'), 'No manual radar values in a data study.')
    ensure(not c.get('tension') or c.get('expression'), 'Interpret the expression separately.')
    if c.get('contour'):
        ensure(pitch, 'Empty pitch review. Remove the contour and use level or listen mode.')
        ensure(isinstance(study.get('review'), dict), 'Supply study.review for a contour.')
        evidence = study['review']
        ensure(evidence['source_id'] == info['id'] and
               evidence['sha256'] == digest(folder/c['contour']), 'Review does not match this source or contour.')
        ensure(evidence['step_ms'] in (5,10), 'Declare a 5 or 10 ms review grid.')
        ensure(evidence['step_ms'] == 5 or all(k%2==0 for k in pitch), 'Review grid conflict.')
        accepted = set()
        end = 0
        for x in evidence['spans']:
            words(x, 'basis')
            a, b = x['range']
            region([a, b])
            ensure(a >= end, 'Order reviewed spans and keep them disjoint.')
            end = b
            accepted.update(grid(a,b,200))
        ensure(pitch.keys() <= accepted, 'Pitch outside the explicitly reviewed spans.')
    else:
        ensure('review' not in study, 'Remove orphan review metadata.')
    for s in c['sections']:
        ensure(s.get('status') in ('music','other','uncertain'), 'Classify every section and explain exclusions.')
        if s['status'] != 'music':
            ensure(not any(i in pitch for i in grid(s['start'],s['end'],200)), 'Pitch in an excluded section.')
    ensure(any(s['status']=='music' for s in c['sections']), 'No usable music section.')
    seen = set()
    for q in c['comparisons']:
        words(q,'match','alternative')
        if 'axis_midi' in q:
            ensure(type(q['axis_midi']) is int and 12<=q['axis_midi']<=120, 'Check the displayed reference note.')
        ensure(len(q['items'])==2, 'Each comparison needs two windows.')
        for item in q['items']:
            region(item['focus'])
        windows = tuple(sorted(tuple(x['focus']) for x in q['items']))
        ensure(windows not in seen, 'Duplicated comparison. Add a different test.')
        seen.add(windows)
        for r in q['items']:
            a,b = r['focus']
            ensure(b-a >= .1-1e-7, 'Use 100 ms or more for a study window.')
            ensure(not any(s['status']!='music' and s['start']<b and s['end']>a
                           for s in c['sections']), 'Comparison inside an excluded section.')
            if 'next' in r:
                ensure(finite(r['next']) and b <= r['next'] < r['end'],
                       'The next attack must be after the marked release and inside its phrase.')
        ensure(('core' in q['items'][0])==('core' in q['items'][1]), 'Mark both cores or neither.')
        ensure(('next' in q['items'][0])==('next' in q['items'][1]), 'Mark both next attacks or neither.')


def assemble(c, info, pitch, levels):
    stride = round(c['pitch_step']*200)
    def collect(span):
        return summary(*span, pitch, levels, stride)
    c['overall'] = collect([0, info['duration']])
    for s in c['sections']:
        s['metrics'] = collect([s['start'],s['end']])
    note_analysis(c, pitch, stride, info['duration'])
    for q in c['comparisons']:
        for r in q['items']:
            stats = collect(r['focus'])
            if q['mode']=='pitch':
                ensure('hz' in stats and stats['valid'] >= .75*stats['total'],
                       'Sparse pitch focus. Choose a better-supported window or use level/listen.')
            elif stats['valid'] < .75*stats['total']:
                for key in ('hz','width','band'):
                    stats.pop(key,None)
            if 'core' in r:
                u,v = r['core']
                ensure('next' in r and finite(u) and finite(v) and r['focus'][0]<=u<v<=r['focus'][1],
                       'Mark a core inside the whole syllable and supply the next attack.')
                stats['core'] = round((v-u)*1000)
            if 'next' in r:
                stats['gap'] = round((r['next']-r['focus'][1])*1000)
                stats['ioi'] = round((r['next']-r['focus'][0])*1000)
            r['metrics'] = stats
    for entry in c['lenses'] + c.get('traits',[]) + c.get('moments',[]):
        entry['metrics'] = collect([entry['start'],entry['end']])
    c['study'].pop('review',None)
    c['study']['clock'] = dict(duration=info['duration'], original_rate=info['source_rate'],
                               analysis_rate=info['rate'], source_tag=info['id'][:12])
    # The portable study displays only editorial fields and derived readings.
    c['study'] = {k:c['study'][k] for k in ('edition','basis','counter','test','clock')}

def note_analysis(c, pitch, stride, duration_s):
    """Measure labelled events independently of silence, pitch scores or interpolation."""
    spec = c.get('note_study')
    if spec is None:
        return
    ensure(pitch, 'Note study needs a reviewed pitch track.')
    words(spec,'basis','insight')
    out = []
    prev = 0
    for a,b,m in spec['notes']:
        ensure(finite(a) and finite(b) and prev<=a<b<=duration_s
               and type(m) is int and 12<=m<=120, 'Check annotated note, order or clock.')
        prev = b
        keys = grid(a,b,200//stride)
        values = np.array([pitch[k*stride] for k in keys if k*stride in pitch])
        duration = round((b-a)*1000)
        item = dict(start=a,end=b,label=m,ms=duration,valid=len(values),total=len(keys))
        if len(values)>=max(5,len(keys)*.75):
            item.update(offset=round(float((np.median(values)-m)*100),2),
                        width=round(float(np.ptp(np.percentile(values,[5,95]))*100),2))
        out.append(item)
    ensure(out, 'Give note boundaries or omit note_study.')
    spec['notes'] = out
    if 'high_midi' in spec:
        p = spec['high_midi']
        ensure(type(p) is int and 12<=p<=120, 'Use an explicit MIDI category.')
        for s in c['sections']:
            vals = [pitch[i] for i in grid(s['start'],s['end'],200) if i in pitch]
            s['metrics']['high'] = sum(1 for n in vals if n>=p-.5)
