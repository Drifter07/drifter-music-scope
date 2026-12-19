#!/usr/bin/env python3
"""Render one continuous reviewed performance from a bilingual cue sheet and an aligned measures CSV."""
import argparse
import json
import re
from insets import widget
from types import SimpleNamespace
from scipy.ndimage import gaussian_filter1d
from gold import (np, cv2, sp, Path, GoldScore, W, WIDTH, RATE, text, GOLD, GLOW, PAPER, BRASS, BLUE, mask3,
                  note, line, label, paste, logomark, fit, ramp, color, ease, clamp)

FPS=25
DARK=(9,10,14)
PEARL=(250,240,218)
MUTED=(188,184,180)

def require(value, message):
    if not value:
        raise ValueError(message)

def check_voice(c):
    """Check the fields actually displayed, including sheets from local templates."""
    lang=c.lang
    names={s.strip().casefold() for s in re.split(r'[×、&/,，]',c.artist)}
    names.add(c.artist.strip().casefold())
    for card in c.cards:
        if 'lead' in card:
            lead=card['lead'].get(lang)
            require(isinstance(lead,str) and lead.strip(),'Supply a localized lead name.')
            names.add(lead.strip().casefold())
    pairs=[]
    if 'tones' in c.meta:
        prev=0
        for tone in c.meta['tones']:
            a,b=tone['at'],tone['until']
            require(prev<=a<b<=c.b,f'Check tones order and duration at {a}.')
            prev=b
            pair=tone.get(lang)
            require(isinstance(pair,list) and len(pair)==2 and
                    all(isinstance(v,str) and v.strip() for v in pair),
                    f'Provide perceived register and resonance in {lang} at {a}.')
            pairs.append(pair)
    else:
        pairs=[k[lang][3:] for k in c.cards]
    misplaced=[str(i) for i,pair in enumerate(pairs,1)
               if any(v.strip().casefold() in names for v in pair)]
    require(not misplaced,'Singer in register/resonance fields at entries '+', '.join(misplaced)+
            '. Move names to lead and use reviewed voice cues or an em dash.')

def voice_at(c,card,t,air):
    blank=('—','—')
    if air or any(a<=t<b for k in ('overlap','mute_pitch') for a,b in c.meta.get(k,[])):
        return blank
    if 'tones' not in c.meta:
        return tuple(card[c.lang][3:]) if t<card.get('until',c.b) else blank
    if not any(a<=t<b for a,b,_ in c.lyric):
        return blank
    return next((tuple(k[c.lang]) for k in c.meta['tones'] if k['at']<=t<k['until']),blank)


def check_edit(meta):
    end=meta['duration']
    last=-1
    camera=meta.get('camera',[])
    require(not camera or camera[0][0]==0,'Start camera at zero.')
    for row in camera:
        require(len(row)==4 or (len(row)==5 and row[4]=='cut'),'Invalid camera keyframe.')
        t,x,y,width=row[:4]
        require(last<t<=end and 0<=x<=1 and 0<=y<=1 and 0<width<=1,'Check camera order and crop.')
        last=t
    last=0
    for a,b,ref in meta.get('freezes',[]):
        require(last<=a<b<=end and 0<=ref<=a and all(abs(v*FPS-round(v*FPS))<1e-6 for v in (a,b,ref)),
                'Use ordered, frame-aligned stills with a reference at or before the start.')
        last=b
    audio=meta.get('audio',{})
    require(isinstance(audio,dict) and set(audio)<={'gain_db','fade_in','fade_out'} and
            all(type(x) in (int,float) and np.isfinite(x) for x in audio.values()),'Check audio fields.')
    fi,fo=audio.get('fade_in',0),audio.get('fade_out',0)
    require(fi>=0 and fo>=0 and fi+fo<=end,'Fades cannot overlap or exceed the edit.')


def framing(meta,card,t):
    camera=meta.get('camera',[])
    if not camera:
        return (*card.get('focus',[.5,.5]),1.)
    previous=camera[0]
    for row in camera[1:]:
        if t<row[0]:
            ratio=0 if len(row)==5 else (t-previous[0])/(row[0]-previous[0])
            return tuple(a+(b-a)*ratio for a,b in zip(previous[1:4],row[1:4]))
        previous=row
    return tuple(previous[1:4])


def visible_notes(notes,overlap):
    """Do not let the gold blocks or MIDI bridge an unidentified singer."""
    for a,b,key in notes:
        for start,end in overlap:
            if start>=b:
                break
            if end<=a:
                continue
            if start-a>=.04-1e-9:
                yield (a,start,key)
            a=max(a,end)
        if b-a>=.04-1e-9:
            yield (a,b,key)


def load(source, csv, sheet, lang):
    meta=json.loads(sheet.read_text(encoding='utf-8'))
    start,duration=meta['start'],meta['duration']
    require(source.is_file() and start>=0 and .4<=duration<=600, 'Use a local clip of 0.4 to 600 seconds.')
    require(abs(duration*FPS-round(duration*FPS))<1e-6,'Duration must be a whole number of 25 fps frames.')
    check_edit(meta)
    arr=np.genfromtxt(csv,delimiter=',',names=True,encoding='utf-8')
    t=arr['source_s']-start
    require(len(t)==round(duration*200) and np.allclose(t,np.arange(len(t))/200,atol=2e-5,rtol=0),
            'Use the 5 ms measure.py table for exactly this cut, in source order.')
    t=np.arange(len(t))/200
    f=arr['f0_hz'].copy()
    power=np.column_stack([arr[f'h{k}_power'] for k in range(1,9)])
    notes=meta.get('notes',[])
    air=meta.get('breaths',[])
    overlap=meta.get('overlap',[])
    lyric=[(a,b,zh if lang=='zh' else en) for a,b,zh,en in meta['lyrics']]
    for key,rows in [('notes',notes),('lyrics',lyric),('breaths',air),('overlap',overlap),('mute_pitch',meta.get('mute_pitch',[]))]:
        prev=0
        for a,b,*_ in rows:
            require(prev<=a<b<=duration,f'Check {key} order or duration at {a}')
            prev=b
    for a,b,n in notes:
        require(isinstance(n,int) and 12<=n<=120 and b-a>=.04,'Check MIDI notes')
    notes=list(visible_notes(notes,overlap))
    for a,b in air+overlap+meta.get('mute_pitch',[]):
        f[(t>=a)&(t<b)]=np.nan
    require(np.all(np.isnan(f)|((f>=40)&(f<=2000))),'F0 must be in Hz or empty.')
    power[~np.isfinite(f)]=0
    require(np.isfinite(power).all() and (power>=0).all(),'Recheck harmonic powers.')
    arc=meta['tension']
    if arc:
        require(len(arc)>=2 and arc[0][0]==0 and arc[-1][0]==duration and
                all(0<=v<=1 for _,v in arc) and all(p[0]<q[0] for p,q in zip(arc,arc[1:])),
                'Use ordered relative tension points from 0 to the end.')
    else:
        require(arc==[] and meta.get('peak') is None and not meta.get('points'),
                'For an unreviewed tension lane, use [] and omit peak and points.')
    peak=meta.get('peak')
    if peak is not None:
        require((peak,1) in [tuple(z) for z in arc] and sum(z[1]==1 for z in arc)==1 and
                any(a<=peak<b for a,b,_ in lyric),'Anchor one reviewed maximum of 1 to a sung syllable.')
        require(abs(peak*FPS-round(peak*FPS))<1e-6,'Align the peak with a display frame.')
    cards=meta['cards']
    require(cards and cards[0]['at']==0 and all(0<=k['at']<duration for k in cards) and
            all(a['at']<b['at'] for a,b in zip(cards,cards[1:])), 'Order cue cards from 0.')
    for j,k in enumerate(cards):
        end=cards[j+1]['at'] if j+1<len(cards) else duration
        require(k['at']<k.get('until',end)<=end,
                'A card must end after its start and no later than the next card or clip end.')
        sizes=(3,5) if 'tones' in meta else (5,)
        require(len(k[lang]) in sizes and all(isinstance(v,str) and v.strip() for v in k[lang]),
                'Give a heading and two lines. Without tones, also supply register and resonance.')
        focus=k.get('focus',[.5,.5])
        detail=k.get('detail',[.5,.5,.2])
        require(len(focus)==2 and len(detail)==3 and detail[-1]>0 and
                all(0<=v<=1 for v in focus+detail),'Use normalized crop coordinates.')
        require(sum(name in k for name in ('compare','detail','hold'))<=1,'Use only one card inset.')
        if 'hold' in k:
            a,b=k['hold']
            require(k['at']<=a<b<=k.get('until',end) and any(u<=a<b<=v for u,v,_ in lyric),
                    'A timed hold belongs inside one lyric and card.')
            require(not any(u<b and v>a for u,v in overlap+air),'A hold cannot cross a breath or overlap.')
        if 'compare' in k:
            (a,b),(u,v)=k['compare']
            require(0<=a<b<=u<v<=duration,'Compare two ordered, nonoverlapping intervals.')
            if 'legend' in k:
                pair=k['legend'].get(lang)
                require(isinstance(pair,list) and len(pair)==2 and all(isinstance(v,str) and v.strip() for v in pair),
                        'Supply two short localized legend labels.')
        else:
            require('legend' not in k,'A legend needs a comparison.')
    points=[(a,zh if lang=='zh' else en) for a,zh,en in meta.get('points',[])]
    require(all(0<=a<=duration-.004 for a,_ in points),'Annotation outside clip.')
    # Keep one time scale across all lanes even for a two-note demonstration.
    rate=max(RATE,10*int(np.ceil(WIDTH/(duration*10))))
    c=SimpleNamespace(src=source.resolve(),a=0.,b=duration,start=start,length=round(duration*rate),rate=rate,
        lang=lang,meta=meta,artist=meta['artist'][lang],title=meta['title'][lang],notes=notes,
        air=air,t=t,f=f,m=69+12*np.log2(f/440),power=power,lyric=lyric,arc=arc,points=points,
        lane=meta.get('lane',{}).get(lang,'唱词' if lang=='zh' else 'Lyrics'),peak=peak,cards=cards)
    check_voice(c)
    return c

def crop(frame,w,h,center,width=1):
    ih,iw=frame.shape[:2]
    cw=min(round(iw*width),round(ih*w/h))
    ch=round(cw*h/w)
    require(min(cw,ch)>=2,'Crop is too small.')
    x=int(np.clip(round(center[0]*iw-cw/2),0,iw-cw))
    y=int(np.clip(round(center[1]*ih-ch/2),0,ih-ch))
    return cv2.resize(frame[y:y+ch,x:x+cw],(w,h),interpolation=cv2.INTER_CUBIC)

class Film:
    def __init__(self,c,square):
        self.c=c
        self.en=c.lang=='en'
        self.square=square
        self.canvas_height=1920 if square else 1080
        self.roll=GoldScore(c)
        o=self.base=np.full((self.canvas_height,W,3),DARK,'uint8')
        self.roll.build(o,square,self.en)
        self.v=self.roll.top
        self.u=1152 if square else 1076
        y,x=np.ogrid[:self.v,:self.u]
        fade=(1-ramp((x/self.u-.83)/.17))*(1-.46*ramp((y/self.v-.66)/.34))
        fade*=1-.66*ramp((y/self.v-.40)/.55)*ramp((920-x)/720)
        if square:
            fade*=1-.86*ramp((y/self.v-.67)/.16)*ramp((850-x)/520)
        self.mat=mask3(fade)
        self.bg=cv2.multiply(o[:self.v,:self.u],255-self.mat,scale=1/255)
        self.l=self.u+14
        self.r=1876
        self.xscale=(self.r-self.l)/768
        self.yscale=self.v/600
        self.header(o)
        power=gaussian_filter1d(c.power,10,axis=0)
        self.weights=power/(power.sum(1,keepdims=True)+1e-20)
        self.ht=np.clip((10*np.log10(self.weights+1e-10)+32)/32,0,1)
    def X(self,u):return round(self.l+self.xscale*u)
    def Y(self,v):return round(v*self.yscale)
    def header(self,o):
        x=self.X;y=self.Y;large=self.square
        paste(o,(logomark(),BRASS),x(0),y(48))
        text(o,'DRIFTER',x(76),y(48),37 if large else 36,'serif',PEARL,3)
        text(o,'VOCAL SCOPE',x(667),y(48),27 if large else 26,'serif',PEARL,3,'r')
        text(o,str(self.c.meta.get('id','001')),x(768),y(49),25,'num',BRASS,0,'r')
        for yy in [91,235,366]:line(o,x(0),y(yy),x(768),y(yy),(80,72,60))
        line(o,x(0),y(91),x(135),y(91),BRASS,2)
        for pos,s in ([(296,'MIDI note'),(553,'Live F0')] if self.en else [(296,'MIDI 音符'),(553,'实时基频')]):
            text(o,s,x(pos),y(130),26 if large else 23,'med',MUTED,2)
            line(o,x(pos-39),y(118),x(pos-39),y(207),(68,63,54))
        text(o,'Hz',x(766),y(193),25 if large else 22,'serif',PEARL,0,'r')
        fields=('Register','Resonance') if self.en else ('声区','共鸣')
        for v,name in zip((275,327),fields):
            s=name if self.en else name+'听感'
            text(o,s,x(0),y(v),(24 if large else 23) if self.en else 27 if large else 24,'med',MUTED,0 if self.en else 2)
        line(o,x(461),y(256),x(461),y(345),(77,66,51))
        if self.en:
            text(o,'H1–H8',x(494),y(336),22 if large else 19,'num',MUTED)
            return
        text(o,'谐波',x(494),y(336),20 if large else 18,'med',MUTED,1)
        text(o,'H1–8',x(558),y(337),19 if large else 17,'num',MUTED)
    def parameters(self,o,t,state):
        x=self.X;y=self.Y;s=self.square
        hz,row,air=state
        alpha=1
        if not row and not air and np.isfinite(hz):
            row=next((q for q in self.c.notes if 0<=t-q[1]<.24),None)
            if row:alpha=.84*(1-ease((t-row[1]-.035)/.21))
        if row:
            txt=note(row[2])
            pt=(123 if s else 107) if len(txt)==2 else (103 if s else 92)
            text(o,txt,x(0),y(160),pt,'serif',GOLD,1,'l',alpha)
            text(o,str(row[2]),x(296),y(185),59 if s else 49,'serif',PEARL,0,'l',alpha)
        else:
            text(o,('Inhale' if self.en else '吸气') if air else '—',x(0),y(161),55,'serif' if self.en else 'songblack',GOLD if air else MUTED,2)
            text(o,'—',x(296),y(185),38,'serif',MUTED)
        text(o,str(round(hz)) if np.isfinite(hz) else '—',x(553),y(185),56 if s else 48,'serif',PEARL)
        register,quality=voice_at(self.c,self.card,t,air)
        a=1.
        for py,label0 in [(275,register),(327,quality)]:
            if self.en:
                val=label0
                text(o,val,x(169),y(py),fit(val,'med',33 if s else 30,x(449)-x(169)),'med',GLOW,0,'l',a)
            else:text(o,label0,x(160),y(py),fit(label0,'songblack',33 if s else 30,x(450)-x(160),2),'songblack',GLOW,2,'l',a)
        j=round((t-self.c.t[0])*200)
        measured=np.isfinite(hz) and self.c.power[j].any()
        for h,k in enumerate(self.ht[j]):
            left=x(494+h*35);end=left+round(19*self.xscale)
            btm=y(313);high=round((btm-y(250))*k) if measured else 0
            line(o,left,btm,end,btm,(94,75,57),2)
            if high<=0:continue
            tint=[255,210,134] if h!=2 else [166,223,255]
            o[btm-high:btm,left:end]=clamp(np.linspace(1,.28,high)[:,None,None]*np.float32(tint))
        val=f'{round(self.weights[j,2]*100)}%' if measured else '—'
        text(o,'H3 '+val,x(760),y(336),21 if s else 19,'num',BLUE,0,'r')
    def draw(self,img,t):
        o=self.base.copy()
        c=self.c
        j=max(i for i,k in enumerate(c.cards) if k['at']<=t)
        card=self.card=c.cards[j]
        hz=c.f[round(t*200)]
        active=next((n for n in c.notes if n[0]<=t<n[1]),None)
        state=hz,active,any(a<=t<b for a,b in c.air)
        still=next((ref for a,b,ref in c.meta.get('freezes',[]) if a<=t<b),None)
        shot_time=t if still is None else still
        shot=next(k for k in reversed(c.cards) if k['at']<=shot_time)
        cx,cy,width=framing(c.meta,shot,shot_time)
        scene=crop(img,self.u,self.v,[cx,cy],width)
        cv2.multiply(scene,self.mat,scale=1/255,dst=scene)
        cv2.add(scene,self.bg,dst=o[:self.v,:self.u])
        if still is not None:
            caption='STILL' if self.en else '定帧'
            o[22:70,36:158]=DARK
            text(o,caption,97,46,23,'bold',GOLD,2,'c')
        s=self.square
        y=self.v-(158 if s else 132)
        line(o,50,y,96,y,BRASS,4)
        text(o,c.artist,113,y,fit(c.artist,'med',35 if s else 30,600,3),'med',PEARL,3)
        style='serif' if c.title.isascii() else 'songblack'
        text(o,c.title,48,self.v-(78 if s else 65),fit(c.title,style,79 if s else 66,810,2),style,PAPER,2)
        self.parameters(o,t,state)
        x=self.l
        stop=c.cards[j+1]['at'] if j+1<len(c.cards) else c.b+1
        stop=card.get('until',stop)
        if t>=stop:
            self.roll.score(o,t,state)
            return o
        alpha=(ease((t-card['at'])/.12) if j else 1)*ease((stop-t)/.12)
        if 'compare' in card or 'hold' in card:
            x=widget(self,o,card,t,x,alpha)
        if 'detail' in card and still is None:
            cx,cy,width=card['detail']
            w,h=(220,196) if s else (184,164)
            y=self.Y(480)-h//2
            part=o[y:y+h,x:x+w]
            cv2.addWeighted(part,1-alpha,crop(img,w,h,[cx,cy],width),alpha,0,dst=part)
            line(o,x,y+h,x+w,y+h,color(GOLD,alpha),2)
            x+=w+28
        tag,l1,l2=card[c.lang][:3]
        if 'lead' in card:
            tag=card['lead'][c.lang]+'  /  '+tag
        text(o,tag,x,self.Y(417),fit(tag,'bold',30 if s else 25,self.r-x,2),'bold',BRASS,2,'l',alpha)
        size=min(fit(v,'med',44 if s else 38,self.r-x) for v in [l1,l2])
        require(size>=24,'Shorten the copy on card '+str(j+1))
        for k,v in enumerate((l1,l2)):
            text(o,v,x,self.Y(483+k*65),size,'med',PAPER,0,'l',alpha)
        self.roll.score(o,t,state)
        return o


FF=['ffmpeg','-nostdin','-v','error','-xerror']
LOCAL=['-protocol_whitelist','file,pipe']


def frames(c,film,preview=None):
    """Decode in presentation order. Preview, export and proof share one clock."""
    source=['-ss',str(c.start),*LOCAL,'-i',str(c.src),'-map','0:v:0','-an']
    n=round(c.b*FPS)
    filters='fps=25:start_time=0,scale=1280:-2,format=rgb24'
    holds=[tuple(round(s*FPS) for s in row) for row in c.meta.get('freezes',[])]
    def reference(j):
        return next((ref for a,b,ref in holds if a<=j<b),j)
    # Seek from the edit in both modes, including for variable frame rate sources.
    if preview is not None:
        idx=round(preview*FPS)
        require(0<=idx<n,'Preview is past the final frame.')
        filters+=f",select='eq(n,{reference(idx)})'"
        png=sp.check_output(FF+source+['-vf',filters,'-frames:v','1','-f','image2pipe','-vcodec','png','-'])
        require(png,'No source frame for this preview.')
        image=cv2.imdecode(np.frombuffer(png,np.uint8),cv2.IMREAD_COLOR)
        yield film.draw(cv2.cvtColor(image,cv2.COLOR_BGR2RGB),idx/FPS)
        return
    png=sp.check_output(FF+source+['-frames:v','1','-vf','scale=1280:-2','-vcodec','png','-f','image2pipe','-'])
    h=int.from_bytes(png[20:24],'big')
    require(h>0,'No video at the edit start.')
    read=FF+source+['-frames:v',str(n),'-vf',filters,'-f','rawvideo','-']
    keep={ref:max(b for _,b,r in holds if r==ref) for _,_,ref in holds}
    frozen={}
    with sp.Popen(read,stdout=sp.PIPE) as dec:
        try:
            for i in range(n):
                buf=dec.stdout.read(1280*h*3)
                require(len(buf)==1280*h*3,'Video ended before the requested cut.')
                image=np.frombuffer(buf,np.uint8).reshape(h,1280,3)
                if i in keep:
                    frozen[i]=image
                ref=reference(i)
                yield film.draw(image if ref==i else frozen[ref],i/FPS)
                if ref in keep and keep[ref]==i+1:
                    del frozen[ref]
            require(not dec.wait(),'Video decode failed.')
        finally:
            if dec.poll() is None:
                dec.terminate()


def audio_options(c):
    settings=c.meta.get('audio',{})
    gain,fi,fo=(settings.get(k,0) for k in ('gain_db','fade_in','fade_out'))
    filters=[]
    if gain:
        filters.append(f'volume={gain}dB')
    if fi:
        filters.append(f'afade=t=in:st=0:d={fi}')
    if fo:
        filters.append(f'afade=t=out:st={c.b-fo}:d={fo}')
    codec=sp.check_output(['ffprobe','-v','error',*LOCAL,'-select_streams','a:0','-show_entries',
                           'stream=codec_name','-of','csv=p=0',str(c.src)],text=True).strip()
    if codec=='aac' and not filters:
        return ['-c:a','copy']
    return (['-af',','.join(filters)] if filters else [])+['-c:a','aac','-b:a','256k']


def render(c,square,out,preview):
    film=Film(c,square)
    if preview is not None:
        require(0<=preview<c.b and out.suffix.lower()=='.png','Use an in-range time and a new PNG.')
        image=next(frames(c,film,preview))
        with out.open('xb') as f:
            f.write(cv2.imencode('.png',image[:,:,::-1])[1].tobytes())
        return
    require(out.suffix.lower()=='.mp4','Use a fresh MP4 path.')
    write=FF+['-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'1920x{film.canvas_height}','-r','25','-i','-',
              '-ss',str(c.start),*LOCAL,'-i',str(c.src),'-map','0:v:0','-map','1:a:0','-t',str(c.b),
              '-map_metadata','-1','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',
              '-movflags','+faststart',*audio_options(c),str(out.resolve())]
    with sp.Popen(write,stdin=sp.PIPE) as enc:
        try:
            for image in frames(c,film):
                enc.stdin.write(memoryview(image))
            enc.stdin.close()
            require(not enc.wait(),'Encoding failed.')
        finally:
            if enc.poll() is None:
                enc.terminate()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['source','csv','sheet','out']:ap.add_argument(key,type=Path)
    ap.add_argument('--lang',choices=['zh','en'],required=True)
    ap.add_argument('--shape',choices=['wide','square'],required=True)
    ap.add_argument('--preview',type=float,help='one frame at clip-relative seconds to PNG')
    args=ap.parse_args()
    if args.out.exists():ap.error('Choose a new output path.')
    c=load(args.source,args.csv,args.sheet,args.lang)
    render(c,args.shape=='square',args.out,args.preview)

if __name__=='__main__':main()
