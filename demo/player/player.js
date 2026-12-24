/* 기록(DATA)을 한 단계씩 보여 주는 재생기. 화면·처리 결과·DB 값은 모두 기록에서 읽고, 여기서는 그리기만 한다. */
{
const $=s=>document.querySelector(s);
const esc=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const cls=(...a)=>a.filter(Boolean).join(' ');
const calm=matchMedia('(prefers-reduced-motion:reduce)');
const SPEEDS=[1,1.5,2,3,.5,.75];
const READ_MS=75;                                    // 글자 하나를 읽는 시간
const OPS={input:'입력',auth:'인증',rule:'규칙',db:'DB',resp:'응답',page:'화면',code:'코드'};
const REACHED={input:0,auth:3,rule:5,db:6,resp:7,page:7}; // 단계마다 서버 처리가 어디까지 드러나는지
const STAGES=['세션 쿠키','회원 조회','로그인 관문','라우터','서비스','저장소·DB'];
const GROUPS=[['auth',0,3],['rule',3,5],['db',5,6]];
const REASON={200:'OK',303:'See Other',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',422:'Unprocessable'};
const WIDE=900,NARROW=480;                           // 기록된 앱 화면을 그리는 가상 폭

/* 기록을 화면 단위(frame)로 펼친다. 장의 첫 frame은 제목 화면이다. */
DATA.programs.forEach(p=>{p.frames=[];const seen={};
  p.chapters.forEach((c,ci)=>{c.at=p.frames.length;
    p.frames.push({c,ci,m:c.cmds[0],st:c.cmds[0].steps[0],intro:true});
    c.cmds.forEach(m=>m.steps.forEach((st,si)=>{p.frames.push({c,ci,m,st,first:!si,last:si===m.steps.length-1,again:seen[st.why]});seen[st.why]=true}));
    c.n=p.frames.length-c.at})});
let P=DATA.programs[0],i=0,playing=false,timer=0,pace=0,stepMode=false,typing=0,cursorAt=null;

/* ---- 왼쪽: 브라우저 ---- */
const frame=$('#page'),doc=()=>frame.contentDocument;
function openFrame(){const d=doc();d.open();
  d.write('<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>'+DATA.css+'\n*{animation:none!important;scroll-behavior:auto!important}html{overflow:hidden}</style></head><body></body></html>');d.close()}
function fitFrame(){const v=$('#view'),w=v.clientWidth>=560?WIDE:NARROW,k=v.clientWidth/w;
  frame.style.width=w+'px';frame.style.height=v.clientHeight/k+'px';frame.style.transform=`scale(${k})`;return k}
const link=url=>decodeURIComponent(url);
function typeInto(text,ms,set){if(ms<=0)return set(text);
  const id=typing,t0=performance.now();set('');
  const tick=t=>{if(id!==typing)return;const q=Math.min(1,Math.max(0,(t-t0)/ms));set(text.slice(0,Math.round(text.length*q)));if(q<1)requestAnimationFrame(tick)};
  requestAnimationFrame(tick)}
function fill(view,ms){
  Object.entries(view.fill||{}).forEach(([sel,value])=>{const e=doc().querySelector(sel);if(!e)return;
    if(e.tagName==='SELECT')e.value=value;else typeInto(value,ms,v=>e.value=v)})}
function codeView({lines,hot}){
  return `<pre>${lines.map(([n,s])=>`<div class="${cls('cl',hot.includes(n)&&'hot',/^\s*#/.test(s)&&'rem')}"><i>${n}</i><span>${esc(s)||' '}</span></div>`).join('')}</pre>`}
function browser(f,ms){const{view}=f.st,alt=view.code||view.term;
  $('#wins').innerHTML=view.code?'<span class="on">에디터</span>':view.term?'<span class="on">터미널</span>'
    :Object.entries(P.wins).map(([k,n])=>`<span class="${k===f.m.who?'on':''}">${esc(n)}</span>`).join('');
  frame.hidden=!!alt;$('#alt').hidden=!alt;
  if(alt){$('#url').textContent=view.code?view.code.path:'서버에 직접 요청';
    $('#alt').innerHTML=view.code?codeView(view.code):`<pre><b>$ ${esc(view.term[0])}</b></pre><div class="out">${esc(view.term[1])}</div>`;return}
  const url='localhost:8000'+link(view.url||'/');
  if(view.addr)typeInto('localhost:8000'+link(view.addr),ms,v=>$('#url').textContent=v);else $('#url').textContent=view.page<0?'':url;
  doc().body.innerHTML=view.page<0?'':DATA.pages[view.page];
  fill(view,ms)}
/* 볼 곳이 창의 가운데에 오도록 기록된 화면을 스크롤한다 */
function scrollToTarget(st){const root=doc().scrollingElement;root.scrollTop=0;
  const els=st.at.filter(a=>a[0]==='view'&&a[2]).map(a=>doc().querySelector(a[2])).filter(Boolean);if(!els.length)return;
  const h=frame.clientHeight,r=els.map(e=>e.getBoundingClientRect()),top=Math.min(...r.map(q=>q.top)),bottom=Math.max(...r.map(q=>q.bottom));
  if(bottom>h-24)root.scrollTop=bottom-top>h-110?top-90:(top+bottom-h)/2;
  /* 누를 버튼은 언제나 보여야 한다 */
  const button=st.view.click&&doc().querySelector(st.view.click)?.getBoundingClientRect();
  if(button&&button.bottom>h-16)root.scrollTop+=button.bottom-h+16}
/* 코드가 창보다 길면 글자를 12px까지 줄이고, 그래도 넘치면 강조한 줄로 스크롤한다 */
function fitCode(){const e=$('#alt');e.scrollTop=0;
  for(const size of[15,14,13,12]){e.style.fontSize=size+'px';if(e.scrollHeight<=e.clientHeight)return}
  const hot=e.querySelector('.hot');if(hot)e.scrollTop=hot.offsetTop-40}

/* ---- 오른쪽: 서버 처리 6단계와 DB ---- */
function stageRow(n,s,shown,here){
  const state=here?'here':shown?s.s:'wait';
  return `<div class="${cls('sg',state)}" data-n="${n}"><b>${n+1} ${STAGES[n]}</b><span class="v">${here?'지금 보는 코드':shown?esc(s.v):''}</span>${shown&&s.c?`<code>${esc(s.c)}</code>`:''}${shown&&s.sql?s.sql.map(q=>`<div class="sql">${esc(q)}</div>`).join(''):''}</div>`}
function server(st){
  const r=st.req,n=r?REACHED[st.op]:0;
  $('#req').innerHTML=r?`<span>${r.m} ${esc(link(r.url))}</span><small>${n?'서버가 받은 요청':'곧 보낼 요청'}</small>`:'<small>요청 없이 코드를 읽는 단계입니다.</small>';
  $('#stages').innerHTML=GROUPS.map(([at,a,b])=>`<div class="${cls('grp',st.op===at&&'now')}" data-at="${at}">${STAGES.slice(a,b).map((_,j)=>stageRow(a+j,st.stages?.[a+j],a+j<n,st.layer===a+j)).join('')}</div>`).join('');
  $('#resp').innerHTML=n<7?'<small>응답 대기</small>':`<span class="code${r.status<400?3:4}">${r.status} ${REASON[r.status]||''}</span>${r.to?`<small>${esc(link(r.to))}로 이동${r.follow.length?` → ${r.follow.map(q=>q.status).join(' → ')}`:''}</small>`:''}`}
function row(key,r,marks,html){const m=marks[key+r[0]];
  return `<div class="${cls('rw',m&&(['add','del'].includes(m)?m:'chg'))}"><i>${r[0]}</i>${html}</div>`}
function database({u,m,s,marks={}}){
  const before=r=>{const k=marks['s'+r[0]];return k&&k!=='add'&&k!=='del'?`${k} → `:''};
  $('#data').innerHTML=`<div class="users"><h3 style="margin:0">users</h3>${u.map(r=>row('u',r,marks,`${esc(r[1])}`)).join('')}</div>
  <div><h3>memos <small>작성자</small></h3>${m.map(r=>row('m',r,marks,`${esc(r[1])}<span>${esc(r[2])}</span>`)).join('')}</div>
  <div><h3>shares <small>보낸 사람 → 받은 사람</small></h3>${s.map(r=>row('s',r,marks,`${esc(r[1])}<span>${esc(r[2])} → ${esc(r[3])}</span><em class="${r[5]}">${before(r)}${esc(r[4])}</em>`)).join('')}</div>`}
function animateServer(st,speed){
  const now=$('#stages .now');if(now)[...now.children].forEach((e,n)=>e.animate([{opacity:0,transform:'translateY(-8px)'},{opacity:1,transform:'none'}],{duration:320/speed,delay:(250+n*330)/speed,fill:'backwards',easing:'ease-out'}));
  if(st.op==='resp')$('#resp').animate([{opacity:0},{opacity:1}],{duration:400/speed});
  if(st.op==='db')document.querySelectorAll('#data .add,#data .chg,#data .del').forEach(e=>e.animate([{transform:'scale(.92)',opacity:0},{transform:'none',opacity:1}],{duration:450/speed,delay:700/speed,fill:'backwards',easing:'ease-out'}))}

/* ---- 주목 테두리와 커서 ---- */
/* main 기준 좌표. 기록된 화면 안의 요소는 축소 비율과 창 경계를 반영한다. */
function locate([area,,sel]){
  const m=$('main').getBoundingClientRect(),host=$(`[data-at="${area}"]`).getBoundingClientRect();let q=host;
  if(sel){
    if(!$('#alt').hidden){const hot=[...document.querySelectorAll('#alt '+sel)];if(!hot.length)return null;
      const a=hot[0].getBoundingClientRect(),z=hot[hot.length-1].getBoundingClientRect();q={left:a.left,right:a.right,top:a.top,bottom:Math.min(z.bottom,host.bottom)}}
    else{const e=doc().querySelector(sel);if(!e)return null;
      const r=e.getBoundingClientRect(),k=host.width/frame.clientWidth;
      q={left:host.left+r.left*k,right:host.left+r.right*k,top:Math.max(host.top,host.top+r.top*k),bottom:Math.min(host.bottom,host.top+r.bottom*k)}}}
  return{x:q.left-m.left,y:q.top-m.top,w:q.right-q.left,h:q.bottom-q.top}}
function spots(f,animate){
  document.querySelectorAll('.spot').forEach((e,j)=>{
    const a=!f.intro&&f.st.at[j],q=a&&locate(a),was=e.classList.contains('on');
    e.classList.toggle('on',!!q);if(!q)return;
    e.style.setProperty('--glide',animate&&was&&!calm.matches?`${.42/Math.min(SPEEDS[pace],2)}s cubic-bezier(.3,.8,.25,1)`:'0s');
    e.style.left=q.x-5+'px';e.style.top=q.y-5+'px';e.style.width=q.w+10+'px';e.style.height=q.h+10+'px';
    e.firstChild.textContent=a[1];
    e.classList.toggle('small',a[0]==='view'&&(q.h<60||!!f.st.view.code));e.classList.toggle('server',a[0]!=='view'&&a[0]!=='addr');
    if(!j&&animate&&innerWidth<1000)followSpot(e)})}
function followSpot(e){const r=e.getBoundingClientRect(),top=$('#cap').offsetHeight+24,bottom=$('footer').getBoundingClientRect().top-10;
  if(r.top<top||r.bottom>bottom)scrollTo({top:scrollY+r.top-top,behavior:calm.matches?'auto':'smooth'})}
function cursor(f,animate,typeMs){
  const e=$('#cursor'),sel=!f.intro&&f.st.view.click,q=sel&&locate(['view','',sel]);e.classList.toggle('on',!!q);
  if(!q){cursorAt=null;return}
  const to=`translate(${q.x+q.w/2}px,${q.y+q.h/2}px)`,from=cursorAt||`translate(${q.x+q.w/2+140}px,${q.y+q.h/2+120}px)`;cursorAt=to;e.style.transform=to;
  if(animate&&!calm.matches)e.animate([{transform:from},{transform:to,offset:.7},{transform:to+' scale(.75)',offset:.85},{transform:to}],{duration:1000/SPEEDS[pace],delay:typeMs,fill:'backwards',easing:'ease-out'})}

/* ---- 화면 갱신 ---- */
const isStopped=st=>st.stages&&(st.op==='auth'&&st.stages.slice(0,3).some(s=>s.s==='stop')||st.op==='rule'&&st.stages.slice(3,5).some(s=>s.s==='stop')||['resp','page'].includes(st.op)&&st.req.status>=400);
function show(n,animate=true){
  typing++;i=Math.max(0,Math.min(P.frames.length-1,n));
  const f=P.frames[i],{c,st}=f,speed=Math.min(SPEEDS[pace],2),moving=animate&&!f.intro&&!calm.matches,typeMs=moving&&(st.view.fill||st.view.addr)?900/speed:0;
  $('main').className=isStopped(st)?'red':'';
  $('#flow').innerHTML=f.m.steps.map((s,j)=>{const at=f.m.steps.indexOf(st);return`<li class="${j<at?'done':j===at?'now':''}"${j===at?' aria-current="step"':''}>${OPS[s.op]}</li>`}).join('');
  $('#text').textContent=st.cap;$('#why').textContent=st.why;
  browser(f,typeMs);fitFrame();frame.hidden?fitCode():scrollToTarget(st);
  server(st);database(st.db);spots(f,animate);cursor(f,animate,typeMs);
  if(moving){animateServer(st,speed);if(st.op==='page')$('#view').firstElementChild.animate([{opacity:.2},{opacity:1}],{duration:350/speed})}
  intro(f,animate);progress(f);
  try{if(location.hash!=='#'+c.id)history.replaceState(null,'','#'+c.id)}catch{}
  plan()}
function intro(f,animate){const e=$('#intro'),[label,title,desc,check]=e.children;
  label.textContent=f.c.label;title.textContent=f.c.title;desc.textContent=f.c.desc;check.lastElementChild.textContent=f.c.check;
  if(e.classList.contains('show')===!!f.intro)return;e.classList.toggle('show',!!f.intro);
  if(animate&&!calm.matches)e.animate(f.intro?[{opacity:0,visibility:'visible'},{opacity:1,visibility:'visible'}]:[{opacity:1,visibility:'visible'},{opacity:0,visibility:'visible'}],{duration:350})}
function progress(f){
  document.querySelectorAll('#time button').forEach((b,j)=>{const k=P.chapters[j];b.setAttribute('aria-current',j===f.ci);b.querySelector('u').style.width=Math.max(0,Math.min(1,(i-k.at+1)/k.n))*100+'%'});
  $('#count').textContent=`단계 ${i+1} / ${P.frames.length}`}

/* ---- 재생 ---- */
/* 움직임을 보는 시간 + 글을 읽는 시간. 앞에서 나온 설명은 짧게 센다. */
function dwell(f){if(f.intro)return 1500+(f.c.title.length+f.c.desc.length+f.c.check.length*.5)*READ_MS;
  const{op,cap,why,view}=f.st,extra=op==='code'?view.code.lines.length*350:view.fill||view.addr?700:0;
  return 1200+extra+(cap.length+why.length*(f.again?.35:1))*READ_MS}
function plan(){clearTimeout(timer);if(!playing)return;
  timer=setTimeout(()=>{const f=P.frames[i];if(i>=P.frames.length-1||stepMode&&f.last&&!f.intro)return play(false);show(i+1)},dwell(P.frames[i])/SPEEDS[pace])}
function play(on){playing=on;$('#play').textContent=on?'일시 정지':'재생';
  if(on&&i>=P.frames.length-1)return show(0);
  if(on&&stepMode&&P.frames[i].last)return show(i+1);plan()}
function open(p,n){P=p;
  $('#time').innerHTML=P.chapters.map((c,j)=>`<button data-j="${j}" style="flex-grow:${Math.sqrt(c.n)}" aria-label="${esc(c.label)} ${esc(c.title)}" title="${esc(c.title)}"><i><u></u></i>${esc(c.label)}</button>`).join('');
  document.querySelectorAll('#progs button').forEach((b,j)=>b.setAttribute('aria-pressed',DATA.programs[j]===P));show(n,false)}
function nextStart(d){const F=P.frames;let n=i;do n+=d;while(n>0&&n<F.length-1&&!F[n].first&&!F[n].intro);return n}
const manual=n=>{play(false);show(n)};

$('#progs').innerHTML=DATA.programs.map((p,j)=>`<button data-j="${j}">${esc(p.name)}</button>`).join('');
$('#progs').onclick=e=>{const b=e.target.closest('button');if(b)open(DATA.programs[b.dataset.j],0)};
$('#time').onclick=e=>{const b=e.target.closest('button');if(b)show(P.chapters[b.dataset.j].at)};
$('#play').onclick=()=>play(!playing);
$('#prev').onclick=()=>manual(i-1);$('#next').onclick=()=>manual(i+1);
$('#prevc').onclick=()=>manual(nextStart(-1));
/* play()를 부르면 '동작마다 멈춤'일 때 한 단계짜리 동작을 건너뛰므로 재생 상태만 켜고 보여 준다 */
$('#nextc').onclick=()=>{playing=true;$('#play').textContent='일시 정지';show(nextStart(1))};
$('#step').onclick=e=>{stepMode=!stepMode;e.currentTarget.setAttribute('aria-pressed',stepMode)};
$('#speed').onclick=e=>{pace=(pace+1)%SPEEDS.length;e.currentTarget.textContent=`속도 ${SPEEDS[pace]}배`;plan()};
$('#fs').onclick=()=>{(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()).catch(()=>{})};
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const onButton=e.target.closest?.('button,a');
  if(e.key===' '&&!onButton){e.preventDefault();play(!playing)}
  else if(e.key==='Enter'&&!onButton)$('#nextc').click();
  else if(e.key==='ArrowRight'){e.preventDefault();manual(i+1)}
  else if(e.key==='ArrowLeft'){e.preventDefault();manual(i-1)}});
addEventListener('resize',()=>{const f=P.frames[i];fitFrame();frame.hidden?fitCode():scrollToTarget(f.st);spots(f,false);cursor(f,false,0)});
function route(){const id=location.hash.slice(1);
  for(const p of DATA.programs){const c=p.chapters.find(c=>c.id===id);if(c)return open(p,c.at)}open(DATA.programs[0],0)}
addEventListener('hashchange',()=>{if(location.hash.slice(1)!==P.frames[i].c.id)route()});
openFrame();route();if(!calm.matches)play(true);
/* 자동 점검용 */
window.motionPlayer={show:(n,a=false)=>{play(false);show(n,a)},open:j=>{open(DATA.programs[j],0);play(false)},frame:()=>P.frames[i],locate,get length(){return P.frames.length},
  minutes:()=>DATA.programs.map(p=>p.frames.reduce((a,f)=>a+dwell(f),0)/60000)};
}
