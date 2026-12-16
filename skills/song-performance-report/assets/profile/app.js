'use strict'
;(()=>{
const $=id=>document.getElementById(id),d=JSON.parse($('data').textContent),T=d.duration
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pad=n=>String(n).padStart(2,'0'),fmt=n=>String(+n.toFixed(2)),clock=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60)),dec=t=>(Math.round(t*100+1e-8)/100).toFixed(2)
const txt=(x,y,s,c='#4b6984',anchor='middle',font=14,bold=500)=>'<text x="'+x+'" y="'+y+'" font-size="'+font+'" font-weight="'+bold+'" fill="'+c+'" text-anchor="'+anchor+'">'+esc(s)+'</text>'
const box=(x,y,w,h,color,r=0,op=1)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+color+'" opacity="'+op+'"/>'
const path=(p,c,w=1,fill='none',add='')=>'<path d="'+p+'" stroke="'+c+'" stroke-width="'+w+'" fill="'+fill+'" stroke-linecap="round" stroke-linejoin="round" '+add+'/>'
const svg=(name,w,h,s,cl='')=>'<svg class="'+cl+'" role="img" aria-label="'+esc(name)+'" viewBox="0 0 '+w+' '+h+'" xmlns="http://www.w3.org/2000/svg">'+s+'</svg>'
const note=n=>['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'][n%12]+(Math.floor(n/12)-1)
const grad=(id,a,b,vertical=false)=>'<defs><linearGradient id="'+id+'" x2="'+(vertical?0:1)+'" y2="'+(vertical?1:0)+'"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient></defs>'
const blue='#1264e7',sea='#00aaac',ink='#092952',cyan='#16cccd'
const dot=(x,y,r,c,add='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" '+add+'/>'
const icons={
play:'M8 5l11 7-11 7z',pause:'M6 5h4v14H6zM14 5h4v14h-4z',
down:'M5 9l7 7 7-7',up:'M5 15l7-7 7 7',
sound:'M3 10v4M7 5v14M11 8v8M15 3v18M19 7v10M23 10v4',
clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 6v6l4 2',
person:'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2',
song:'M8 17V5l12-2v12M8 9l12-2M8 17a3.1 2.6 0 1 1-6.2 1 3.1 2.6 0 1 1 6.2-1M20 15a3.1 2.6 0 1 1-6.2 1 3.1 2.6 0 1 1 6.2-1',
top:'M3 18l6-7 4 4 8-10M14 5h7v7',
keys:'M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2M8 4v9M10 4v9M15 4v9M17 4v9M9 13v7M16 13v7',
tone:'M3 11v2M6 7v10M9 3v18M12 9v6M15 6v12M18 4v16M21 10v4',
cycle:'M6 6h10a5 5 0 0 1 5 5M13 3l3 3-3 3M18 18H8a5 5 0 0 1-5-5M11 15l-3 3 3 3',
head:'M3 14v-2a9 9 0 1 1 18 0v2M3 14q0-2 2-2h2v8H5q-2 0-2-2zM21 14q0-2-2-2h-2v8h2q2 0 2-2z',
mic:'M8 6a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0zM5 11v1a7 7 0 0 0 14 0v-1M12 19v3M9 22h6',
time:'M3 13h4l3-9 4 16 3-10 2 3h3',
disc:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 12a6 6 0 0 1 6-6',
film:'M5 5h9q2 0 2 2v10q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M16 10l6-4v12l-6-4',
data:'M5 19V9M12 19V4M19 19v-7',
fast:'M5 6v12l9-6zM18 5v14',
heart:'M12 20C9 17 3 13 3 8a5 5 0 0 1 9-3 5 5 0 0 1 9 3c0 5-6 9-9 12Z',
star:'M12 2Q12 12 22 12Q12 12 12 22Q12 12 2 12Q12 12 12 2Z',
}
const ic=(key,sz=20)=>'<svg aria-hidden="true" class="icon" width="'+sz+'" height="'+sz+'" viewBox="0 0 24 24">'+path(icons[key],'currentColor',1.8,['play','pause'].includes(key)?'currentColor':'none')+'</svg>'
const cueList=[]
function cue(label,spans,cl='listen',icon='play',only=false){
 const i=cueList.push({label,spans})-1
 return '<button type="button" class="'+cl+' interactive" data-play="'+i+'" aria-label="'+esc(label)+'" title="'+esc(label)+'">'+ic(icon,16)+(only?'':'<span>'+esc(label)+'</span>')+'</button>'
}
const cap=(i,s,n='')=>'<div class="cap"><b>'+pad(i)+'</b><h2>'+esc(s)+'</h2><i></i><small>'+esc(n)+'</small></div>'
const frame=(name,p,cls='')=>'<section class="block '+cls+'">'+name+p+'</section>'
const range=(a,b)=>[Math.max(0,a),Math.min(T,b)]
function logo(){
 return svg('Drifter',55,38,grad('lg',blue,cyan)+[8,18,29,18,10,23,36,23,12,5].map((h,i)=>box(1+5.5*i,(38-h)/2,3.8,h,'url(#lg)',2)).join(''),'mark')
}
function ribbon(){
 let s=grad('rb','#3d89fb','#00c7cb')
 for(let i=0;i<34;i++){
  let a=i/33
  s+=path('M-4 '+(113+30*a)+' C108 '+(159-142*a)+', 160 '+(45+139*a)+', 268 '+(86+15*a)+' S393 '+(43-120*a)+',542 '+(86+83*a),'url(#rb)',1,'none','opacity="'+(.13+.21*a)+'"')
 }
 return svg('声波装饰',535,191,s,'ribbon')
}
function hero(){
 const art=d.cover?'<figure class="cover"><img alt="所给演唱录像中的现场画面" src="data:image/jpeg;base64,'+d.cover.jpeg+'" style="object-position:'+100*d.cover.x+'% center"></figure>':'<figure class="cover vinyl">'+ic('disc',108)+'</figure>'
 return '<header><div class="brand">'+logo()+'<b>Drifter <span>Scope</span></b></div><div class="issue">演唱分析报告 <i></i> <span>Nº '+esc(d.edition)+'</span></div></header>'+
 '<div class="hero">'+ribbon()+art+'<div class="identity"><div class="eyebrow">V O C A L　 P R O F I L E</div><h1>'+esc(d.title)+'</h1><div class="by"><strong>'+esc(d.artist)+'</strong><i></i>'+esc(d.version)+'<i></i>'+ic('clock',16)+clock(T)+'</div></div>'+
 '<div class="action">'+cue('听完整段',[[0,T]],'primary')+(d.video?'<button class="link interactive" id="watch">'+ic('film',17)+'看现场</button>':'')+'</div></div>'+
 '<div class="judgment"><div class="pick">'+ic('head',21)+'<b>'+(d.lead_in?'对照着听':'最值得听')+'</b><span>'+(d.lead_in?clock(d.lead_in[0])+' / '+clock(d.highlight[0]):clock(d.highlight[0])+' – '+clock(d.highlight[1]))+'</span></div><div><h2>'+esc(d.judgment)+'</h2><p>'+esc(d.why)+'</p></div>'+cue(d.lead_in?'两句对着听':'听这句',[d.lead_in,d.highlight].filter(Boolean),'round', 'play',true)+'</div>'
}
function facts(){
 let rows=[]
 if(d.notes.length){
  const min=d.notes.find(r=>r[2]==d.lo),most=d.highest.at(-1),long=d.longest
  rows.push(['keys','这段唱到的音',note(d.lo)+' – '+note(d.hi),'相隔 '+(d.hi-d.lo)+' 个半音',[min,most].map(r=>range(r[0]-.4,r[1]+.4))])
  rows.push(['top','最高音',note(d.hi),(d.labels?.high||'共出现 '+d.highest.length+' 次'),d.highest.slice(0,4).map(r=>range(r[0]-.4,r[1]+.4))])
  rows.push(['clock','保持最久的音',dec(long[1]-long[0])+' 秒',(d.labels?.long||note(long[2]))+'  ·  '+clock(long[0]),[range(long[0]-.42,long[1]+.35)]])
 }
 if(d.frequent){
   const k=d.frequent[0],n=d.notes.filter(r=>r[2]==k).sort((a,b)=>b[1]-b[0]-a[1]+a[0])
   let sample=[]
   if(!n.length){
    const pivot=d.melody.findIndex(x=>x!==null&&Math.round(x)===k)*d.step
    sample=[range(pivot-.35,pivot+.7)]
   }
   rows.push(['song','唱得最多的音',note(k),'累计约 '+dec(d.frequent[1]*d.step)+' 秒',n.length?n.slice(0,2).map(r=>range(r[0]-.25,r[1]+.2)):sample])
 }
 if(!rows.length)return ''
 return '<div class="facts">'+rows.map(([icon,label,v,ex,spans])=>'<div class="fact"><div>'+ic(icon,20)+esc(label)+'</div><strong>'+esc(v)+'</strong><small>'+esc(ex)+'</small>'+cue('听'+label,spans,'tap','play',true)+'</div>').join('')+'</div>'
}
function dna(){
 let s=grad('dna1','#1168e6','#25d4cb',true)+grad('dna2','#0bbebd','#416df8',true)
 function point(n,side){return [42+side*31*Math.sin(.032*n+.2),n]}
 for(let h=6;h<209;h+=7){
  let [a,y]=point(h,1),b=point(h,-1)[0]
  s+=path('M'+a+' '+y+'H'+b,'#5cc9e4',2.6,'none','opacity=".52"')
 }
 for(const side of [1,-1]){
  let p=''
  for(let h=0;h<=214;h++){
   let [a,y]=point(h,side);p+=(h?'L':'M')+fmt(a)+' '+y
  }
  s+=path(p,side>0?'url(#dna1)':'url(#dna2)',6.2)
 }
 return svg('声音 DNA 装饰',84,214,s,'helix')
}
function fingerprint(){
 return frame(cap(1,'这段演唱的特点'),'<div class="personal">'+dna()+'<div class="traits">'+d.traits.map((t,j)=>'<div class="trait"><div><span>'+esc(t.aspect)+'</span><b>'+esc(t.title)+'</b>'+cue('听'+t.title,[t.range,t.also].filter(Boolean),'mini','play',true)+'</div><p>'+esc(t.body)+'</p></div>').join('')+'</div></div>')
}
const isBlack=n=>[1,3,6,8,10].includes(n%12)
function piano(){
 const lo=Math.max(0,d.lo-5),hi=d.hi+6
 let keys=[],n=0,w=0
 for(let i=lo;i<=hi;i++){keys.push([i,n]);if(!isBlack(i))n++}
 w=382/n
 let s=grad('keyfill','#dbf6fc','#67e1dc',true)+grad('keysblue','#168bfc','#0846b4',true)
 function col(k){return k===d.hi||k===d.lo?'url(#keysblue)':k>=d.lo&&k<=d.hi?'url(#keyfill)':'#f6faff'}
 for(let bl of [false,true])for(let [k,idx] of keys){
   if(isBlack(k)!=bl)continue
   const x=7+(idx-(bl?.32:0))*w
   if(x<0)continue
   s+=box(x,4,w*(bl?.64:1)-1,bl?31:52,bl?(k===d.hi||k===d.lo?blue:k>=d.lo&&k<=d.hi?'#167fac':ink):col(k),2)+(bl?'':path('M'+(x+.5)+' 5v51h'+(w-1)+'V5','#c7dbea',.7))
 }
 for(let [k,idx] of keys)if(k===d.hi||k===d.lo||k===d.frequent?.[0]){
    const cx=7+(idx+(isBlack(k)?0:.5))*w
    s+=txt(cx,75,note(k),k===d.frequent?.[0]?sea:blue,'middle',14,700)
 }
 return svg('本段用到的音的范围',396,81,s,'keys')
}
function distribution(){
 let s='',groups=Object.entries(d.hist||{}).map(([k,v])=>[+k,v]).sort((a,b)=>b[1]-a[1]).slice(0,4)
 for(let [k,n] of groups)s+='<div class="bar"><b>'+note(k)+'</b><i><span style="width:'+100*n/d.frequent[1]+'%"></span></i><span>'+dec(n*d.step)+' 秒</span></div>'
 return s
}
function register(){
 if(!d.notes.length&&!d.frequent)return ''
 return frame(cap(2,'哪些音唱得最多'),(d.notes.length?piano():'')+(d.frequent?'<div class="bands">'+distribution()+'</div>':'')+
 '<div class="aside">'+(d.frequent?'在有标注的旋律里，'+note(d.frequent[0])+' 停留最久。'+(d.labels?.common?esc(d.labels.common)+'也落在这里。':''):'标出的琴键只涵盖这次唱到的范围。')+'</div>','range')
}
function lineData(arr,x,y,step=1){
 let gap=true,s=''
 for(let k=0;k<arr.length;k+=step){
  if(arr[k]==null){gap=true;continue}
  s+=(gap?'M':'L')+fmt(x(k))+' '+fmt(y(arr[k]));gap=false
 }
 return s
}
function graph(){
 const f=d.melody,ms=d.mix,x=t=>52+834*t/T
 let s=grad('area','#77dadd','#f7fefe',true)
 const lo=d.lo??(f.length?Math.floor(f.reduce((m,n)=>n==null?m:Math.min(m,n),130)):45)
 const hi=d.hi??(f.length?Math.ceil(f.reduce((m,n)=>n==null?m:Math.max(m,n),0)):72)
 const low=Math.min(lo,f.reduce((m,n)=>n==null?m:Math.min(m,n),lo))
 const top=Math.max(hi,f.reduce((m,n)=>n==null?m:Math.max(m,n),hi))
 const y=p=>145-103*(p-low)/Math.max(1,top-low)
 let a=d.group?d.chapters[d.group.index].range:d.highlight
 s+=box(x(a[0]),17,x(a[1])-x(a[0]),150,'#dff1ff',5)
 const amp=ms.map(n=>10**(n/20)),ceil=amp.reduce((v,n)=>Math.max(v,n),.001)
 let ps=lineData(amp,k=>x(k*.01),n=>165-(f.length?54:118)*n/ceil,Math.max(1,Math.floor(amp.length/1200)))
 s+=path(ps+' L886 165 H52Z','none',0,'url(#area)','opacity=".65"')+path(ps,'#36c4c6',1.2)
 if(f.length){
   for(let n of [...new Set([lo,Math.round((lo+hi)/2),hi])])s+=path('M52 '+y(n)+'H886','#c8ddef',1,'none','stroke-dasharray="4 4"')+txt(42,y(n)+5,note(n),'#496885','end',14)
   s+=path(lineData(f,k=>x(k*d.step),y),blue,2.65)
 }
 for(const m of d.marks){
  const [a,b]=m.range
  const n=d.notes.filter(v=>v[0]<b&&v[1]>a).at(-1)
  if(!n)continue
  const cx=x((a+b)/2),cy=y(n[2])
  s+=path('M'+cx+' 24 V'+cy,blue,1,'none','stroke-dasharray="2 3"')+dot(cx,cy,4.2,blue,'stroke="white" stroke-width="1.4"')+txt(Math.min(863,cx),17,m.title,blue,'middle',15,700)
 }
 for(let i=0;i<=6;i++){
  const t=i===6||T<6?i*T/6:Math.floor(i*T/6);s+=txt(x(t),186,T<6?fmt(i*T/6)+'s':clock(t),'#4a6786',i===6?'end':'middle',14)
 }
 s+='<line id="cursor" x1="0" x2="0" y1="5" y2="166" stroke="#06377b" stroke-width="2" visibility="hidden"/>'
 let text=d.group?'这 '+dec(a[1]-a[0])+' 秒，集中了全段约 '+Math.round(d.group.pct)+'% 的高音。':'再听一次，留意声音从哪里开始变化。'
 const legend=(f.length?'<span><b></b>歌声高低</span>':'')+'<span><i></i>录音强弱</span>'
 return frame(cap(d.notes.length||d.frequent?3:2,'演唱走势')+'<div class="peak"><h3>'+esc(text)+'</h3><div>'+legend+'</div></div>',
 '<div id="graph">'+svg('全段旋律、混音起伏及重点时刻',920,192,s,'timeline')+'</div><div class="chapters">'+d.chapters.map((r,i)=>'<div class="'+(d.group?.index===i?'accent':'')+'" style="--len:'+(r.range[1]-r.range[0])+'"><b>'+esc(r.name)+'</b><small>'+clock(r.range[0])+'</small>'+cue('听'+r.name,[r.range],'tap','play',true)+'</div>').join('')+'</div>'+
 '<div class="plotNote">'+(d.group?'按时长算，'+note(d.group.high)+' 及以上的音共 '+dec(d.group.all*d.step)+' 秒，蓝色区域占了 '+dec(d.group.parts[d.group.index]*d.step)+' 秒。蓝线空白处可能仍有人声。':'浅色区域为建议回听的段落。录音强弱包含伴奏。')+'</div>','land')
}
function pairView(item){
 const list=item.examples
 let s=''
 if(['gap','duration'].includes(item.view)){
  const gap=item.view==='gap',amount=x=>x.focus[1]-x.focus[0],total=x=>gap?x.next-x.focus[0]:amount(x)
  let scale=287/Math.max(...list.map(total))
  for(let [i,r] of list.entries()){
   const y=10+i*45,tail=(total(r)-amount(r)),end=amount(r)*scale,wide=total(r)*scale,c=i?sea:blue
   s+=txt(0,y+11,r.label,ink,'start',14,650)+box(70,y-1,end,14,c,4)+txt(70+end/2,y+29,dec(amount(r))+' 秒',c,'middle',13,600)
   if(gap)s+=box(70+end,y-1,Math.max(0,wide-end),14,'#d6e5f5',1)+path('M'+(70+wide)+' '+(y-4)+'v20',ink,1.5)+txt(Math.min(405,Math.max(70+wide+12,310)),y+29,'隔 '+dec(tail)+' 秒','#4a6381','end',13,600)
  }
 }else{
  let arr=list.map(v=>{let step=item.view==='pitch'?d.step:.01,raw=item.view==='pitch'?d.melody:d.mix
    let [x,y]=v.focus.map(t=>Math.ceil(t/step-1e-7)),a=raw.slice(x,y),b=a.filter(Number.isFinite)
    const mid=b.reduce((v,n)=>v+n,0)/Math.max(1,b.length)
    return a.map(n=>n==null?null:n-mid)
  })
  const span=Math.max(...arr.map(x=>x.length))
  const peak=arr.flat().reduce((m,n)=>Math.max(m,Math.abs(n)),.01)
  for(let [i,v] of arr.entries()){
    let y=23+45*i
    s+=txt(0,y+5,list[i].label,ink,'start',15,650)+path('M65 '+y+'H398','#bad0e6',1,'none','stroke-dasharray="4 4"')
    s+=path(lineData(v,k=>65+332*k/span,n=>y-19*n/peak),i?sea:blue,2.6)
  }
 }
 return svg(item.question,410,91,s,'miniPlot')
}
function scene(q,i){
 return '<div class="scene"><div class="qtitle"><span>'+ic(['time','tone','song'][i%3],21)+'</span><h3>'+esc(q.question)+'</h3></div><p>'+esc(q.hint)+'</p>'+pairView(q)+'<b>'+esc(q.answer)+'</b><div class="tools">'+cue('连听两句',q.examples.map(r=>r.range))+cue('只听细节',q.examples.map(r=>r.focus),'quiet','head')+cue('倒过来听',q.examples.map(r=>r.range).reverse(),'quiet','cycle')+'</div></div>'
}
function challenge(){
 let v=d.discoveries.slice(0,2)
 if(!v.length)return ''
 return frame(cap(d.notes.length||d.frequent?4:3,'唱法拆解','两句对着听')+'<div class="duet">'+v.map(scene).join('')+'</div>','','experiments')
}
function practice(){
 return '<div class="practice"><div class="practiceHead">'+ic('mic',27)+'<span>跟着唱一次</span></div><div><h3>'+esc(d.experiment)+'</h3><p>'+esc(d.try)+' '+esc(d.listen_for)+'</p></div>'+cue('听原句',[d.practice||d.highlight],'white')+'</div>'
}
document.title=d.artist+' · '+d.title+' — 演唱分析报告'
$('sheet').innerHTML=hero()+facts()+'<div class="topPair">'+fingerprint()+register()+'</div>'+graph()+challenge()+practice()+
 '<footer><span>DRIFTER　/　MUSIC SCOPE</span><span>'+esc(d.title)+'　·　'+esc(d.artist)+'　｜　仅分析本次录音</span></footer>'
function wordGuide(){
 if(!d.highlights.length)return ''
 const tiles=d.highlights.map(w=>'<article><div class="wordTitle"><b>'+esc(w.title)+'</b><small>'+(w.pitches.length?esc(w.pitches.map(note).join(' → '))+'　':'')+clock(w.focus[0])+'</small></div>'+
   '<p>'+esc(w.hear)+'</p><div class="wordData">'+(w.pitches.length?'最长单音 '+dec(w.sustain)+' 秒　':'')+'整字 '+dec(w.focus[1]-w.focus[0])+' 秒</div>'+
   '<div class="tools">'+cue('听原句',[w.range])+cue('只听这个字',[w.focus],'quiet','head')+'</div></article>').join('')
 return '<h2 class="moreTitle">点一个字，听他怎么唱</h2><p class="wordHint">先听原句，再单独听这个字。整字时长包括咬字和收尾。单音时长只算持续唱在同一个音上的那一段。</p><div id="words">'+tiles+'</div>'
}
function extra(){
 const notes=d.notes.map(([a,b,n],i)=>'<button data-note="'+i+'"><small>'+pad(i+1)+'</small><strong>'+note(n)+'</strong><span>'+dec(a)+' 秒</span></button>').join('')
 const chapters=d.chapters.map(s=>'<div class="chapter">'+cue(s.name,[s.range])+'<p>'+esc(s.hear)+'</p></div>').join('')
 const defs=d.discoveries.map(s=>'<p><b>'+esc(s.question)+'</b> '+esc(s.limit)+'</p>').join('')
 return wordGuide()+'<div class="moreTitle">继续探索</div><details><summary>逐段听完整段演唱</summary>'+chapters+'</details>'+
 d.discoveries.slice(2).map((s,i)=>'<details><summary>'+esc(s.question)+'</summary>'+scene(s,i+2)+'</details>').join('')+
 (notes?'<details id="explorer"><summary>逐个回听 '+d.notes.length+' 个音</summary><p>每个音都带上前后各 0.3 秒。可以按音高筛选。</p><div id="filters"><button class="selected" data-filter="all">全部</button>'+[...new Set(d.notes.map(n=>n[2]))].sort((a,b)=>a-b).map(n=>'<button data-filter="'+n+'">'+note(n)+'</button>').join('')+'</div><div id="noteList">'+notes+'</div></details>':'')+
 '<details><summary>数据来源与计算方法</summary><p>'+esc(d.scope)+'</p><p>'+esc(d.note_info)+'</p><p>'+esc(d.track_info)+'</p>'+
 (d.group?'<p>全段 '+dec(T)+' 秒，旋律有标注的时间约 '+dec(d.count*d.step)+' 秒。高音分布按有标注的时长计算。整段中落在 '+note(d.group.high)+' 或更高的时间约为 '+dec(d.group.all*d.step)+' 秒，其中 '+dec(d.group.parts[d.group.index]*d.step)+' 秒集中在「'+esc(d.chapters[d.group.index].name)+'」。最长的音按连续标注时长计算，唱得最多的音按旋律逐点归类后累计。</p>':'')+
 '<p>录音强弱是整条录音的起伏，包含录进去的伴奏和环境声。音名用国际通行的标记，C4 是钢琴中央的哆。字母后面的数字每增加一，音就高一个八度。</p>'+defs+'<button id="export">导出本次数据</button></details>'
}
$('extras').innerHTML=extra()
const m=$('media')
$('player').innerHTML='<div>'+ic('sound',23)+'<button id="toggle" aria-label="播放或暂停">'+ic('play')+'</button><span id="status">播放整段</span><span id="time">00:00</span><input id="seek" type="range" min="0" max="'+T+'" step=".005" value="0" aria-label="播放位置"><span>'+clock(T)+'</span><button id="rate" aria-label="调整回听速度">1×</button>'+(d.video?'<button id="show">'+ic('film',19)+'现场</button>':'')+'<button id="toNotes">'+ic('data',18)+'详情</button></div>'
let playId=0,queue=[],to=0,current=null,paused=false
function sync(){
 let t=m.currentTime
 $('time').textContent=clock(t)
 $('seek').value=t
 let x=52+834*t/T,c=$('cursor')
 c.setAttribute('visibility', t>0?'visible':'hidden')
 c.setAttribute('x1',x);c.setAttribute('x2',x)
}
function stop(pause=false){
 playId++
 m.pause()
 paused=pause
 $('toggle').innerHTML=ic('play')
 if(current)current.classList.remove('playing')
 if(!pause){current=null;$('status').textContent='回听结束'}
}
function resume(){
 const id=++playId
 paused=false
 if(current)current.classList.add('playing')
 $('toggle').innerHTML=ic('pause')
 m.play().catch(()=>{if(playId===id){stop();$('status').textContent='请用浏览器打开'}})
 function tick(){
  if(id!==playId)return
  sync()
  if(!m.seeking&&(m.ended||m.currentTime>=to-.002)){
    if(queue.length){m.pause();next()}
    else stop()
  }else requestAnimationFrame(tick)
 }
 requestAnimationFrame(tick)
}
function next(){
 let [a,b]=queue.shift();to=b;m.currentTime=a;resume()
}
function play(label,spans,btn=null){
 stop()
 current=btn;queue=spans.slice()
 $('status').textContent=label
 next()
}
document.querySelectorAll('[data-play]').forEach(btn=>btn.onclick=()=>{
 if(current===btn&&!paused)return stop()
 const q=cueList[+btn.dataset.play]
 play(q.label,q.spans,btn)
})
$('toggle').onclick=()=>{
 if(!m.paused)return stop(true)
 if(paused)return resume()
 play('播放整段',[[m.currentTime>=T-.05?0:m.currentTime,T]])
}
$('graph').onclick=e=>{
 const rect=$('graph').querySelector('svg').getBoundingClientRect()
 play('从这里听',[[Math.min(T-.08,Math.max(0,((e.clientX-rect.left)/rect.width*920-52)/834*T)),T]])
}
$('seek').oninput=e=>{
 const active=!m.paused,t=+e.target.value
 stop()
 queue=[];to=T;m.currentTime=t;$('status').textContent='播放整段'
 if(active&&t<T)resume()
}
m.onseeked=sync
$('rate').onclick=()=>{
 m.playbackRate=m.playbackRate===1?.75:1;$('rate').textContent=m.playbackRate+'×'
}
if(d.video){
 $('show').onclick=()=>$('film').hidden=!$('film').hidden
 $('watch').onclick=()=>{$('film').hidden=false;play('看现场',[[0,T]])}
}
$('shut').onclick=()=>$('film').hidden=true
$('toNotes').onclick=()=>{$('extras').querySelector('details').open=true;$('extras').scrollIntoView({behavior:'smooth'})}
document.querySelectorAll('[data-note]').forEach(b=>b.onclick=()=>{
 let [x,y,n]=d.notes[+b.dataset.note]
 play(note(n),[range(x-.3,y+.3)],b)
})
document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('[data-filter]').forEach(el=>el.classList.toggle('selected',el===b))
 document.querySelectorAll('[data-note]').forEach(el=>el.hidden=b.dataset.filter!=='all'&&d.notes[+el.dataset.note][2]!==+b.dataset.filter)
})
$('export').onclick=()=>{
 const {cover,...entry}=d
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(entry,null,2)],{type:'application/json'}))
 a.download='voice-profile.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000)
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&!m.paused)stop(true)})
window.addEventListener('beforeprint',()=>{
 const page=document.createElement('style')
 page.id='autoPage'
 page.textContent='@page{size:1056px '+(Math.ceil($('sheet').getBoundingClientRect().height)+2)+'px;margin:0}'
 document.head.append(page)
})
window.addEventListener('afterprint',()=>$('autoPage')?.remove())
sync();window.reportReady=true
})()
