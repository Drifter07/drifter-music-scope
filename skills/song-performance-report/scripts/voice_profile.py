"""Listener-first overview. Read a small editorial document and verified measurements."""
import base64
from collections import Counter
import csv
import json
import math
from pathlib import Path
import subprocess

from deep import ensure, finite, words
from study import digest, grid


def draft(source_id, duration, title):
    """Minimal writing space. No musical findings are inferred by the scanner."""
    return dict(source_id=source_id, artist='', title=title, version='', edition='',
                judgment='', why='', scope='', highlight=None, chapters=[
                    dict(name='', range=[0, duration], hear='')],
                traits=[dict(aspect='', title='', range=None, body='')],
                discoveries=[], highlights=[], experiment='', listen_for='', **{'try': ''})


def _clock(take, when):
    ensure(isinstance(when,list) and len(when)==2,"Supply a two-number time range.")
    a,b=when
    ensure(finite(a) and finite(b) and 0<=a<b<=take, "Use seconds on the original input clock.")


def _media(root, name, sha):
    path=root/name
    ensure(not path.is_symlink() and path.is_file() and path.resolve().parent==root.resolve()
           and digest(path)==sha, 'Review the original media and cache before continuing.')
    return path


def _contour(folder, spec, source_id, duration):
    if not spec:
        return [],0
    words(spec,'basis')
    ensure(spec['source_id']==source_id and spec['step_ms'] in (5,10), 'Check pitch origin and grid.')
    path=_media(folder,spec['file'],spec['sha256'])
    step=spec['step_ms']/1000
    points=[None]*math.ceil(duration/step-1e-7)
    last=-1
    with path.open(encoding='utf-8-sig') as fh:
        rows=csv.DictReader(fh)
        ensure(rows.fieldnames==['source_s','f0_hz'],'Only accept the reviewed two-column export.')
        for r in rows:
            t=float(r['source_s'])
            k=round(t/step)
            ensure(0<=t<duration and abs(k*step-t)<1e-7 and last<k<len(points),'Check pitch clock and order.')
            last=k
            if r['f0_hz']:
                hz=float(r['f0_hz'])
                ensure(30<hz<2200,'Check pitch in Hz.')
                points[k]=round(69+12*math.log2(hz/440),3)
    ensure(any(x is not None for x in points),'Omit the empty pitch track.')
    return points,step


def _copy(record, *keys):
    words(record,*keys)
    return {key:record[key] for key in keys}


def prepare(root, doc):
    """No prior page layout, scoring prompt or prose report is required."""
    info=json.loads((root/'analysis.json').read_text(encoding='utf8'))
    duration=info['duration']
    ensure(doc['source_id']==info['id'], 'The profile is for a different performance.')
    src=_media(root,'media.mp4' if info['video'] else 'media.m4a',info['media_hash'])
    trace=_media(root,'trace.csv',info['trace_hash'])
    with trace.open(encoding='utf8') as fh:
        levels=[float(row['mix_dbfs']) for row in csv.DictReader(fh)]
    ensure(len(levels)==info['frames'] and all(map(finite,levels)), 'Check level data.')
    F,dt=_contour(root,doc.get('track'),info['id'],duration)
    d=_copy(doc,'artist','title','edition','version','judgment','why','scope','experiment','try','listen_for')
    d.update(duration=duration,video=info['video'],mix=levels,step=dt,melody=F,
             origin=info['id'][:12],notes=[],chapters=[],traits=[],discoveries=[],marks=[])
    if F:
        d['track_info']=doc['track']['basis']
    if info['video'] and 'cover' in doc:
        when=doc['cover']['time']
        pos=doc['cover']['x']
        ensure(finite(when) and 0<=when<duration and finite(pos) and 0<=pos<=1,'Check cover frame.')
        image=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(when),'-i',str(src),
            '-frames:v','1','-q:v','2','-f','image2pipe','-vcodec','mjpeg','-'])
        ensure(image.startswith(b'\xff\xd8'),'Choose an available frame.')
        d['cover']=dict(time=when,x=pos,jpeg=base64.b64encode(image).decode())
    def values(span):
        if not F:
            return []
        return [F[i] for i in grid(*span,round(1/dt)) if F[i] is not None]
    prev=0
    for a,b,n in doc.get('notes',[]):
        _clock(duration,[a,b])
        ensure(prev<=a and type(n) is int and 12<=n<=120, 'Use ordered, reviewed note labels.')
        d['notes'].append([a,b,n])
        prev=b
    if d['notes']:
        d.update(_copy(doc,'note_info'))
        d['lo']=min(x[2] for x in d['notes'])
        d['hi']=max(x[2] for x in d['notes'])
        d['longest']=max(d['notes'],key=lambda row:row[1]-row[0])
        d['highest']=[row for row in d['notes'] if row[2]==d['hi']]
    _clock(duration,doc['highlight'])
    d['highlight']=doc['highlight']
    if 'lead_in' in doc:
        _clock(duration,doc['lead_in'])
        ensure(doc['lead_in'][1]<=doc['highlight'][0],'Use an earlier phrase as the lead-in.')
        d['lead_in']=doc['lead_in']
    prev=0
    for section in doc['chapters']:
        a,b=section['range']
        _clock(duration,[a,b])
        ensure(abs(prev-a)<.0001, 'Cover the whole excerpt without overlap.')
        d['chapters'].append(dict(**_copy(section,'name','hear'),range=[a,b]))
        prev=b
    ensure(abs(duration-prev)<.0001,'Include the last phrase or label the excluded ending.')
    for kind in ('traits','marks'):
        for item in doc.get(kind,[]):
            _clock(duration,item['range'])
            row=_copy(item,'title')
            if kind=='traits':
                row.update(_copy(item,'body','aspect'))
                if 'also' in item:
                    _clock(duration,item['also'])
                    row['also']=item['also']
            d[kind].append(dict(**row,range=item['range']))
    ensure(1<=len(d['traits'])<=4, 'Choose one to four distinct audible traits with real examples.')
    if F:
        counts=Counter(math.floor(v+.5) for v in F if v is not None)
        d['count']=sum(counts.values())
        d['frequent']=counts.most_common(1)[0]
        d['hist']=dict(counts)
        if 'high_midi' in doc:
            threshold=doc['high_midi']
            ensure(type(threshold) is int and 12<=threshold<=120,'State the high-note definition.')
            total=sum(v for k,v in counts.items() if k>=threshold)
            ensure(total>0,'No reviewed time in this band. Omit the threshold.')
            bucket=[sum(n>=threshold-.5 for n in values(s['range'])) for s in d['chapters']]
            ensure(sum(bucket)==total,'Check section boundaries.')
            peak=bucket.index(max(bucket))
            d['group']=dict(high=threshold,all=total,parts=bucket,index=peak,
                            pct=round(100*bucket[peak]/total,1))
    d['highlights']=[]
    for word in doc.get('highlights',[]):
        a,b=word['range']
        _clock(duration,[a,b])
        x,y=word['focus']
        ensure(finite(x) and finite(y) and a<=x<y<=b, 'Mark a word inside its actual phrase.')
        cores=[(start,end,n) for start,end,n in d['notes'] if x<=start and end<=y]
        labels=[n for start,end,n in cores]
        sustain=max([end-start for start,end,_ in cores],default=None)
        d['highlights'].append(dict(**_copy(word,'title','hear'),range=[a,b],focus=[x,y],pitches=labels,sustain=sustain))
    for review in doc.get('discoveries',[]):
        out=_copy(review,'question','answer','hint','limit')
        kind=review['view']
        ensure(kind in ('gap','duration','pitch','level'), 'Choose the display from the comparison question.')
        samples=review['examples']
        ensure(len(samples)==2, 'This display needs two comparable examples.')
        out.update(view=kind,examples=[])
        for item in samples:
            a,b=item['range']
            x,y=item['focus']
            _clock(duration,[a,b])
            ensure(finite(x) and finite(y) and a<=x<y<=b,'The measured excerpt must be inside the replay.')
            row=dict(**_copy(item,'label'),range=[a,b],focus=[x,y])
            if kind=='gap':
                nxt=item['next']
                ensure(finite(nxt) and y<=nxt<b,'Check next syllable onset.')
                row['next']=nxt
            if kind=='level':
                ensure(len(grid(x,y,100))>=2,'Select at least two level samples.')
            if kind=='pitch':
                z=values([x,y])
                ensure(F and len(z)*dt>=max(.1,.75*(y-x))-1e-7,'Use a voiced example with sufficient reviewed data.')
            out['examples'].append(row)
        (a,b),(x,y)=sorted(k['focus'] for k in out['examples'])
        ensure(b<=x,'Avoid comparing a passage with itself.')
        d['discoveries'].append(out)
    if 'practice' in doc:
        _clock(duration,doc['practice'])
        d['practice']=doc['practice']
    if not F:
        ensure('high_midi' not in doc,'Remove the unused high-note threshold.')
    if 'labels' in doc:
        tags=doc['labels']
        ensure(isinstance(tags,dict) and all(isinstance(v,str) for v in tags.values()), 'Use brief labels.')
        d['labels']={k:tags[k] for k in ('low','high','long','common') if k in tags}
    return d,src


def publish(args, assets):
    doc=json.loads(args.review.read_text(encoding='utf8'))
    d,src=prepare(args.folder,doc)
    template=(assets/'index.html').read_text(encoding='utf8')
    for key,filename in [('__STYLE__','style.css'),('__SCRIPT__','app.js')]:
        template=template.replace(key,(assets/filename).read_text(encoding='utf8'))
    mime='video/mp4' if d['video'] else 'audio/mp4'
    url='data:'+mime+';base64,'+base64.b64encode(src.read_bytes()).decode()
    blob=json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    ensure(template.count('__DATA__')==template.count('__MEDIA__')==1,'Incomplete profile template.')
    html=template.replace('__MEDIA__',url).replace('__DATA__',blob)
    args.html.parent.mkdir(exist_ok=True,parents=True)
    with args.html.open('x',encoding='utf8') as h:
        h.write(html)
    print('Offline profile:',args.html)
