(()=>{
  const $=s=>document.querySelector(s)
  const d=JSON.parse($('#data').textContent)
  const src=$('#src'), lab=$('#lab'), seek=$('#seek'), info=$('#info')
  let current=src, start=0, end=d.duration, name='整段原声', speed=1, done=true, owner=null, serial=0
  const clock=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+(t%60).toFixed(1).padStart(4,'0')
  const markers=[...document.querySelectorAll('.playhead')]
  function track(t){
    for(const m of markers){
      const a=Number(m.dataset.begin),b=Number(m.dataset.limit)
      const visible=t>=a&&t<=b
      if(visible){
        const x=Number(m.dataset.x)+Number(m.dataset.width)*(t-a)/(b-a)
        m.setAttribute('x1',x)
        m.setAttribute('x2',x)
      }
      m.setAttribute('opacity',visible?1:0)
    }
  }
  const show=()=> {
    const t=Math.max(start,Math.min(end,current.currentTime))
    track(!done&&current===src?t:-1)
    seek.value=1000*(t-start)/(end-start)
    info.textContent=name+'  '+clock(t)+' / '+clock(end)
    $('#toggle').textContent=current.paused?(done?'听全段':'继续'):'暂停'
    if(owner)owner.classList.toggle('active',!current.paused)
  }
  function finish(){
    current.pause()
    done=true
    show()
    if(owner)owner.classList.remove('active')
    info.textContent=name+'　已听完'
    seek.value=1000
  }
  function watch(token){
    if(token!==serial||current.paused) return
    if(current.currentTime>=end-.006){finish();return}
    show()
    requestAnimationFrame(()=>watch(token))
  }
  async function play(){
    const token=++serial
    done=false
    current.playbackRate=speed
    try{
      await current.play()
      if(token===serial)watch(token)
    }catch(err){
      if(token===serial){info.textContent='请下载后在浏览器中打开并点播放';done=true}
    }
  }
  function startClip(c,el){
    if(el&&owner===el&&!current.paused){current.pause();show();return}
    src.pause();lab.pause()
    if(owner)owner.classList.remove('active')
    owner=el
    current=c.sound?lab:src
    if(c.sound)lab.src=c.sound
    start=c.sound?0:c.span[0]
    end=c.sound?c.duration:c.span[1]
    name=c.label
    current.currentTime=start
    play()
  }
  function all(){
    startClip({span:[0,d.duration],label:'整段原声'},null)
  }
  for(const el of [src,lab]){
    el.onended=()=>{if(current===el)finish()}
    el.ontimeupdate=()=>{if(current===el&&!done&&el.currentTime>=end)finish()}
  }
  document.querySelectorAll('.clip').forEach(b=>b.onclick=()=>startClip(d.clips[Number(b.dataset.id)],b))
  $('#toggle').onclick=()=>{
    if(done)all()
    else if(current.paused)play()
    else{current.pause();show()}
  }
  $('#restart').onclick=()=>{current.currentTime=start;play()}
  seek.oninput=()=>{done=false;current.currentTime=start+(end-start)*seek.value/1000;show()}
  $('#speed').onclick=()=>{
    speed=speed===1 ? .75 : speed===.75 ? .5 : 1
    current.playbackRate=speed
    $('#speed').textContent=speed+'×'
  }
  document.querySelectorAll('.blind').forEach(b=>{
    let order=Math.random()<.5?[1,0]:[0,1]
    const field=b.querySelector('span')
    b.querySelectorAll('[data-choice]').forEach((el,i)=>{
      el.onclick=()=>{
        const pair=d.pairs[b.dataset.k]
        startClip({label:'对照 '+('AB'[i]),duration:pair.seconds,sound:pair.audio[order[i]]},el)
      }
    })
    b.querySelector('.reveal').onclick=()=>{
      field.textContent=order.map((x,i)=>'AB'[i]+'　'+d.pairs[b.dataset.k].spans[x].join(' – ')+' s').join('　/　')
    }
    b.querySelector('.shuffle').onclick=()=>{
      if(owner&&b.contains(owner)){finish();owner=null;start=0;end=d.duration;current=src;name='整段原声'}
      order=Math.random()<.5?[1,0]:[0,1]
      field.textContent='顺序已重新抽取'
    }
  })
  function menu(open){
    $('nav').hidden=!open
    $('#index').setAttribute('aria-expanded',String(open))
  }
  $('#index').onclick=()=>menu($('nav').hidden)
  $('nav').onclick=()=>menu(false)
  document.addEventListener('keydown',event=>{if(event.key==='Escape')menu(false)})
  $('#print').onclick=()=>window.print()
  window.reportReady=true
})()
