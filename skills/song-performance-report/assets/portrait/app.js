'use strict';
(() => {
const $ = id => document.getElementById(id)
const d = JSON.parse($('data').textContent)
const T = d.duration, F = d.pitch_MIDI || [], M = d.mix, step = d.pitch_step || .005
const [G,A,W,S,L,V] = ['#f4c485','#7adbd9','#eee9dd','#9caeb8','#31434d','#c2adf3']
const esc = text => String(text ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c])
const pad = n => String(n).padStart(2,'0')
const when = t => Math.floor(t/60)+':'+pad(Math.floor(t%60))
const span = r => [r.start,r.end]
const stamp = r => r.start.toFixed(2)+' – '+r.end.toFixed(2)+' s'
const letter=(i,text)=>/^[AB](?:\s|[·.])/.test(text)?esc(text):(i?'B':'A')+'　'+esc(text)
const pitch = n => ['C','D♭','D','E♭','E','F','G♭','G','A♭','A','B♭','B'][n%12]+(Math.floor(n/12)-1)
const clamp = (x,a=0,b=1)=>Math.max(a,Math.min(b,x))
const rnd = x=>Math.round(x*10)/10
const extent = values => {
  let min=Infinity, max=-Infinity, count=0
  for(const v of values)if(Number.isFinite(v)){min=Math.min(min,v);max=Math.max(max,v);count++}
  return {min,max,count}
}
const f = extent(F), levels = extent(M)
const lo = Math.floor(f.min)-1, hi = Math.ceil(f.max)+1
const low = Math.floor(levels.min/5)*5-1, high=Math.ceil(levels.max/5)*5+1
function miniature(r){
  const a=r.start,b=r.end,x=t=>16+448*(t-a)/(b-a)
  const first=Math.ceil(a/step-1e-6),last=Math.ceil(b/step-1e-6)
  const covered=f.count&&extent(F.slice(first,last)).count>1
  const values=covered?F:M
  const min=covered?lo:low,max=covered?hi:high,dt=covered?step:.01
  const label=covered?pitch(lo)+' – '+pitch(hi):low+' – '+high+' dBFS'
  const y=v=>143-108*(v-min)/(max-min)
  let s=tx(16,18,covered?'音高':'电平',covered?G:A,'start')+tx(464,18,label,S,'end')
  for(const h of [35,89,143])s+=line(16,h,464,h)
  s+=trace(values,Math.ceil(a/dt-1e-6),Math.ceil(b/dt-1e-6),i=>x(i*dt),y,covered?G:A,2.1)
  s+=playhead(a,b,16,464,143)
  return '<div class="chart micro">'+chart(153,s,r.name||r.axis,480)+'</div>'
}
const jobs=[], heads=[], sheets=[]
function cue(label, ranges, flags={}, primary=false) {
  const i=jobs.push({label,ranges,...flags})-1
  return `<button class="cue${primary?' primary':''}" data-job="${i}">${esc(label)}</button>`
}
function add(id, title, contents) {
  sheets.push({id,title,contents})
}
function rows(records, fn) {
  return '<div class="rows evidence">'+records.map(fn).join('')+'</div>'
}
const logo=Array.from({length:6},(_,j)=>`<ellipse cx="${16+j*6.6}" cy="21" rx="9" ry="19" transform="rotate(-35 ${16+j*6.6} 21)"/>`).join('')
document.title=d.title+' · '+d.artist+'　/　DRIFTER'
const stats=[[T.toFixed(2)+' s','原片时长'],[d.sections.length,'已标注区间'],
  ...(f.count?[[pitch(Math.round(f.min))+' – '+pitch(Math.round(f.max)),'所选轨迹范围'],[Math.min(T,f.count*step).toFixed(2)+' s','核对过的轨迹']]:
  [[d.comparisons.length,'对照组'],[d.lenses.length,'听辨角度']])]
add('cover','Music Scope　 /　 Vocal Portrait',`
  <header class="mast"><div class="brand"><svg viewBox="0 0 66 42" fill="none" stroke="${G}" stroke-width="1.4">${logo}</svg>DRIFTER</div><nav id="menu"></nav></header>
  <div class="hero">
   <div class="intro"><div class="caps g">Music Scope　 /　 Vocal Portrait</div>
    <h1>${esc(d.title)}</h1><div class="kicker">${esc(d.artist)}</div>
    <h3>${esc(d.headline)}</h3><p>${esc(d.summary)}</p>
    <div class="actions">${cue('从头听',[[0,T]],{},true)}${d.video?cue('看现场',[[0,T]],{video:true}):''}
      ${d.anchor?cue('听关键乐句',[d.anchor]):''}</div>
   </div>
   <figure><div class="dial"><canvas id="orb" width="1500" height="1500" aria-label="声音轨道图"></canvas><i id="hand"></i></div>
   <figcaption>从正上方顺时针读时间。青色为录音电平。${f.count?'金线越靠外，音越高。':'外圈分隔乐段。'}<span class="interactive">点击回听。</span></figcaption></figure>
  </div>
  <div class="metrics">${stats.map(([value,label])=>`<div><strong>${value}</strong><span>${label}</span></div>`).join('')}</div>
  <p class="note">${esc(d.scope)}</p>`)

// SVG content for measured traces. Reviewed pitch gaps split the path.
const line=(x,y,u,v,c=L,width=1)=>`<line x1="${rnd(x)}" y1="${rnd(y)}" x2="${rnd(u)}" y2="${rnd(v)}" stroke="${c}" stroke-width="${width}"/>`
const tx=(x,y,t,c=S,a='middle')=>`<text x="${rnd(x)}" y="${rnd(y)}" font-size="14" text-anchor="${a}" fill="${c}">${esc(t)}</text>`
const rect=(x,y,w,h,c,o)=>`<rect x="${rnd(x)}" y="${y}" width="${rnd(w)}" height="${h}" fill="${c}" opacity="${o}"/>`
const path=(p,c,width=2)=>`<path d="${p}" fill="none" stroke="${c}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"/>`
const chart=(h,svg,label,width=1140)=>`<svg role="img" aria-label="${esc(label)}" class="viz" viewBox="0 0 ${width} ${h}">${svg}</svg>`
function trace(arr,start,end,x,y,color,width=1.9) {
  let s='',pen=false
  for(let i=Math.max(0,start);i<Math.min(end,arr.length);i++){
    if(!Number.isFinite(arr[i])){pen=false;continue}
    s+=(pen?'L':'M')+rnd(x(i))+' '+rnd(y(arr[i]))
    pen=true
  }
  return path(s,color,width)
}
function playhead(a,b,x0,x1,height) {
  return `<line class="playhead" data-t="${a},${b},${x0},${x1}" y1="0" y2="${height}" stroke="#fff2be" stroke-width="1.6" visibility="hidden"/>`
}
function grid(min,max,top,bottom,note=false) {
  const y=v=>bottom-(v-min)/(max-min)*(bottom-top)
  let svg='', step=Math.max(1,Math.ceil((max-min)/4))
  for(let i=min;i<=max;i+=step){
    svg+=line(74,y(i),1100,y(i))+tx(62,y(i)+4,note?pitch(i):i,S,'end')
  }
  return {y,svg}
}
function mixTrack(a,b,x,t) {
  const g=grid(low,high,t,t+110)
  return g.svg+trace(M,Math.round(a*100),Math.round(b*100),i=>x(i/100),g.y,A)
}
function times(a,b,x,y) {
  let s=''
  for(let j=0;j<=8;j++){
    const t=a+(b-a)*j/8
    s+=tx(x(t),y,b-a>30?when(t):t.toFixed(b-a<1?3:2)+'s')
  }
  return s
}
add('land','Vocal Landscape　/　声音地形',`
 <h2>从一个乐段听到下一段</h2>
 <div class="actions tiles" id="zoom">${['全段',...d.sections.map(r=>r.name)].map(name=>`<button>${esc(name)}</button>`).join('')}</div>
 <figure class="frame"><div class="line"><div class="key">${f.count?'<span class="g">核准音高</span>':''}<span class="a">录音电平 · dBFS</span></div><span id="view" class="note"></span></div>
 <div id="map" class="chart scroll"></div>
 <figcaption>${f.count?'曲线缺口表示没有核准音高。':'缺少经核准的主旋律，图示只保留录音电平。'}电平包含录音中全部声源。<span class="interactive">选择区间放大，点击图线回听。</span></figcaption></figure>
 <p id="sectionLabel" class="lead interactive"></p>
 <div class="actions"><button class="primary cue" id="playZone">听选中区间</button></div>`)
for(let n=0;n<d.sections.length;n+=6){
  add('part'+n,'Listening Guide　/　分段听记',`<h2>${when(d.sections[n].start)}　—　${when(d.sections[Math.min(d.sections.length,n+6)-1].end)}</h2>
  <div class="rule"></div>${rows(d.sections.slice(n,n+6),(r,i)=>`<article><span class="note">${pad(n+i+1)}　/　${stamp(r)}</span>
    <h3>${esc(r.name)}</h3>${miniature(r)}<p>${esc(r.listen)}</p><div class="actions">${cue('回听',[span(r)])}</div></article>`)}`)
}
function zoom(i){
  const zone=d.sections[i], [a,b]=zone?span(zone):[0,T]
  const x=t=>74+1026*(t-a)/(b-a)
  let y=53,s=''
  for(const [j,r] of d.sections.entries()){
    if(r.end<=a||r.start>=b)continue
    const width=x(r.end)-x(r.start),label=String(r.name)
    s+=rect(x(r.start),0,width,26,j%2?A:G,.14)
    if(width>16*label.length+8)s+=tx(x(r.start)+width/2,18,label,j%2?A:G)
    else if(width>28)s+=tx(x(r.start)+width/2,18,pad(j+1))
  }
  if(f.count){
    const g=grid(lo,hi,y,y+145,true)
    s+=g.svg+trace(F,Math.ceil(a/step),Math.ceil(b/step),j=>x(j*step),g.y,G)
    y+=185
  }
  s+=mixTrack(a,b,x,y)+times(a,b,x,y+140)+playhead(a,b,74,1100,y+112)
  $('map').innerHTML=chart(y+150,s,'乐段轨迹')
  $('map').onclick=e=>{
    const r=$('map').firstElementChild.getBoundingClientRect()
    const t=a+clamp(((e.clientX-r.left)/r.width*1140-74)/1026)*(b-a)
    play({label:'图上回听',ranges:[[Math.max(a,Math.min(t,b-.15)),b]]})
  }
  $('view').textContent=a.toFixed(2)+' – '+b.toFixed(2)+' s'
  $('sectionLabel').textContent=zone?zone.listen:d.scope
  $('playZone').onclick=()=>play({label:zone?zone.name:'原声',ranges:[[a,b]]})
  Array.from($('zoom').children).forEach((el,j)=>el.classList.toggle('active',i===j-1))
  registerHeads()
}

// Compare at original speed. Time zero is the beginning of each phrase.
function comparison(q){
  if(q.mode==='listen')return ''
  const note=q.mode==='pitch', duration=Math.max(...q.items.map(r=>r.end-r.start))
  const e=extent(q.items.flatMap(r=>r.values)), x=t=>74+1026*t/duration
  const g=grid(Math.floor(e.min)-1,Math.ceil(e.max)+1,15,194,note)
  let s=g.svg+times(0,duration,x,260)
  q.items.forEach((r,i)=>{
    const c=[G,A][i], [u,v]=r.focus
    s+=trace(r.values,0,r.values.length,k=>x(r.origin+k*r.step-r.start),g.y,c)
    s+=rect(x(u-r.start),209+14*i,x(v)-x(u),7,c,.86)
    s+=playhead(r.start,r.end,x(0),x(r.end-r.start),199)
  })
  return `<figure class="frame">
    <div class="key"><span class="g">${letter(0,q.items[0].label)}</span><span class="a">${letter(1,q.items[1].label)}</span></div>
    <div class="chart scroll">${chart(270,s,q.question)}</div>
    <figcaption>${note?'核准音高，A4 为 440 Hz。':'录音电平，单位为 dBFS。'}两句各自从零开始，横轴为经过时间。图下短线为重点回听区间。</figcaption></figure>`
}
for(const [j,q] of d.comparisons.entries()){
  add('pair'+j,'Technique Microscope　/　'+q.tab,`
  <h2>${esc(q.question)}</h2><p class="lead">${esc(q.prompt)}</p>
  <div class="actions">${cue('连听两句',q.items.map(span),{},true)}${cue('只听重点',q.items.map(r=>r.focus))}</div>
  ${comparison(q)}
  ${rows(q.items,(r,i)=>`<article>
    <h3 class="${i?'a':'g'}">${letter(i,r.label)}</h3>
    <div class="note">${stamp(r)}　/　重点 ${r.focus.map(t=>t.toFixed(2)).join(' – ')} s</div>
    <p>${esc(r.insight)}</p><div class="actions">${cue('听原句',[span(r)])}${cue('听重点',[r.focus])}</div>
    </article>`)}
  <p class="quote">${esc(q.detail)}</p>
  ${q.ask?`<div class="exper" style="margin-top:22px"><h4>${esc(q.ask)}</h4>
  <div class="actions">${['A','B','两者','不确定'].map((label,k)=>`<button data-vote="${j},${k}">${label}</button>`).join('')}</div>
  <aside class="status" id="answer${j}" aria-live="polite"></aside></div>`:''}`)
}
function evidence(r,i,stage=false,micro=false){
  return `<article>
    <span class="note">${pad(i+1)}　/　${stamp(r)}</span>
    <h3>${esc(r.axis||r.name)}</h3>${micro?miniature(r):''}
    <h4>${esc(r.listen)}</h4><p>${esc(r.reason)}</p>
    <div class="actions">${cue('回听',[span(r)])}${stage?cue('静音看动作',[span(r)],{video:true,mute:true}):''}${d.video?cue('看原片',[span(r)],{video:true}):''}</div>
  </article>`
}
if(d.lenses.length){
  add('lenses','Technical Atlas　/　技巧图谱',`<h2>这一次的演唱选择</h2>
    <p class="lead">每一项都可以放回原句复核。试着闭眼听一遍，再看标记。</p>
    ${rows(d.lenses,(r,i)=>evidence(r,i))}`)
}
function expression(){
  if(!d.tension?.length)return ''
  const x=t=>74+t/T*1026, y=v=>134-110*v
  const curve=d.tension.map(([t,v],i)=>(i?'L':'M')+rnd(x(t))+' '+rnd(y(v))).join('')
  const s=tx(54,28,'强')+tx(54,134,'弱')+line(74,134,1100,134)+path(curve,G,2.3)
    +mixTrack(0,T,x,177)+times(0,T,x,318)+playhead(0,T,x(0),x(T),290)
  return `<figure class="frame"><div class="key"><span class="g">张力 · 听感判断</span><span class="a">电平 · dBFS</span></div>
  <div class="chart scroll">${chart(330,s,'张力与录音电平对照')}</div><figcaption>上层为听者标注的相对张力，线连接各观察点。下层为录音电平。两轨独立刻度，无法由此推断歌者的内心感受。</figcaption></figure>`
}
if(d.expression||d.stage||d.tension?.length){
  const expr=d.expression?[{...d.expression,name:'听感与表达'}]:[]
  if(d.stage)expr.push({...d.stage,name:'现场表现'})
  add('expression','Expression Map　/　表达地图',`<h2>语气与张力</h2>
    ${expression()}${rows(expr,(r,i)=>evidence(r,i,r.name==='现场表现'))}`)
}
function moments(title,id,heading,items){
  for(let j=0;j<items.length;j+=6){
    add(id+(j||''),title,`<h2>${heading}</h2><div class="rule"></div>${rows(items.slice(j,j+6),(r,i)=>evidence(r,i+j,false,true))}`)
  }
}
moments('Music DNA　/　声音画像','traits','这次录音里，什么最容易辨认？',d.traits||[])

if(d.radar){
  const R=d.radar, coord=(j,v)=>[270+156*v*Math.sin(j*Math.PI*.4),213-156*v*Math.cos(j*Math.PI*.4)]
  const polygon=points=>'M'+points.map(([x,y])=>rnd(x)+' '+rnd(y)).join('L')+'Z'
  let svg=''
  for(let k=1;k<=5;k++)svg+=path(polygon(R.axes.map((_,i)=>coord(i,k/5))),L,1)
  R.axes.forEach((axis,i)=>{
    svg+=line(270,213,...coord(i,1))+tx(...coord(i,1.2),pad(i+1),W)
  })
  for(const [key,color] of [['a',G],['b',A]]){
    const points=R.axes.map((r,i)=>coord(i,r[key]/r.max))
    svg+=`<path d="${polygon(points)}" stroke="${color}" stroke-width="2.4" fill="${color}25"/>`
    for(const [x,y] of points)svg+=`<circle cx="${x}" cy="${y}" r="4" fill="${color}"/>`
  }
  const names=R.labels.map((label,i)=>`<span class="${i?'a':'g'}">${i?'B':'A'}　${esc(label)} · ${R.ranges[i].map(t=>t.toFixed(2)).join(' – ')} s</span>`).join('')
  add('radar','Vocal Pentagon　/　五维对照',`<h2>把两个片段放在一起听</h2>
  <p class="lead">各轴自零点向外线性增加，按表中各自的上限显示。图形面积不表示能力高低。</p>
  <div class="duet rev"><figure><div class="chart">${chart(410,svg,'五项测量值按显示上限绘图',540)}</div>
    <div class="key">${names}</div><div class="actions">${cue('两段对听',R.ranges,{},true)}</div></figure>
    <table class="numeric"><thead><tr><th>观察项与方法</th><th>A</th><th>B</th><th>上限</th></tr></thead>
    <tbody>${R.axes.map((axis,i)=>`<tr><td><span class="axisName">${pad(i+1)}　${esc(axis.name)}　${esc(axis.unit)}</span>
    <span class="axisMethod">${esc(axis.method)}</span>${axis.ranges?`<div class="actions">${cue('听这一项',axis.ranges)}</div>`:''}</td>
    <td>${esc(axis.a)}</td><td>${esc(axis.b)}</td><td>${esc(axis.max)}</td></tr>`).join('')}</tbody></table>
  </div><p class="quote">${esc(R.detail)}</p>`)
}
const picks=d.moments?.length?d.moments:d.comparisons.flatMap(q=>q.items.map(r=>({
  start:r.focus[0],end:r.focus[1],name:r.label,listen:r.insight,reason:q.prompt
}))).filter((r,i,all)=>all.findIndex(k=>k.start===r.start&&k.end===r.end)===i).slice(0,4)
moments('Signature Moments　/　标志性瞬间','moments','再听一次，你会留下哪一刻？',picks)

add('lab','Possibility Lab　/　听辨与表达实验',`
  <h2>把听见的变化留给下一次</h2><p class="lead">${esc(d.keep)}</p>
  <div class="actions">${d.anchor?cue('听这一句',[d.anchor]):''}</div>
  ${d.try_once?`<div class="exper two">
    <div><h3 class="expTitle"><span>01</span>尝试一次</h3><p>${esc(d.try_once)}</p></div>
    <div><h3 class="expTitle"><span>02</span>如何判断</h3><p>${esc(d.check)}</p></div>
  </div>`:''}
  ${d.practice?`<div class="actions">${cue('听一句，留一句给我',[d.practice],{practice:true},true)}<button id="cancel">结束练习</button></div>
   <p class="note">示范区间 ${d.practice.map(t=>t.toFixed(2)).join(' – ')} s。听完后留出等长静默。不开麦，不录音。</p>
   <aside class="status" id="turn" aria-live="polite"></aside>`:''}
  <div class="rule"></div><h3>我的听记</h3>
  <div class="interactive"><textarea id="journal" rows="4" aria-label="听记" placeholder="现在正在听什么？我想留下哪一种唱法？"></textarea>
  <div class="actions"><button id="save">导出听记</button><button id="dataset">导出报告数据</button></div>
  <p class="note">笔记只在本页暂存，关闭前请导出。数据文件含分析记录与轨迹，不含音视频。</p></div>
  <div class="paper"><div class="rule"></div><div class="rule"></div></div>`)
add('method','Evidence & Methods　/　分析依据',`
  <h2>如何复核这份报告</h2><p class="lead">${esc(d.scope)}</p>
  <div class="two copy"><div><h3>分析方法</h3><p>${esc(d.methods)}</p></div>
  <div><h3>解释边界</h3><p>${esc(d.limits)}</p></div></div>
  <p class="quote">本报告只描述这次录音。不同演唱、录音设备与后期处理都可能改变听感。</p>
  <div class="rule"></div><p class="note">DRIFTER　/　MUSIC SCOPE　　交互版包含录音或录像，分享前请核对权限。</p>
  <div class="actions"><button id="print">打印或保存为 PDF</button><a class="navlink" href="#cover">回到首页</a></div>`)
$('report').innerHTML=sheets.map(({id,title,contents},i)=>`
  <section class="sheet" id="${id}"><div class="inside">
    ${i?`<div class="record"><span>${pad(i+1)}　 /　 ${esc(title)}</span><span>DRIFTER　·　MUSIC SCOPE</span></div>`:''}
    ${contents}</div><div class="pageNo"><span>DRIFTER　 /　 MUSIC SCOPE</span><span>VOCAL PORTRAIT　　　${pad(i+1)}　 /　 ${sheets.length}</span></div>
  </section>`).join('')
$('menu').innerHTML=Object.entries({land:'地形',pair0:'对照',lenses:'技巧',expression:'表达',traits:'画像',radar:'五维',moments:'瞬间',lab:'实验',method:'依据'}).filter(([id])=>$(id)).map(([id,label])=>`<a href="#${id}">${label}</a>`).join('')

// Chronological radial plot with a separate band for each measured quantity.
function orbit(){
  const c=$('orb'), g=c.getContext('2d'), tau=Math.PI*2
  g.save()
  g.scale(c.width/680,c.height/680)
  g.translate(340,340)
  const angle=t=>t/T*tau-Math.PI/2, xy=(r,a)=>[Math.cos(a)*r,Math.sin(a)*r]
  function arc(r,a,b,col,width,o){
    g.globalAlpha=o;g.strokeStyle=col;g.lineWidth=width
    g.beginPath();g.arc(0,0,r,a,b);g.stroke()
  }
  function ray(a,r,v,col,width,o){
    g.globalAlpha=o;g.strokeStyle=col;g.lineWidth=width
    g.beginPath();g.moveTo(...xy(r,a));g.lineTo(...xy(v,a));g.stroke()
  }
  function text(x,y,t,h,color,font='monospace'){
    g.globalAlpha=1;g.fillStyle=color;g.font=h+'px '+font
    g.textAlign='center';g.textBaseline='middle';g.fillText(t,x,y)
  }
  const grad=g.createRadialGradient(0,0,75,0,0,310)
  grad.addColorStop(0,'#102a3111');grad.addColorStop(.44,'#399eaa19')
  grad.addColorStop(.75,'#4f9ba40c');grad.addColorStop(1,'#06101800')
  g.fillStyle=grad;g.fillRect(-340,-340,680,680)
  for(const r of [108,112,146,178,192,221,250,279,299,310])arc(r,0,tau,'#758a94',.8,.45)
  for(let k=0;k<600;k++)ray(angle(T*k/600),k%10?299:292,k%10?302:309,k%10?S:G,1,.55)
  const count=T<2?4:12
  for(let k=0;k<count;k++){
    const t=T*k/count,a=angle(t),label=T>=60?when(t):t.toFixed(T<2?2:1)
    text(...xy(320,a),label,13,S);ray(a,113,292,S,.6,.23)
  }
  for(const [j,r] of d.sections.entries()){
    const gap=Math.min(.012,(r.end-r.start)/T)
    arc(287,angle(r.start)+gap,angle(r.end)-gap,j%2?A:G,2,.72)
  }
  const width=Math.min(6,Math.max(.9,1210/M.length))
  for(let i=0;i<M.length;i+=Math.max(1,Math.floor(M.length/3600))){
    const a=angle(i/100),k=clamp((M[i]-low)/(high-low)),q=116+k*(f.count?59:160)
    ray(a,116,q,A,width,.15+k*.56);ray(a,q,q+1.7,'#d0ffff',width,.82)
  }
  for(let v=0;v<3;v++){
    g.shadowBlur=v===0?13:0;g.shadowColor=G
    for(let i=0;i<F.length;i+=Math.max(1,Math.floor(F.length/(v?3800:960)))){
      if(F[i]==null)continue
      const a=angle(i*step),q=182+(F[i]-lo)/(hi-lo)*95
      if(v===0)ray(a,q-7,q+3,'#eba85b',3,.32)
      if(v===1)ray(a,178,q,G,width,.18)
      if(v===2)ray(a,q-1,q+1,'#ffdc9f',width,.9)
    }
  }
  for(const r of picks){
    const a=angle(r.start)
    ray(a,105,288,G,1,.47);ray(a,285,290,W,4,.95)
  }
  text(0,-32,d.video?'VIDEO TAKE':'AUDIO TAKE',11,S)
  text(0,1,T.toFixed(2),T>=1000?32:39,W,'Georgia,serif');text(0,34,'SECONDS',10,A)
  g.restore()
  c.onclick=e=>{
    const b=c.getBoundingClientRect(),x=(e.clientX-b.left)/b.width-.5,y=(e.clientY-b.top)/b.height-.5
    const t=((Math.atan2(y,x)/tau+1.25)%1)*T
    play({label:'声音轨道',ranges:[[Math.hypot(x,y)<.13?0:Math.min(T-.04,t),T]]})
  }
}

// One media clock for timed replay, the playhead, and optional silent turns.
const p=$('player')
let active=null,queue=[],generation=0,limit=T,waiting=false,paused=false
$('seek').max=String(T)
$('show').hidden=!d.video
function registerHeads(){
  heads.length=0
  document.querySelectorAll('.playhead').forEach(el=>{
    const [a,b,x0,x1]=el.dataset.t.split(',').map(Number)
    heads.push({el,a,b,x0,x1})
  })
}
function update(){
  const t=Math.min(T,p.currentTime)
  $('hand').style.transform='rotate('+360*t/T+'deg)'
  $('hand').style.opacity=t>0?'1':'0'
  $('seek').value=String(t)
  $('clock').textContent=when(t)+' / '+when(T)
  for(const h of heads){
    const visible=t>=h.a&&t<h.b
    h.el.setAttribute('visibility',visible?'visible':'hidden')
    if(visible){
      const x=h.x0+(t-h.a)/(h.b-h.a)*(h.x1-h.x0)
      h.el.setAttribute('x1',x);h.el.setAttribute('x2',x)
    }
  }
}
function show(visible,mute=false){
  $('screen').hidden=!visible||!d.video
  p.muted=mute
  $('mute').textContent=mute?'恢复声音':'静音看动作'
  $('show').textContent=visible?'收起':'画面'
}
function stop(){
  generation++;p.pause();queue=[]
  waiting=false;paused=false;active=null;limit=T
  $('toggle').textContent='▶'
  if($('turn'))$('turn').textContent=''
}
function next(k){
  if(k!==generation)return
  if(!queue.length){
    $('toggle').textContent='▶'
    if(active?.practice){
      waiting=true;$('turn').textContent='轮到你了。';$('now').textContent='轮到你了'
      setTimeout(()=>{
        if(k===generation){waiting=false;$('turn').textContent=d.check;$('now').textContent='练习结束'}
      },1000*(d.practice[1]-d.practice[0]))
    }else $('now').textContent='回听结束'
    return
  }
  const [a,b]=queue.shift()
  limit=b;p.currentTime=a
  run(k)
}
function run(k){
  paused=false
  $('toggle').textContent='Ⅱ'
  $('now').textContent=active.label
  p.play().catch(()=>{
    if(k===generation){stop();$('now').textContent='播放失败，请检查浏览器音视频支持。'}
  })
  function tick(){
    if(k!==generation||paused)return
    update()
    if(!p.seeking&&(p.currentTime>=limit-.003||p.ended)){p.pause();next(k);return}
    requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
}
function play(job){
  stop();active=job;queue=job.ranges.slice()
  show(job.video,job.mute)
  if(job.practice)$('turn').textContent='先听原句。'
  next(generation)
}
$('toggle').onclick=()=>{
  if(waiting){stop();$('now').textContent='原声';return}
  if(!p.paused){generation++;p.pause();paused=true;$('toggle').textContent='▶';return}
  if(paused&&active){run(++generation);return}
  play({label:'原声',ranges:[[p.currentTime>=T-.02?0:p.currentTime,T]],video:!$('screen').hidden,mute:p.muted})
}
$('seek').oninput=e=>{
  const resume=!p.paused,t=+e.target.value
  stop()
  if(resume&&t<T)play({label:'原声',ranges:[[t,T]],video:!$('screen').hidden,mute:p.muted})
  else {p.currentTime=t;update()}
}
$('show').onclick=()=>show($('screen').hidden)
$('hide').onclick=()=>show(false)
$('mute').onclick=()=>show(true,!p.muted)
$('replay').onclick=()=>play({...(active||{label:'原声',ranges:[[0,T]]}),video:true,mute:p.muted})
$('full').onclick=()=>p.requestFullscreen?p.requestFullscreen():p.webkitEnterFullscreen?.()
p.onseeked=update;p.onclick=$('toggle').onclick
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
document.querySelectorAll('[data-job]').forEach(b=>b.onclick=()=>play(jobs[+b.dataset.job]))
document.querySelectorAll('[data-vote]').forEach(b=>b.onclick=()=>{
  const [i,j]=b.dataset.vote.split(',').map(Number)
  $('answer'+i).textContent=d.comparisons[i].answers[j]
})
Array.from($('zoom').children).forEach((b,i)=>b.onclick=()=>{zoom(i-1);update()})
if($('cancel'))$('cancel').onclick=()=>{stop();$('now').textContent='练习结束'}
const notes=[]
$('pin').onclick=()=>{
  const t=+p.currentTime.toFixed(3)
  if(!notes.includes(t)){
    notes.push(t)
    $('journal').value+=($('journal').value?'\n':'')+t.toFixed(3)+' s　'
    $('pin').textContent='已记 '+notes.length
  }
}
function save(name,obj){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}))
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
$('save').onclick=()=>save('listening-notes.json',{title:d.title,artist:d.artist,marks:notes,notes:$('journal').value})
$('dataset').onclick=()=>save('report-data.json',d)
$('print').onclick=()=>window.print()
zoom(-1);orbit();update()
window.reportReady=true
})()
