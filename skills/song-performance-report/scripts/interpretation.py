"""An authored performance essay. Compile listening experiments and original-time figures."""
import base64
import html
import io
import json
import math
import subprocess
import wave

import numpy as np
from scipy import signal
from deep import ensure, finite, words
from study import digest, grid
from voice_profile import _clock, _contour, _media

RATE = 24000
COLORS = ['#1255b5', '#00847e', '#b65d21', '#667597']
FONT = 'Arial, PingFang SC, Noto Sans CJK SC, sans-serif'


def draft(source_id, duration, title):
    return dict(format='interpretation/1', source_id=source_id, artist='', title=title, version='',
                edition='', question='', reading='', limits='', alternative='', test='',
                sections=[dict(title='', section='', range=[0, duration], lead='',
                    paragraphs=[['', '']], clips=[dict(label='', span=[0, duration])],
                    closing='', figures=[])])


def render_wave(samples):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as f:
        f.setparams((1, 2, RATE, 0, 'NONE', 'NONE'))
        f.writeframes(np.round(np.clip(samples, -1, 1)*32767).astype('<i2').tobytes())
    return 'data:audio/wav;base64,'+base64.b64encode(buf.getvalue()).decode()


def samples(path, duration):
    # A mono input should remain at unity gain. Preserve both channels for stereo and average explicitly.
    n = int(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-select_streams',
        'a:0','-show_entries','stream=channels','-of','csv=p=0',str(path)]).strip().strip(b','))
    n = min(n,2)
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-nostdin', '-protocol_whitelist',
        'file', '-i', str(path), '-map', '0:a:0', '-vn', '-t', str(duration), '-ar', str(RATE),
        '-ac', str(n), '-f', 'f32le', '-'])
    x = np.frombuffer(raw, '<f4').reshape(-1,n).mean(1,dtype=np.float64)
    ensure(abs(len(x)/RATE-duration) < .06 and np.isfinite(x).all(), 'Check source and decoded audio clocks.')
    return x


def segment(x, span):
    a, b = span
    return x[round(a*RATE):round(b*RATE)]


def arrival(points, target, step, tolerance=.30, hold=.05):
    """First complete in-band run. A missing sample breaks the run."""
    count = 0
    required = math.ceil(hold/step-1e-8)
    for i,(_,v) in enumerate(points):
        count = count+1 if v is not None and abs(v-target)<=tolerance+1e-8 else 0
        if count == required:
            return round((i+1-required)*step,6)
    return None


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def experiment(x, clip):
    """Render a named, disclosed intervention. Never resynthesize the voice."""
    if 'tones' in clip:
        ensure('span' not in clip and 'cut' not in clip, 'Use an independent tone illustration.')
        notes = clip['tones']
        ensure(1 <= len(notes) <= 64, 'Check the tone sequence.')
        out = np.zeros(round(30*RATE))
        prev = 0
        for t, u, pitch in notes:
            ensure(all(map(finite, [t,u,pitch])) and prev <= t < u <= 30 and u-t >= .04
                   and 24 <= pitch <= 96, 'Check timing and range of discrete tones.')
            y = segment(out, [t,u])
            time = np.arange(len(y))/RATE
            phase = time*2*np.pi*440*2**((pitch-69)/12)
            y[:] = (.26*np.sin(phase)+.05*np.sin(2*phase))*np.clip(np.minimum(time,u-t-time)/.017,0,1)
            prev = u
        return out[:round(prev*RATE)], '示意音'
    _clock(len(x)/RATE, clip['span'])
    y = segment(x,clip['span'])
    if 'cut' in clip:
        a,b = clip['span']
        _clock(len(x)/RATE,clip['cut'])
        i,j = clip['cut']
        ensure(a < i < j < b-.020 and j-i > .020, 'Put the edit inside the excerpt.')
        L = round(.020*RATE)
        e = np.linspace(0,1,L)
        i,j = round(i*RATE)-round(a*RATE),round(j*RATE)-round(a*RATE)
        return np.r_[y[:i],y[i:i+L]*(1-e)+y[j:j+L]*e,y[j+L:]], '剪辑'
    return y, '原段'


def compare(x, pair):
    """Display shared contrast and two references. Matching scales the whole mix."""
    ensure(len(pair) == 2, 'A comparison needs exactly two excerpts.')
    a,b = pair
    for c in pair:
        _clock(len(x)/RATE, c)
    ensure(a[1]<=b[0] or b[1]<=a[0], 'Use distinct non-overlapping comparison excerpts.')
    ensure(abs((a[1]-a[0])-(b[1]-b[0]))<.00005, 'Match the two window lengths.')
    parts = [segment(x, c).copy() for c in pair]
    for y in parts:
        ensure(len(y) >= RATE*.08 and rms(y) > 1e-6, 'Choose audible excerpts.')
        fade = np.linspace(0,1,round(.006*RATE))
        y[:len(fade)] *= fade
        y[-len(fade):] *= fade[::-1]
        y /= rms(y)
    scale = min(.16, .94/max(np.max(abs(y)) for y in parts))
    return [y*scale for y in parts]


def e(value):
    return html.escape(str(value),quote=True)


def cursor(a,b,x,y,w,h):
    return (f'<line class="playhead" data-begin="{a}" data-limit="{b}" data-x="{x}" data-width="{w}" '
            f'x1="{x}" x2="{x}" y1="{y}" y2="{y+h}" stroke="#bf5e29" stroke-width="2.5" opacity="0"/>')


def point(x,y):
    return f'{x:.2f},{y:.2f}'


def label(x,y,text,size=17,color='#4a5e77',anchor='start',weight=500):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-weight="{weight}" '
            f'font-family="{FONT}" fill="{color}" font-size="{size}">{e(text)}</text>')


def rule(x,y,x1,y1,color='#d1dce6',weight=1):
    return f'<path d="M{point(x,y)} L{point(x1,y1)}" stroke="{color}" stroke-width="{weight}"/>'


def trace(points, color, w=2.2, fill='none'):
    return (f'<path d="{points}" stroke="{color}" fill="{fill}" stroke-width="{w}" '
            'stroke-linejoin="round" stroke-linecap="round"/>')


def svg(h, desc, body):
    return f'<svg role="img" aria-label="{e(desc)}" viewBox="0 0 756 {h}">{body}</svg>'


def box(x,y,w,h,ink,r=2):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{ink}"/>'


def note(q):
    k = round(q)
    return ('C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B')[k%12]+str(k//12-1)


class Essay:
    def __init__(self, folder, doc, source):
        self.doc = doc
        info = json.loads((folder/'analysis.json').read_text(encoding='utf8'))
        self.duration = info['duration']
        ensure(doc['format']=='interpretation/1' and doc['source_id']==info['id'], 'Check the editorial draft against this take.')
        words(doc,'artist','title','version','edition','question','reading','limits','alternative','test')
        self.has_video = info['video']
        src = _media(folder, 'media.mp4' if info['video'] else 'media.m4a', info['media_hash'])
        if source is not None:
            ensure(digest(source)==info['id'], 'The supplied measurement source differs from this scan.')
        self.path = source or src
        self.x = samples(self.path, self.duration)
        ensure(len(self.x) >= round(self.duration*RATE), 'Decode the entire take before building.')
        self.pitch,self.step = _contour(folder,doc.get('track'),info['id'],self.duration)
        self.clips = []
        self.pairs = []
        self.calculated = []
        self.cache = {}

    def listen(self, clip):
        words(clip,'label')
        if 'match' in clip:
            ensure(not any(k in clip for k in ('tones','cut','span')), 'Use a separate matched pair.')
            for span in clip['match']:
                _clock(self.duration,span)
            parts = compare(self.x,clip['match'])
            k = len(self.pairs)
            self.pairs.append(dict(spans=clip["match"],seconds=len(parts[0])/RATE, audio=[render_wave(y) for y in parts]))
            return (f'<div class="blind" data-k="{k}"><b>{e(clip["label"])}</b>'
                    '<button data-choice="0">听 A</button><button data-choice="1">听 B</button>'
                    '<button class="reveal">看顺序</button><button class="shuffle">重排</button>'
                    '<span aria-live="polite"></span></div>')
        if 'span' in clip:
            _clock(self.duration,clip['span'])
            ensure(clip['span'][1]-clip['span'][0]>=.05,'Provide a playable phrase.')
        y,kind = experiment(self.x,clip)
        k = len(self.clips)
        d = dict(label=clip['label'],kind=kind,span=clip.get('span'),duration=len(y)/RATE)
        if kind != '原段':
            d['sound'] = render_wave(y)
        self.clips.append(d)
        return (f'<button class="clip" data-id="{k}"><i></i>{e(clip["label"])}'
                f'<small>{kind}　{d["duration"]:.1f}s</small></button>')

    def pitches(self,a,b):
        ensure(self.pitch,'Pitch figures require an approved track. Choose another illustration.')
        return [(k*self.step, self.pitch[k]) for k in grid(a,b,round(1/self.step))]

    def pitch_line(self, a,b,x,y,ink,w=2.4):
        points = ''
        verb = 'M'
        for t,q in self.pitches(a,b):
            if q is None:
                verb = 'M'
                continue
            points += verb+point(x(t),y(q))
            verb = 'L'
        return trace(points,ink,w) if points else ''

    def trajectories(self,f):
        rows = f['rows']
        low,high = f['scale']
        ensure(all(map(finite,[low,high])) and low < high and 1 <= len(rows) <= 4, 'Use comparable vertical axes.')
        height = 158 if len(rows)==1 else 113
        g = ''
        for i,r in enumerate(rows):
            _clock(self.duration,r['span'])
            a,b = r['span']
            top = 35+i*(height+57)
            ink = COLORS[i]
            ref = r.get('relative',0)
            x = lambda t: 64+678*(t-a)/(b-a)
            y = lambda q: top + height*(high-(q-ref))/(high-low)
            g += label(4,top-12,r['name'],18,ink,'start',700)
            g += label(743,top-12,f'{a:g} – {b:g} s',16,'#526981','end')
            for q,txt in f['grid']:
                g += rule(64,y(q+ref),742,y(q+ref))+label(49,y(q+ref)+5,txt,15,'#4a657f','end')
            if 'relative' in r:
                ensure(finite(ref),'Choose a note reference.')
            marks = list(r.get('marks',[]))
            if r.get('arrival'):
                ensure('relative' in r,'Choose an explicit target for the arrival comparison.')
                times = [arrival(self.pitches(a,b),ref,self.step,tol) for tol in (.20,.30,.50)]
                ensure(times[1] is not None, 'No continuous 50 ms arrival in this window.')
                self.calculated.append(dict(window=[a,b],arrival_seconds=times))
                marks.append([a+times[1],str(round(1000*times[1]))+' ms'])
            for t,txt in marks:
                ensure(a<=t<=b, 'Place each marker in the correct phrase.')
                g += rule(x(t),top,x(t),top+height,'#c9d8e1')
                g += label(x(t),top+height+19,txt,16,ink,'middle',700)
            vals = [q-ref for _,q in self.pitches(a,b) if q is not None]
            ensure(vals and min(vals)>=low and max(vals)<=high,'Expand scale to fit reviewed pitch.')
            g += self.pitch_line(a,b,x,y,ink,3)+cursor(a,b,64,top,678,height)
        return svg(len(rows)*(height+57)+7,f['title'],g)

    def parallels(self,f):
        """Compare two reviewed ending notes per row with measured medians."""
        g = ''
        ensure(len(f['labels'])==3 and f['rows'],'Give the note comparison three headers and paired rows.')
        for i,t in enumerate(f['labels']):
            g += label([1,286,666][i],21,t,16,'#48627d','start' if i<2 else 'middle',700)
        for i,row in enumerate(f['rows']):
            ensure(len(row)==2,'Choose two note windows.')
            qs = []
            top = 37+63*i
            for k,(name,a,b) in enumerate(row):
                _clock(self.duration,[a,b])
                pts = self.pitches(a,b)
                q = [z for _,z in pts if z is not None]
                ensure(len(q)>=max(5,.6*len(pts)), 'Need a supported note for each ending.')
                med = float(np.median(q))
                hz = 440*2**((med-69)/12)
                qs.append(med)
                x = [3,288][k]
                g += label(x,top+29,name,24,COLORS[k],'start',700)
                g += label(x+83,top+28,f'{note(med)}  ·  {hz:.1f} Hz',18,'#192e49')
                self.calculated.append([name,a,b,round(med,3),round(hz,2)])
            ensure(len(qs)==2,'Supply two note windows.')
            g += label(667,top+28,f'{qs[1]-qs[0]:+.1f}',22,COLORS[0],'middle',700)
            g += rule(0,top+49,756,top+49)
        return svg(35+len(f['rows'])*63,f['title'],g)

    def overview(self, f):
        g = ''
        x = lambda t: 69+671*t/self.duration
        for t,txt in f.get('marks',[]):
            ensure(finite(t) and 0<=t<=self.duration,'Check event position.')
            g += rule(x(t),31,x(t),294,'#c2d2df')+label(x(t),22,txt,16,'#304f75','middle',700)
        ensure(finite(f['tick']) and f['tick']>=self.duration/20,'Use readable tick spacing.')
        for t in np.arange(0,self.duration,f['tick']):
            g += label(x(t),318,f'{t:g}s',16,'#557089','middle')
        g += label(1,76,'听感',17,COLORS[1])+label(1,166,'音高',17,COLORS[0])+label(1,258,'电平',17,'#657891')
        for l in [112,210,292]:
            g += rule(67,l,742,l)
        if 'reading' in f:
            ensure(len(f['reading'])>=2, 'Use two or more authored listening marks or omit the line.')
            prev = -1
            line = ''
            for t,v in f['reading']:
                ensure(finite(t) and finite(v) and prev<t<=self.duration and t>=0 and 0<=v<=1,'Check subjective landmarks.')
                line += ('L' if line else 'M')+point(x(t),112-76*v)
                prev = t
            g += trace(line,COLORS[1],3.3)
        else:
            g += label(72,74,'沿时间线听原句，留意自己的感受。')
        if self.pitch:
            q = [v for v in self.pitch if v is not None]
            lo,hi = min(q),max(q)
            g += self.pitch_line(0,self.duration,x,lambda v:205-(v-lo)*78/max(hi-lo,1),COLORS[0],2.5)
        else:
            g += label(72,165,'没有可靠的主唱轨迹，保留原段听辨。')
        for a in np.linspace(0, self.duration, 235,endpoint=False):
            v = rms(segment(self.x,[a,a+self.duration/235]))
            g += rule(x(a),292,x(a),292-65*min(1,v/.40),'#899fb9',1.65)
        return svg(326,f['title'],g+cursor(0,self.duration,69,30,671,264))


    def pulse(self,f):
        """Evaluate persistence under several analysis choices, with no stem attribution."""
        a,beat,n,split = f['start'],f['beat'],f['count'],f['split']
        ensure(finite(beat) and beat>=.1 and type(n) is int and 1<n<=64 and 0<split<n, 'Check pulse grid.')
        _clock(self.duration,[a-.04,a+n*beat+.04])
        values = []
        for lo,hi in [(32,78),(28,80),(35,72)]:
            low = signal.sosfiltfilt(signal.butter(6,[lo,hi],fs=RATE,btype='bandpass',output='sos'), self.x)
            for offset in (0,-.04,.04):
                t = a+np.arange(n+1)*beat+offset
                db = [20*math.log10(max(rms(segment(low,[s,u])),1e-8)) for s,u in zip(t,t[1:])]
                values.append([sum(q>-32 for q in db[:split]),sum(q>-32 for q in db[split:])])
                if len(values)==1:
                    main = db
        self.calculated.append(dict(pulse_counts=values,db=[round(x,1) for x in main]))
        g = ''
        for k in (-20,-32,-45,-55):
            y = 25+3.5*(-k-18)
            g += label(48,y+5,str(k),16,anchor='end')+rule(57,y,750,y)
        for i,v in enumerate(main):
            x = 58+690*i/n
            g += box(x,172-3.5*np.clip(v+60,0,42),690/n*.78,3.5*np.clip(v+60,0,42),COLORS[int(i>=split)])
            if i%max(1,math.ceil(n/8))==0:
                g += label(x,203,f'{a+beat*i:.1f}',16)
        mid = 58+690*split/n
        g += rule(mid,20,mid,180,'#a35623',2)+label(mid,16,f'{a+beat*split:.2f} s',17,'#a35623','middle',700)
        return svg(212,f['title'],g+cursor(a,a+n*beat,58,22,690,155))

    def spectrum(self,f):
        """Matched 60 ms windows on the accepted contour, peaks near partials 1 to 8."""
        rows = f['rows']
        ensure(len(rows)==2 and self.pitch,'Choose two reviewed excerpts.')
        g = ''
        ensure(abs(np.diff(rows[0]['span'])[0]-np.diff(rows[1]['span'])[0])<.0001, 'Match the vowel durations.')
        for k,r in enumerate(rows):
            a,b=r['span']
            _clock(self.duration,[a,b])
            ensure(b-a>=.12 and b-a<=10 and a>=.03 and b+.03<=self.duration,'Use supported vowel windows.')
            vals = []
            pts = self.pitches(a,b)
            for t,q in pts:
                if q is None:
                    continue
                y = segment(self.x,[t-.03,t+.03])
                S = abs(np.fft.rfft(y*np.hanning(len(y)),6144))**2
                hz = 440*2**((q-69)/12)
                centers = np.round(hz*np.arange(1,9)*6144/RATE).astype(int)
                ensure(centers[-1]+3<=len(S),'The upper partial exceeds the measuring range.')
                vals.append([max(S[c-2:c+3]) for c in centers])
            ensure(len(vals) >= .75*len(pts),'Choose a clearer vowel for a spectral comparison.')
            mean = np.mean(vals,axis=0)
            ensure(sum(mean)>0,'Check the audio level.')
            share = mean/sum(mean)*100
            self.calculated.append(dict(span=r['span'],h3_8=round(float(sum(share[2:])),2)))
            g += label(10+380*k,22,r['name']+'   '+f'{sum(share[2:]):.1f}%',19,COLORS[k],'start',700)
            for h,v in enumerate(share):
                x = 10+91*h
                if k==0:
                    g += label(x+33,203,str(h+1),16,anchor='middle')
                g += box(x+33*k,175-1.37*v,27,1.37*v,COLORS[k])
        return svg(209,f['title'],g+rule(7,176,747,176))

    def photos(self, f):
        ensure(self.has_video and 1<=len(f['rows'])<=4,'Only use visible, authorized footage.')
        out = '<div class="photos">'
        for t,caption in f['rows']:
            ensure(finite(t) and 0<=t<self.duration,'Check frame time.')
            if t not in self.cache:
                frame = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file',
                    '-ss',str(t),'-i',str(self.path),'-frames:v','1','-q:v','2','-f','image2pipe','-vcodec','mjpeg','-'])
                ensure(frame.startswith(b'\xff\xd8'),'Review the frame near the cut.')
                self.cache[t] = base64.b64encode(frame).decode()
            out += ('<div><img alt="'+e(caption)+'" src="data:image/jpeg;base64,'+self.cache[t]+
                    f'"><span>{t:.2f} s　{e(caption)}</span></div>')
        return out+'</div>'

    def figure(self,f):
        kind = f['type']
        words(f,'title','caption')
        registry = dict(photos=self.photos, paths=self.trajectories, endings=self.parallels,
                        overview=self.overview,pulse=self.pulse,partials=self.spectrum)
        ensure(kind in registry,'Unknown illustration.')
        body = registry[kind](f)
        return (f'<figure class="{kind}"><h3>{e(f["title"])}</h3>{body}'
                f'<figcaption>{e(f["caption"])}</figcaption></figure>')

    def chapter(self,s,k,n):
        words(s,'section','closing')
        if k:
            words(s,'title','lead')
        _clock(self.duration,s['range'])
        a,b = s['range']
        ensure(s['paragraphs'] and s['clips'], 'Explain a musical relationship and provide playback.')
        paras = ''
        for head,body in s['paragraphs']:
            ensure(isinstance(head,str) and head.strip() and isinstance(body,str) and body.strip(),'Add a listening argument.')
            paras += f'<p><strong>{e(head)}</strong>{e(body)}</p>'
        figs = ''.join(self.figure(f) for f in s.get('figures',[]))
        listen = ''.join(self.listen(c) for c in s['clips'])
        ensure(any('span' in c and 'cut' not in c and c['span'][0]<b and c['span'][1]>a
                   for c in s['clips']), 'Include the actual phrase beside any simulation.')
        d = self.doc
        title = e(s.get('title',''))
        cls = 'page' if k else 'page cover'
        extra = ''
        if not k:
            title = e(d['question'])
            extra = f'<div class="work">{e(d["artist"])}　《{e(d["title"])}》<em>{e(d["version"])}</em></div>'
        if k==n-1:
            paras += ''.join('<p><strong>'+head+'</strong>'+e(d[key])+'</p>' for head,key in
                  [('另一种解释','alternative'),('怎样检验','test'),('材料边界','limits')])
        return f"""<section id="s{k}" class="{cls}">
            <header><b><span>DRIFTER</span>　音乐细读　 /　 {e(d['edition'])}</b><span>{e(s['section'])}　 {k+1:02d}</span></header>
            {extra}<h1>{title}</h1><div class="lead">{e(d['reading'] if not k else s['lead'])}</div>
            <div class="clips">{listen}</div>{figs}
            <article>{paras}</article><aside>{e(s['closing'])}</aside>
            <footer><span>{e(d['artist'])}　/　{e(d['title'])}　 ·　{a:g} – {b:g} s</span>
            <span>{k+1:02d}　/　{n:02d}</span></footer></section>"""

    def render(self,assets):
        d=self.doc
        sections=d['sections']
        ensure(len(sections)>=2, 'Develop the reading, then test it.')
        ensure(len({s['section'] for s in sections})==len(sections),'Give the reader distinct section names.')
        body = ''.join(self.chapter(s,k,len(sections)) for k,s in enumerate(sections))
        # Keep the sample clock even on long takes. Avoid codec padding on short cues.
        audio = render_wave(self.x)
        meta = json.dumps(dict(clips=self.clips,pairs=self.pairs,measurements=self.calculated,
                 duration=self.duration,origin=d['source_id'][:12]),allow_nan=False,ensure_ascii=False).replace('<',r'\u003c')
        index = ''.join(f'<a href="#s{k}">{k+1:02d}　{e(s["section"])}</a>' for k,s in enumerate(sections))
        return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>{e(d['artist'])} · {e(d['title'])} | DRIFTER</title>
        <style>{(assets/'style.css').read_text(encoding='utf8')}</style></head>
        <body><main>{body}</main>
        <nav hidden>{index}</nav><div id="dock">
        <button id="index" aria-expanded="false">目录</button><button id="toggle">听全段</button>
        <button id="restart">重听</button><div id="info" aria-live="polite">按章节听，也可以从头听</div>
        <input aria-label="播放位置" id="seek" type="range" value="0" min="0" max="1000">
        <button id="speed">1×</button><button id="print">存 PDF</button></div>
        <audio id="src" preload="auto" src="{audio}"></audio><audio id="lab"></audio>
        <script type="application/json" id="data">{meta}</script>
        <script>{(assets/'app.js').read_text(encoding='utf8')}</script></body></html>"""

def publish(args,assets):
    doc = json.loads(args.review.read_text(encoding='utf8'))
    book = Essay(args.folder,doc,args.check_source)
    out = book.render(assets)
    args.html.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with args.html.open('x',encoding='utf8') as h:
        h.write(out)
    print('Offline listening essay:',args.html)
