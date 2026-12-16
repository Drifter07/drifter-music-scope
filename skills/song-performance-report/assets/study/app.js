'use strict'
;(()=>{
const $ = id=>document.getElementById(id)
const d=JSON.parse($('data').textContent), st=d.study, T=d.duration, dt=d.pitch_step, o=d.overall
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pad=n=>String(n).padStart(2,'0'), fmt=n=>Number.isFinite(n)?String(+n.toFixed(2)):'—'
const clock=t=>Math.floor(Math.round(t*100)/6000)+':'+pad(Math.floor(Math.round(t*100)/100)%60)+'.'+pad(Math.round(t*100)%100)
const range=r=>[r.start,r.end], stamp=a=>a.map(x=>x.toFixed(3).replace(/0$/,'')).join(' – ')+' s'
const note=n=>['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'][Math.round(n)%12]+(Math.floor(Math.round(n)/12)-1)
const cover=m=>d.pitch_MIDI.length&&m.total?(100*m.valid/m.total).toFixed(1)+'%':'—'
const band=m=>m.band?m.band.map(note).join(' – '):'—'
const pages=[],jobs=[],A='#82e6cf',B='#ffbd7f',muted='#abc4ce',rule='#365360'
const cue=(name,spans,css='',video=false)=>'<button class="'+css+'" data-cue="'+(jobs.push({name,spans,video})-1)+'">▶ '+esc(name)+'</button>'
const sub=t=>'<h3 class="section">'+esc(t)+'</h3>'
const title=(en,h)=>'<div class="eyebrow">'+esc(en)+'</div><h2>'+esc(h)+'</h2>'
const legend=(a,b)=>'<div class="legend"><span>'+a+'</span><span>'+b+'</span></div>'
const stat=(n,u,l)=>'<div><strong>'+esc(n)+' <em>'+esc(u)+'</em></strong><small>'+esc(l)+'</small></div>'
const fig=(name,h,s)=>'<div class="chart"><svg class="plot" role="img" aria-label="'+esc(name)+'" viewBox="0 0 720 '+h+'">'+s+'</svg></div>'
const f=n=>Math.round(n*100)/100
const text=(x,y,t,c=muted,anchor='start')=>'<text x="'+f(x)+'" y="'+f(y)+'" text-anchor="'+anchor+'" fill="'+c+'">'+esc(t)+'</text>'
const line=(x,y,X,Y,c=rule,w=1)=>'<path d="M'+f(x)+' '+f(y)+'L'+f(X)+' '+f(Y)+'" stroke="'+c+'" stroke-width="'+w+'"/>'
const box=(x,y,w,h,c,op=1)=>'<rect x="'+f(x)+'" y="'+y+'" width="'+f(w)+'" height="'+h+'" fill="'+c+'" opacity="'+op+'"/>'
const head=(a,b,x,end,y,h)=>'<line class="cursor" data-zone="'+[a,b,x,end].join(',')+'" stroke="#fff" stroke-width="1.4" y1="'+y+'" y2="'+(y+h)+'" visibility="hidden"/>'
function trace(arr,step,a,b,x,y,color){
 let s='',pen=false
 for(let i=Math.ceil(a/step-1e-7);i<Math.min(arr.length,Math.ceil(b/step-1e-7));i++){
  if(!Number.isFinite(arr[i])){pen=false;continue}
  s+=(pen?'L':'M')+f(x(i*step))+' '+f(y(arr[i]));pen=true
 }
 return '<path d="'+s+'" fill="none" stroke="'+color+'" stroke-linejoin="round" stroke-width="2"/>'
}
function extent(rows){
 let low=Infinity,high=-Infinity
 for(const v of rows)if(Number.isFinite(v)){low=Math.min(low,v);high=Math.max(high,v)}
 return [low,high]
}
function landscape(){
 const x=t=>53+644*t/T,F=d.pitch_MIDI,has=F.length,top=has?161:54
 let s=''
 for(const [i,r] of d.sections.entries()){
  let width=x(r.end)-x(r.start)
  s+=box(x(r.start),0,width,22,i%2?B:A,.13)
  if(width>27)s+=text(x(r.start)+7,16,width>r.name.length*15+20?r.name:pad(i+1),i%2?B:A)
 }
 for(let i=0;i<=4;i++){
  const t=i*T/4
  s+=line(x(t),24,x(t),top+56)+text(x(t),top+77,fmt(t)+' s',muted,i===4?'end':'middle')
 }
 if(has){
  const [l,h]=extent(F),lo=Math.floor(l)-1,hi=Math.ceil(h)+1
  const y=n=>136-(n-lo)*93/(hi-lo)
  for(const n of [lo,Math.round((lo+hi)/2),hi])s+=text(0,y(n)+4,note(n))+line(53,y(n),697,y(n))
  s+=trace(F,dt,0,T,x,y,A)
 }
 const [low,high]=extent(d.mix),floor=Math.floor(low/5)*5,ceil=Math.ceil(high/5)*5+1
 const db=v=>top+55-52*(v-floor)/(ceil-floor)
 s+=text(0,top+8,ceil)+text(0,top+55,floor)+line(53,top+55,697,top+55)
 s+=trace(d.mix,.01,0,T,x,db,B)+head(0,T,53,697,24,top+32)
 return '<figure class="panel">'+legend(has?'<b style="color:'+A+'">━</b>　复核音高　/　A4 = 440 Hz':'原片时间轴','<b style="color:'+B+'">━</b>　录音电平　/　dBFS')+
  fig('原片全程的复核音高与录音电平',top+84,s)+'<small>'+(has?'音高线断开表示缺少核准值。':'未核准主旋律，仅显示录音电平。')+'电平包含全部声源。</small></figure>'
}
function ledger(records){
 return '<div class="ledger"><table><thead><tr><th>段落 / 原片秒数</th><th>音高 P5–95</th><th>覆盖率</th><th>电平中位</th><th>段落变化</th></tr></thead><tbody>'+
 records.map(r=>'<tr><td>'+esc(r.name)+'<small>'+stamp(range(r))+'</small>'+(r.status==='music'?'':'<small>'+(r.status==='other'?'非演唱':'待核实')+'</small>')+cue('回听',[range(r)],'action')+'</td><td>'+band(r.metrics)+'</td><td>'+cover(r.metrics)+'</td><td>'+fmt(r.metrics.level)+' dBFS</td><td style="max-width:32ch">'+esc(r.listen)+'</td></tr>').join('')+'</tbody></table>'+records.map(r=>'<p class="mobile-note note">'+esc(r.name)+'　'+esc(r.listen)+'</p>').join('')+'</div>'
}
function register(records){
 const limit=d.note_study?.high_midi
 if(!limit||records.length>6)return ''
 const step=33
 let s=''
 for(const [i,r] of records.entries()){
  const m=r.metrics,y=i*step+12
  const normal=m.valid/m.total, high=m.high/m.total
  s+=text(1,y+7,r.name.slice(0,8))+box(127,y-5,369,14,rule)
  s+=box(127,y-5,369*normal,14,A)+box(127,y-5,369*high,14,B)
  s+=text(594,y+7,fmt(m.high*dt)+' s',B,'end')+text(711,y+7,m.valid?(100*m.high/m.valid).toFixed(1)+'%':'—',muted,'end')
 }
 return '<figure class="panel">'+legend('橙色　'+note(limit)+' 及以上　 /　青色　其余复核点','高音时长　 /　占复核点')+
 fig('逐段覆盖及高音时长',records.length*step+4,s)+'<small>每条代表该段的全部时间，深灰为未复核部分。右列只在有音高的帧中统计，按最近半音归类。</small></figure>'
}
function notePage(){
 const spec=d.note_study,rows=spec.notes,kept=rows.filter(z=>Number.isFinite(z.offset)),g=r=>r.ms<=200?0:r.ms<400?1:2
 const colors=[B,muted,A],size=Math.max(25,Math.ceil(kept.reduce((m,r)=>Math.max(m,Math.abs(r.offset)),0)/25)*25)
 const x=t=>73+615*t/T, y=c=>101-72*c/size
 let s=''
 for(const v of [-size,0,size])s+=text(58,y(v)+4,v,muted,'end')+line(73,y(v),688,y(v))
 for(let i=0;i<=4;i++)s+=line(x(T*i/4),20,x(T*i/4),180)+text(x(T*i/4),202,fmt(T*i/4)+' s',muted,'middle')
 for(const r of kept){
  s+='<circle cx="'+f(x((r.start+r.end)/2))+'" cy="'+f(y(r.offset))+'" r="4" fill="'+colors[g(r)]+'" opacity=".88"><title>'+stamp(range(r))+'　'+note(r.label)+'　'+fmt(r.offset)+' 音分</title></circle>'
 }
 s+=head(0,T,73,688,20,160)
 const median=vs=>{
  const a=vs.sort((u,v)=>u-v),n=a.length
  return !n?'—':fmt((a[Math.floor((n-1)/2)]+a[Math.floor(n/2)])/2)
 }
 const groups=['短音 ≤ 200 ms','中间时长','长音 ≥ 400 ms'].map((label,i)=>{
  const all=rows.filter(r=>g(r)===i),meas=all.filter(r=>Number.isFinite(r.offset))
  return '<tr><td>'+label+'</td><td class="num">'+meas.length+' / '+all.length+'</td><td class="num">'+median(meas.map(r=>Math.abs(r.offset)))+'</td><td class="num">'+median(meas.map(r=>r.width))+'</td></tr>'
 }).join('')
 return title('NOTES　 /　音段索引',rows.length+' 个音段，哪些值得再听？')+'<p>'+esc(spec.basis)+'</p>'+
 '<figure class="panel">'+legend('音段中位音高 − 标注中心　/　音分','<span style="color:'+B+'">短音</span>　中间　<span style="color:'+A+'">长音</span>')+
 fig('音段中心与标注之间的有符号差值',214,s)+'<small>每点一个音段，横坐标为时间中点。零线取标注的音名中心。滑入、收尾和标注边界均会影响读数。</small></figure>'+
 '<table><thead><tr><th>按标注时长</th><th class="num">纳入 / 全部</th><th class="num">中心距离</th><th class="num">起伏宽度</th></tr></thead><tbody>'+groups+'</tbody></table>'+
 '<p class="note">末两列单位为音分。先对每个音段求中心绝对距离及 P95 − P5，再按时长组取中位数。每段至少 5 个有效点且覆盖达到 75%。</p>'+
 '<div class="point"><p>'+esc(spec.insight)+'</p></div>'+
 '<details class="browse"><summary>逐音回听　 /　'+rows.length+' 个音段</summary><div><table><thead><tr><th>原片秒数</th><th>音名</th><th>中心差</th><th>起伏</th><th>复核点</th></tr></thead><tbody>'+
 rows.map(r=>'<tr><td>'+cue(fmt(r.start)+' s',[[Math.max(0,r.start-.25),Math.min(T,r.end+.25)]],'action')+'</td><td>'+note(r.label)+'</td><td>'+fmt(r.offset)+'</td><td>'+fmt(r.width)+'</td><td>'+r.valid+'/'+r.total+'</td></tr>').join('')+
 '</tbody></table></div></details><p class="note">交互版可逐个音段回听，前后各留约 250 毫秒。完整读数可在底栏导出。</p>'
}

document.title=d.title+' · '+d.artist+' | DRIFTER'
const first=d.comparisons[0],full=range({start:0,end:T})
pages.push('<div class="eyebrow">PERFORMANCE STUDY　 /　演唱数据报告</div>'+
 '<h1>'+esc(d.title)+'</h1><div class="by">'+esc(d.artist)+'　·　'+esc(d.scope)+'</div>'+
 '<p class="lead">'+esc(d.headline)+'</p><p class="intro">'+esc(d.summary)+'</p>'+
 '<div class="actions">'+cue('听关键乐句',[d.anchor],'core')+cue('对听 A / B',first.items.map(range))+cue('从头播放',[full])+(d.video?cue('看现场',[d.anchor],'',true):'')+'</div>'+
 landscape()+'<div class="statset">'+stat(T.toFixed(2),'s','素材时长')+
 (d.pitch_MIDI.length?stat(band(o),'','复核音高 P5–95')+stat(cover(o),'','复核音高约 '+fmt(o.valid*dt)+' s'):stat(d.sections.length,'','段落数')+stat(d.comparisons.length,'','成组对照'))+
 stat(fmt(o.level),'dBFS','录音电平中位')+'</div>'+
 (d.note_study?sub('先听这两处')+'<div class="duo">'+first.items.map((r,i)=>'<div><strong class="'+(i?'two':'one')+'">'+esc(r.label)+'　'+stamp(r.focus)+'</strong><p>'+esc(r.insight)+'</p>'+cue('放回乐句',[range(r)],'action')+'</div>').join('')+'</div>':sub('乐段纵览')+ledger(d.sections.slice(0,2)))+'<p class="note">'+(d.note_study?'分段统计见下页。':d.sections.length>2?'其余段落见下页。':'')+(d.pitch_MIDI.length?'音高分布仅代表复核样本。覆盖率为复核帧数占时段内全部网格点的比例。':'音高未核准，表中只列录音电平。')+'</p>')
let plotted=false
for(let j=d.note_study?0:2;j<d.sections.length;j+=7){
 const records=d.sections.slice(j,j+7)
 const addPlot=records.length<=5&&d.pitch_MIDI.length
 pages.push(title('STRUCTURE　 /　段落记录','原片分段数据')+ledger(records)+register(records)+(addPlot?distribution():''))
 if(addPlot)plotted=true
}
function contrast(q){
 const items=q.items, name=i=>i?'B':'A'
 let s='',explain=''
 if('next' in items[0]){
  const max=Math.max(...items.map(i=>i.next-i.focus[0])),x=t=>44+628*t/max
  for(let i=0;i<=4;i++)s+=text(x(max*i/4),19,fmt(max*i/4)+' s',muted,'middle')+line(x(max*i/4),29,x(max*i/4),177)
  items.forEach((r,i)=>{
   const [a,b]=r.focus,y=49+76*i,c=i?B:A
   s+=text(5,y+19,name(i),c)+box(x(0),y,x(b-a)-44,26,c)+box(x(b-a),y,x(r.next-a)-x(b-a),26,c,.15)
   if(r.core)s+=box(x(r.core[0]-a),y+10,x(r.core[1]-a)-x(r.core[0]-a),6,'#103441',.85)
   s+=line(x(r.next-a),y-8,x(r.next-a),y+34,'white',2)
   s+=text(44,y+47,r.metrics.ms+' ms',c)+text(x(r.next-a),y+47,'间隔 '+r.metrics.gap+' ms',muted,'end')
   s+=head(a,r.next,44,x(r.next-a),y-4,34)
  })
  explain=items[0].core?'实色为整字，内部深线为主音，浅色为字间空隙，白线为下一字起点。':'实色表示标注时段，浅色表示此后间隔，白线标出下一音起点。'
 }else{
  const pitch=q.mode==='pitch',step=pitch?dt:.01,arr=pitch?d.pitch_MIDI:d.mix
  const values=items.flatMap(r=>arr.slice(...r.focus.map(t=>Math.ceil(t/step-1e-7)))).filter(Number.isFinite)
  const [l,h]=extent(values),wide=pitch&&h-l>=5,ref=pitch?Math.round(wide?l:(q.axis_midi??(l+h)/2)):0
  const scale=n=>pitch?100*(n-ref):n
  const lo=wide?scale(l)-55:Math.floor(scale(l))-1,hi=wide?scale(h)+55:Math.ceil(scale(h))+1
  const y=n=>167-(scale(n)-lo)*133/(hi-lo)
  const max=Math.max(...items.map(r=>r.focus[1]-r.focus[0]))
  const x=t=>72+605*t/max
  for(let j=0;j<=4;j++){
   const t=j*max/4
   s+=line(x(t),28,x(t),167)+text(x(t),191,fmt(t)+' s',muted,'middle')
  }
  for(const v of (wide?[100*Math.round(l-ref),100*Math.round((lo+hi)/200),100*Math.round(h-ref)]:[lo,(lo+hi)/2,hi])){
   let p=167-(v-lo)*133/(hi-lo)
   s+=line(72,p,677,p)+text(62,p+4,wide?note(ref+v/100):fmt(v),muted,'end')
  }
  items.forEach((r,i)=>{
   const [a,b]=r.focus
   s+=trace(arr,step,a,b,t=>x(t-a),y,i?B:A)+head(a,b,72,x(b-a),28,139)
  })
  explain='两个窗口从各自起点对齐，横轴为经过时间。'+(wide?'纵轴按半音等距排列，标记为音名。':pitch?'纵轴为相对 '+note(ref)+' 的音分差。':'纵轴为录音电平，单位 dBFS。')
 }
 return '<figure class="panel">'+legend('<span style="color:'+A+'">A　'+esc(items[0].label)+'</span>','<span style="color:'+B+'">B　'+esc(items[1].label)+'</span>')+fig(q.tab,201,s)+'<small>'+explain+'</small></figure>'
}
function bands(q){
 const pts=q.bands
 let s=''
 for(const [i,row] of pts.entries()){
  let x=53
  const y=7+i*34,c=i?B:A
  s+=text(8,y+14,i?'B':'A',c)
  for(let j=0;j<3;j++){
   const pct=[row.pct[0],row.pct[1],row.upper][j], w=552*pct/100
   s+=box(x,y,w,18,[rule,muted,c][j])
   if(w>61)s+=text(x+w/2,y+14,'H'+(j===2?'3–8':j+1),j?'#102c3a':'white','middle')
   x+=w
  }
  s+=text(703,y+14,fmt(row.upper)+'%',c,'end')
 }
 return '<figure class="panel">'+legend('同一窗口内的谐波分布','H3–8 合计')+fig('前八阶峰功率占比',66,s)+'<small>每条合计 100%。由左至右为基频、第二阶、第三至第八阶。只计匹配频带，含伴奏。</small></figure>'
}
function table(rows){
 return '<table><thead><tr><th>测量项</th><th class="num one">A</th><th class="num two">B</th><th class="num">B − A</th></tr></thead><tbody>'+
 rows.filter(([,u,a,b])=>Number.isFinite(a)&&Number.isFinite(b)).map(([key,u,a,b])=>'<tr><td>'+esc(key)+' <small style="display:inline">'+esc(u)+'</small></td><td class="num one">'+fmt(a)+'</td><td class="num two">'+fmt(b)+'</td><td class="num">'+(f(b-a)>0?'+':'')+fmt(b-a)+'</td></tr>').join('')+'</tbody></table>'
}
for(const [i,q] of d.comparisons.entries()){
 const rows=[['ms',q.items[0].core?'整字时长':'窗口时长','ms'],['core','主音时长','ms'],['gap',q.items[0].core?'字间空隙':'收尾至下一音','ms'],['ioi',q.items[0].core?'字头至下一字头':'起点至下一音','ms'],['hz','复核基频中位','Hz'],['width','音高 P95 − P5','音分'],['level','录音电平中位','dBFS'],['spread','电平 P90 − P10','dB']].map(([k,n,u])=>[n,u,...q.items.map(r=>r.metrics[k])])
 pages.push(title('A / B　 '+pad(i+1)+'　·　'+q.tab,q.question)+'<p>'+esc(q.prompt)+'</p>'+
 '<div class="actions">'+cue('连听两句',q.items.map(range),'core')+cue('只听标记处',q.items.map(r=>r.focus))+cue('倒序 B / A',q.items.map(r=>r.focus).reverse())+'</div>'+
 contrast(q)+(q.bands?bands(q):'')+table(q.items[0].core?rows.slice(0,4):q.bands?rows.slice(4,7):rows)+'<div class="duo">'+q.items.map((r,j)=>'<div><strong class="'+(j?'two':'one')+'">'+(j?'B':'A')+'　'+stamp(r.focus)+'</strong><p>'+esc(r.insight)+'</p><small>'+(d.pitch_MIDI.length?'复核点 '+r.metrics.valid+' / '+r.metrics.total+'　':'')+'</small>'+cue('单听',[r.focus],'action')+'</div>').join('')+'</div>'+
 '<div class="point"><p>'+esc(q.detail)+'</p></div><p class="note"><b>对照条件　</b>'+esc(q.match)+'</p><p class="note"><b>其他解释　</b>'+esc(q.alternative)+'</p>')
}
if(d.note_study)pages.push(notePage())
function distribution(){
 if(!d.pitch_MIDI.length)return ''
 const [lo,hi]=extent(d.pitch_MIDI)
 const min=Math.round(lo),max=Math.round(hi),bins=max-min+1
 const freqs=Array(bins).fill(0)
 for(const v of d.pitch_MIDI)if(Number.isFinite(v))freqs[Math.round(v)-min]++
 const largest=Math.max(...freqs),w=650/bins
 let s=line(35,122,685,122)
 for(const [i,count] of freqs.entries()){
  const x=35+(i+.5)*w, h=91*count/largest, label=bins<=18||i%Math.ceil(bins/8)===0
  const bw=Math.min(48,w*.66)
  s+=box(x-bw/2,122-h,bw,h,count===largest?B:A,.94)
  if(label)s+=text(x,145,note(min+i),muted,'middle')
  if(count&&label&&bins<=18&&(bins<16||count===largest))s+=text(x,112-h,fmt(count*dt),count===largest?B:A,'middle')
 }
 return '<figure class="panel">'+legend('已复核 '+o.valid+' 帧　/　约 '+fmt(o.valid*dt)+' s','按最近半音累计　/　秒')+fig('复核轨迹各半音累计时长',154,s)+'<small>橙色为复核样本最多的一组。长音可能跨越多个半音。空白处也可能有未能确认的音。</small></figure>'
}
function harmonics(r){
 const w=426
 let s=''
 for(const [i,axis] of r.axes.entries()){
  const y=16+34*i
  s+=text(0,y+7,axis.name)+text(711,y+7,fmt(axis.max)+' '+axis.unit,muted,'end')
  s+=box(146,y-6,w,6,rule)+box(146,y+4,w,6,rule)
  s+=box(146,y-6,w*axis.a/axis.max,6,A)+box(146,y+4,w*axis.b/axis.max,6,B)
 }
 return '<figure class="panel">'+legend('<span style="color:'+A+'">A　上轨</span>','<span style="color:'+B+'">B　下轨</span>')+fig('两段声音的分轴测量',173,s)+'<small>每行从零到右侧标出的上限。只在同一行内比较长度。</small></figure>'
}

function entry(r){
 const m=r.metrics
 return '<div class="entry"><div><strong>'+esc(r.name||r.axis)+'</strong><small>'+stamp(range(r))+'</small>'+
 cue('回听',[range(r)],'action')+(d.video?cue('现场',[range(r)],'action',true):'')+'</div><div><p>'+esc(r.listen)+' '+esc(r.reason)+'</p>'+
 (m?'<small>'+(m.hz&&m.valid>=m.total*.75?'复核基频中位 '+fmt(m.hz)+' Hz　':'')+'录音电平中位 '+fmt(m.level)+' dBFS</small>':'')+'</div></div>'
}
function checks(){
 if(!st.checks)return ''
 const cols=st.checks.map(r=>'<tr><td>'+esc(r.label)+'<small>'+stamp(r.focus)+'</small></td>'+
 r.trials.map(m=>'<td class="num">'+fmt(m.width)+'<small>'+m.valid+'/'+m.total+'</small></td>').join('')+
 '<td class="num">'+fmt(r.trials[1].h3)+(Number.isFinite(r.trials[1].h3)?'%':'')+'</td></tr>')
 return sub('换三种窗长，再看音高起伏')+'<table><thead><tr><th>原片选段</th><th class="num">48 ms</th><th class="num">64 ms</th><th class="num">80 ms</th><th class="num">H3 占比</th></tr></thead><tbody>'+cols.join('')+'</tbody></table>'+
 '<p class="note">参照 '+[...new Set(st.checks.map(r=>fmt(r.ref)))].join(' / ')+' Hz。三列为音高宽度（音分）及匹配帧数 / 总帧数。H3 取 64 ms 窗内第三谐波占前四阶匹配峰功率之和的比例中位数。低于 75% 或不足 20 帧时留空。</p>'
}
const entries=[...d.lenses,...(d.stage?[{...d.stage,name:'现场动作'}]:[]),...(d.expression?[{...d.expression,name:'听感解读'}]:[])]
if(!entries.length)pages.push(title('OBSERVATIONS　 /　听辨','换一个解释')+(plotted?'':distribution())+'<p>'+esc(st.counter)+'</p>')
for(let j=0;j<entries.length;j+=6)pages.push(title('OBSERVATIONS　 /　声音细节','从局部处理到乐句走向')+
 (j===0&&entries.length<=4&&!plotted?distribution():'')+entries.slice(j,j+6).map(entry).join('')+(j||entries.length>5?'':checks())+(j?'':sub('换一个解释')+'<p>'+esc(st.counter)+'</p>'))
if(d.radar){
 const r=d.radar
 pages.push(title('ACOUSTICS　 /　局部声学','两段声音的五项测量')+
 '<p>'+esc(r.detail)+'</p><div class="duo">'+r.ranges.map((a,i)=>'<div><strong>'+(i?'B':'A')+'　'+esc(r.labels[i])+'</strong><p class="mono">'+stamp(a)+'</p>'+cue('播放',[a],'action')+'</div>').join('')+'</div>'+
 harmonics(r)+table(r.axes.map(x=>[x.name,x.unit==='%'?'% · 差值为百分点':x.unit,x.a,x.b]))+
 sub('怎样读这五项')+r.axes.map(a=>'<p class="small"><b>'+esc(a.name)+'　</b>'+esc(a.method)+'</p>').join('')+
 '<p class="note">五项分别使用各自的量纲，只对这里选定的两段负责。音高起伏包含滑动和摆动。</p>')
}
if(st.checks&&(!entries.length||entries.length>5))pages.push(title('CHECK　 /　复算','测量对窗长敏感吗？')+checks()+'<p>'+esc(st.basis)+'</p>')
const extras=[...(d.traits||[]),...(d.moments||[])]
for(let i=0;i<extras.length;i+=6)pages.push(title('SIGNATURE　 /　本次录音','值得记住的声音选择')+
 extras.slice(i,i+6).map(entry).join('')+(i?'':sub('保留一处')+'<p>'+esc(d.keep)+'</p>'+sub('只改一个变量')+'<p>'+esc(st.test)+'</p>'))
pages.push(title('EVIDENCE　 /　复核说明','这份报告能说明什么')+
 '<p>'+esc(st.basis)+'</p>'+sub('材料与时间轴')+
 '<div class="statset">'+stat(st.clock.original_rate/1000,'kHz','输入采样率')+stat(st.clock.analysis_rate/1000,'kHz','分析采样率')+
 stat(d.pitch_MIDI.length?Math.round(dt*1000):'—','ms','复核音高网格')+stat(10,'ms','录音电平步长')+'</div>'+
 '<p class="note">SHA-256 前 12 位　'+esc(st.clock.source_tag)+'　 /　'+esc(({mix:'混音',solo:'独唱',stem:'分轨',unknown:'其他信号'})[d.kind])+'　 /　'+esc(d.scope)+'</p>'+
 sub('读数的依据')+'<p class="small">'+esc(d.methods.replace(/ 五维图从零[^。]+。面积不表示表现分数。/,'').trim())+'</p>'+
 '<p class="small">时间均取原片秒数，区间含起点、不含终点。窗口长度来自标注。P95 − P5 表示中间 90% 音高样本跨越的宽度，100 音分为一个半音。电平来自分析声道的均方值。短于 100 毫秒的区间不显示电平统计。</p>'+
 (d.pitch_MIDI.length?'<p class="small">音高按等距半音统计，再换算到 Hz。概览只概括已复核部分，约 '+fmt(o.valid*dt)+' 秒，缺口不插值。局部对照需要至少 200 毫秒有效音高且覆盖达到 75%。缺值用横线标出。</p>':'')+
 sub('解释边界')+'<p>'+esc(d.limits)+'</p>'+
 (!extras.length?sub('试一次')+'<p>'+esc(d.keep)+' '+esc(st.test)+'</p>':'')+
 '<div class="point"><p>本页结论仅适用于这次录音。交互文件包含原声，分享前请核对授权。</p></div>')
const brand='<div class="brand"><svg viewBox="0 0 32 32" fill="none" stroke="#04736e" stroke-width="1.8"><path d="M5 3H13A13 13 0 0 1 13 29H5ZM10 7H13A9 9 0 0 1 13 25H10ZM15 12V20"/></svg>DRIFTER</div>'
$('pages').innerHTML=pages.map((body,i)=>'<article><header>'+brand+'<span>'+esc(st.edition)+'</span></header>'+body+'<div class="folio"><span>MUSIC SCOPE　 /　'+esc(d.title)+'</span><b>'+pad(i+1)+'　/　'+pad(pages.length)+'</b></div></article>').join('')
const picker=$('jump')
pages.forEach((body,i)=>{
 const article=document.querySelectorAll('article')[i]
 const label=article.querySelector('h1,h2').textContent
 picker.add(new Option(pad(i+1)+'  '+label,i))
})
picker.onchange=()=>{document.querySelectorAll('article')[+picker.value].scrollIntoView({block:'start'});picker.selectedIndex=0}
const p=$('media'),heads=Array.from(document.querySelectorAll('.cursor')).map(el=>[el,...el.dataset.zone.split(',').map(Number)])
let gen=0,queue=[],end=T,mode='idle'
function sync(){
 const t=p.currentTime
 $('seek').value=t
 $('time').textContent=clock(t)
 for(const [el,a,b,x,y] of heads){
  const visible=t>=a&&t<b
  el.setAttribute('visibility',visible?'visible':'hidden')
  if(visible)for(const key of ['x1','x2'])el.setAttribute(key,x+(y-x)*(t-a)/(b-a))
 }
}
function stop(state='idle'){
 gen++;p.pause();mode=state;$('play').textContent='播放'
}
function resume(){
 const k=++gen
 mode='playing';$('play').textContent='暂停'
 p.play().catch(()=>{if(k===gen){stop();$('status').textContent='请检查音频格式';$('time').textContent='解码失败'}})
 function tick(){
  if(gen!==k)return
  sync()
  if(!p.seeking&&(p.ended||p.currentTime>=end-.002)){
   stop()
   if(queue.length)next()
   else $('status').textContent='回听结束'
   return
  }
  requestAnimationFrame(tick)
 }
 requestAnimationFrame(tick)
}
function next(){
 const span=queue.shift()
 end=span[1];p.currentTime=span[0]
 resume()
}
function play(job){
 stop();$('status').textContent=job.name
 $('screen').hidden=!(job.video&&d.video)
 queue=job.spans.slice();next()
}
document.querySelectorAll('[data-cue]').forEach(el=>el.onclick=()=>play(jobs[+el.dataset.cue]))
$('play').onclick=()=>{
 if(mode==='playing')return stop('paused')
 if(mode==='paused')return resume()
 play({name:'原声',spans:[[p.currentTime>=T-.02?0:p.currentTime,T]],video:!$('screen').hidden})
}
$('seek').max=T
$('seek').oninput=e=>{
 const was=mode==='playing'
 stop();queue=[];end=T;p.currentTime=+e.target.value;sync()
 $('status').textContent='原声'
 if(was&&p.currentTime<T)resume()
}
p.onseeked=sync
$('show').hidden=!d.video
$('show').onclick=()=>$('screen').hidden=!$('screen').hidden
$('close').onclick=()=>$('screen').hidden=true
$('print').onclick=()=>window.print()
$('download').onclick=()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:'application/json'}))
 a.download='study-data.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&mode==='playing')stop('paused')})
sync();window.reportReady=true
})()
