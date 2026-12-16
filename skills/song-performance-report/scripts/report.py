"""Analyze a local song and publish an offline, reviewed listening report."""
from pathlib import Path
import argparse, csv, json, math, base64, hashlib, subprocess as sp
from itertools import groupby
from harmonics import N, SR, np, estimate
from deep import enrich, finite
from study import validate_review, assemble

ROOT=Path(__file__).resolve().parent.parent
DIMS=['音高与走向','时间与咬字','强弱组织','音色与质感','乐句与技巧']
def check(test,msg):
    if not test:raise ValueError(msg)
def read(p):
    return json.loads(p.read_text(encoding='utf8'))
def save(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def hashfile(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()
def probe(p):
    a=json.loads(sp.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_format','-show_streams','-of','json',str(p)]))
    streams=a['streams']
    video=next((x for x in streams if x['codec_type']=='video' and not x.get('disposition',{}).get('attached_pic')),None)
    audio=next((x for x in streams if x['codec_type']=='audio'),None)
    check(audio,'No audio track. Submit the audible take.')
    return video,audio,a['format']
def stats(sig,lo,hi):
    # 64 ms centered analysis, 10 ms hop. Resolve no pitches across untrusted intervals.
    n=len(sig)
    for i in range(0,n,SR//100):
        x=sig[max(0,i-N//2):i+N//2]
        rms=round(10*np.log10(max(1e-12,float(np.mean(x**2)))),2)
        a=estimate(x.mean(1).astype('f8'),lo,hi) if rms>-60 else None
        yield [round(i/SR,2),rms,round(float(a[0]),3) if a is not None else None,round(float(a[1]),2) if a is not None else None]
def scan(args):
    src=args.media.resolve();d=args.folder.resolve()
    check(src.is_file() and not d.exists(),'Supply a file and an unused analysis folder.')
    check(50<=args.low<args.high<=1600,'Check the pitch search bounds.')
    v,a,fmt=probe(src)
    video=bool(v) and not args.audio_only
    check(not video or abs(float(v.get('start_time',0))-float(a.get('start_time',0)))<.15,'Check video/audio time offset and align a working copy.')
    d.mkdir(mode=0o700,parents=True)
    pcm=d/'working.f32'
    nchan=min(2,int(a['channels']))
    common=['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file','-i',str(src)]
    try:
        sp.run(common+['-map',f"0:{a['index']}",'-ac',str(nchan),'-ar',str(SR),'-f','f32le',str(pcm)],check=True)
        x=np.memmap(pcm,mode='r',dtype='<f4').reshape(-1,nchan)
        length=len(x)/SR
        check(length>=.4 and np.isfinite(x).all(),'Supply a valid musical excerpt.')
        check(np.max(np.abs(x))>.0002,'No usable signal. Check the audio track.')
        frames=list(stats(x,args.low,args.high))
        del x
    finally:
        pcm.unlink(missing_ok=True)
    for keep,rows in groupby(frames,key=lambda r:r[2]!=None):
        part=list(rows)
        if keep and len(part)<5:
            for r in part:r[2:]=[None,None]
    selected=sum(r[2]!=None for r in frames)
    with (d/'trace.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['relative_s','mix_dbfs','candidate_hz','candidate_H3_pct']);w.writerows(frames)
    # The local preview has the same edit clock and never loops.
    file=d/('media.mp4' if video else 'media.m4a')
    base=['-map',f"0:{a['index']}",'-map_metadata','-1','-map_chapters','-1','-c:a','aac','-ar','44100','-ac',str(nchan),'-b:a','192k','-movflags','+faststart']
    view=['-map',f"0:{v['index']}",'-vf',"scale='min(960,iw)':'min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,format=yuv420p",'-c:v','libx264','-preset','veryfast','-crf','21'] if video else ['-vn']
    sp.run(common+view+base+['-t',str(length),str(file)],check=True)
    v2,a2,_=probe(file)
    check(abs(float(a2['duration'])-length)<.10,'Playback clock differs. Inspect source timestamps.')
    if video:check(abs(float(v2['duration'])-length)<.18,'Video length differs. Prepare a matched audio/video copy.')
    duration=math.floor(length*1000)/1000
    log=dict(id=hashfile(src),duration=duration,video=video,rate=SR,step=.01,frames=len(frames),valid=selected,window_s=.064,
             search_hz=[args.low,args.high],media=file.name,media_hash=hashfile(file),trace_hash=hashfile(d/'trace.csv'),source_rate=int(a['sample_rate']))
    save(d/'analysis.json',log)
    dB=np.array([z[1] for z in frames]);peaks=[]
    for j in range(0,len(frames),2000):
        sub=frames[j:j+2000];valid=[r[2] for r in sub if r[2]]
        peaks.append({'from':j/100,'to':min(duration,(j+len(sub))/100),'frames':len(sub),'candidates':len(valid),
                      'level_p10_p90_dbfs':np.round(np.percentile(dB[j:j+2000],[10,90]),2).tolist(),
                      'strongest_local_s':(j+int(np.argmax(dB[j:j+2000])))/100})
    save(d/'audit.json',peaks)
    save(d/'draft.json',dict(source_id=log['id'],title=src.stem,artist='',scope='',kind=args.kind,role=args.role,headline='',summary='',sections=[],
        comparisons=[],lenses=[dict(axis=q,start=None,end=None,listen='',reason='') for q in DIMS],stage=None,expression=None,keep='',try_once='',check='',limits=''))
    from voice_profile import draft
    save(d/'profile.draft.json',draft(log['id'],duration,src.stem))
    from interpretation import draft as essay_draft
    save(d/'interpretation.draft.json',essay_draft(log['id'],duration,src.stem))
    print(f"{duration:.3f}s · {selected}/{len(frames)} candidate frames · {len(peaks)} review windows · {d}")
def need(x,*names):
    for k in names:check(isinstance(x.get(k),str) and x[k].strip(),'Missing '+k)
def cache(d,name):
    p=d/name
    check(not p.is_symlink() and p.is_file() and p.resolve().parent==d.resolve(),'Invalid analysis file: '+name)
    return p
def result(d,c,study=False):
    a=read(cache(d,'analysis.json'))
    check(a['media']==('media.mp4' if a['video'] else 'media.m4a'),'Unexpected media path.')
    cache(d,a['media'])
    cache(d,'trace.csv')
    check(c['source_id']==a['id'] and hashfile(d/a['media'])==a['media_hash'] and hashfile(d/'trace.csv')==a['trace_hash'],'Wrong recording or analysis cache.')
    need(c,'title','artist','headline','summary','scope','keep','limits')
    check(c['kind'] in ('solo','mix','stem','unknown') and c['role'] in ('self','reference'),'Specify the source type and subject.')
    dur=a['duration']
    def region(x):
        u,v=x
        check(finite(u) and finite(v) and 0<=u<v<=dur,'Bad time range '+str(x))
    def timed(r):region([r['start'],r['end']])
    end=0
    for s in c['sections']:
        timed(s);need(s,'name','listen')
        check(abs(end-s['start'])<.001,'Account for each source section, including instrumental or excluded spans.')
        end=s['end']
    check(abs(dur-end)<.001,'Missing last section. Check the full timeline.')
    if c.get('stage'):
        check(a['video'],'No visual claims from audio alone.')
        timed(c['stage']);need(c['stage'],'listen','reason')
    if c.get('expression'):
        timed(c['expression']);need(c['expression'],'listen','reason')
    check(len({r['axis'] for r in c['lenses']})==len(c['lenses']),'Choose one main example per listening axis.')
    for r in c['lenses']:
        check(r['axis'] in DIMS,'Unknown listening axis.');timed(r);need(r,'listen','reason')
    check(c['lenses'] or c['comparisons'],'A report needs evidence to replay.')
    if c.get('try_once'):need(c,'check')
    if c.get('practice'):
        need(c,'try_once','check')
        region(c['practice'])
        check(.4-1e-9<=c['practice'][1]-c['practice'][0]<=25+1e-9,'Use a short, complete phrase for practice.')
    if c.get('anchor'):region(c['anchor'])
    check(0<=c.get('poster',0)<dur,'Poster outside take.')
    with (d/'trace.csv').open() as f:rows=list(csv.DictReader(f))
    # Never draw a mix candidate as a singer. Use only reviewed, externally supplied contours.
    pitch={}
    if c.get('contour'):
        check(Path(c['contour']).suffix.lower()=='.csv','Supply a CSV contour.')
        path=(d/c['contour']).resolve()
        check(path.is_relative_to(d.resolve()),'Keep reviewed contours in the working directory.')
        seen=set()
        with path.open(encoding='utf-8-sig') as h:
            reader=csv.DictReader(h)
            check(reader.fieldnames==['source_s','f0_hz'],'Use a reviewed two-column contour, never raw film measurements.')
            for z in reader:
                t=float(z['source_s']);key=round(t*200)
                check(abs(t*200-key)<1e-4 and 0<=t<dur and key not in seen,'Use 5 ms source-time trace with unique timestamps.')
                seen.add(key)
                if z['f0_hz']:
                    hz=float(z['f0_hz']);check(30<hz<2200,'Invalid frequency')
                    pitch[key]=round(69+12*math.log2(hz/440),3)
    levels=np.array([float(z['mix_dbfs']) for z in rows])
    check(len(levels)==a['frames'] and np.isfinite(levels).all(),'Invalid trace.')
    if study:validate_review(c,a,d,pitch,region)
    enrich(c,a,pitch,rows,levels,region)
    if study:assemble(c,a,pitch,levels)
    elif c.get('study'):c.pop('study')
    # Bucket edges are spaced uniformly in *seconds*, exactly as in the player.
    edges=np.rint(np.linspace(0,dur*100,min(1080,len(rows))+1)).astype(int)
    edges[-1]=len(rows)
    c['wave']=[round(float(np.quantile(levels[i:max(i+1,j)],.65)),2) for i,j in zip(edges,edges[1:])]
    for q in c['comparisons']:
        need(q,'tab','question','detail','prompt')
        check(len(q['items'])==2 and q['mode'] in ('pitch','level','listen'),'Choose two examples with a clear listening question.')
        if 'ask' in q:
            need(q,'ask')
            check(len(q['answers'])==4 and all(isinstance(s,str) and s.strip() for s in q['answers']),'Give a response for A, B, both and unsure.')
        spans=[]
        for r in q['items']:
            need(r,'label','insight')
            timed(r);region(r['focus'])
            u,v=r['focus'];spans.append((u,v))
            check(r['start']<=u<v<=r['end'] and r['end']-r['start']<=40,'Focus must sit inside a short replay.')
            r['step']=c['pitch_step'] if q['mode']=='pitch' else .01
            r['origin']=round(r['start']/r['step'])*r['step']
            check(v-u>=.05-1e-9,'Choose an audible focus of at least 50 ms.')
            if q['mode']=='pitch':
                r['values']=c['pitch_MIDI'][round(r['start']/r['step']):round(r['end']/r['step'])]
                inside=[pitch[i] for i in range(round(u*200),round(v*200)) if i in pitch]
                check(len(inside)>=max(5,math.ceil((v-u)*.5/r['step']-1e-9)),'Insufficient reviewed pitch in focus. Use listen mode.')
            if q['mode']=='level':r['values']=np.round(levels[round(r['start']*100):round(r['end']*100)],1).tolist()
        (u,v),(r,s)=sorted(spans);check(v<=r,'Choose non-overlapping focus excerpts.')
    for k in ['source_id','contour']:c.pop(k,None)
    c['duration']=dur;c['video']=a['video']
    return c,a
def build(args):
    if args.layout is None:
        spec=read(args.review)
        args.layout='interpretation' if spec.get('format')=='interpretation/1' else ('profile' if 'judgment' in spec else 'deep')
    if args.layout=='interpretation':
        from interpretation import publish
        return publish(args, ROOT/'assets'/'interpretation')
    if args.layout=='profile':
        from voice_profile import publish
        return publish(args, ROOT/'assets'/'profile')
    d=args.folder;c=read(args.review)
    check(not args.html.exists(),'Choose an unused output filename.')
    c,a=result(d,c,args.layout=='study')
    if args.layout=='study':
        from window_check import crosscheck, band_power
        crosscheck(c, args.check_source, a)
        band_power(c, args.check_source, a)
    if args.layout=='compact':
        template=(ROOT/'assets/listen.html').read_text(encoding='utf8')
    else:
        assets=ROOT/'assets'/('study' if args.layout=='study' else 'portrait')
        template=(assets/'index.html').read_text(encoding='utf8')
        for key,filename in [('__STYLE__','style.css'),('__SCRIPT__','app.js')]:
            check(template.count(key)==1,'Missing '+key)
            template=template.replace(key,(assets/filename).read_text(encoding='utf8'))
    blob=json.dumps(c,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    file=d/a['media']
    url=('data:video/mp4' if a['video'] else 'data:audio/mp4')+';base64,'+base64.b64encode(file.read_bytes()).decode()
    check(template.count('__DATA__')==1 and template.count('__MEDIA__')==1,'Incomplete template')
    html=template.replace('__MEDIA__',url).replace('__DATA__',blob)
    args.html.parent.mkdir(exist_ok=True,parents=True)
    with args.html.open('x',encoding='utf8') as f:f.write(html)
    print('Offline report:',args.html)
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('scan')
    p.add_argument('media',type=Path);p.add_argument('folder',type=Path)
    p.add_argument('--low',type=float,default=80);p.add_argument('--high',type=float,default=860)
    p.add_argument('--kind',choices=['solo','mix','stem','unknown'],default='unknown')
    p.add_argument('--role',choices=['self','reference'],default='self');p.add_argument('--audio-only',action='store_true')
    b=sub.add_parser('build')
    b.add_argument('folder',type=Path);b.add_argument('review',type=Path);b.add_argument('html',type=Path)
    b.add_argument('--check-source',type=Path,help='Original file for optional study window sensitivity checks')
    b.add_argument('--layout',choices=['interpretation','profile','deep','compact','study'],help='Auto-detect authored interpretation, profile or legacy portrait. Select compact or study explicitly.')
    x=cli.parse_args()
    try: scan(x) if x.cmd=='scan' else build(x)
    except (ValueError,KeyError,OSError,TypeError,IndexError,AttributeError,sp.CalledProcessError) as err:cli.error(str(err))
if __name__=='__main__':main()
