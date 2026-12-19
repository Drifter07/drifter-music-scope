"""Visual primitives of the gold edition. All image buffers are RGB."""
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
import subprocess as sp
import numpy as np
import cv2, glob, os
from types import SimpleNamespace
from scipy.signal import fftconvolve
from scipy.fft import rfft
from scipy.interpolate import PchipInterpolator
cv2.setNumThreads(1)
ASSETS=Path(__file__).resolve().parent.parent/'assets'
W=1920
MILK=(244,233,220)
PAPER=(246,247,250)
GOLD=(255,204,119)
BLUE=(146,220,255)
BRASS=(239,194,131)
INK=(12,12,15)
def choose():
    if os.getenv("VOCAL_SCOPE_FONT"):return os.environ["VOCAL_SCOPE_FONT"],0,0,0
    for pattern,medium,bold,mono in [
       ('/System/Library/AssetsV2/*/*/AssetData/PingFang.ttc',7,11,3),
       ('/System/Library/Fonts/PingFang.ttc',7,11,3),
       ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',2,2,2),
       ('C:/Windows/Fonts/msyh.ttc',0,0,0),
       ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',0,0,0)]:
        paths=glob.glob(pattern)
        if paths:return paths[0],medium,bold,mono
    raise ValueError('Set VOCAL_SCOPE_FONT to a font with the needed language coverage.')
pf,md,bld,normal=choose()
FONTS={'med':(pf,md),'bold':(pf,bld),'songblack':(pf,bld),'hel':(pf,normal),
       'serif':(str(ASSETS/'cormorant-garamond-latin-400-normal.woff2'),0),
       'num':(str(ASSETS/'ibm-plex-mono-latin-400-normal.woff2'),0)}
FONTS['mono']=FONTS['num']
songti=Path('/System/Library/Fonts/Supplemental/Songti.ttc')
if not os.getenv('VOCAL_SCOPE_FONT') and songti.is_file():
    FONTS['songblack']=(str(songti),0)
if Path('/System/Library/Fonts/HelveticaNeue.ttc').is_file():
    FONTS['hel']=('/System/Library/Fonts/HelveticaNeue.ttc',10)
@lru_cache(None)
def font(style,size):
    f,i=FONTS[style]
    try:return ImageFont.truetype(f,size,index=i)
    except OSError:
        if not f.endswith('.woff2'):raise
        return ImageFont.truetype(pf,size,index=md)
@lru_cache(750)
def label(text,style,size,color,tracking=0):
    if '♯' in text and (not font('hel',size*2).getmask('♯').getbbox() or FONTS['hel'][0]==pf):
        text=text.replace('♯','#')
    f=font(style,size*2)
    tw=int(np.ceil(sum(f.getlength(c) for c in text)+tracking*2*(len(text)-1)))
    h=size*4
    lay=Image.new('L',(tw+size*2,h),0)
    x=size
    onto=ImageDraw.Draw(lay)
    if not tracking and style in ('serif','ital','inter','num'):
        onto.text((x,int(h*.68)),text,fill=255,font=f,anchor='ls')
        text=''
    for c in text:
        typed=font('hel',size*2) if c=='♯' else f
        onto.text((x,int(h*.68)),c,fill=255,font=typed,anchor='ls')
        x+=typed.getlength(c)+2*tracking
    if not lay.getbbox():raise ValueError('Empty text or unsupported glyph')
    u,v,r,b=lay.getbbox()
    crop=lay.crop((u,v,r,b))
    m=np.asarray(crop.resize(((r-u+1)//2,(b-v+1)//2),Image.Resampling.LANCZOS))
    return (cv2.merge((m,m,m)),color)
def paste(dst,stamp,x,y,anchor='l',opacity=1.0):
    if opacity<=.003:return
    mask,col=stamp
    h,w=mask.shape[:2]
    x=int(round(x-{'l':0,'r':w,'c':w/2}[anchor]));y=int(round(y-h/2))
    x0=max(0,x);x1=min(dst.shape[1],x+w)
    y0=max(0,y);y1=min(dst.shape[0],y+h)
    if x1<=x0 or y1<=y0: return
    m=mask[y0-y:y1-y,x0-x:x1-x]
    region=dst[y0:y1,x0:x1]
    if opacity<.999:m=cv2.convertScaleAbs(m,alpha=opacity)
    tmp=cv2.multiply(region,cv2.bitwise_not(m),scale=1/255)
    if isinstance(col,tuple):
        tmp2=cv2.multiply(m,col+(0,),scale=1/255)
    else:tmp2=cv2.multiply(m,col[y0-y:y1-y,x0-x:x1-x],scale=1/255)
    cv2.add(tmp,tmp2,dst=region)
def text(dst,s,x,y,size,style='med',color=MILK,track=0,anchor='l',opacity=1.):
    paste(dst,label(s,style,size,color,track),x,y,anchor,opacity)
def line(dst,ax,ay,bx,by,c,w=1):
    cv2.line(dst,(int(ax),int(ay)),(int(bx),int(by)),c,w,cv2.LINE_AA)
def dot(dst,x,y,r,c,width=-1):
    cv2.circle(dst,(round(x*16),round(y*16)),int(r*16),c,width,cv2.LINE_AA,4)
def mask3(arr):
    m=np.uint8(np.clip(arr*255+.5,0,255))
    return cv2.merge((m,m,m))
def mixcolor(c,v):return tuple(int(round(bg+(x-bg)*v)) for bg,x in zip((10,20,33),c))
@lru_cache(None)
def light(radius,c):
    y,x=np.mgrid[-radius:radius+1,-radius:radius+1].astype('f')
    q=np.exp(-(x*x+y*y)*5/radius**2)
    return np.uint8(q[:,:,None]*np.array(c,'f'))
def flare(dst,x,y,r,c):
    x=int(round(x));y=int(round(y))
    a=max(0,x-r);b=min(dst.shape[1],x+r+1)
    u=max(0,y-r);v=min(dst.shape[0],y+r+1)
    if a>=b or u>=v:return
    box=dst[u:v,a:b]
    cv2.add(box,light(r,c)[u-y+r:v-y+r,a-x+r:b-x+r],dst=box)

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)
def ramp(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def color(c,v=1):return tuple(round(p*v) for p in c)
def clamp(z):return np.clip(z,0,255).astype(np.uint8)
def note(n):return ['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'][n%12]+str(n//12-1)

def path(img,x,y,c,w=1):
    cv2.polylines(img,[np.rint(np.stack([x,y],1)*16).astype('int32')],False,c,w,cv2.LINE_AA,4)

def logomark():
    mask=np.zeros((200,244),'uint8')
    for i in range(6):
        cv2.ellipse(mask,(65+23*i,100),(34+2*i,79-i*4),-31,0,360,255,7,cv2.LINE_AA)
    return cv2.resize(cv2.merge([mask]*3),(52,43),interpolation=cv2.INTER_AREA)
def clocked(t):return '%02d:%02d.%02d'%(int(t)//60,int(t)%60,round(100*t)%100)

RATE=250
X=146
RIGHT=1886
WIDTH=RIGHT-X
TH=47
STEP=20
BLACK=(1,3,6,8,10)
SR=44100
TRACK=864
SPEC=966
SH=106
DB0=-42; DB1=0
def spectrum(a,rate,centres):
    # A fixed geometric frequency scale. Integrate over a narrow band for every pixel.
    n=4096; win=round(rate*.068)
    win+=win%2
    w=np.hanning(win).astype('f')
    z=np.lib.stride_tricks.sliding_window_view(a,win,axis=0)
    f=np.arange(n//2+1)*rate/n
    freqs=np.geomspace(6000,135,SH)
    kernel=np.exp(-.5*((f[None,:]-freqs[:,None])/np.maximum(10,freqs[:,None]*.014))**2)
    kernel/=kernel.sum(axis=1,keepdims=True)
    kernel=kernel.astype('f')
    d=[]
    for chunk in np.array_split(centres,28):
        v=z[chunk-win//2]
        mag=abs(rfft(v*w,n=n,axis=2,workers=2))*(2/w.sum())
        d.append(((mag**2).mean(1)@kernel.T).T)
    db=10*np.log10(np.hstack(d)+1e-12)
    return db,freqs

def shade(db):
    levels=[-69,-59,-51,-42,-34,-25,-17,-9]
    inks=[[8,8,13],[14,12,25],[31,19,51],[72,33,79],[154,55,86],[234,102,63],[255,172,70],[255,236,168]]
    return clamp(np.stack([np.interp(db,levels,ch) for ch in zip(*inks)],axis=2))
def height(db):
    return 9+((DB1-db)/(DB1-DB0))*(SPEC-TRACK-20)

def fields(c):
    centers=np.rint(np.arange(c.length)/c.rate*SR).astype(int)
    raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-ss',str(c.start),'-protocol_whitelist','file,pipe','-i',str(c.src),
        '-t',str(c.b),'-map','0:a:0','-ac','2','-ar',str(SR),'-af','aresample=async=1:first_pts=0','-f','f32le','-'])
    wave=np.frombuffer(raw,'<f4').reshape(-1,2)
    if len(wave)<centers[-1]-SR*.02:raise ValueError('Incomplete audio at clip end')
    wave=np.pad(wave,((4096,4096),(0,0)))
    centers+=4096
    w=np.hanning(round(SR*.160))
    meanpower=fftconvolve((wave.astype('float64')**2).mean(1),w/w.sum(),mode='same')
    db=10*np.log10(meanpower[centers].clip(min=1e-12))
    S,f=spectrum(wave,SR,centers)
    return np.clip(db,DB0,DB1),S,f

def envelope(db,rate):
    n=len(db)
    h=SPEC-TRACK
    x=np.arange(n)
    y=height(db)
    distance=np.arange(h)[:,None]-y[None,:]
    tint=np.stack([np.interp(db,[-28,-18,-10],v) for v in [(142,244,255),(94,124,187),(148,114,96)]],1)
    out=np.zeros((h,n,3),np.uint8);out[:]=(13,13,17)
    for lev in (-30,-20,-10):
        yp=round(height(lev));out[yp,:,:]=(40,37,41)
    for col in range(0,n,rate//2):out[:,col,:]=(46,41,43) if col%rate==0 else (31,29,35)
    # The halo follows the actual level. Colour is tied to level, not play position.
    fill=(distance>=0)*(.43*np.exp(-np.maximum(distance,0)/37)+.041)
    halo=np.exp(-(distance/7.5)**2)*.15
    out=cv2.add(out,clamp((fill+halo)[...,None]*tint[None,:,:]))
    mask=np.zeros((h,n),np.uint8)
    path(mask,x,y,255,2)
    out=cv2.add(out,clamp(mask[...,None]/255*(.78*tint[None,:,:]+[20,13,14])))
    return out
class Mix:
    def __init__(self,c):
        self.db,spec,self.f=fields(c)
        self.heat=shade(spec)
        self.line=envelope(self.db,c.rate)

def hot_curve(dst,z,c,alpha=1):
    a=z.astype('float32')/255
    a=(a+cv2.GaussianBlur(a,(0,0),2)*.64+cv2.GaussianBlur(a,(0,0),7)*1.03)*alpha
    cv2.add(dst,clamp(a[...,None]*np.float32(c)),dst=dst)
def keystrip(active,ac,BASE,AH,keys):
    mat=np.empty((AH,X,3),np.uint8);mat[:]=(12,14,22)
    for n in keys:
        h=(BASE-n)*STEP
        if n%12 not in BLACK:
            a=max(h-(STEP if (n+1)%12 in BLACK else STEP//2),0)
            b=h+(STEP if (n-1)%12 in BLACK else STEP//2)
            mat[a:b-1,:76]=np.array(ac if n==active else [183,191,209])*(np.linspace(.75,1.,76)[:,None])
            line(mat,0,b-2,75,b-2,(97,102,116))
            line(mat,0,a,75,a,color(ac,.87) if n==active else (238,239,247))
    for n in keys:
        h=(BASE-n)*STEP
        if n%12 in BLACK:
            mat[h-10:h+10,:50]=(5,7,12)
            mat[h-8:h+6,:47]=ac if n==active else (28,31,40)
            line(mat,0,h-7,46,h-7,ac if n==active else (59,62,74))
    return mat

@lru_cache(500)
def fit(s,style,pt,maxw,track=0):
    while pt>10 and label(s,style,pt,GOLD,track)[0].shape[1]>maxw:pt-=1
    return pt
GLOW=(255,204,120);ROW=(15,14,15);DULL=(196,184,166)
def diamond(o,x,y,r,c):
    poly=np.int32([(x,y-r),(x+r,y),(x,y+r),(x-r,y)])
    cv2.fillConvexPoly(o,poly,c,cv2.LINE_AA)

class GoldScore:
    def __init__(self,c):
        self.c=c
        self.rate=c.rate
        self.total=max(WIDTH,c.length)
        self.origin=None
        keys=[n for _,_,n in c.notes]
        vals=c.m[np.isfinite(c.m)]
        if not keys and not len(vals):raise ValueError('No usable notes or pitch')
        if len(vals):keys.extend([int(np.floor(vals.min())),int(np.ceil(vals.max()))])
        self.high=max(keys)+2
        self.low=min(min(keys)-2,self.high-9)
        self.base=self.high+1
        self.ah=(self.base-self.low+1)*STEP
        self.pitches=range(self.low,self.high+1)
        self.keys={k:keystrip(k,GOLD,self.base,self.ah,self.pitches) for k in [None]+list(set(keys))}
        self.load_strip(0)
    def load_strip(self,left):
        # Static plots are larger than their on-screen slice. Keep at most 18 seconds
        # cached, with one second of overlap for FFT, level smoothing and line halos.
        # Left, playhead and all score coordinates elsewhere are whole-take pixels.
        if self.origin is not None and self.origin<=left and (
                self.origin+self.px==self.total or left+WIDTH+self.rate<=self.origin+self.px):
            return False
        c=self.c
        self.origin=max(0,left//self.rate-1)*self.rate
        self.px=min(self.total-self.origin,18*self.rate)
        block=SimpleNamespace(src=c.src,start=c.start+self.origin/self.rate,
                              b=min(c.b-self.origin/self.rate,self.px/self.rate),
                              rate=self.rate,length=min(c.length-self.origin,self.px))
        self.mix=Mix(block)
        self.setup()
        return True
    def x(self,t):
        return np.rint(t*self.rate).astype(int) if isinstance(t,np.ndarray) else round(t*self.rate)
    def y(self,n):return (self.base-n)*STEP
    def setup(self):
        c=self.c
        body=np.zeros((self.ah,self.px,3),np.uint8)
        ticks=self.ticks=np.full((TH,self.px,3),INK,np.uint8)
        for n in self.pitches:
            y=self.y(n)
            body[max(y-10,0):y+10]=(14,15,19) if n%12 in BLACK else (20,21,25)
            if y>9:body[y-10]=(52,50,48) if n%12==11 else (31,32,37)
        for x in range(0,self.px,self.rate//10):
            main=x%self.rate==0;half=x%(self.rate//2)==0
            if half: body[:,x]=(51,49,51) if main else (37,37,42)
            size=12 if main else 8 if half else 4
            line(ticks,x,TH-1,x,TH-size,(150,142,132) if main else (78,75,72))
        for a,b in c.air:
            p=max(0,self.x(a)-self.origin);q=min(self.px,self.x(b)-self.origin)
            if q<=p:continue
            img=body[:,p:q]
            cv2.add(img,(7,16,20,0),dst=img)
            line(ticks,p,TH-5,q,TH-5,BLUE,3)
        self.sheet=body
        self.future=body.copy()
        light=np.zeros(body.shape[:2],np.uint8)
        for a,b,n,*_ in c.notes:
            l,r=max(0,self.x(a)+1-self.origin),min(self.px-1,self.x(b)-2-self.origin)
            if r<l:continue
            y=self.y(n)
            light[y-8:y+9,l:r+1]=255
            for part,c1,c2,edge in [(body,[222,157,76],[112,71,31],(255,214,148)),
                                    (self.future,[110,82,54],[65,48,29],(195,150,92))]:
                part[y-8:y+9,l:r+1]=np.linspace(c1,c2,17).astype('uint8')[:,None,:]
                cv2.rectangle(part,(l,y-9),(r,y+9),edge,1,cv2.LINE_AA)
                line(part,l+1,y-8,r-1,y-8,edge)
        blur=cv2.GaussianBlur(light,(0,0),10).astype('float32')/255
        for sheet,col in [(body,[55,32,12]),(self.future,[34,20,5])]:
            cv2.add(sheet,clamp(blur[...,None]*np.float32(col)),dst=sheet)
        mask=np.zeros_like(light)
        ix=np.where(np.isfinite(c.m)&(c.t>=self.origin/self.rate)&(c.t<(self.origin+self.px)/self.rate))[0]
        for part in np.split(ix,np.where(np.diff(ix)>1)[0]+1):
            if len(part)>1:
                path(mask,(c.t[part]-c.a)*self.rate-self.origin,self.y(c.m[part]),255,2)
        # Blue remains legible on a gold bar. Dim forthcoming notes without dimming the time axis.
        for layer,gain in [(body,1),(self.future,.70)]:
            shadow=cv2.GaussianBlur(mask,(0,0),1.75)
            layer[:]=clamp(layer*(1-.75*shadow[:,:,None]/255.))
            hot_curve(layer,mask,(49,151,246),.49*gain)
            m=cv2.merge([mask]*3)
            cv2.add(cv2.multiply(layer,255-m,scale=1/255),cv2.multiply(m,color(BLUE,gain)+(0,),scale=1/255),dst=layer)

    def build(self,base,square,en=False):
        self.en=en
        self.s=square
        self.top,self.gridtop,self.ly,self.at,self.level,self.spec,self.h=(
            (746,806,1194,1264,1542,1690,1920) if square else (482,525,747,795,926,997,1080))
        if self.c.arc:
            self.peak=max(self.c.arc,key=lambda z:z[1])[0]
            self.peakword=next((word for a,b,word in self.c.lyric if a<=self.peak<b),'')
            if self.c.peak is None:self.peakword=""
            self.arc=PchipInterpolator(*zip(*self.c.arc))
        else:
            # Give the pitch plot the extra space when there is no listening judgment.
            self.ly+=self.level-self.at
            self.at=self.level
        self.height=self.level-self.at
        self.prepare_drawing()
        self.size=(1.25 if square else 1.)
        base[self.top:]=INK
        for y in (self.top,self.ly,self.at,self.level,self.spec):
            line(base,0,y,W,y,(83,67,46))
        text(base,'MIDI',X/2,(self.top+self.gridtop)/2,round(24*self.size),'num',BRASS,2,'c')
        text(base,self.c.lane,X/2,(self.ly+self.at)/2,round(24*self.size),'med',DULL,1 if en else 3,'c')
        if self.height:
            text(base,'Tension' if en else '情绪张力',X/2,self.at+self.height*.41,30 if square else 27,'bold',GOLD,1,'c')
            text(base,'By ear' if en else '听感',X/2,self.at+self.height*.69,26 if en and square else 28 if square else 22,'med',DULL,1 if en else 2,'c')
        for tag,unit,y,b in [('电平','dBFS',self.level,self.spec),('声谱','kHz',self.spec,self.h)]:
            if en:tag='Level' if unit=='dBFS' else 'Spec.'
            text(base,tag,42,y+(b-y)*.32,round((21 if en else 24)*self.size),'med',BRASS,0 if en else 1,'c')
            text(base,unit,42,y+(b-y)*.72,round(18*self.size),'num',DULL,0,'c')
            line(base,83,y+11,83,b-10,(66,56,48))
        for db in (-10,-20,-30):
            text(base,str(db),X-8,self.meter_y(db),round(17*self.size),'num',DULL,0,'r')
        for k,label0 in [(4000,'4'),(1000,'1'),(250,'0.25')]:
            y=self.spec+np.argmin(abs(self.mix.f-k))*(self.h-self.spec)/SH
            text(base,label0,X-8,y,round(17*self.size),'num',DULL,0,'r')
    def meter_y(self,db):
        return self.level+height(db)*(self.spec-self.level)/(SPEC-TRACK)
    def off(self,x):return ease((min(x-X,RIGHT-x)-8)/26)
    def ty(self,u):
        return self.height*(.937-.647*u)
    def prepare_drawing(self):
        if not self.height:return
        h=self.height;n=self.px
        self.ink=np.full((h,n,3),ROW,'uint8')
        z=self.ink
        z[:1]=(61,50,36)
        xs=np.arange(n);t=self.c.a+(xs+self.origin)/self.rate
        y=self.ty(self.arc(np.minimum(t,self.c.b)))
        for x in range(0,n,self.rate//2):
            line(z,x,1,x,h-1,(37,34,32) if x%self.rate==0 else (26,24,24))
        d=np.arange(h,dtype='f')[:,None]-y.astype('f')
        shade=.26*np.exp(-np.maximum(d,0)/(h*.28))*(d>=0)+.2*np.exp(-(d/(h*.06))**2)
        cv2.add(z,clamp(shade[:,:,None]*np.float32([246,137,25])),dst=z)
        # The top edge is the only trace. All inner filaments are a scaled fill to the baseline.
        for f in np.linspace(0.,1.,15 if self.s else 11,endpoint=False)[::-1]:
            yy=y*(1-f)+.953*h*f
            path(z,xs,yy,color((252,169,67),.35+.58*(1-f)**2),1)
        path(z,xs,y,(255,214,145),3 if self.s else 2)
        for a,s in self.c.points:
            if a==self.c.peak:continue
            x=self.x(a)-self.origin
            if not 0<=x<n:continue
            py=y[x]
            dot(z,x,py,4.6,GLOW);dot(z,x,py,2.3,(96,55,26))
    def score(self,o,t,state):
        hz,r,air=state
        key=r[2] if r else None
        p=self.x(t);left=min(max(0,p-WIDTH//2),self.total-WIDTH)
        if self.load_strip(left):self.prepare_drawing()
        start=left-self.origin
        head=p-self.origin
        def xx(sec):return X+self.x(sec)-left
        u=X+p-left
        top,low=self.high,self.low;gh=self.ly-self.gridtop
        step=gh/(top-low)
        def row(n):return self.gridtop+(top-n)*step
        picture=np.empty((self.ah,RIGHT,3),np.uint8)
        picture[:,:X]=self.keys[key]
        picture[:,X:u]=self.sheet[:,start:head]
        picture[:,u:RIGHT]=self.future[:,head:start+WIDTH]
        transform=np.array([[1.,0,0],[0,STEP/step,(self.base-top)*STEP]],np.float32)
        cv2.warpAffine(picture,transform,(RIGHT,gh),dst=o[self.gridtop:self.ly,:RIGHT],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        marked=[]
        for n in sorted(self.pitches,key=lambda k: (k!=key,k%12!=0,k%12 not in (9,4))):
            pos=row(n)
            if not self.gridtop+10<pos<self.ly-10 or (n%12 in BLACK and key!=n):continue
            if any(abs(pos-q)<(23 if self.s else 17) for q in marked):continue
            marked.append(pos)
            text(o,note(n),111,pos,round(self.size*(20 if n!=key else 22)),'mono',GOLD if n==key else (188,186,185),0,'c')
        # The columns never change horizontally, even when the visible pitch range narrows.
        for sy,ey,mat in [(self.top+1,self.gridtop,self.ticks),(self.level+1,self.spec,self.mix.line),(self.spec+1,self.h,self.mix.heat)]:
            n=min(WIDTH,self.c.length-left)
            cv2.resize(mat[:,start:start+n],(n,ey-sy),dst=o[sy:ey,X:X+n],interpolation=cv2.INTER_LINEAR)
        for sec in range(left//self.rate,min(left+WIDTH,self.c.length)//self.rate+1):
            pos=sec*self.rate;x=X+pos-left
            q=ease((x-X+8)/9)*ease((RIGHT-x-78)/14)
            if q>0 and all(abs(self.x((a+b)/2)-(pos+38))>90 for a,b in self.c.air):
                text(o,clocked(sec)[:5],x+6,self.top+(self.gridtop-self.top)*.415,round(20*self.size),'num',DULL,0,'l',q)
        for a,b in self.c.air:
            x=xx((a+b)*.5);q=ease((min(x-X,RIGHT-x)-(45 if self.en else 19))/12)
            if q>0:text(o,'Inhale' if self.en else '吸气',x,self.top+(self.gridtop-self.top)*.41,round(23*self.size),'med',BLUE,1 if self.en else 2,'c',q)
        if self.height:o[self.at:self.level,X:RIGHT]=self.ink[:,start:start+WIDTH]
        # Current column. Data is not brighter to the left of the playhead in the audio lanes.
        l=max(X,u-34);r=min(RIGHT,u+34)
        box=o[self.gridtop:self.h,l:r]
        w=np.exp(-((np.arange(l,r)-u)/12)**2)
        glow=np.broadcast_to(clamp(w[:,None]*[32,20,7]),box.shape).copy()
        cv2.add(box,glow,dst=box)
        line(o,u,self.gridtop-11,u,self.ly-1,GOLD,2)
        line(o,u,self.at,u,self.h-1,GOLD,2)
        cv2.fillConvexPoly(o,np.array([[u-9,self.gridtop-13],[u+9,self.gridtop-13],[u,self.gridtop]]),GOLD,cv2.LINE_AA)
        if np.isfinite(hz):
            y=row(69+12*np.log2(hz/440))
            flare(o,u,y,38,(116,66,18));flare(o,u,y,21,(162,105,44))
            dot(o,u,y,5.5,(255,252,227))
        dot(o,u,self.meter_y(self.mix.db[head]),5.2,(255,234,196))
        # Keep pitch captions and lyrics separate so a melisma only has one word.
        for a,b,n in self.c.notes:
            if b-a<.45:continue
            x=xx((a+b)/2)
            q=ease((min(x-X,RIGHT-x)-28)/18)
            if q<=0:continue
            dist=44 if not self.s else 56
            y=row(n)+dist
            if y>self.ly-17:y=row(n)-dist
            text(o,note(n),x,y,round(22*self.size),'mono',GOLD if t>=a else DULL,0,'c',q)
        for a,b,s in self.c.lyric:
            x0=xx(a);x1=xx(b)
            if x0>RIGHT or x1<X:continue
            now=a<=t<=b
            nchar=len(s)
            begin=max(x0,X);end=min(x1,RIGHT)
            maxsize=round((31 if now else 28)*self.size)
            size=min(maxsize,max(22,int((x1-x0-3)/nchar)))
            q=ease((end-begin-size*nchar+3)/min(17,max(2,x1-x0-size*nchar+3)))
            mid=(begin+end)/2
            y=(self.at+self.ly)/2-3
            if self.en:
                size=fit(s,'bold',round(30*self.size),x1-x0-5)
                tw=label(s,'bold' if now else 'med',size,GOLD)[0].shape[1]
                q=ease((end-begin-tw)/min(14,max(1,x1-x0-tw)))
            if q>0:
                lane=o[:,begin:end] if self.en else o
                text(lane,s,mid-begin if self.en else mid,y,size,'bold' if now else 'med',GLOW if now else (216,209,196) if a<t else (169,164,156),0 if self.en else 1,'c',q)
            line(o,begin,self.at-3,end,self.at-3,(67,61,50))
            if now:
                line(o,begin,self.at-4,end,self.at-4,(189,139,73),2)
                dot(o,u,self.at-4,4.4,GOLD)
        if self.c.length<WIDTH:
            o[self.gridtop:self.h,X+self.c.length:RIGHT]=INK
        # Curve and event cues. A single top-scoring annotated word per excerpt.
        if not self.height:return
        py=self.at+self.ty(self.arc(t))
        dot(o,u,py,5.4,PAPER)
        xp=xx(self.peak)
        for a,s in self.c.points:
            x=xx(a)
            if a==self.c.peak or not X+24<x<RIGHT-24:continue
            q=ease((min(x-X,RIGHT-x)-27)/21)
            y0=self.ty(self.arc(a))
            y=self.at+y0+(-32 if y0>65 else 32)*self.size
            if self.s and y0<100:y=self.at+y0+49
            if self.en:
                if s=="Release":y-=round(11*self.size)
                tw=label(s,'med',round(23*self.size),GOLD)[0].shape[1]
                q=ease((min(x-X,RIGHT-x)-tw/2-3)/21)
            text(o,s,x,y,round(23*self.size),'med',(241,215,176) if a<=t else (177,161,144),0 if self.en else 2,'c',q)
        if X<=xp<=RIGHT and self.peakword:
            yp=round(self.at+self.ty(1.))
            v=np.exp(-((t-self.peak)/.18)**2)
            for y in range(self.gridtop,yp,12):
                if self.ly<=y<self.at:continue
                line(o,xp,y,xp,y+3,(210,162,97),1)
            flare(o,xp,yp,round(54+17*v),color((120,71,21),.74+.26*v))
            diamond(o,xp,yp,round(10*self.size+4*v),GOLD)
            diamond(o,xp,yp,round(5*self.size+3*v),(255,243,203))
            side=1 if xp<X+350 else -1
            labx=xp+side*round(68*self.size);laby=self.at+round(21*self.size)
            line(o,xp+side*9,yp-4,xp+side*36,laby,(255,203,129),2)
            line(o,xp+side*36,laby,labx-side*9,laby,(255,203,129),2)
            op=ease(min(xp-X,RIGHT-xp)/24)
            if self.en:
                text(o,'Peak  “'+self.peakword+'”',labx,laby,round(32*self.size),'bold',(255,221,155),0,'l' if side>0 else 'r',op)
            else:text(o,'峰值「'+self.peakword+'」',labx,laby,round(32*self.size),'songblack',(255,221,155),2,'l' if side>0 else 'r',op)
