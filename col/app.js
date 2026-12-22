/* ColLexEikôn — сверка чтений рукописи по фотографиям.
   Глобальные $, esc, ls, I, lname нужны клавиатуре LexEikôn (ekb.js); всё остальное — внутри замыкания. */
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ls={get:(k,d)=>{try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},
  set:(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},del:k=>{try{localStorage.removeItem(k)}catch(e){}}};
let I={};const setI=()=>{I={kbd:_t('kbd'),kbClose:_t('kbClose'),space:_t('space'),bksp:_t('bksp')}};setI();
const lname=l=>(_t('L')||{})[l]||l;

const appStart=(()=>{
const VER='1.71';
const LEX='https://kimserge.github.io/lexeikon/data/';
const API='https://lexeikon-projects.revsergeykim.workers.dev';
const RTL=new Set(['syr','ar','he']);
/* направление строки: @dir в text.txt (ltr/rtl) или само — смешанная строка с латиницей/кириллицей (словари, печатные издания) идёт слева направо,
   как в печатном образце; пометки в [квадратных скобках] не считаются */
const MIXRE=/[A-Za-z\u00C0-\u024F\u0400-\u04FF]/;
/* в смешанной строке (направление слева направо, сирийские слова внутри) пробелы и запятые должны вести себя как латинские:
   перед каждым пробелом ставится невидимая метка LRM; программа её не видит (value, selectionStart… — без меток), в текст она не попадает */
const LRM='\u200E',PV=Object.getOwnPropertyDescriptor,HI=HTMLInputElement.prototype,HT=HTMLTextAreaElement.prototype;
const lrmAdd=t=>String(t).replace(/\u200E/g,'').replace(/ /g,LRM+' ');
function lrmOn(el,on){if(!!el.__raw===on)return;const P=el.tagName==='TEXTAREA'?HT:HI,V=PV(P,'value'),SS=PV(P,'selectionStart'),SE=PV(P,'selectionEnd'),SR=P.setSelectionRange;
  if(!on){const c=[el.value,el.selectionStart,el.selectionEnd];for(const k of ['value','selectionStart','selectionEnd','setSelectionRange','__raw','__setRaw'])delete el[k];V.set.call(el,c[0]);SR.call(el,c[1],c[2]);return}
  const raw=()=>V.get.call(el),c2r=(r,k)=>{let i=0,n=0;while(i<r.length&&(n<k||r[i]===LRM)){if(r[i]!==LRM)n++;i++}return i},r2c=(r,k)=>k-(r.slice(0,k).match(/\u200E/g)||[]).length;
  const cv=[V.get.call(el),SS.get.call(el),SE.get.call(el)];el.__raw=raw;
  Object.defineProperty(el,'value',{configurable:true,get:()=>raw().replace(/\u200E/g,''),set:v=>V.set.call(el,lrmAdd(v))});
  Object.defineProperty(el,'selectionStart',{configurable:true,get:()=>r2c(raw(),SS.get.call(el)),set:v=>SS.set.call(el,c2r(raw(),v))});
  Object.defineProperty(el,'selectionEnd',{configurable:true,get:()=>r2c(raw(),SE.get.call(el)),set:v=>SE.set.call(el,c2r(raw(),v))});
  el.setSelectionRange=(a,b,d)=>{const r=raw();SR.call(el,c2r(r,a),c2r(r,b),d)};el.__setRaw=(a,b,d)=>SR.call(el,a,b,d);
  const c=cv[0].replace(/\u200E/g,''),a=r2c(cv[0],cv[1]),b=r2c(cv[0],cv[2]);el.value=c;el.setSelectionRange(a,b)}
/* после ручного ввода — расставить метки заново, курсор на месте */
document.addEventListener('input',e=>{const q=e.target;if(!q||!q.__raw)return;const r=q.__raw();if(r===lrmAdd(r))return;const a=q.selectionStart,b=q.selectionEnd,dir=q.selectionDirection;q.value=q.value;q.setSelectionRange(a,b,dir)},true);
function dirOf(t){const d=(META&&META.dir||'').toLowerCase();if(d==='ltr'||d==='rtl')return d;if(!RTL.has(lang))return 'ltr';return MIXRE.test(String(t||'').replace(/\[[^\]]*\]/g,'').replace(/^#.*$/gm,''))?'ltr':'rtl'}

/* ---------- словари LexEikôn по языкам: [файл, сокращение, название, включён по умолчанию] ---------- */
const DREG={
 syr:[['syr','LS','Lexidion Syriacum',1],['psm','PSm','Payne Smith, Compendious Syriac Dictionary',1],['brk','Brk','Brockelmann, Lexicon Syriacum',1],['gis','Gis','Gismondi, Glossarium',1],['cos','Cos','Costaz',0],['jas','Jas','Jastrow (17 МБ)',0]],
 gez:[['dil','Dil','Dillmann, Lexicon Linguae Aethiopicae',1],['gez','Chr','Dillmann, Chrestomathia: glossarium',1],['rai','Rai','Raineri, Dizionario geʿez–italiano',0]],
 ka:[['ka','Ser','Серебряков, Древнегрузинско-русский словарь',1],['agwb','AGWB','Sarjveladze, Fähnrich, Altgeorgisch-deutsches Wörterbuch',1],['kac','Chub','Чубинашвили 1887',0],['tch','Tch','Чубинов 1840 (16 МБ)',0]],
 grc:[['ml','LSi','Liddell–Scott, Intermediate',1],['grc','Dvor','Дворецкий (19 МБ)',0],['bailly','Bailly','Bailly, Abrégé',0]],
 hy:[['hy','Bed','Bedrossian',1],['mis','Misk','Miskgian',1],['kun','Kün','Künzle',1],['hyf','Calfa','Calfa',0],['ciak','Ciak','Ciakciak',0]],
 cop:[['crum','Crum','Crum, Coptic Dictionary',1],['ccl','CCL','Comprehensive Coptic Lexicon',1]],
 ar:[['bar','Bar','Баранов',1],['che','Che','Cheikho',1],['lane','Lane','Lane (34 МБ)',0],['graf','Graf','Graf',0]],
 he:[['heb','TBESH','STEPBible TBESH',1],['jas','Jas','Jastrow (17 МБ)',0]],
 la:[['la','Tan','Тананушко',1],['laen','Whit','Whitaker',1],['lafr','LQ','Lebaigue–Quicherat',0],['lade','FD','FreeDict La-De',0]],
 cu:[['dyach','Dyach','Дьяченко',1],['torot','Torot','Торот',1],['srz','Srz','Срезневский',0]]};
const XLINK={gez:[['Beta maṣāḥǝft','https://betamasaheft.eu/']],ka:[['NPLG','http://www.nplg.gov.ge/gwdict/index.php'],['TITUS','https://titus.uni-frankfurt.de/']]};

/* ---------- состояние ---------- */
let SRC=null;            // источник: GitHub или папка с диска
let PID='', META={}, LN=[], LAY={}, AUTO={}, pos=0, dirty=false, layDirty=false, COLTS=0, VIEW=ls.get('cl_view','col'), FULL=false;
let lang='syr', zoom=1, curWord='', curA=0, curB=0, rootLock=false;
const IMG={}, DICT={}, MC={};

/* ---------- мелочи ---------- */
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const deb=(f,ms)=>{let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>f(...a),ms)}};
function b64(s){const u=new TextEncoder().encode(s);let r='';for(let i=0;i<u.length;i+=0x8000)r+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(r)}
const encP=p=>p.split('/').map(encodeURIComponent).join('/');
const show=id=>{for(const s of ['#login','#plist','#work'])$(s).hidden=s!==id};
document.querySelectorAll('.ver').forEach(x=>x.textContent='v'+VER);
/* обновление программы: version.json рядом с index.html */
function reloadApp(){if(PEND&&!confirm(_t('upd_pend')))return;
  try{autosave()}catch(e){}setTimeout(()=>location.replace(location.pathname+'?u='+Date.now()+location.hash),300)}
async function checkVer(){try{const r=await fetch('version.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;const j=await r.json();
  if(j.ver&&j.ver!==VER){const b=$('#upd');b.hidden=false;$('#updV').textContent=j.ver+(j.note?' — '+j.note:'')}}catch(e){}}
setTimeout(checkVer,4000);setInterval(checkVer,15*60*1000);
const mget=(u,txt)=>MC[u]||(MC[u]=fetch(u).then(r=>r.ok?(txt?r.text():r.json()):null).catch(()=>null));

/* ---------- источник: GitHub ---------- */
function ghSource(repo,tok){
  const api=(p,o={})=>fetch('https://api.github.com'+p,{cache:'no-store',...o,headers:{Authorization:'Bearer '+tok,Accept:o.accept||'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...(o.headers||{})}});
  const C=p=>`/repos/${repo}/contents/${encP(p)}`;
  return {kind:'gh',repo,
    api,
    async text(p){const r=await api(C(p),{accept:'application/vnd.github.raw'});if(r.status===404)return null;if(!r.ok)throw new Error(p+': '+r.status);return r.text()},
    async blob(p){const r=await api(C(p),{accept:'application/vnd.github.raw'});if(!r.ok)throw new Error(p+': '+r.status);return r.blob()},
    async list(p){const r=await api(C(p));if(r.status===404)return [];if(!r.ok)throw new Error(p+': '+r.status);return r.json()},
    async put(p,content,msg){let sha;const g=await api(C(p));if(g.ok)sha=(await g.json()).sha;
      const r=await api(C(p),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:msg,content:b64(content),sha})});
      if(!r.ok)throw new Error(p+': '+r.status+' '+((await r.json().catch(()=>({}))).message||''))}};
}
/* ---------- источник: сервер LexEikôn (вход по нику и паролю LexEikôn) ---------- */
function wsSource(tok){
  const call=(p,o={})=>fetch(API+p,{cache:'no-store',...o,headers:{Authorization:'Bearer '+tok,...(o.headers||{})}});
  const q=p=>'?path='+encodeURIComponent(p);
  return {kind:'gh',repo:'kimserge/collexeikon',call,
    async text(p){const r=await call('/col/raw'+q(p));if(r.status===404)return null;if(!r.ok)throw new Error(p+': '+r.status);return r.text()},
    async blob(p){const r=await call('/col/raw'+q(p));if(!r.ok)throw new Error(p+': '+r.status);return r.blob()},
    async list(p){const r=await call('/col/list'+q(p));if(!r.ok)throw new Error(p+': '+r.status);return r.json()},
    async put(p,content,msg){const r=await call('/col/file'+q(p),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({content,message:msg})});
      if(!r.ok)throw new Error(p+': '+r.status+' '+((await r.json().catch(()=>({}))).detail||''))}};
}
/* ---------- источник: папка с диска ---------- */
function localSource(files){const M={};for(const f of files){const p=f.webkitRelativePath||f.name;M[p.split('/').slice(1).join('/')||p]=f}
  return {kind:'local',M,
    async text(p){const f=M[p];return f?f.text():null},
    async blob(p){const f=M[p];if(!f)throw new Error(_t('e_nofile',{p}));return f},
    async put(p,content){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}));
      a.download=p.replace(/\//g,'_');document.body.appendChild(a);a.click();a.remove();await sleep(400)}};
}

/* ---------- вход ---------- */
async function login(){const nick=$('#lgNick').value.trim(),pass=$('#lgPass').value,m=$('#lgMsg');
  if(!nick||!pass){m.className='msg err';m.textContent=_t('e_login_empty');return}
  m.className='msg';m.textContent=_t('logging');
  try{const r=await fetch(API+'/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,password:pass})});
    if(r.status===401){m.className='msg err';m.textContent=_t('e_badpass');return}
    if(!r.ok){m.className='msg err';m.textContent=_t('e_srv',{s:r.status});return}
    const j=await r.json();ls.set('cl_sess',j.token);$('#lgPass').value='';await session(j.token)}
  catch(e){m.className='msg err';m.textContent=_t('e_net',{e:e.message})}}
function tab(t){document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',b.dataset.tab===t));$('#fIn').hidden=t!=='in';$('#fReg').hidden=t!=='reg';$('#fReq').hidden=t!=='req';$('#fFor').hidden=t!=='for';$('#fNew').hidden=t!=='new';$('.tabs').hidden=['req','for','new'].includes(t);$('#lgMsg').textContent=''}
async function session(tok){const m=$('#lgMsg'),s=wsSource(tok);
  const r=await s.call('/col/me').catch(()=>null);
  if(!r||r.status===401){ls.del('cl_sess');show('#login');tab('in');return}
  if(r.status===403){const j=await r.json().catch(()=>({}));show('#login');tab('req');SRC=s;
    $('#rqTxt').textContent=j.status==='pending'?_t('rq_pending'):j.status==='rejected'||j.status==='revoked'?_t('rq_closed'):_t('rq_none');
    $('#rqGo').hidden=j.status==='pending';$('#rqNote').parentNode.hidden=j.status==='pending';return}
  if(!r.ok){show('#login');tab('in');m.className='msg err';m.textContent=_t('e_colsrv',{s:r.status});return}
  const j=await r.json();s.user=j.nick;s.admin=!!j.admin;SRC=s;projects()}
async function register(){const m=$('#lgMsg'),nick=$('#rgNick').value.trim().toLowerCase(),email=$('#rgMail').value.trim(),password=$('#rgPass').value,note=$('#rgNote').value.trim();
  m.className='msg';m.textContent=_t('registering');
  try{const r=await fetch(API+'/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,email,password,lang:UIL})});
    const j=await r.json().catch(()=>({}));
    if(!r.ok){m.className='msg err';m.textContent={nick:_t('e_nick'),email:_t('e_mail'),password:_t('e_pass'),taken:_t('e_taken')}[j.error]||_t('e_code',{s:r.status});return}
    ls.set('cl_sess',j.token);await wsSource(j.token).call('/col/request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({note})});
    $('#rgPass').value='';await session(j.token)}
  catch(e){m.className='msg err';m.textContent=_t('e_net',{e:e.message})}}
async function forgot(){const m=$('#lgMsg'),nick=$('#fgNick').value.trim();if(!nick)return;m.className='msg';m.textContent=_t('sending');
  try{await fetch(API+'/reset-request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,back:location.origin+location.pathname})});
    m.textContent=_t('reset_sent')}catch(e){m.className='msg err';m.textContent=_t('e_net',{e:e.message})}}
let RESET=null;
async function newPass(){const m=$('#lgMsg'),password=$('#npPass').value;m.className='msg';m.textContent=_t('saving');
  try{const r=await fetch(API+'/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:RESET,password})});const j=await r.json().catch(()=>({}));
    if(!r.ok){m.className='msg err';m.textContent=j.error==='password'?_t('e_pass'):j.error==='expired'?_t('e_expired'):_t('e_code',{s:r.status});return}
    RESET=null;history.replaceState(null,'',location.pathname);ls.set('cl_sess',j.token);$('#npPass').value='';await session(j.token)}catch(e){m.className='msg err';m.textContent=_t('e_net',{e:e.message})}}
async function requestAccess(){const r=await SRC.call('/col/request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({note:$('#rqNote').value.trim()})}).catch(()=>null);
  if(r&&r.ok)session(ls.get('cl_sess'));else{$('#lgMsg').className='msg err';$('#lgMsg').textContent=_t('e_req')}}
/* администратор: заявки и доступ */
async function admPanel(){const box=$('#adm');box.hidden=!(SRC&&SRC.admin);if(box.hidden)return;const ul=$('#admList');
  const r=await SRC.call('/col/admin/users').catch(()=>null);if(!r||!r.ok){ul.innerHTML='<li class="mut">'+_t('e_list')+'</li>';return}
  const L=await r.json(),SN={pending:_t('s_pending'),approved:_t('s_approved'),rejected:_t('s_rejected'),revoked:_t('s_revoked')};
  ul.innerHTML=L.length?L.map(u=>`<li><b>${esc(u.nick)}</b><span class="mut">${esc(u.email)}</span><span class="st ${u.status}">${SN[u.status]||u.status}</span><span class="grow"></span>
    ${u.status!=='approved'?`<button data-adm="approve" data-n="${esc(u.nick)}" class="pri">${_t('a_approve')}</button>`:''}${u.status==='pending'?`<button data-adm="reject" data-n="${esc(u.nick)}">${_t('a_reject')}</button>`:''}${u.status==='approved'?`<button data-adm="revoke" data-n="${esc(u.nick)}">${_t('a_revoke')}</button>`:''}
    ${u.note?`<span class="note">${esc(u.note)}</span>`:''}</li>`).join(''):'<li class="mut">'+_t('no_req')+'</li>'}
async function admAct(a,nick){if(a!=='approve'&&!confirm(_t(a==='reject'?'c_reject':'c_revoke',{n:nick})))return;
  const r=await SRC.call('/col/admin/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick})}).catch(()=>null);if(!r||!r.ok)alert(_t('e_fail'));admPanel()}
function logout(){const t=ls.get('cl_sess');if(t)fetch(API+'/logout',{method:'POST',headers:{Authorization:'Bearer '+t}}).catch(()=>{});ls.del('cl_sess');SRC=null;show('#login');tab('in')}

async function projects(){show('#plist');$('#plRepo').textContent=SRC.repo;$('#plUser').textContent=SRC.user;const ul=$('#plItems'),m=$('#plMsg');ul.innerHTML='';m.textContent=_t('loading');
  try{const [P,R]=await Promise.all([SRC.list('projects'),SRC.list('results')]);const rs=new Set(R.filter(x=>x.type==='dir').map(x=>x.name));
    const D=P.filter(x=>x.type==='dir');m.textContent=D.length?'':_t('no_proj');
    admPanel();ul.innerHTML=D.map(x=>`<li data-p="${esc(x.name)}"><b>${esc(x.name)}</b><span class="mut">${rs.has(x.name)?_t('has_res'):_t('new_p')}</span></li>`).join('')}
  catch(e){m.className='msg err';m.textContent=e.message}}

/* ---------- разбор text.txt ----------
   # комментарий · @title … · @lang syr|gez|… · @page путь/к/фото.jpg · @col a · остальные непустые строки — строки рукописи */
let FOL={},VV={};
function parseText(src){const meta={title:'',lang:'syr'},L=[];let pg='',col='';FOL={};VV={};
  for(const raw of String(src).replace(/^﻿/,'').split(/\r?\n/)){const s=raw.trim();if(!s||s.startsWith('#'))continue;
    const m=s.match(/^@(\w+)\s*(.*)$/);if(m){const k=m[1].toLowerCase(),v=m[2].trim();if(k==='page'){pg=v;col=''}else if(k==='col')col=v;else if(k==='folio')FOL[pg]=v;else if(k==='vv')VV[pg]=v;else meta[k]=v;continue}
    L.push({pg,col,o:s,t:s,st:'',note:'',w:{}})}
  renum(L);return {meta,L}}
function renum(L=LN){const cnt={};for(const l of L){l.k=l.pg+'|'+l.col;l.j=cnt[l.k]=(cnt[l.k]??-1)+1}for(const l of L)l.n=cnt[l.k]+1}
/* несколько фото одной страницы: @page a.jpg | b.jpg | c.jpg */
/* «@page #168v» — страница без снимка (метка только различает страницы) */
const pgs=l=>l.pg.split(/\s*\|\s*/).filter(x=>x&&x[0]!=='#');
let PH={};const ph=l=>{const P=pgs(l);return P[Math.min(PH[l.pg]||0,P.length-1)]||''};
const lk=l=>ph(l)+'|'+l.col;
/* авторазметка (autolayout.json): страница p=[x0,y0,x1,y1], колонки c=[[x0,x1,[ys]]…] — используется, пока колонка не размечена вручную */
function autoLay(l){const A=AUTO[ph(l)];if(!A||!A.c||!A.c.length)return null;const ci=l.col==='b'?1:l.col==='c'?2:0,C=A.c[Math.min(ci,A.c.length-1)];
  const ys=C[2].slice();if(!ys.length)return null;const sp=ys.length>1?(ys[ys.length-1]-ys[0])/(ys.length-1):40;while(ys.length<l.n)ys.push(Math.round(ys[ys.length-1]+sp));
  return {x0:C[0],x1:C[1],ys,auto:true}}
const layOwn=()=>Object.fromEntries(Object.entries(LAY).filter(([k,v])=>!v.auto));
function getLay(l){if(!LAY[lk(l)]){const z=autoLay(l);if(z)LAY[lk(l)]=z}const a=LAY[lk(l)];if(a&&a.ys&&a.ys.length&&a.ys.length<l.n){const sp=lhOf(a);while(a.ys.length<l.n)a.ys.push(Math.round(a.ys[a.ys.length-1]+sp))}if(a&&!a.man&&a.top!=null&&a.bot!=null&&a.ys&&a.ys.length!==l.n){const lh=(a.bot-a.top)/l.n;a.ys=Array.from({length:l.n},(_,i)=>Math.round(a.top+lh*(i+.5)))}return a}
function exportText(){const o=[];if(META.title)o.push('@title '+META.title);o.push('@lang '+lang);let pg=null,col=null;
  for(const l of LN){if(l.pg!==pg){o.push('','@page '+l.pg);if(FOL[l.pg])o.push('@folio '+FOL[l.pg]);if(VV[l.pg])o.push('@vv '+VV[l.pg]);pg=l.pg;col=''}if(l.col!==col){o.push('@col '+l.col);col=l.col}o.push(l.t)}return o.join('\n')+'\n'}
const where=l=>FOL[l.pg]?FOL[l.pg]+(l.col?' '+l.col:'')+', '+(l.j+1):(pgs(l)[0]||'').replace(/^.*\//,'').replace(/\.[a-z0-9]+$/i,'').replace(/=.*$/,'')+(l.col?' '+l.col:'')+', '+(l.j+1);
/* перелистывание: по страницам (листам) и переход к листу по новой или старой фолиации */
function pageStarts(){const r=[];let p=null;LN.forEach((l,i)=>{if(l.pg!==p){r.push(i);p=l.pg}});return r}
const actF=()=>{const f=MODE==='blk'?$('#blk'):$('#cur');if(typeof kbOpen==='function'&&!matchMedia('(pointer: coarse)').matches&&ls.get('cl_kb',1))kbOpen(f);f.focus()};
function goPage(d){if(MODE==='blk'&&BPEND)askBlock();const S=pageStarts();let k=0;for(let i=0;i<S.length;i++)if(S[i]<=pos)k=i;
  const t=d<0&&pos>S[k]?k:k+d;go(S[Math.max(0,Math.min(S.length-1,t))],true);actF()}
function goFolio(q){if(MODE==='blk'&&BPEND)askBlock();q=String(q||'').trim().toLowerCase().replace(/\s+/g,' ');if(!q)return;const S=pageStarts();
  const old=/^ag\b/.test(q),m=q.replace(/^ag\s*(i{1,3}|iv)?\s*,?\s*/,'').match(/^(\d+)(?:([a-z])(?=\s*[rv]))?\s*([rv]?)/);
  let hit=-1;
  if(m){const n=+m[1],sx=old?'':(m[2]||''),sd=m[3];for(const i of S){const f=(FOL[LN[i].pg]||'').toLowerCase();
      const mm=old?f.match(/ag\s*[iv]+,\s*(\d+)()([rv]?)/):f.match(/^(\d+)(?:([a-z])(?=[rv]))?([rv]?)/);
      const ph=old?null:(LN[i].pg.match(/A-(\d{3})(r|v)?/i)||[]);
      const N=mm?+mm[1]:(ph[1]?+ph[1]:NaN),SX=mm?(mm[2]||''):'',SD=mm?mm[3]:(ph[2]||'');
      if(N===n&&SX===sx&&(!sd||!SD||SD===sd)){hit=i;break}}}
  if(hit<0)for(const i of S)if(((FOL[LN[i].pg]||'')+' '+LN[i].pg).toLowerCase().includes(q)){hit=i;break}
  if(hit<0){$('#goF').classList.add('bad');setTimeout(()=>$('#goF').classList.remove('bad'),900);return}
  go(hit,true);$('#goF').value='';actF()}

/* ---------- открыть проект ---------- */
async function openProject(id,base){PID=id;PMP=null;const B=base??`projects/${id}/`;SRC.base=B;
  show('#work');$('#pTitle').textContent=_t('loading2');
  const txt=await SRC.text(B+'text.txt');if(txt==null){alert(_t('e_nofile',{p:B+'text.txt'}));return projects()}
  BASEH=hashS(txt);const P=parseText(txt);META=P.meta;LN=P.L;pos=ls.get('cl_pos_'+id,0);lang=(META.lang||'syr').toLowerCase();
  LAY=JSON.parse(await SRC.text(B+'layout.json')||'{}');try{AUTO=JSON.parse(await SRC.text(B+'autolayout.json')||'{}')}catch(e){AUTO={}}
  try{await mgLoad(id,B)}catch(e){MG=[]}
  const resP=SRC.kind==='gh'?`results/${id}/collation.json`:'collation.json';
  let col=null;try{col=JSON.parse(await SRC.text(resP)||'null')}catch(e){}
  if(!col&&SRC.kind==='local'){try{col=JSON.parse(await SRC.text(`results/${id}/collation.json`)||'null')}catch(e){}}
  COLTS=0;PH={};if(col&&Array.isArray(col.lines)&&col.lines.length&&col.lines.every(x=>x.pg!=null)){LN=fromFull(col.lines);pos=col.pos||0;COLTS=col.ts||0;PH=col.ph||{}}
  else if(col&&Array.isArray(col.lines)){applyLines(col.lines);pos=col.pos||0;COLTS=col.ts||0;PH=col.ph||{};
    if(col.lines.length!==LN.length)alert(_t('c_mism',{a:col.lines.length,b:LN.length}))}
  /* renames.json: старое имя снимка → новое; переносим на него локальный черновик (разметку и строки) */
  let RN={};try{RN=JSON.parse(await SRC.text(B+'renames.json')||'{}')}catch(e){RN={}}
  const rnPg=p=>p&&Object.keys(RN).length?p.split(/\s*\|\s*/).map(x=>RN[x]||x).join(' | '):p,rnLay=o=>{if(!o)return o;const r={};for(const k in o){const i=k.lastIndexOf('|'),im=i<0?k:k.slice(0,i);r[(RN[im]||im)+(i<0?'':k.slice(i))]=o[k]}return r};
  const dr=ls.get(dkey());if(dr&&Object.keys(RN).length){dr.lay=rnLay(dr.lay);if(dr.full)dr.full.forEach(x=>{if(x&&x.pg)x.pg=rnPg(x.pg)})}
  /* локальный черновик: только если в нём есть настоящие правки; если текст проекта с тех пор обновлён — переносим лишь правки (по исходному тексту строк) */
  if(dr&&dr.ts>COLTS){const A=dr.full||dr.lines||[],E=A.filter(x=>x&&!Array.isArray(x)&&(x.t!==x.o||x.st||x.note||(x.w&&Object.keys(x.w).length))).length;
    if(!E&&!dr.lay)ls.del(dkey());
    else if(dr.base===BASEH){if(confirm(_t('c_draft',{d:new Date(dr.ts).toLocaleString(UIL)})+'\n('+_t('c_edits',{n:E})+')')){if(dr.full)LN=fromFull(dr.full);else applyLines(dr.lines);pos=dr.pos||0;PH=dr.ph||PH;if(dr.lay){LAY=dr.lay;layDirty=true}dirty=true}else ls.del(dkey())}
    else if(E&&confirm(_t('c_draft_old',{d:new Date(dr.ts).toLocaleString(UIL),n:E}))){const keep=LN.length;applyLines(A.filter(x=>x&&(x.t!==x.o||x.st||x.note||(x.w&&Object.keys(x.w).length))));if(LN.length===keep)dirty=true;if(dr.lay){LAY=Object.assign(LAY,dr.lay);layDirty=true}}
    else ls.del(dkey())}
  $('#pTitle').textContent=(META.title||id)+' · '+lname(lang)+' · '+_t('lines_n',{n:LN.length});
  const dir=RTL.has(lang)?'rtl':'ltr';for(const s of ['#cur','#hl','#root','#blk'])$(s).dir=dir;/* подписи строк (Gismondi p. 5 …) всегда слева: ряды — слева направо, текст в них — по своему направлению */$('#rPrev').dir=$('#rNext').dir='ltr';$('#cur').lang=lang;$('#blk').lang=lang;$('#root').lang=lang;
  MODE=(META.blk||'').toLowerCase()==='off'?'lin':ls.get('cl_mode','blk');FILT=ls.get('cl_filt_'+id,false);applyMode();zoom=ls.get('cl_zoom_'+id,1);FITW=ls.get('cl_fitw_'+id,false);fitBtn();buildDchk();go(Math.min(pos,LN.length-1),true);setSave();
  if(typeof kbOpen==='function'&&!matchMedia('(pointer: coarse)').matches)kbOpen(MODE==='blk'?$('#blk'):$('#cur'));(MODE==='blk'?$('#blk'):$('#cur')).focus()
                                     if(typeof checkLayoutStatus==='function')checkLayoutStatus(PID);try{vvAfterOpen()}catch(e){}try{ckAfterOpen()}catch(e){}}
function applyLines(A){const used=new Set();
  A.forEach((a,i)=>{const x=Array.isArray(a)?{t:a[0],st:a[1],note:a[2],w:a[3],o:a[4]}:a;let l=LN[i];
    if(x.o!=null&&(!l||l.o!==x.o)){const k=LN.findIndex((y,j)=>!used.has(j)&&y.o===x.o);l=k>=0?LN[k]:null;if(k>=0)used.add(k)}else used.add(i);
    if(!l)return;if(x.t!=null)l.t=x.t;l.st=x.st||'';l.note=x.note||'';l.w=x.w||{}})}
function fromFull(A){const L=A.map(x=>({pg:x.pg,col:x.col||'',o:x.o??x.t,t:x.t??x.o,st:x.st||'',note:x.note||'',w:x.w||{},an:x.an?1:0}));renum(L);return L}
const dkey=()=>'cl_draft_'+(SRC.repo||'local')+'_'+PID;

/* ---------- навигация и отрисовка строк ---------- */
/* правка строки: черновик в поле, в работу попадает по «💾 строка»; при уходе со строки — вопрос */
let PEND=false;
function markPend(){const c=$('#cur'),l=LN[pos];PEND=!!l&&c.value!==l.t;c.classList.toggle('pend',PEND);$('#bLine').disabled=!PEND}
function commitLine(quiet){const c=$('#cur'),l=LN[pos];if(!l)return;if(c.value!==l.t){l.t=c.value;touch();srvSave();if(!quiet)setSave(_t('line_saved',{w:SRC.kind==='gh'?_t('to_srv'):_t('to_br')}))}PEND=false;c.classList.remove('pend');$('#bLine').disabled=true}
function askLine(){if(!PEND)return true;const c=$('#cur'),l=LN[pos];
  if(confirm(_t('c_line',{w:where(l),a:l.t,b:c.value}))){commitLine(true);return true}
  PEND=false;c.classList.remove('pend');return true}
const srvSave=deb(()=>{if(dirty&&SRC.kind==='gh'&&!PEND)save(true)},20000);
function go(i,force){if(!LN.length)return;i=Math.max(0,Math.min(LN.length-1,i));if(MODE==='blk'&&BPEND&&bk(LN[i])!==BPG)askBlock();if(i!==pos)askLine();VL=null;PEND=false;$('#cur').classList.remove('pend');$('#bLine')&&($('#bLine').disabled=true);const same=i===pos&&!force;pos=i;
  const l=LN[pos],c=$('#cur');c.dir=$('#hl').dir=dirOf(l.t);lrmOn(c,c.dir==='ltr'&&RTL.has(lang));c.value=l.t;c.classList.toggle('ch',l.t!==l.o);
  rowHtml($('#rPrev'),LN[nbr(pos,-1)]);rowHtml($('#rNext'),LN[nbr(pos,1)]);cntUpd();$('#lnCur').innerHTML=whereH(l);
  $('#note').value=l.note||'';stBtns();origLine();
  if(!same){c.focus({preventScroll:true});c.setSelectionRange(0,0);/* начало строки — у её начала на экране (в смешанной строке слева) */if(typeof visEdge==='function'&&/[\u0590-\u08FF]/.test(c.value))visEdge(c,'S');curWord=null}
  if(MODE==='blk'){loadBlock();autosave();return}
  drawImg(!force);caretWord();autosave()}
/* список (проверка словарей, @blk off): нумерация, счётчик «проверено N из M», фильтр непроверенных */
const LIST=()=>(META.blk||'').toLowerCase()==='off',isDone=l=>l.st==='ok'||l.st==='q'||l.t!==l.o;/* исправленная строка тоже проверена */let FILT=false;
function nbr(i,d){i+=d;if(LIST()&&FILT)while(i>=0&&i<LN.length&&isDone(LN[i]))i+=d;return i}
function step(d){const i=nbr(pos,d);if(i>=0&&i<LN.length)go(i);else if(LIST()&&FILT)setSave(_t('f_none'))}
function cntUpd(){const c=$('#lcnt'),b=$('#bFilt'),on=LIST();if(!c)return;c.hidden=b.hidden=!on;if(!on)return;const n=LN.length,a=LN.filter(isDone).length;
  const e=LN.filter(l=>l.t!==l.o).length;c.textContent=_t('cnt',{a,n})+(e?' · '+_t('cnt_e',{e}):'');b.textContent=FILT?_t('f_all'):_t('f_un');b.classList.toggle('on',FILT)}
const whereH=l=>{if(LIST())return `<b>№ ${LN.indexOf(l)+1}</b> · `+esc(where(l)).replace(/, \d+$/,'').replace(/ (\S+)$/,'<br>$1');const w=esc(where(l));return /\) /.test(w)?w.replace(/\) /,')<br>'):/\), \d+$/.test(w)?w.replace(/\), (\d+)$/,')<br>$1'):w.replace(/, (\d+)$/,'<br>$1')};
function rowHtml(el,l){if(!l){el.innerHTML='<span class="ln"></span><span class="tx"> </span>';el.onclick=null;return}
  el.innerHTML=`<span class="ln">${whereH(l)}</span><span class="tx" dir="${dirOf(l.t)}">${esc(l.t)}</span><span class="st ${l.st}">${l.st==='ok'?'✓':l.st==='q'?'?':''}${l.an?'⚓':''}</span>`;
  el.onclick=()=>go(LN.indexOf(l))}
function stBtns(){const s=LN[pos].st;document.querySelectorAll('[data-st]').forEach(b=>b.classList.toggle('on',!!s&&b.dataset.st===s))}
function origLine(){const l=LN[pos];$('#orig').innerHTML=l.t!==l.o?esc(_t('orig'))+' <del>'+esc(l.o)+'</del>':''}
function setSt(s){commitLine(true);if(s==='')LN[pos].an=0;LN[pos].st=s;stBtns();touch();cntUpd()}

/* ---------- слово под курсором ---------- */
const WCH=/[\p{L}\p{M}\p{N}ʾʿ]/u;
function caretWord(){const B=MODE==='blk',c=B?$('#blk'):$('#cur'),s=c.value,p=c.selectionStart??0;let a=p,b=p;
  while(a>0&&WCH.test(s[a-1]))a--;while(b<s.length&&WCH.test(s[b]))b++;
  if(a===b){while(b<s.length&&!WCH.test(s[b]))b++;a=b;while(b<s.length&&WCH.test(s[b]))b++}
  curA=a;curB=b;const w=s.slice(a,b);
  if(!B){const L=c.__raw?lrmAdd:x=>x;$('#hl').innerHTML=esc(L(s.slice(0,a)))+(w?'<mark>'+esc(L(w))+'</mark>':'')+esc(L(s.slice(b)))+' '}$('#hl').scrollLeft=c.scrollLeft;
  if(w!==curWord){curWord=w;wordPanel(w)}}

/* ---------- правая панель: анализ формы и словари ---------- */
let wTok=0;
async function wordPanel(w){const t=++wTok,l=LN[pos];$('#wForm').textContent=w||'—';$('#ana').value=(w&&l.w&&l.w[w])||'';$('#ana').disabled=!w;
  $('#sugg').innerHTML='';$('#cands').innerHTML='';if(!w){$('#dres').innerHTML='';return}
  const {cands,sugg}=await analyse(w);if(t!==wTok)return;
  $('#sugg').innerHTML=sugg.map(s=>`<button type="button" data-sg="${esc(s)}" title="${esc(_t('sg_t'))}">${esc(s)}</button>`).join('');
  rootLock=false;await showCands(cands,t)}
async function showCands(cands,t){await loadChecked();if(t!==wTok)return;
  const hits=cands.map(c=>({c,n:lookup(c).length}));const best=hits.find(h=>h.n)||hits[0];
  $('#cands').innerHTML=hits.map(h=>`<button type="button" data-cd="${esc(h.c)}" class="${h.n?'hit':''}${h===best?' on':''}" title="${h.n?_t('cd_hits',{n:h.n}):_t('cd_none')}">${esc(h.c)}</button>`).join('');
  if(!rootLock){$('#root').value=best?best.c:'';showDict(best?best.c:'')}}

/* --- нормализация ключей --- */
const GEZ8=c=>c.replace(/[ሀ-ፗ]/g,x=>String.fromCharCode(x.charCodeAt(0)&~7));
function kn(s,L=lang){s=String(s??'').replace(/^\d+\./,'').normalize('NFC');
  switch(L){case 'syr':return s.replace(/[^ܐ-ܯݍ-ݏ]/g,'');
    case 'gez':return s.replace(/[^ሀ-፿]/g,'').replace(/[፡-፿]/g,'');
    case 'he':return s.replace(/[֑-ׇ]/g,'').replace(/[^א-ת]/g,'').replace(/[ךםןףץ]/g,c=>({'ך':'כ','ם':'מ','ן':'נ','ף':'פ','ץ':'צ'})[c]);
    case 'ar':return s.replace(/[ً-ْٰـ]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ؤ/g,'و').replace(/ئ/g,'ي').replace(/ء/g,'').replace(/[^ء-ي]/g,'');
    default:return s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[^\p{L}]/gu,'')}}
/* словари только для вошедших (не в открытом репозитории): с сервера, /priv/ID.json */
const PRIVD=new Set(['agwb']);
const privGet=id=>MC['priv:'+id]||(MC['priv:'+id]=fetch(API+'/priv/'+id+'.json',{headers:{Authorization:'Bearer '+ls.get('cl_sess','')}}).then(r=>r.ok?r.json():null).catch(()=>null));
async function getDict(id){if(DICT[id])return DICT[id];const d=await (PRIVD.has(id)?privGet(id):mget(LEX+id+'.json'));if(!d||!d.entries)return DICT[id]={id,E:[],ix:new Map(),bad:true};
  const ix=new Map(),ix8=new Map(),L=d.lang||lang;d.entries.forEach((e,i)=>{for(const h of String(e[0]).split(/\s*[,/]\s*/)){const k=kn(h,L);if(!k)continue;(ix.get(k)||ix.set(k,[]).get(k)).push(i);if(L==='gez'){const k8=GEZ8(k);(ix8.get(k8)||ix8.set(k8,[]).get(k8)).push(i)}}});
  return DICT[id]={id,L,E:d.entries,ix,ix8}}
const dOn=()=>{const def=(DREG[lang]||[]).filter(d=>d[3]).map(d=>d[0]);return new Set(ls.get('cl_dicts2_'+lang,def))};
async function loadChecked(){const on=dOn();const ids=(DREG[lang]||[]).filter(d=>on.has(d[0])).map(d=>d[0]);
  const lab=id=>document.querySelector(`#dchk label[data-d="${id}"]`);ids.forEach(id=>{if(!DICT[id])lab(id)?.classList.add('ld')});
  await Promise.all(ids.map(id=>getDict(id).then(()=>lab(id)?.classList.remove('ld'))));return ids}
function lookup(root){const on=dOn(),k=kn(root),R=[];if(!k)return R;
  for(const [id,ab] of DREG[lang]||[]){const d=DICT[id];if(!on.has(id)||!d)continue;let hit=d.ix.get(k)||[];if(!hit.length&&lang==='gez')hit=d.ix8.get(GEZ8(k))||[];
    for(const i of hit.slice(0,8))R.push({id,ab,e:d.E[i]})}return R}
function buildDchk(){const on=dOn();$('#dchk').innerHTML=(DREG[lang]||[]).map(([id,ab,nm])=>`<label data-d="${id}" title="${esc(nm)}"><input type="checkbox" value="${id}"${on.has(id)?' checked':''}> ${esc(ab)}</label>`).join('')||'<span class="mut">'+_t('no_dicts')+'</span>';
  $('#xl').innerHTML=(XLINK[lang]||[]).concat([['LexEikôn','https://kimserge.github.io/lexeikon/']]).map(([n,u])=>`<a href="${u}" target="_blank" rel="noopener">${esc(n)}</a>`).join(' · ')}
function fmt(raw){return esc(raw).replace(/\x12[^\x13]*\x13|\x14[^\x15]*\x15/g,'').replace(/\x02([^\x03]*)\x03/g,'<i>$1</i>').replace(/\x06([^\x07]*)\x07/g,'<b>$1</b>')
  .replace(/\x04([^\x05]*)\x05/g,'<span class="ex">$1</span>').replace(/\x0b([^\x0c]*)\x0c/g,'<span class="rf">$1</span>').replace(/[\x00-\x08\x0b-\x1f]/g,'').replace(/(^|\n)\u2063/g,'$1<span class="gsi"></span>')}
async function showDict(root){const el=$('#dres');if(!root){el.innerHTML='';return}await loadChecked();
  let R=lookup(root),ft=false;
  if(!R.length){/* нет заголовка — ищем в тексте статей (производные внутри гнезда) */const on=dOn(),k=kn(root);ft=true;
    if(k.length>=2)for(const [id,ab] of DREG[lang]||[]){const d=DICT[id];if(!on.has(id)||!d)continue;let n=0;
      for(const e of d.E){const T=String(e[1]).replace(/[\x00-\x1f]/g,' ').split(/[\s\u1360-\u1368,;.:()\[\]{}·]+/);if(T.some(x=>x&&kn(x)===k)){R.push({id,ab,e});if(++n>=4)break}}}}
  const lx=`<a class="lxbtn" href="https://kimserge.github.io/lexeikon/?q=${encodeURIComponent(root)}" target="_blank" rel="noopener">${esc(_t('lx_open'))} ↗</a>`;
  el.innerHTML=lx+(R.length?(ft?'<div class="none">'+_t('ft_hdr')+'</div>':'')+R.map(r=>`<div class="de"><div class="dh"><small>${esc(r.ab)}</small><b>${esc(String(r.e[0]).replace(/^\d+\./,''))}</b></div><div class="dt cut">${fmt(r.e[1])}</div></div>`).join('')
    :'<div class="none">'+_t('not_found')+'</div>')}

/* --- анализ формы: кандидаты в леммы/корни и подсказки --- */
/* геэз: упрощённый анализ — каждая часть слитной формы отдельно: «praep. (ለ) + n. pr. m. sg. (ኢየሱስ)» */
const GZPOS=[['Independent Personal Pronoun','pron. pers.'],['Personal Pronoun','pron. pers.'],['Relative Pronoun','pron. rel.'],['Demonstrative Pronoun','pron. dem.'],['Interrogative Pronoun','pron. interr.'],
 ['Pronominal Suffix','suff.'],['Proper Name','n. pr.'],['Common Noun','n.'],['Negative Particle','part. neg.'],['Interrogative Particle','part. interr.'],['Quotative Particle','part. quot.'],['Preposition','praep.'],['Conjunction','conj.'],
 ['Adjective','adj.'],['Adverb','adv.'],['Interjection','interj.'],['Cardinal','num. card.'],['Ordinal','num. ord.'],['Numeral','num.'],['Particle','part.'],['Pronoun','pron.'],['Verb','v.'],['Noun','n.']];
const GZF={Perfect:'pf.',Imperfect:'impf.',Subjunctive:'subj.',Imperative:'imp.',Gerund:'ger.',Infinitive:'inf.',First:'1',Second:'2',Third:'3',Masculine:'m.',Feminine:'f.',Communis:'c.',Singular:'sg.',Plural:'pl.',Accusative:'acc.',Vocative:'voc.'};
function gzPart(p){p=p.replace(/Construct state/g,'§cs').replace(/Pronominal state/g,'§pr').replace(/(Nominal|Absolute) state/g,'');let pos='';
  for(const [k,v] of GZPOS)if(p.includes(k)){pos=v;p=p.replace(k,'');break}
  const o=[];for(let t of p.split(/\s+/)){if(!t)continue;if(t==='§cs'){o.push('st. cs.');continue}if(t==='§pr'){o.push('st. pron.');continue}
    t=t.replace(/[SP]$/,'');t=t[0].toUpperCase()+t.slice(1).toLowerCase();const v=GZF[t];if(v&&!o.includes(v))o.push(v)}
  return [pos,...o].filter(Boolean).join(' ')}
function gzSimple(x){const m=String(x).match(/^(.*?)\s+—\s+(.*?)\s*\(([^()]*)\)\s*$/);if(!m)return x;const A=m[2].split(/\s*\+\s*/),L=m[3].split(/\s*\+\s*/);
  if(!m[2].trim())return null;if(!/[A-Z][a-z]/.test(m[2]))return `${m[2]} (${m[3]})`;
  return A.map((a,i)=>`${gzPart(a)||'?'} (${L[i]||'?'})`).join(' + ')}
const GZPRE=[['ወ','conj.'],['ለ','praep.'],['በ','praep.'],['ዘ','pron. rel.'],['ከ','praep.'],['እም','praep.'],['እስከ','praep.'],['እንበለ','praep.']];
async function gzLook(fm,G,PM){const S=[],C=[];for(const x of (PM&&PM[fm])||[]){S.push(x);const m=x.match(/\(([^()]+)\)\s*$/);if(m)C.push(...m[1].split(/\s*\+\s*/).slice(-1))}
  for(const lem of (G&&G.F[fm])||[]){C.push(lem);for(const e of G.L[lem]||[])if(e[0]===fm)S.push(`${e[1]} — ${e[2]} (${lem})`)}return {S,C}}
async function analyse(w){const f=kn(w),C=[],S=[];const add=x=>{x=kn(x);if(x&&!C.includes(x))C.push(x)};
  if(lang==='gez'){const G=await mget(LEX+'lem/gez.json');const fm=w.replace(/[፡።\s]/g,'');const PM=await projMorph();
    const r=await gzLook(fm,G,PM);r.C.forEach(add);for(const x of r.S){const y=gzSimple(x);if(y&&!S.includes(y))S.push(y)}
    /* слитные предлоги/союзы: если формы целиком нет — отделить и разобрать остаток */
    if(!S.length)for(const [p,lab] of GZPRE)if(fm.startsWith(p)&&fm.length>p.length+1){const rest=fm.slice(p.length),q=await gzLook(rest,G,PM);
      if(q.S.length||q.C.length){q.C.forEach(add);const sub=q.S.map(gzSimple).filter(Boolean);for(const y of (sub.length?sub:[`? (${q.C[0]||rest})`])){const z=`${lab} (${p}) + ${y}`;if(!S.includes(z))S.push(z)}}}
    add(fm)}
  else if(lang==='syr'){add(f);for(const c of syrCands(f))add(c)}
  else if(lang==='ka'){const K=await mget(LEX+'lem/ka.json');for(const x of (K&&K.F[w.replace(/[^ა-ჿ]/g,'')])||[])add(x);add(f)}
  else if(lang==='cop'){const K=await mget(LEX+'lem/cop.json');for(const x of (K&&K.F[f])||[])add(x);add(f)}
  else if(lang==='cu'){const K=await mget(LEX+'lem/cu.json');if(K)for(const x in K.F)if(kn(x)===f)K.F[x].forEach(add);add(f)}
  else if(lang==='grc'){add(f);const k=f;if(k.length>2){const t=await mget(LEX+'lem/grc/'+k.slice(0,3)+'.txt',1);const line=t&&t.split('\n').find(l=>l.slice(0,l.indexOf('\t'))===k.slice(3));
      if(line){const LL=((await mget(LEX+'lem/grc/_lemmata.txt',1))||'').split('\n');line.split('\t')[1].split(',').forEach(i=>LL[+i]&&add(LL[+i]))}}}
  else if(lang==='ar'){add(f);for(const p of ['وال','فال','بال','كال','لل','ال','و','ف','ب','ك','ل'])if(f.startsWith(p)&&f.length-p.length>=2){const r=f.slice(p.length);add(r);for(const s of ['ات','ون','ين','ان','ها','هم','ه','ة'])if(r.endsWith(s)&&r.length-s.length>=2)add(r.slice(0,-s.length))}}
  else add(f);
  return {cands:C,sugg:S}}
let PMP=null;function projMorph(){if(!PMP)PMP=SRC.text(SRC.base+'morph.json').then(t=>t?JSON.parse(t):null).catch(()=>null);return PMP}
function syrCands(s){const P='ܘܕܒܠ',SUF=['ܝܗܘܢ','ܗܘܢ','ܟܘܢ','ܝܗܝܢ','ܗܝܢ','ܘܗܝ','ܝܗ','ܬܐ','ܘܬܐ','ܝܬܐ','ܘܬܐ','ܝܢ','ܢ','ܐ','ܗ','ܝ','ܟ','ܢܝ','ܬ','ܘ','ܬܘܢ'],R=[];
  const bases=[s];if(P.includes(s[0])&&s.length>2){bases.push(s.slice(1));if(P.includes(s[1])&&s.length>3)bases.push(s.slice(2))}
  for(const b of bases){R.push(b);for(const x of SUF)if(b.endsWith(x)&&b.length-x.length>=2){const r=b.slice(0,-x.length);R.push(r,r+'ܐ')}
    if(!b.endsWith('ܐ'))R.push(b+'ܐ')}
  return R}

/* ---------- окно фото ---------- */
/* путь снимка может ссылаться на другой проект: «../sev-hex-A/img/…» */
const normP=p=>{const o=[];for(const x of p.split('/')){if(x==='..')o.pop();else if(x!=='.')o.push(x)}return o.join('/')};
async function img(pg){if(!IMG[pg])IMG[pg]=SRC.blob(normP(SRC.base+pg)).then(b=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(new Error(_t('e_img',{p:pg})));i.src=URL.createObjectURL(b)}));return IMG[pg]}
let yNow=null,kNow=null,anim=0;
/* четырёхугольная колонка (4 точки: углы, косые края): a.q=[[x,y]×4] — верх-лево, верх-право, низ-право, низ-лево */
const lerp=(p,q,f)=>[p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f];
function qOrder(P){const s=P.slice().sort((a,b)=>a[1]-b[1]),t=s.slice(0,2).sort((a,b)=>a[0]-b[0]),b=s.slice(2).sort((a,b)=>a[0]-b[0]);return [t[0],t[1],b[1],b[0]]}
/* строка j: левая и правая точки середины строки (с учётом ручных сдвигов ys) */
function lineLR(a,j){if(!a.q)return [[a.x0,a.ys[j]],[a.x1,a.ys[j]]];const n=a.ys.length,f=(j+.5)/n,L=lerp(a.q[0],a.q[3],f),R=lerp(a.q[1],a.q[2],f),d=a.ys[j]-(L[1]+R[1])/2;return [[L[0],L[1]+d],[R[0],R[1]+d]]}
const lineAng=(a,j)=>{if(!a||!a.q)return 0;const [L,R]=lineLR(a,j);return Math.atan2(R[1]-L[1],R[0]-L[0])};
const lhOf=a=>a.ys.length>1?(a.ys[a.ys.length-1]-a.ys[0])/(a.ys.length-1):(a.lh||((a.bot-a.top)||60));
async function drawImg(animate){try{lnCnt();vvShow();mgCnt()}catch(e){}const l=CL(),msg=$('#imgMsg'),cv=$('#cv');const P=pgs(l),pi=Math.min(PH[l.pg]||0,P.length-1);const fn=ph(l).replace(/^.*\//,''),src=(s=>s.k.startsWith('f:')?'':s.n+(s.f?' ('+s.f+')':''))(srcOf(fn));$('#pgLbl').textContent=(FOL[l.pg]||fn)+(l.col?' · '+_t('col')+' '+l.col:'')+(src?' · '+src:'');$('#pgLbl').title=fn;phBtns();{const g=$('#goF');if(g)g.placeholder=(FOL[l.pg]||'').split(/\s/)[0]||'58r · AG 68'}
  if(!P.length){cv.width=0;cv.height=0;cv.style.height='120px';msg.hidden=false;msg.textContent=_t('no_img');return}
  let I0;try{msg.hidden=true;I0=await img(ph(l))}catch(e){cv.width=0;cv.height=0;cv.style.height='120px';msg.hidden=false;msg.textContent=e.message;return}
  if(CL()!==l)return;const a=getLay(l),K=lk(l);
  if(FULL&&(!a||!a.ys)){kNow=null;fullPage(I0,null);return}
  if(!a||!a.ys||a.ys.length<l.n){kNow=null;const W=$('#imgBox').clientWidth,H=boxH(),s=Math.min(W/I0.width,H/I0.height),sw=W/s,sh=H/s;paint(I0,I0.width/2-sw/2,I0.height/2-sh/2,sw,sh,W,H,0);
    msg.hidden=false;msg.textContent=a?_t('lay_mism',{a:(a.ys||[]).length,b:l.n}):_t('lay_none',{n:l.n});return}
  if(a.auto)$('#pgLbl').title=$('#pgLbl').title.split('\n')[0]+'\n'+_t('auto_t');
  const target=a.ys[l.j];if(animate&&kNow===K&&yNow!=null&&Math.abs(target-yNow)<lhOf(a)*4){const y0=yNow,t0=performance.now(),id=++anim;
    const step=t=>{if(id!==anim)return;const k=Math.min(1,(t-t0)/180),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;yNow=y0+(target-y0)*e;frame(I0,a);if(k<1)requestAnimationFrame(step)};requestAnimationFrame(step)}
  else{anim++;yNow=target;kNow=K;frame(I0,a)}}
/* границы страницы на снимке: авторазметка + ручные колонки этого снимка */
function pageBox(l,I0){const P=ph(l),A=AUTO[P];let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
  if(A&&A.p){[x0,y0,x1,y1]=A.p}
  for(const [k,v] of Object.entries(LAY))if(k.startsWith(P+'|')&&v&&!v.auto&&v.ys&&v.ys.length){const h=lhOf(v);x0=Math.min(x0,v.x0);x1=Math.max(x1,v.x1);y0=Math.min(y0,v.ys[0]-h);y1=Math.max(y1,v.ys[v.ys.length-1]+h)}
  return isFinite(x0)?[x0,y0,x1,y1]:[0,0,I0.width,I0.height]}
/* окно фото фиксированного размера: ширина окна × постоянная высота (3 строки) или ×0.62 экрана (вся страница) */
const boxH=()=>{const tb=$('#txtBox');if(tb&&MODE!=='blk'){const avl=()=>$('#lscroll').clientHeight-tb.offsetHeight-((($('#imgBox .tools')||{}).offsetHeight||44)+16);
    /* мало места над клавиатурой: прячем соседние строки, чтобы ничего не уходило под клавиатуру */
    if(!tb.classList.contains('tight')&&avl()<110)tb.classList.add('tight');else if(tb.classList.contains('tight')&&avl()>220)tb.classList.remove('tight');
    const bc=document.body.classList;if(tb.classList.contains('tight')&&!bc.contains('kbc')&&avl()<70)bc.add('kbc');else if(bc.contains('kbc')&&(!tb.classList.contains('tight')||avl()>200))bc.remove('kbc')}else document.body.classList.remove('kbc');
  const L=$('#lscroll');if(MODE==='blk'&&!FULL&&L&&matchMedia('(max-width:760px)').matches){const th=(($('#imgBox .tools')||{}).offsetHeight||36);return Math.round(Math.max(90,Math.min(L.clientHeight*.5,L.clientHeight-th-190)))}
  const tbx=$('#txtBox'),bk=$('#blk'),av=L?L.clientHeight-(MODE==='blk'?(tbx&&bk&&bk.offsetHeight?tbx.offsetHeight-bk.offsetHeight+(matchMedia('(max-height:820px)').matches?76:110):230):((tbx||{}).offsetHeight||260))-((($('#imgBox .tools')||{}).offsetHeight||44)+16):innerHeight;
  /* окно фото подстраивается под место над клавиатурой, чтобы ничего не уходило под неё */
  return FULL?Math.round(Math.max(120,Math.min(innerHeight*.62,av))):Math.round(Math.max(MODE==='blk'?150:64,Math.min(270,innerHeight*.27,av)))};
function fullPage(I0,a){const l=CL(),W=$('#imgBox').clientWidth,H=boxH(),[x0,y0,x1,y1]=pageBox(l,I0),pw=(x1-x0)*1.08,phh=(y1-y0)*1.06;
  const s=FITW?W/((x1-x0)*1.03):Math.min(W/pw,H/phh),sw=W/s,sh=H/s,px=(x0+x1)/2-sw/2,yc=FITW&&a&&a.ys?Math.max(y0+sh/2-phh*.02,Math.min(y1-sh/2+phh*.02,yNow??a.ys[l.j])):(y0+y1)/2,py=yc-sh/2;paint(I0,px,py,sw,sh,W,H,0);if(!a||!a.ys)return;
  const g=$('#cv').getContext('2d'),lh=lhOf(a),dy=(yNow??a.ys[l.j])-a.ys[l.j],[L,R]=lineLR(a,l.j),an=lineAng(a,l.j),ox=-Math.sin(an)*lh/2,oy=Math.cos(an)*lh/2;
  const kt=(lh/2+(a.et||0))/(lh/2),kb=(lh/2+(a.eb||0))/(lh/2),P=[[L[0]-ox*kt,L[1]-oy*kt],[R[0]-ox*kt,R[1]-oy*kt],[R[0]+ox*kb,R[1]+oy*kb],[L[0]+ox*kb,L[1]+oy*kb]].map(([x,y])=>[(x-px)*s,(y+dy-py)*s]);
  g.beginPath();P.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle='rgba(91,155,213,.18)';g.fill();g.strokeStyle='#2f6fb0';g.lineWidth=2;g.stroke();
  if(a.q){g.setLineDash([5,4]);g.strokeStyle='rgba(224,68,43,.7)';g.lineWidth=1;g.beginPath();a.q.forEach(([x,y],i)=>{x=(x-px)*s;y=(y-py)*s;i?g.lineTo(x,y):g.moveTo(x,y)});g.closePath();g.stroke();g.setLineDash([])}}
function frame(I0,a){if(FULL)return fullPage(I0,a);let X0=a.x0,X1=a.x1;const lj=CL().j;if(VIEW==='page'){const b=pageBox(CL(),I0);X0=Math.min(X0,b[0]);X1=Math.max(X1,b[2])}
  const W=$('#imgBox').clientWidth,H=boxH(),lh=lhOf(a),cx=(X0+X1)/2;
  const s=FITW?W/((X1-X0)*(VIEW==='page'?1.04:1.06)):Math.min(H/(3*lh),W/((X1-X0)*(VIEW==='page'?1.12:1.35)))*zoom,sw=W/s,sh=H/s;
  let rot=null,cxx=cx;if(a.q&&a.ys[lj]!=null){const [L,R]=lineLR(a,lj),m=[(L[0]+R[0])/2,(L[1]+R[1])/2+(yNow-a.ys[lj])];rot={a:lineAng(a,lj),cx:m[0],cy:m[1]};cxx=VIEW==='page'?cx:m[0]}
  paint(I0,cxx-sw/2,(rot?rot.cy:yNow)-sh/2,sw,sh,W,H,lh*s,rot,[(a.x0-(cxx-sw/2))*W/sw,(a.x1-(cxx-sw/2))*W/sw],[(a.et||0)*s,(a.eb||0)*s])}
/* поворот снимка (выпрямление строк): угол из авторазметки, все координаты разметки — в выпрямленном снимке */
const angOf=()=>{const A=AUTO[ph(CL())];return A&&A.a?A.a:0};
function drawRot(g,I0,ang){if(ang){const cx=I0.width/2,cy=I0.height/2;g.translate(cx,cy);g.rotate(-ang*Math.PI/180);g.translate(-cx,-cy)}g.drawImage(I0,0,0)}
function paint(I0,sx,sy,sw,sh,dw,dh,band,rot,box,ex){const cv=$('#cv'),dpr=devicePixelRatio||1;
  if(cv.width!==Math.round(dw*dpr)||cv.height!==Math.round(dh*dpr)){cv.style.width=dw+'px';cv.style.height=dh+'px';cv.width=Math.round(dw*dpr);cv.height=Math.round(dh*dpr)}
  const g=cv.getContext('2d'),k=dw/sw;g.setTransform(dpr,0,0,dpr,0,0);g.fillStyle='#222';g.fillRect(0,0,dw,dh);g.imageSmoothingQuality='high';
  g.setTransform(dpr*k,0,0,dpr*k,-sx*dpr*k,-sy*dpr*k);if(rot&&rot.a){g.translate(rot.cx,rot.cy);g.rotate(-rot.a);g.translate(-rot.cx,-rot.cy)}drawRot(g,I0,angOf());g.setTransform(dpr,0,0,dpr,0,0);if(!band)return;const y1=dh/2-band/2-((ex&&ex[0])||0),y2=dh/2+band/2+((ex&&ex[1])||0);band=y2-y1;g.fillStyle='rgba(20,20,20,.38)';g.fillRect(0,0,dw,y1);g.fillRect(0,y2,dw,dh-y2);
  /* рамка: обводится только своя колонка строки, остальное в полосе затемнено */if(box&&box[1]-box[0]<dw*.9){const bx0=Math.max(0,box[0]-6),bx1=Math.min(dw,box[1]+6);g.fillRect(0,y1,bx0,band);g.fillRect(bx1,y1,dw-bx1,band);g.strokeStyle='#5b9bd5';g.lineWidth=2.5;g.strokeRect(bx0,y1,bx1-bx0,band);return}g.strokeStyle='#5b9bd5';g.lineWidth=2;g.beginPath();g.moveTo(0,y1);g.lineTo(dw,y1);g.moveTo(0,y2);g.lineTo(dw,y2);g.stroke()}
/* размер рамки строки: края колонки слева/справа (вся колонка), запас сверху/снизу (et/eb, для всей колонки) */
/* свои линии строк: добавить после текущей / удалить текущую (число линий больше не привязано к тексту) */
function lnEdit(d){const l=CL(),a=getLay(l);if(!a||!a.ys)return;const j=Math.min(l.j,a.ys.length-1),p=lhOf(a),all=$('#lyAll').checked;
  if(d>0){const nx=a.ys[j+1];let y;if(all||nx==null){y=a.ys[j]+p;if(all)for(let k=j+1;k<a.ys.length;k++)a.ys[k]+=p}else y=(a.ys[j]+nx)/2;a.ys.splice(j+1,0,Math.round(y))}
  else{if(a.ys.length<2)return;a.ys.splice(j,1);if(all)for(let k=j;k<a.ys.length;k++)a.ys[k]-=p}
  a.man=true;a.auto=false;delete a.top;delete a.bot;layDirty=true;kNow=null;drawImg(false);touch();lnCnt()}
function lnCnt(){const l=CL(),a=l&&getLay(l),e=$('#lnCnt');if(e)e.textContent=a&&a.ys?_t('ln_n',{n:a.ys.length}):''}
function frEdge(v){const l=CL(),a=getLay(l);if(!a||!a.ys)return;
  if(v==='0'){delete a.et;delete a.eb}else{const [sd,d0]=v.split(','),d=+d0,sx=Math.max(2,(a.x1-a.x0)/60),sy=Math.max(1,lhOf(a)/10);
    if(sd==='l'){a.x0-=sx*d;if(a.q){a.q[0][0]-=sx*d;a.q[3][0]-=sx*d}}
    else if(sd==='r'){a.x1+=sx*d;if(a.q){a.q[1][0]+=sx*d;a.q[2][0]+=sx*d}}
    else if(sd==='t')a.et=Math.max(-lhOf(a)*.45,(a.et||0)+sy*d);
    else if(sd==='b')a.eb=Math.max(-lhOf(a)*.45,(a.eb||0)+sy*d);
    if(a.x1-a.x0<10){if(sd==='l')a.x0=a.x1-10;else a.x1=a.x0+10}}
  a.auto=false;layDirty=true;kNow=null;drawImg(false);touch()}
function shiftCol(d){const l=CL(),a=getLay(l);if(!a||!a.ys)return;const st=Math.max(2,(a.x1-a.x0)/60)*d;a.x0+=st;a.x1+=st;if(a.q)a.q=a.q.map(([x,y])=>[x+st,y]);a.auto=false;layDirty=true;kNow=null;drawImg(false);touch()}
function shiftLine(d){const l=CL(),a=getLay(l);if(!a||!a.ys)return;const st=lhOf(a)/10*d;
  if($('#lyAll').checked)for(let j=l.j;j<a.ys.length;j++)a.ys[j]+=st;else a.ys[l.j]+=st;a.auto=false;layDirty=true;yNow=a.ys[l.j];kNow=lk(l);img(ph(l)).then(I0=>frame(I0,a));touch()}

/* ---------- режим «блок»: вся страница одним полем; строки — по Enter, колонки — через пустую строку; фото следует за курсором ---------- */
let MODE=ls.get('cl_mode','blk'),VL=null,BPEND=false,BPG=null;
const CL=()=>VL||LN[pos];
/* блок разбивки — одна колонка (сначала одна колонка, потом другая) */
const bk=l=>l.pg+'|'+l.col;
function pageRange(i){const k=bk(LN[i]);let a=i,b=i;while(a>0&&bk(LN[a-1])===k)a--;while(b<LN.length-1&&bk(LN[b+1])===k)b++;return [a,b]}
function pageCols(a,b){const K=[];for(let i=a;i<=b;i++)if(!K.includes(LN[i].col))K.push(LN[i].col);return K}
function blockText(a,b){const G=[];let c=null;for(let i=a;i<=b;i++){if(LN[i].col!==c){G.push([]);c=LN[i].col}G[G.length-1].push(LN[i].t)}return G.map(g=>g.join('\n')).join('\n\n')}
function loadBlock(){const [a,b]=pageRange(pos),B=$('#blk');BPG=bk(LN[pos]);{const t=blockText(a,b);B.dir=dirOf(t);lrmOn(B,B.dir==='ltr'&&RTL.has(lang));B.value=t}BPEND=false;B.classList.remove('pend');$('#bBlkSave').disabled=true;
  /* курсор — на строку pos */
  const tx=B.value.split('\n');let ln=0,c=null,cnt=0;for(let i=a;i<=b;i++){if(i>a&&LN[i].col!==LN[i-1].col)ln++;if(i===pos)break;ln++}
  let off=0;for(let k=0;k<ln&&k<tx.length;k++)off+=tx[k].length+1;B.setSelectionRange(off,off);if(B.dir==='ltr'&&typeof visEdge==='function'&&/[\u0590-\u08FF]/.test(tx[ln]||''))visEdge(B,'S');blkCaret();blkBtns()}
function blkPos(){const B=$('#blk'),pre=B.value.slice(0,B.selectionStart).split('\n'),L=B.value.replace(/\s+$/,'').split('\n');const j=pre.length-1;return {col:0,j,n:Math.max(L.length,j+1)}}
function blkCaret(){if(MODE!=='blk'||!LN.length)return;const [a,b]=pageRange(pos),K=pageCols(a,b),p=blkPos();
  const col=K[p.col]??(K.length?String.fromCharCode(97+p.col):'');VL={pg:LN[pos].pg,col,j:p.j,n:p.n,k:LN[pos].pg+'|'+col};
  $('#lnBlk').innerHTML=esc((FOL[VL.pg]||'')+(col?' · '+_t('col')+' '+col:''))+' · '+_t('line')+' '+(p.j+1);drawImg(true)}
function commitBlock(quiet){if(MODE!=='blk'||!BPEND||BPG==null)return;const i0=LN.findIndex(l=>bk(l)===BPG);if(i0<0)return;pos=i0;const [a,b]=pageRange(i0),K=pageCols(a,b),old=LN.slice(a,b+1);
  const byT=new Map();for(const l of old)if(!byT.has(l.t))byT.set(l.t,l);
  const G=[$('#blk').value.replace(/\r/g,'').replace(/\s+$/,'').split('\n').map(x=>x.replace(/\s+$/,''))];/* одна колонка: пустые строки внутри — просто пустые строки */
  const N=[];G.forEach((g,ci)=>{const col=K[ci]??(K.length&&K[0]!==''?String.fromCharCode(97+ci):'');for(const t of (g.length?g:[''])){const p=byT.get(t);N.push({pg:old[0].pg,col:old[0].col,o:p?p.o:t,t,st:p?p.st:'',note:p?p.note:'',w:p?p.w:{},an:p?p.an:0})}});
  if(!N.length)N.push({pg:old[0].pg,col:old[0].col,o:'',t:'',st:'',note:'',w:{}});
  LN.splice(a,b-a+1,...N);renum();BPEND=false;$('#blk').classList.remove('pend');$('#bBlkSave').disabled=true;touch();srvSave();if(!quiet)setSave(_t('page_saved'))}
function askBlock(){if(!BPEND)return;if(confirm(_t('c_block')))commitBlock(true);else{BPEND=false}}
/* остаток блока после курсора — в начало следующей страницы */
/* «Отослать на предыдущую/следующую страницу»: выделенное начало блока — в конец предыдущей страницы, выделенный конец — в начало следующей (можно часть слова) */
function blkSel(){const B=$('#blk'),a=B.selectionStart,b=B.selectionEnd,v=B.value;return {a,b,v,head:a===0&&b>a,tail:b>a&&!v.slice(b).trim()}}
function blkBtns(){const s=blkSel(),[a0,b0]=LN.length?pageRange(pos):[0,0];$('#bBlkPrev').disabled=!(s.head&&a0>0);$('#bBlkNext').disabled=!(b0<LN.length-1&&(s.tail||(s.a===s.b&&s.v.slice(s.a).trim())))}
function blkPrev(){const s=blkSel();if(!s.head)return;const [a0]=pageRange(pos);if(a0<=0)return;const S=s.v.slice(0,s.b),B=$('#blk');
  B.value=s.v.slice(s.b);BPEND=true;commitBlock(true);const [p0,p1]=pageRange(a0-1),L=S.split('\n'),last=LN[p1],sm=last.t===last.o;
  last.t=last.t+L[0];if(sm)last.o=last.t;const add=L.slice(1).filter((x,k,A)=>x.length||k<A.length-1).map(t=>({pg:last.pg,col:last.col,o:t,t,st:'',note:'',w:{}}));
  if(add.length)LN.splice(p1+1,0,...add);renum();touch();srvSave();go(p0,true);setSave(_t('sent_prev'))}
function blkNext(){const s=blkSel(),B=$('#blk');if(s.a===s.b){B.setSelectionRange(s.a,s.v.length)}const t=blkSel();if(!t.tail)return;const T=t.v.slice(t.a);
  B.value=t.v.slice(0,t.a);BPEND=true;commitBlock(true);const [,b0]=pageRange(pos);if(b0+1>=LN.length){alert(_t('no_more'));return}
  const L=T.split('\n'),n=LN[b0+1],sm=n.t===n.o;n.t=L[L.length-1]+n.t;if(sm)n.o=n.t;
  const add=L.slice(0,-1).filter((x,k)=>x.length||k>0).map(t=>({pg:n.pg,col:n.col,o:t,t,st:'',note:'',w:{}}));if(add.length)LN.splice(b0+1,0,...add);
  renum();touch();srvSave();go(b0+1,true);setSave(_t('sent_next'))}
function blkPush(){const B=$('#blk'),p=B.selectionStart,rest=B.value.slice(p).replace(/^\s+/,'');if(!rest.trim())return;B.value=B.value.slice(0,p).replace(/\s+$/,'');BPEND=true;commitBlock(true);
  const [a,b]=pageRange(pos);if(b+1>=LN.length){alert(_t('no_more'));return}const n=LN[b+1],same=n.t===n.o;n.t=(rest.replace(/\s*\n\s*/g,' ')+' '+n.t).trim();if(same)n.o=n.t;touch();srvSave();go(b+1,true)}
function setMode(m){if(MODE==='blk')commitBlock(true);else commitLine(true);MODE=m;ls.set('cl_mode',m);VL=null;applyMode();go(pos,true);const f=m==='blk'?$('#blk'):$('#cur');if(typeof kbOpen==='function'&&!$('#kbp').hidden)kbOpen(f);f.focus()}
function applyMode(){const blk=MODE==='blk';document.body.classList.toggle('blkM',blk);$('#blkBox').hidden=!blk;document.querySelectorAll('#txtBox .row,#txtBox .lctl,#orig').forEach(e=>e.hidden=blk);
  document.querySelectorAll('.ttab').forEach(b=>b.classList.toggle('on',b.dataset.mode===MODE));
  /* @blk off в text.txt (проверка словарей): вкладка «Разбивка на строки» видна, но неактивна */
  const off=(META.blk||'').toLowerCase()==='off',tb=document.querySelector('.ttab[data-mode=blk]');if(tb){tb.disabled=off;tb.classList.toggle('dis',off)}}

/* ---------- разбивка текста на строки рукописи ---------- */
/* разрез у курсора: знаки препинания (፡ ። …) остаются в конце первой части */
function cut(t,p){const m=t.slice(p).match(/^[\s\u1360-\u1368.,;:·܀-܍]*/)[0];return [(t.slice(0,p)+m).replace(/\s+$/,''),t.slice(p+m.length).replace(/^\s+/,'')]}
function splitLine(){commitLine(true);const c=$('#cur'),l=LN[pos],p=c.selectionStart??l.t.length;let a,b;[a,b]=cut(l.t,p);if(!b||!a)return;
  const same=l.t===l.o;l.t=a;if(same)l.o=a;LN.splice(pos+1,0,{pg:l.pg,col:l.col,o:same?b:'',t:b,st:'',note:'',w:{}});renum();touch();go(pos+1,true)}
/* слово между строками: последнее слово — в начало следующей строки, первое слово следующей — в конец текущей */
function wordDown(){commitLine(true);const l=LN[pos],n=LN[pos+1];if(!n)return;const m=l.t.match(/^(.*\S)\s+(\S+)$/);const w=m?m[2]:l.t.trim(),rest=m?m[1]:'';if(!w)return;
  const sl=l.t===l.o,sn=n.t===n.o;l.t=rest;if(sl)l.o=l.t;n.t=(w+' '+n.t).trim();if(sn&&sl)n.o=n.t;touch();srvSave();go(pos,true);const c=$('#cur');c.setSelectionRange(c.value.length,c.value.length)}
function wordUp(){commitLine(true);const l=LN[pos],n=LN[pos+1];if(!n)return;const m=n.t.match(/^(\S+)\s*(.*)$/);if(!m)return;
  const sl=l.t===l.o,sn=n.t===n.o;l.t=(l.t+' '+m[1]).trim();if(sl&&sn)l.o=l.t;n.t=m[2];if(sn)n.o=n.t;touch();srvSave();go(pos,true);const c=$('#cur');c.setSelectionRange(c.value.length,c.value.length)}
/* ⚓ якорь: «строка на фото начинается с …» — текст вокруг перераспределяется: до якоря — от предыдущего якоря (или начала предыдущей страницы),
   после — до следующего якоря (или конца следующей страницы); число строк не меняется, строки ✓ и якоря служат границами */
const skel=s=>{let o='',m=[];const EQ={0x1210:0x1200,0x1280:0x1200,0x1220:0x1230,0x12D0:0x12A0,0x1340:0x1338};
  for(let i=0;i<s.length;i++){let x=s.charCodeAt(i);if(x>=0x1200&&x<=0x137F){if(x>=0x1369)continue;let b=x&~7;b=EQ[b]||b;o+=String.fromCharCode(b);m.push(i)}else if(/[\p{L}]/u.test(s[i])){o+=s[i].toLowerCase();m.push(i)}}return [o,m]};
function pageIdx(i){const P=pageStarts();let k=0;for(let j=0;j<P.length;j++)if(P[j]<=i)k=j;return [k,P]}
function rewrap(a,b,txt,typ){const N=b-a+1;if(N<=0)return;const W=txt.split(/\s+/).filter(Boolean),tot=W.reduce((x,w)=>x+w.length+1,0),per=Math.max(tot/N,(typ||0)*.85),out=Array.from({length:N},()=>[]);let k=0,len=0;
  if(tot/N>=(typ||0)*.85){let acc=0;for(const w of W){out[Math.min(N-1,Math.floor((acc+w.length/2)/tot*N))].push(w);acc+=w.length+1}}
  else for(const w of W){if(len&&len+w.length>per*1.08&&k<N-1){k++;len=0}out[k].push(w);len+=w.length+1}
  for(let i=0;i<N;i++){const l=LN[a+i],t=out[i].join(' '),same=l.t===l.o;l.t=t;if(same)l.o=t}}
function anchorAt(q){commitLine(true);const [qs]=skel(q);if(qs.length<2){alert(_t('anc_short'));return}
  const [k,P]=pageIdx(pos),lo=P[Math.max(0,k-1)],hi=(P[k+2]??LN.length)-1;
  /* поток текста окна lo..hi с отметкой начала каждой строки */
  let str='',st=[];for(let i=lo;i<=hi;i++){st.push(str.length);str+=LN[i].t+' '}
  const [sk,map]=skel(str);let best=-1,bd=1e9;const here=st[pos-lo];
  for(let j=sk.indexOf(qs);j>=0;j=sk.indexOf(qs,j+1)){const off=map[j],d=Math.abs(off-here);if(d<bd){bd=d;best=off}}
  if(best<0){alert(_t('anc_nf',{q}));return}
  let off=best;while(off>0&&!/\s/.test(str[off-1]))off--;   /* к началу слова */
  /* границы: предыдущий/следующий якорь или ✓ */
  let A=lo;for(let i=pos-1;i>=lo;i--)if(LN[i].an||LN[i].st==='ok'){A=i+1;break}
  let B=hi;for(let i=pos+1;i<=hi;i++)if(LN[i].an||LN[i].st==='ok'){B=i-1;break}
  const sA=st[A-lo],sB=(B+1-lo<st.length?st[B+1-lo]:str.length);
  if(off<sA||off>sB){alert(_t('anc_far'));return}
  const ed=[];for(let i=A;i<=B;i++)if(LN[i].t!==LN[i].o)ed.push(i);if(ed.length&&!confirm(_t('anc_ed',{n:ed.length})))return;
  const LL=[];for(let i=lo;i<=hi;i++)if(LN[i].t.length>3)LL.push(LN[i].t.length+1);LL.sort((x,y)=>x-y);const typ=LL[LL.length>>1]||20;
  rewrap(A,pos-1,str.slice(sA,off),typ);rewrap(pos,B,str.slice(off,sB),typ);LN[pos].an=1;touch();srvSave();go(pos,true)}
function joinNext(){commitLine(true);const l=LN[pos],n=LN[pos+1];if(!n)return;const same=l.t===l.o&&n.t===n.o,p=l.t.length;
  l.t=(l.t+' '+n.t).trim();l.o=same?l.t:(l.o+' '+n.o).trim();if(n.note)l.note=(l.note?l.note+'; ':'')+n.note;Object.assign(l.w,n.w);
  if(n.k!==l.k&&n.n===1){n.t=n.o='';n.note='';n.w={}}else LN.splice(pos+1,1);renum();touch();go(pos,true);$('#cur').setSelectionRange(p,p)}
/* остаток строки — в начало следующей страницы/колонки */
function pushNextPage(){commitLine(true);const c=$('#cur'),l=LN[pos],p=c.selectionStart??l.t.length;let i=pos+1;while(i<LN.length&&LN[i].k===l.k)i++;
  const n=LN[i];if(!n){alert(_t('no_more'));return}const [a,b]=cut(l.t,p);if(!b)return;
  const same=l.t===l.o,ns=n.t===n.o;l.t=a;if(same)l.o=a;n.t=(b+' '+n.t).trim();if(ns&&same)n.o=n.t;
  /* строки, ставшие лишними, убрать: если после курсора текущей страницы осталось пустое */
  renum();touch();go(pos,true)}
function delLine(){commitLine(true);const l=LN[pos];if(l.t.trim()){if(!confirm(_t('c_del')))return}if(l.n===1){l.t=l.o='';go(pos,true);touch();return}LN.splice(pos,1);renum();touch();go(Math.min(pos,LN.length-1),true)}
function nextPhoto(d=1){const l=CL(),P=pgs(l);if(P.length<2)return;PH[l.pg]=((PH[l.pg]||0)+d+P.length)%P.length;kNow=null;touch();drawImg(false)}

/* ---------- разметка колонки ---------- */
let CAL=null;
let FITW=false;function fitBtn(){const b=$('#bFitW');if(b)b.classList.toggle('on',!!FITW)}
async function calOpen(){const l=CL();let I0;try{I0=await img(ph(l))}catch(e){alert(e.message);return}
  const s=Math.min(1,(innerWidth-30)/I0.width);CAL={l,I0,s,r:null,drag:null,pts:[]};const cv=$('#calCv');cv.width=I0.width*s;cv.height=I0.height*s;
  $('#calInfo').textContent=_t('cal_info',{p:ph(l),c:l.col?' · '+_t('column')+' '+l.col:'',n:l.n});
  const a=LAY[lk(l)];if(a&&a.q)CAL.pts=a.q.map(p=>p.slice());else if(a)CAL.r={x0:a.x0,x1:a.x1,top:a.top??a.ys[0]-lhOf(a)/2,bot:a.bot??a.ys[a.ys.length-1]+lhOf(a)/2};
  $('#cal').hidden=false;$('#calOk').disabled=!(CAL.r||CAL.pts.length===4);calPaint()}
function calPaint(){const {I0,s,l,r}=CAL,g=$('#calCv').getContext('2d');g.setTransform(1,0,0,1,0,0);g.fillStyle='#222';g.fillRect(0,0,g.canvas.width,g.canvas.height);g.setTransform(s,0,0,s,0,0);drawRot(g,I0,angOf());g.setTransform(1,0,0,1,0,0);
  for(const k in LAY){if(k===lk(l)||!k.startsWith(ph(l)+'|'))continue;const a=LAY[k];g.setLineDash([6,4]);g.strokeStyle='#999';if(a.q){g.beginPath();a.q.forEach(([x,y],i)=>i?g.lineTo(x*s,y*s):g.moveTo(x*s,y*s));g.closePath();g.stroke();continue}g.strokeRect(a.x0*s,(a.top??a.ys[0])*s,(a.x1-a.x0)*s,((a.bot??a.ys[a.ys.length-1])-(a.top??a.ys[0]))*s)}
  g.setLineDash([]);const Q=CAL.pts;if(Q.length){g.fillStyle='#e0442b';for(const [x,y] of Q){g.beginPath();g.arc(x*s,y*s,5,0,7);g.fill()}
    if(Q.length===4){const q=qOrder(Q);g.strokeStyle='#e0442b';g.lineWidth=2;g.beginPath();q.forEach(([x,y],i)=>i?g.lineTo(x*s,y*s):g.moveTo(x*s,y*s));g.closePath();g.stroke();
      g.strokeStyle='rgba(47,93,138,.8)';g.lineWidth=1;for(let i=0;i<l.n;i++){const f=(i+.5)/l.n,A=lerp(q[0],q[3],f),B=lerp(q[1],q[2],f);g.beginPath();g.moveTo(A[0]*s,A[1]*s);g.lineTo(B[0]*s,B[1]*s);g.stroke()}}
    else{g.strokeStyle='#e0442b';g.lineWidth=1.5;g.beginPath();Q.forEach(([x,y],i)=>i?g.lineTo(x*s,y*s):g.moveTo(x*s,y*s));g.stroke()}return}
  if(!r)return;const x0=Math.min(r.x0,r.x1),x1=Math.max(r.x0,r.x1),t=Math.min(r.top,r.bot),b=Math.max(r.top,r.bot);
  g.strokeStyle='#e0442b';g.lineWidth=2;g.strokeRect(x0*s,t*s,(x1-x0)*s,(b-t)*s);const lh=(b-t)/l.n;g.strokeStyle='rgba(47,93,138,.8)';g.lineWidth=1;
  for(let i=0;i<l.n;i++){const y=(t+lh*(i+.5))*s;g.beginPath();g.moveTo(x0*s,y);g.lineTo(x1*s,y);g.stroke()}}
function calXY(e){const r=$('#calCv').getBoundingClientRect();return [(e.clientX-r.left)/CAL.s,(e.clientY-r.top)/CAL.s]}
function calDone(ok){if(ok&&CAL.pts.length===4){const q=qOrder(CAL.pts).map(([x,y])=>[Math.round(x),Math.round(y)]),{l}=CAL,ys=[];
    for(let i=0;i<l.n;i++){const f=(i+.5)/l.n,A=lerp(q[0],q[3],f),B=lerp(q[1],q[2],f);ys.push(Math.round((A[1]+B[1])/2))}
    const xs=q.map(p=>p[0]),yy=q.map(p=>p[1]);LAY[lk(l)]={q,x0:Math.min(...xs),x1:Math.max(...xs),top:Math.min(...yy),bot:Math.max(...yy),ys};layDirty=true;touch();kNow=null}
  else if(ok&&CAL.r){const r=CAL.r,{l}=CAL,x0=Math.min(r.x0,r.x1),x1=Math.max(r.x0,r.x1),t=Math.min(r.top,r.bot),b=Math.max(r.top,r.bot),lh=(b-t)/l.n;
    LAY[lk(l)]={x0:Math.round(x0),x1:Math.round(x1),top:Math.round(t),bot:Math.round(b),ys:Array.from({length:l.n},(_,i)=>Math.round(t+lh*(i+.5)))};layDirty=true;touch();kNow=null}
  $('#cal').hidden=true;CAL=null;drawImg(false);$('#cur').focus()}

/* ---------- сохранение ---------- */
function touch(){dirty=true;setSave();autosave();if(typeof cntUpd==="function"&&LN.length)cntUpd()}
let BASEH='';const hashS=x=>{let h=5381;for(let i=0;i<x.length;i++)h=(h*33^x.charCodeAt(i))>>>0;return h.toString(36)+':'+x.length};
const autosave=deb(()=>{if(!PID)return;ls.set('cl_pos_'+PID,pos);if(!dirty)return;ls.set(dkey(),{ts:Date.now(),base:BASEH,pos,ph:PH,full:LN.map(l=>({pg:l.pg,col:l.col,o:l.o,t:l.t,st:l.st,note:l.note,w:l.w,an:l.an||0})),lay:layDirty?layOwn():null})},700);
function setSave(x){$('#saveSt').textContent=x||(dirty?_t('unsaved'):COLTS?_t('saved_at',{d:new Date(COLTS).toLocaleString(UIL)}):'')}
function collation(){return {app:'ColLexEikôn',ver:VER,project:PID,title:META.title||PID,lang,user:SRC.user||'',ts:Date.now(),pos,
  ph:PH,lines:LN.map(l=>{const o={pg:l.pg,col:l.col,o:l.o,t:l.t};if(l.st)o.st=l.st;if(l.an)o.an=1;if(l.note)o.note=l.note;if(l.w&&Object.keys(l.w).length)o.w=l.w;return o})}}
function report(c){const N=LN.length,ok=LN.filter(l=>l.st==='ok').length,q=LN.filter(l=>l.st==='q').length,ch=LN.filter(l=>l.t!==l.o);
  const cell=s=>String(s||'').replace(/\|/g,'\\|');
  let r=`# ${_t('r_title')}: ${META.title||PID}\n\nColLexEikôn v${VER} · ${new Date(c.ts).toLocaleString(UIL)} · ${c.user}\n\n${_t('r_lines')}: ${N} · ${_t('r_ok')} ${ok} · ${_t('r_q')} ${q} · ${_t('r_ch')} ${ch.length}\n`;
  r+='\n## '+_t('r_fix')+'\n\n'+_t('r_th')+'\n|---|---|---|---|\n'+(ch.map(l=>`| ${where(l)} | ${cell(l.o)} | ${cell(l.t)} | ${cell(l.note)} |`).join('\n')||'| — | | | |')+'\n';
  const dq=LN.filter(l=>l.st==='q'||(l.note&&l.t===l.o));
  r+='\n## '+_t('r_doubt')+'\n\n'+(dq.map(l=>`- **${where(l)}** ${l.st==='q'?'(?)':''} ${l.t}${l.note?' — '+l.note:''}`).join('\n')||'—')+'\n';
  const wa=LN.filter(l=>l.w&&Object.keys(l.w).length);
  r+='\n## '+_t('r_gram')+'\n\n'+(wa.map(l=>Object.entries(l.w).map(([w,a])=>`- ${where(l)}: *${w}* — ${a}`).join('\n')).join('\n')||'—')+'\n';return r}
async function save(auto){if(!LN.length)return;if(PEND&&!auto)commitLine(true);if(MODE==='blk'&&BPEND&&!auto)commitBlock(true);const b=$('#bSave');b.disabled=true;setSave(_t('saving'));
  try{const c=collation(),msg=`ColLexEikôn: ${PID} — ${c.user} ${new Date(c.ts).toISOString().slice(0,16)}`;
    const R=SRC.kind==='gh'?`results/${PID}/`:'';
    await SRC.put(R+'collation.json',JSON.stringify(c,null,1),msg);await SRC.put(R+'text.txt',exportText(),msg);await SRC.put(R+'report.md',report(c),msg);
    if(mgDirty){await SRC.put((SRC.kind==='gh'?R:'')+'marginalia.json',JSON.stringify(MG,null,1),msg+' (marginalia)');mgDirty=false}
    if(layDirty){await SRC.put(SRC.kind==='gh'?SRC.base+'layout.json':'layout.json',JSON.stringify(layOwn(),null,1),msg+_t('layout_msg'));layDirty=false}
    dirty=false;COLTS=c.ts;ls.del(dkey());setSave(SRC.kind==='gh'?_t('saved_in',{p:R}):_t('downloaded'))}
  catch(e){setSave(_t('err',{e:e.message}));if(!auto)alert(_t('e_save',{e:e.message}))}
  b.disabled=false}

function setUIL(v){if(!L10N[v])return;UIL=v;try{localStorage.setItem('lex_ui',JSON.stringify(v))}catch(e){}applyI18n();setI();viewBtns();setSave();applyMode();if(!$('#work').hidden&&LN.length){$('#pTitle').textContent=(META.title||PID)+' · '+lname(lang)+' · '+_t('lines_n',{n:LN.length});go(pos,true)}else if(!$('#plist').hidden&&SRC)projects()}
function viewBtns(){$('#bView').textContent=VIEW==='col'?_t('v_col'):_t('v_page');$('#bFull').textContent=FULL?_t('v_3'):_t('v_full');$('#bView').disabled=FULL}
/* ---------- события ---------- */
function bind(){
  $('#lgGo').onclick=login;$('#bWd').onclick=()=>{wordDown();$('#cur').focus()};$('#bWu').onclick=()=>{wordUp();$('#cur').focus()};$('#anc').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();anchorAt(e.target.value);e.target.value=''}};$('#bAnc').onclick=()=>{anchorAt($('#anc').value);$('#anc').value=''};document.querySelectorAll('.ttab').forEach(b=>b.onclick=()=>{if(b.dataset.mode!==MODE)setMode(b.dataset.mode)});applyMode();
  {const B=$('#blk');B.addEventListener('input',()=>{BPEND=true;B.classList.add('pend');$('#bBlkSave').disabled=false;blkCaret()});
   for(const ev of ['keyup','click'])B.addEventListener(ev,e=>{if(ev==='keyup'&&!/Arrow|Home|End|Page|Enter|Backspace|Delete/.test(e.key))return;blkCaret()});
   B.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();e.stopPropagation();commitBlock();save()}
     else if(e.altKey&&e.key==='Enter'){e.preventDefault();blkPush()}else if(e.key==='PageDown'){e.preventDefault();goPage(1)}else if(e.key==='PageUp'){e.preventDefault();goPage(-1)}
     else if(e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();shiftLine(e.key==='ArrowUp'?-1:1)}
     /* ↓ на последней строке колонки — следующая колонка, ↑ на первой — предыдущая */
     else if(!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&(e.key==='ArrowDown'||e.key==='ArrowUp')){const v=B.value,p=B.selectionStart;const last=!v.slice(p).includes('\n'),first=!v.slice(0,p).includes('\n');
       if(e.key==='ArrowDown'&&last){if(BPEND)commitBlock(true);const [,b]=pageRange(pos);if(b+1<LN.length){e.preventDefault();go(b+1)}}
       else if(e.key==='ArrowUp'&&first){if(BPEND)commitBlock(true);const [a]=pageRange(pos);if(a>0){e.preventDefault();go(a-1)}}}});
   $('#bBlkPrev').onclick=()=>{blkPrev();$('#blk').focus()};$('#bBlkNext').onclick=()=>{blkNext();$('#blk').focus()};
   for(const ev of ['select','keyup','mouseup','input'])B.addEventListener(ev,blkBtns);document.addEventListener('selectionchange',()=>{if(document.activeElement===B)blkBtns()});
   $('#bBlkKb').onclick=()=>{if($('#kbp').hidden&&typeof kbOpen==='function')kbOpen(B);else if(typeof kbClose==='function')kbClose();B.focus()};$('#bBlkSave').onclick=()=>{commitBlock();B.focus()}}
  $('#bLine').onclick=()=>{commitLine();$('#cur').focus()};
  $('#bView').onclick=()=>{VIEW=VIEW==='col'?'page':'col';ls.set('cl_view',VIEW);viewBtns();kNow=null;drawImg(false);$('#cur').focus()};
  document.querySelectorAll('select.uil').forEach(x=>x.onchange=e=>setUIL(e.target.value));
  $('#bFull').onclick=()=>{FULL=!FULL;viewBtns();kNow=null;drawImg(false);$('#cur').focus()};viewBtns();
  document.querySelectorAll('[data-act=upd]').forEach(b=>b.onclick=reloadApp);
  addEventListener('beforeunload',e=>{if(PEND||BPEND||dirty){e.preventDefault();e.returnValue=''}});$('#goF').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();goFolio(e.target.value)}};$('#rgGo').onclick=register;$('#lgForgot').onclick=()=>{$('#fgNick').value=$('#lgNick').value;tab('for')};$('#fgGo').onclick=forgot;$('#npGo').onclick=newPass;$('#npPass').onkeydown=e=>{if(e.key==='Enter')newPass()};$('#rqGo').onclick=requestAccess;$('#rgNote').onkeydown=e=>{if(e.key==='Enter')register()};$('#lgPass').onkeydown=e=>{if(e.key==='Enter')login()};
  $('#lgLocal').onclick=()=>$('#lgDir').click();
  $('#lgDir').onchange=e=>{const F=[...e.target.files];if(!F.length)return;SRC=localSource(F);SRC.user='local';
    const T=Object.keys(SRC.M).filter(p=>/(^|\/)text\.txt$/.test(p)&&!/^results\//.test(p));
    if(!T.length){alert(_t('no_text'));return}
    const pick=T.length===1?T[0]:prompt(_t('which')+T.join('\n'),T[0]);if(!pick)return;
    const base=pick.replace(/text\.txt$/,''),id=(base.match(/projects\/([^/]+)\/$/)||[])[1]||(F[0].webkitRelativePath||'').split('/')[0]||'local';openProject(id,base)};
  document.addEventListener('click',e=>{const tg=e.target.closest('[data-tab],[data-adm],[data-act],[data-p],[data-nav],[data-st],[data-ly],[data-lx],[data-fe],[data-ln],[data-zm],[data-sg],[data-cd],[data-pg]');if(!tg)return;const d=tg.dataset;
    if(d.tab){tab(d.tab);return}if(d.adm){admAct(d.adm,d.n);return}
    if(d.act==='logout')logout();else if(d.act==='projects'){if(dirty&&!confirm(_t('c_leave')))return;SRC.kind==='gh'?projects():location.reload()}
    else if(d.pg)goPage(+d.pg);else if(d.p)openProject(d.p);else if(d.nav)step(+d.nav);else if(d.st!=null&&tg.closest('.lctl')){setSt(d.st);$('#cur').focus()}
    else if(d.ly)shiftLine(+d.ly);else if(d.lx)shiftCol(+d.lx);else if(d.fe)frEdge(d.fe);else if(d.ln)lnEdit(+d.ln);else if(d.zm==='w'){FITW=!FITW;ls.set('cl_fitw_'+PID,FITW);fitBtn();kNow=null;drawImg(false)}else if(d.zm){FITW=false;ls.set('cl_fitw_'+PID,false);fitBtn();zoom=Math.max(.4,Math.min(4,zoom*(+d.zm>0?1.2:1/1.2)));ls.set('cl_zoom_'+PID,zoom);drawImg(false)}
    else if(d.sg){const a=$('#ana');a.value=(a.value?a.value+'; ':'')+d.sg;a.dispatchEvent(new Event('input'))}
    else if(d.cd){rootLock=true;$('#root').value=d.cd;document.querySelectorAll('#cands button').forEach(b=>b.classList.toggle('on',b===tg));showDict(d.cd)}});
  const c=$('#cur');
  c.addEventListener('input',()=>{const l=LN[pos];c.classList.toggle('ch',c.value!==l.o);markPend();caretWord()});
  for(const ev of ['keyup','click','focus','select'])c.addEventListener(ev,caretWord);
  document.addEventListener('selectionchange',()=>{if(document.activeElement===c)caretWord()});
  c.addEventListener('scroll',()=>{$('#hl').scrollLeft=c.scrollLeft});
  c.addEventListener('keydown',e=>{if(e.isComposing)return;
    if(e.key==='Enter'&&e.shiftKey){e.preventDefault();splitLine()}
    else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='j'){e.preventDefault();joinNext()}
    else if(e.altKey&&e.shiftKey&&e.key==='ArrowDown'){e.preventDefault();wordDown()}else if(e.altKey&&e.shiftKey&&e.key==='ArrowUp'){e.preventDefault();wordUp()}
    else if(e.altKey&&e.key==='Enter'){e.preventDefault();pushNextPage()}
    else if(e.altKey&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();nextPhoto(e.key==='ArrowRight'?1:-1)}
    else if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();commitLine(true);setSt('ok');step(1)}
    else if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='s'){e.preventDefault();e.stopPropagation();commitLine()}
    else if(e.key==='Enter'&&!e.shiftKey&&!e.altKey){e.preventDefault();step(1)}
    else if(e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();shiftLine(e.key==='ArrowUp'?-1:1)}
    else if(!e.ctrlKey&&!e.metaKey&&e.key==='ArrowDown'){e.preventDefault();step(1)}
    else if(!e.ctrlKey&&!e.metaKey&&e.key==='ArrowUp'){e.preventDefault();step(-1)}
    else if(e.key==='PageDown'){e.preventDefault();goPage(1)}else if(e.key==='PageUp'){e.preventDefault();goPage(-1)}});
  $('#note').addEventListener('input',e=>{LN[pos].note=e.target.value;touch()});
  $('#ana').addEventListener('input',e=>{const l=LN[pos],w=curWord;if(!w)return;l.w=l.w||{};const v=e.target.value.trim();if(v)l.w[w]=e.target.value;else delete l.w[w];touch()});
  $('#root').addEventListener('input',deb(e=>{rootLock=true;document.querySelectorAll('#cands button').forEach(b=>b.classList.toggle('on',b.dataset.cd===kn($('#root').value)));showDict($('#root').value)},350));
  $('#dchk').addEventListener('change',()=>{ls.set('cl_dicts2_'+lang,[...document.querySelectorAll('#dchk input:checked')].map(x=>x.value));const w=curWord;curWord=null;if(w!=null){const r=rootLock?$('#root').value:null;wordPanel(w).then(()=>{if(r){rootLock=true;$('#root').value=r;showDict(r)}})}});
  $('#bRevert').onclick=()=>{const l=LN[pos];if(l.t===l.o)return;l.t=l.o;go(pos,true);touch()};
  $('#bKb').onclick=()=>{if(typeof kbOpen==='function')kbOpen($('#cur'));$('#cur').focus()};
  $('#bSave').onclick=save;$('#bCal').onclick=calOpen;spInit();$('#bSplit').onclick=()=>{splitLine();$('#cur').focus()};$('#bJoin').onclick=()=>{joinNext();$('#cur').focus()};$('#bPush').onclick=()=>{pushNextPage();$('#cur').focus()};$('#bDel').onclick=()=>{delLine();$('#cur').focus()};
  addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.key.toLowerCase()==='s'&&!$('#work').hidden){e.preventDefault();save()}if(e.key==='Escape'&&CAL)calDone(false)});
  addEventListener('resize',deb(()=>{if(!$('#work').hidden&&LN.length)drawImg(false)},150));
  addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
  const cv=$('#calCv');
  /* перетаскивание — прямоугольник; клик — точка (4 точки = четырёхугольник с косыми краями) */
  cv.addEventListener('mousedown',e=>{const [x,y]=calXY(e);CAL.drag=[x,y];CAL.r0=CAL.r;});
  addEventListener('mousemove',e=>{if(!CAL||!CAL.drag)return;const [x,y]=calXY(e),[x0,y0]=CAL.drag;if(Math.abs(x-x0)*CAL.s<6&&Math.abs(y-y0)*CAL.s<6&&!CAL.dragging)return;CAL.dragging=true;CAL.pts=[];CAL.r={x0,x1:x,top:y0,bot:y};calPaint()});
  addEventListener('mouseup',()=>{if(!CAL||!CAL.drag)return;const [x,y]=CAL.drag,was=CAL.dragging;CAL.drag=null;CAL.dragging=false;
    if(!was){if(CAL.pts.length>=4)CAL.pts=[];CAL.pts.push([x,y]);CAL.r=null;$('#calOk').disabled=CAL.pts.length!==4;calPaint();return}
    const r=CAL.r;$('#calOk').disabled=!(Math.abs(r.x1-r.x0)>10&&Math.abs(r.bot-r.top)>10)});
  /* запятые, точки с запятой, вопросы и пробелы — латинские (системная сирийская/арабская раскладка даёт ، ؛ ؟ и неразрывные пробелы) */
  document.addEventListener('input',e=>{const q=e.target;if(!q||!(q.tagName==='TEXTAREA'||q.tagName==='INPUT')||!q.closest('#work'))return;const v=q.value;if(!/[\u060C\u061B\u061F\u00A0\u2000-\u200A\u202F]/.test(v))return;
    const a=q.selectionStart,b=q.selectionEnd;q.value=v.replace(/\u060C/g,',').replace(/\u061B/g,';').replace(/\u061F/g,'?').replace(/[\u00A0\u2000-\u200A\u202F]/g,' ');try{q.setSelectionRange(a,b)}catch(_){}},true);
  /* клавиатура открылась/закрылась или окно изменилось — окно фото подстраивается */
  if(window.ResizeObserver){let lh=0,tm=null;new ResizeObserver(()=>{const h=$('#lscroll').clientHeight;if(Math.abs(h-lh)<4)return;lh=h;clearTimeout(tm);tm=setTimeout(()=>{if(LN.length&&!$('#work').hidden){kNow=null;drawImg(false)}},120)}).observe($('#lscroll'))}
  $('#bFilt').onclick=()=>{FILT=!FILT;ls.set('cl_filt_'+PID,FILT);if(FILT&&isDone(LN[pos])){const i=nbr(pos,1),j=nbr(pos,-1);go(i<LN.length?i:j>=0?j:pos)}else go(pos,true);cntUpd();$('#cur').focus()};
  $('#calOk').onclick=()=>calDone(true);$('#calNo').onclick=()=>calDone(false);
}

/* ---------- источники фото и разворот (verso предыдущего листа | recto текущего) ---------- */
function srcOf(p){const fn=String(p||'').replace(/^.*\//,'');let m;
  if(m=fn.match(/Img0*(\d+)/))return {k:'hmml',n:'HMML 2012',f:_t('sp_frame')+' '+m[1],fn};
  /* HMML 2012 для рукописи C: файлы IMG_NNNN и с пометкой hmml */
  if(/hmml/i.test(fn)||/(?:^|[^C])IMG_\d/.test(fn)){m=fn.match(/IMG_0*(\d+)/);return {k:'hmml',n:'HMML 2012',f:m?'IMG '+m[1]:'',fn}}
  /* съёмка М. Герверса 2005 г. (файлы MERC и HAbdu — один и тот же набор) */
  if(/MERC|HAbdu/.test(fn)){m=fn.match(/CIMG0*(\d+)/);return {k:'gerv',n:'Gervers 2005',f:m?'CIMG '+m[1]:'',fn}}
  if(/Davies/.test(fn)){m=fn.match(/Page_0*(\d+)/);return {k:'dav',n:'Davies 1968',f:m?_t('sp_page')+' '+m[1]:'',fn}}
  /* чёрно-белые снимки Ж. Леруа (1960), «Abba Garima A/B détail N» */
  if(/Leroy1960/.test(fn)){m=fn.match(/Leroy1960-([AB]\d+)/);return {k:'ler',n:'Leroy 1960',f:m?'phot. '+m[1]:'',fn}}
  return {k:'f:'+fn,n:fn.replace(/\.[a-z0-9]+$/i,''),f:'',fn}}
/* кнопки фото текущей страницы: по одной на каждый набор */
function phBtns(){const l=CL();if(!l)return;const P=pgs(l),pi=Math.min(PH[l.pg]||0,P.length-1),box=$('#phSet');if(!box)return;
  /* все источники снимков проекта всегда на месте: недоступные на этой странице видны блёкло, чтобы кнопки не скакали */
  if(PHALL.pid!==PID||PHALL.ln!==LN){const seen=[],pgSeen=new Set();for(const x of LN){if(!x||pgSeen.has(x.pg))continue;pgSeen.add(x.pg);for(const q of pgs(x)){const s=srcOf(q);if(!s.k.startsWith('f:')&&!seen.includes(s.n))seen.push(s.n)}}PHALL={pid:PID,ln:LN,n:seen}}
  const cur=P.map(p=>srcOf(p).n).map((n,i,a)=>{const k=a.slice(0,i).filter(x=>x===n).length;return k?n+' · '+(k+1):n}),all=PHALL.n.length>1?PHALL.n.concat(cur.filter(n=>!PHALL.n.includes(n))):(P.length<2?[]:cur);
  const sh=n=>{const m=n.match(/^(\S)\S*\s+\d\d(\d\d)(?:\s*·\s*(\d+))?$/);return m?m[1]+m[2]+(m[3]?'·'+m[3]:''):n.slice(0,6)},lb=n=>`<i class="phI">📷 </i><span class="phL">${esc(n)}</span><span class="phS">${esc(sh(n))}</span>`;
  box.innerHTML=all.map(n=>{const i=cur.indexOf(n);return i<0?`<button disabled class="phx" title="${esc(n)}">${lb(n)}</button>`:`<button data-phi="${i}" class="${i===pi?'on':''}" title="${esc(n+' — '+srcOf(P[i]).fn)}">${lb(n)}</button>`}).join('');
  box.querySelectorAll('button[data-phi]').forEach(b=>b.onclick=()=>{PH[l.pg]=+b.dataset.phi;kNow=null;touch();drawImg(false)})}
let PHALL={pid:null,n:[]};
/* фолиации страницы: лист рукописи (наша нумерация) и старая (AG I, …) */
/* лист с буквой (156Ar/156Av — лист вне фолиации, как 399A у Macomber) */
function folOf(pg){const f=FOL[pg]||'',m=f.match(/^\s*(\d+)(?:([a-z])(?=[rv]))?\s*([rv])?/i),o=f.match(/\(=\s*([^)]+)\)/),fm=(pg.match(/A-0*(\d+)([rv])/i)||[]);
  const n=m?+m[1]:(fm[1]?+fm[1]:null),sx=((m&&m[2])||''),sd=((m&&m[3])||fm[2]||'').toLowerCase();return {n,sx,sd,nf:n!=null?n+sx+sd:'',old:o?o[1].trim():'',raw:f}}
let SP=null;
/* сигла рукописи (из @group или из имени снимка) и направление листания: сирийские/арабские/еврейские — справа налево */
function msSig(){const g=(META.group||'').split(/\s+/)[1];if(g)return g;for(const l of LN){const m=String(l.pg||'').replace(/^.*\//,'').match(/^([A-Z][A-Za-z]?)[-_]/);if(m)return m[1]}return ''}
const spRtl=()=>RTL.has(lang);
function spPages(){const r=[];let p=null;for(const l of LN)if(l.pg!==p){r.push(l.pg);p=l.pg}return r}
function spAt(i){const P=spPages(),f=folOf(P[i]||'');
  if(f.sd==='v'){const r=i+1<P.length&&folOf(P[i+1]).sd!=='v'?i+1:null;return {L:i,R:r}}
  if(f.sd==='r'){const l=i>0&&folOf(P[i-1]).sd==='v'?i-1:null;return {L:l,R:i}}
  return i%2?{L:i,R:i+1<P.length?i+1:null}:{L:i>0?i-1:null,R:i}}
function spOpen(){const P=spPages(),i=Math.max(0,P.indexOf(CL().pg));SP={P,cur:spAt(i),z:1,x:0,y:0,src:ls.get('cl_spsrc',''),dim:ls.get('cl_spdim',true)};$('#spDim').classList.toggle('on',SP.dim);$('#spread').hidden=false;spDraw()}
function spClose(){if(SPC)spCropMode(false);$('#spread').hidden=true;SP=null;actF()}
function spNav(d){const {L,R}=SP.cur,P=SP.P;const i=d>0?(R??L)+1:(L??R)-1;if(i<0||i>=P.length)return;SP.cur=spAt(i);SP.z=1;SP.x=SP.y=0;spDraw().then(()=>spFlash(d))}
/* без анимации перелистывания — только ясный знак направления */
function spFlash(d){const c=SP.cur,f=i=>i==null?'':(folOf(SP.P[i]).nf||'?'),t=$('#spFl');
  const r2=spRtl(),pp=esc((r2?[f(c.R),f(c.L)]:[f(c.L),f(c.R)]).filter(Boolean).join(' | ')),vis=r2?-d:d;t.className='spFl '+(vis>0?'fwd':'back');t.innerHTML=vis>0?`<b>${esc(_t(d>0?'sp_fwd':'sp_back'))} ▶</b><span>${pp}</span>`:`<b>◀ ${esc(_t(d>0?'sp_fwd':'sp_back'))}</b><span>${pp}</span>`;
  t.hidden=false;void t.offsetWidth;t.classList.add('show');clearTimeout(spFlash.t);spFlash.t=setTimeout(()=>{t.classList.remove('show');setTimeout(()=>t.hidden=true,250)},900);
  const rt=spRtl(),fw=rt?d<0:d>0;for(const b of [$(fw?'#spNext':'#spPrev'),$(fw?'#spRa':'#spLa')]){b.classList.add('hit');setTimeout(()=>b.classList.remove('hit'),400)}}
function spGoto(q){q=String(q||'').trim().toLowerCase();if(!q)return;const old=/^ag/.test(q),m=q.replace(/^ag\s*(i{1,3}|iv)?\s*,?\s*/,'').match(/^(\d+)\s*([rv]?)/);if(!m)return;
  const k=SP.P.findIndex(pg=>{const f=folOf(pg);if(old){const o=f.old.toLowerCase().match(/(\d+)\s*([rv]?)/);return o&&+o[1]===+m[1]&&(!m[2]||o[2]===m[2])}return f.n===+m[1]&&(!m[2]||f.sd===m[2])});
  if(k<0){$('#spGo').classList.add('bad');setTimeout(()=>$('#spGo').classList.remove('bad'),900);return}SP.cur=spAt(k);SP.z=1;SP.x=SP.y=0;$('#spGo').value='';spDraw()}
function spPick(pg){const A=pg.split(/\s*\|\s*/).filter(Boolean);if(!A.length)return '';const k=A.findIndex(p=>srcOf(p).k===SP.src);return A[k>=0?k:0]}
function spTf(){$('#spStage').style.transform=`translate(${SP.x}px,${SP.y}px) scale(${SP.z})`;$('#spZ').textContent=Math.round(SP.z*100)+'%'}
function spZoom(f,cx,cy){const st=$('#spView').getBoundingClientRect();cx=cx??st.width/2;cy=cy??st.height/2;const z=Math.max(1,Math.min(12,SP.z*f));const k=z/SP.z;SP.x=cx-(cx-SP.x)*k;SP.y=cy-(cy-SP.y)*k;SP.z=z;if(z===1)SP.x=SP.y=0;spTf()}
async function spDraw(){const {L,R}=SP.cur,P=SP.P,rt=spRtl(),tok=SP.tok=(SP.tok||0)+1;const sides=rt?[['L',R],['R',L]]:[['L',L],['R',R]];
  /* наборы фото на развороте */
  const srcs=new Map();for(const [,i] of sides)if(i!=null)for(const p of P[i].split(/\s*\|\s*/).filter(Boolean)){const s=srcOf(p);if(!srcs.has(s.k))srcs.set(s.k,s.n)}
  if(!srcs.has(SP.src))SP.src=srcs.keys().next().value||'';
  /* наборов нет (у каждой страницы просто свой снимок) — выбирать нечего */
  $('#spSrc').innerHTML=[...srcs.keys()].every(k=>k.startsWith('f:'))?'':[...srcs].map(([k,n])=>{const miss=sides.filter(([,i])=>i!=null&&!P[i].split(/\s*\|\s*/).some(p=>srcOf(p).k===k)).length;return `<button data-k="${esc(k)}" class="${k===SP.src?'on':''}" title="${miss?esc(_t('sp_miss')):''}">📷 ${esc(n)}${miss?' *':''}</button>`}).join('');
  $('#spSrc').querySelectorAll('button').forEach(b=>b.onclick=()=>{SP.src=b.dataset.k;ls.set('cl_spsrc',SP.src);spDraw()});
  const fl=i=>i==null?null:folOf(P[i]);const a=fl(L),b=fl(R);
  $('#spTtl').textContent=_t('sp_title')+': '+(rt?[b&&(b.nf||'?'),a&&(a.nf||'?')]:[a&&(a.nf||'?'),b&&(b.nf||'?')]).filter(Boolean).join(' | ');
  $(rt?'#spNext':'#spPrev').disabled=(L??R)<=0;$(rt?'#spPrev':'#spNext').disabled=(R??L)>=P.length-1;
  /* постоянные стрелки по бокам: куда перелистнётся */
  const nf=i=>i==null?'':(folOf(P[i]).nf||'?'),pi=(L??R)-1,ni=(R??L)+1,pv=pi>=0?spAt(pi):null,nx=ni<P.length?spAt(ni):null,pr=o=>esc((rt?[nf(o.R),nf(o.L)]:[nf(o.L),nf(o.R)]).filter(Boolean).join(' | '));
  const back=pv?`<span>${pr(pv)}</span><small>${esc(_t('sp_back'))}</small>`:'',fwd=nx?`<span>${pr(nx)}</span><small>${esc(_t('sp_fwd'))}</small>`:'';
  $('#spLa').innerHTML=(rt?nx:pv)?'<span class="spAr">◀</span>'+(rt?fwd:back):'';$('#spLa').disabled=!(rt?nx:pv);
  $('#spRa').innerHTML=(rt?pv:nx)?'<span class="spAr">▶</span>'+(rt?back:fwd):'';$('#spRa').disabled=!(rt?pv:nx);
  for(const [s,i] of sides){const pane=$('#sp'+s),cap=$('#sp'+s+'c');pane.innerHTML='';
    const side=$('#sp'+s+'f');
    if(i==null){pane.innerHTML=`<div class="spNone">${esc(_t('sp_none'))}</div>`;cap.innerHTML='';side.innerHTML='';continue}
    const f=folOf(P[i]),p=spPick(P[i]),so=srcOf(p),fell=SP.src&&so.k!==SP.src;
    side.innerHTML=`<div class="spBig" title="${esc(_t('sp_leaf'))}">${esc((msSig()?msSig()+' ':'')+(f.nf||'—'))}</div>`+(f.old?`<hr><div class="spBig spOld" title="${esc(_t('sp_old'))}">${esc(f.old)}</div>`:'');
    cap.innerHTML=`<span class="spF${fell?' warn':''}"><span class="mut">${esc(_t('sp_photo'))}</span> <b>${esc(so.n)}</b>${so.f?' · '+esc(so.f):''}</span>`;
    cap.title=so.fn;
    const cr=LAY[p+'|@crop'];if(cr)cap.innerHTML+=` <button class="lnk spCrX" data-ph="${esc(p)}" title="${esc(_t('sp_crx_t'))}">✕ ${esc(_t('sp_crx'))}</button>`;
    try{const im=await img(p);if(!SP||SP.tok!==tok)return;
      const w=document.createElement('div');w.className='spImg';w.dataset.ph=p;w.dataset.w=im.naturalWidth;w.dataset.h=im.naturalHeight;
      const e=new Image();e.src=im.src;e.draggable=false;w.appendChild(e);w.insertAdjacentHTML('beforeend',`<svg viewBox="0 0 ${im.naturalWidth} ${im.naturalHeight}" preserveAspectRatio="none"></svg>`);pane.appendChild(w);spMask(w)}
    catch(er){pane.innerHTML=`<div class="spNone">${esc(er.message)}</div>`}}
  $('#spread').querySelectorAll('.spCrX').forEach(b=>b.onclick=()=>{delete LAY[b.dataset.ph+'|@crop'];layDirty=true;touch();spDraw()});
  spFitImgs();spTf()}
/* вписать фото в половину разворота (явные размеры — чтобы маска легла точно на снимок) */
function spFitImgs(){document.querySelectorAll('#spStage .spImg').forEach(w=>{const pn=w.parentNode,W=pn.clientWidth,H=pn.clientHeight,k=Math.min(W/w.dataset.w,H/w.dataset.h);w.style.width=Math.floor(w.dataset.w*k)+'px';w.style.height=Math.floor(w.dataset.h*k)+'px'})}
/* затемнение всего, что вне рамки страницы (4 точки) */
function spMask(w){const sv=w.querySelector('svg'),W=+w.dataset.w,H=+w.dataset.h,p=w.dataset.ph,cr=LAY[p+'|@crop'];let h='';
  const pts=SPC&&SPC.p===p?SPC.pts:null;
  if(cr&&SP.dim){const q=cr.q.map(([x,y])=>x+','+y).join(' L');h+=`<path d="M0,0 H${W} V${H} H0 Z M${q} Z" fill-rule="evenodd" class="spDim"/>`;
    h+=`<path d="M${q} Z" class="spEdge"/>`}
  if(pts){h+=pts.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="${Math.max(W,H)/120}" class="spPt"/>`).join('');if(pts.length>1)h+=`<path d="M${pts.map(([x,y])=>x+','+y).join(' L')}" class="spEdge"/>`}
  sv.innerHTML=h}
/* режим «рамка страницы»: 4 щелчка по углам листа на любой из двух страниц */
let SPC=null;
function spCropMode(on){SPC=on?{p:null,pts:[]}:null;$('#spCrop').classList.toggle('on',!!on);$('#spView').classList.toggle('crop',!!on);$('#spMsg').textContent=on?_t('sp_crop_msg'):'';$('#spMsg').hidden=!on;document.querySelectorAll('#spStage .spImg').forEach(spMask)}
function spCropClick(e){const w=e.target.closest('.spImg');if(!w)return;const r=w.getBoundingClientRect(),x=Math.round((e.clientX-r.left)/r.width*w.dataset.w),y=Math.round((e.clientY-r.top)/r.height*w.dataset.h);
  if(SPC.p!==w.dataset.ph)SPC={p:w.dataset.ph,pts:[]};SPC.pts.push([x,y]);
  if(SPC.pts.length===4){LAY[SPC.p+'|@crop']={q:qOrder(SPC.pts)};layDirty=true;touch();SP.dim=true;ls.set('cl_spdim',true);$('#spDim').classList.add('on');spCropMode(false);spDraw();return}
  $('#spMsg').textContent=_t('sp_crop_msg')+' — '+SPC.pts.length+'/4';spMask(w)}
function spInit(){const v=$('#spView');let drag=null;
  $('#spClose').onclick=spClose;$('#spPrev').onclick=$('#spLa').onclick=()=>spNav(spRtl()?1:-1);$('#spNext').onclick=$('#spRa').onclick=()=>spNav(spRtl()?-1:1);$('#spIn').onclick=()=>spZoom(1.4);$('#spOut').onclick=()=>spZoom(1/1.4);$('#spFit').onclick=()=>{SP.z=1;SP.x=SP.y=0;spTf()};
  $('#spGo').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();spGoto(e.target.value)}e.stopPropagation()};
  $('#spOpenPg').onclick=()=>{const i=SP.cur.R??SP.cur.L,pg=SP.P[i],k=LN.findIndex(l=>l.pg===pg);spClose();if(k>=0)go(k,true)};
  v.addEventListener('wheel',e=>{if(!SP)return;e.preventDefault();const r=v.getBoundingClientRect();spZoom(e.deltaY<0?1.15:1/1.15,e.clientX-r.left,e.clientY-r.top)},{passive:false});
  v.addEventListener('dblclick',e=>{if(SPC)return;const r=v.getBoundingClientRect();spZoom(SP.z>=3?1/SP.z:2,e.clientX-r.left,e.clientY-r.top)});
  v.addEventListener('click',e=>{if(SPC)spCropClick(e)});
  v.addEventListener('pointerdown',e=>{if(SPC||SP.z<=1)return;drag={x:e.clientX-SP.x,y:e.clientY-SP.y};v.setPointerCapture(e.pointerId);v.classList.add('grab')});
  v.addEventListener('pointermove',e=>{if(!drag)return;SP.x=e.clientX-drag.x;SP.y=e.clientY-drag.y;spTf()});
  const up=()=>{drag=null;v.classList.remove('grab')};v.addEventListener('pointerup',up);v.addEventListener('pointercancel',up);
  /* жест «щипок» на тачпаде/экране (Safari) */
  let g0=1;v.addEventListener('gesturestart',e=>{e.preventDefault();g0=SP.z});v.addEventListener('gesturechange',e=>{e.preventDefault();const r=v.getBoundingClientRect();spZoom(g0*e.scale/SP.z,e.clientX-r.left,e.clientY-r.top)});
  addEventListener('keydown',e=>{if(!SP||$('#spread').hidden||e.target===$('#spGo'))return;const k=e.key;
    if(k==='Escape'){if(SPC)spCropMode(false);else spClose()}else if(k==='PageDown'){spNav(1)}else if(k==='PageUp'){spNav(-1)}else if(k==='ArrowRight'){spNav(spRtl()?-1:1)}else if(k==='ArrowLeft'){spNav(spRtl()?1:-1)}else if(k==='+'||k==='='){spZoom(1.4)}else if(k==='-'){spZoom(1/1.4)}else if(k==='0'){SP.z=1;SP.x=SP.y=0;spTf()}else return;
    e.preventDefault();e.stopPropagation()},true);
  $('#spCrop').onclick=()=>spCropMode(!SPC);$('#spDim').onclick=()=>{SP.dim=!SP.dim;ls.set('cl_spdim',SP.dim);$('#spDim').classList.toggle('on',SP.dim);document.querySelectorAll('#spStage .spImg').forEach(spMask)};
  addEventListener('resize',()=>{if(SP)spFitImgs()});
  $('#bSpread').onclick=spOpen}


/* мобильный: место над экранной клавиатурой и панель разбора по кнопке ⓘ */
function mobInit(){const r=document.documentElement,m=$('#mkb');
  {const st=document.getElementById('layoutStatus');if(st){document.body.appendChild(st);let tm=null;new MutationObserver(()=>{clearTimeout(tm);st.classList.toggle('on',!!st.textContent);if(/готова|ready|prête/i.test(st.textContent))tm=setTimeout(()=>st.classList.remove('on'),2500)}).observe(st,{childList:true,characterData:true,subtree:true})}}
  {const L=$('#lscroll');if(L)L.addEventListener('scroll',()=>{if(document.body.classList.contains('blkM')&&matchMedia('(max-width:760px)').matches&&L.scrollTop)L.scrollTop=0})}
  /* Safari на iPhone: плавающая панель браузера закрывает низ экрана */
  if(/iPhone|iPod/.test(navigator.userAgent)&&!navigator.standalone&&!matchMedia('(display-mode: standalone)').matches)document.body.classList.add('iosbar');
  const upd=()=>{const on=m&&!m.hidden&&m.offsetHeight>0;document.body.classList.toggle('mkbOn',!!on);r.style.setProperty('--mkbh',(on?m.offsetHeight:0)+'px')};
  if(m){new MutationObserver(upd).observe(m,{attributes:true,attributeFilter:['hidden','style','class']});if(window.ResizeObserver)new ResizeObserver(upd).observe(m)}upd();
  $('#bAna').onclick=()=>document.body.classList.toggle('anaOn');$('#bAnaX').onclick=()=>document.body.classList.remove('anaOn')}
/* ---------- главы и стихи Евангелий: переход по ссылке и между рукописями группы (@group, @vv) ---------- */
const VB=['Mt','Mc','Lc','Jn'],VBN={mt:0,matt:0,matth:0,'мф':0,'мт':0,mc:1,mk:1,mr:1,marc:1,'мк':1,lc:2,lk:2,luc:2,'лк':2,jn:3,joh:3,jo:3,'ин':3};
const VBL={ru:['Мф','Мк','Лк','Ин'],en:['Mt','Mk','Lk','Jn'],de:['Mt','Mk','Lk','Joh'],fr:['Mt','Mc','Lc','Jn'],it:['Mt','Mc','Lc','Gv']};
const vNum=(b,c,v)=>b*1e6+c*1000+v;
function vParse(q,defB){q=String(q||'').trim().toLowerCase().replace(/\./g,' ');const m=q.match(/^([a-zа-яё]+)?\s*(\d+)(?:\s*[:,\s]\s*(\d+))?$/i);if(!m)return null;
  let b=m[1]?VBN[m[1]]:defB;if(b==null)return null;return {b,c:+m[2],v:m[3]?+m[3]:1}}
function vvRange(s){const m=String(s||'').match(/^(Mt|Mc|Lc|Jn) (\d+):(\d+)-(?:(Mt|Mc|Lc|Jn) )?(?:(\d+):)?(\d+)$/);if(!m)return null;
  const b0=VB.indexOf(m[1]),b1=m[4]?VB.indexOf(m[4]):b0,c1=m[5]?+m[5]:+m[2];return {s:vNum(b0,+m[2],+m[3]),e:vNum(b1,c1,+m[6]),b0,c0:+m[2],v0:+m[3],b1,c1,v1:+m[6]}}
/* члены группы рукописей: «@group имя X» (A,B,C) или «@group имя X F,D,E» */
const grpMs=()=>{const g=(META.group||'').split(/\s+/);return g[2]?g[2].split(',').filter(Boolean):['A','B','C']};
const vLbl=(b,c,v)=>(VBL[UIL]||VBL.en)[b]+' '+c+':'+v;
function vvHere(){const l=CL();const r=l&&vvRange(VV[l.pg]);return r}
function vvShow(){const e=$('#vvLbl');if(!e)return;const r=vvHere();e.textContent=r?(vLbl(r.b0,r.c0,r.v0)+'–'+(r.b1!==r.b0?vLbl(r.b1,r.c1,r.v1):r.c1!==r.c0?r.c1+':'+r.v1:r.v1)):'';
  /* в поле перехода — текущее место (на телефоне метка стихов скрыта) */{const gi=$('#vvGo');if(gi)gi.placeholder=e.textContent||_t('vv_ph')}
  const g=(META.group||'').split(/\s+/);{const hv=!!Object.keys(VV).length;$('#vvNav').hidden=!hv&&g.length<2;for(const id of ['#vvGo','#bBix','#vvLbl'])$(id)&&($(id).style.display=hv?'':'none');document.querySelectorAll('#vvNav>.mut').forEach(e=>e.style.display=hv?'':'none')}const sb=$('#vvSib');
  if(g.length>=2){const cur=g[1];sb.innerHTML=grpMs().map(x=>`<button data-sib="${x}" class="${x===cur?'on':''}" title="${esc(_t('vv_sib_t',{m:x}))}">${x}</button>`).join('')}else sb.innerHTML=''}
function goVerse(q){const cur=vvHere(),t=vParse(q,cur?cur.b0:0);if(!t){$('#vvGo').classList.add('bad');setTimeout(()=>$('#vvGo').classList.remove('bad'),900);return false}
  const T=vNum(t.b,t.c,t.v),S=pageStarts();let best=-1,bs=-1;
  for(const i of S){const r=vvRange(VV[LN[i].pg]);if(!r)continue;if(r.s<=T&&T<=r.e){best=i;break}if(r.s<=T&&r.s>bs){bs=r.s;best=i}}
  if(best<0){$('#vvGo').classList.add('bad');setTimeout(()=>$('#vvGo').classList.remove('bad'),900);return false}
  go(best,true);$('#vvGo').value='';vvShow();return true}
function vvInit(){$('#vvGo').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();goVerse(e.target.value)}e.stopPropagation()};
  $('#vvSib').onclick=e=>{const b=e.target.closest('[data-sib]');if(!b||b.classList.contains('on'))return;const g=(META.group||'').split(/\s+/)[0],r=vvHere();
    if(dirty&&!confirm(_t('c_leave')))return;try{sessionStorage.setItem('cl_vgo',r?vLbl(r.b0,r.c0,r.v0).replace(/^\S+/,VB[r.b0]):'')}catch(_){}openProject(g+'-'+b.dataset.sib)}}
function vvAfterOpen(){vvShow();let q='';try{q=sessionStorage.getItem('cl_vgo')||'';sessionStorage.removeItem('cl_vgo')}catch(_){}if(q)goVerse(q)}

/* ---------- пометы на полях: отдельный слой (results/<проект>/marginalia.json; затравка — projects/<проект>/marginalia.json) ---------- */
let MG=[],mgDirty=false,MGV=null;
const MGT=['amm','can','tit','lit','end','corr','late','other'],MGH=['orig','later','occ','unvoc','restored'];
async function mgLoad(id,B){MG=[];mgDirty=false;let seed=[],own=null;
  try{seed=JSON.parse(await SRC.text(B+'marginalia.json')||'[]')}catch(e){}
  try{own=JSON.parse(await SRC.text((SRC.kind==='gh'?`results/${id}/`:'')+'marginalia.json')||'null')}catch(e){}
  const m=new Map();for(const x of seed)m.set(x.id,x);if(Array.isArray(own))for(const x of own)m.set(x.id,x);MG=[...m.values()];mgCnt()}
function mgPageOf(x){if(x.pg)return x.pg;const f=String(x.fol||'').toLowerCase();for(const i of pageStarts()){const g=(FOL[LN[i].pg]||'').toLowerCase().match(/^(\d+[rv]?)/);if(g&&g[1]===f)return x.pg=LN[i].pg}return null}
function mgOnPage(pg){return MG.filter(x=>mgPageOf(x)===pg)}
function mgCnt(){const b=$('#bMarg');if(!b)return;const l=CL();const n=l?mgOnPage(l.pg).length:0;b.innerHTML='✎ '+esc(_t('mg_btn'))+'<span class="mgn">'+(n?' ('+n+')':'')+'</span>';b.hidden=!LN.length}
function mgOpen(){const l=CL();if(!l)return;MGV={pg:l.pg,sel:null,drag:null,z:1};$('#marg').hidden=false;mgDraw()}
function mgClose(){$('#marg').hidden=true;MGV=null;mgCnt();actF()}
function mgPages(){return pageStarts().map(i=>LN[i].pg)}
function mgNav(d,unchk){const P=mgPages();let i=P.indexOf(MGV.pg);for(;;){i+=d;if(i<0||i>=P.length)return;if(!unchk||mgOnPage(P[i]).some(x=>!x.st))break}MGV.pg=P[i];MGV.sel=null;mgDraw()}
async function mgDraw(){const pg=MGV.pg,P=pgs({pg}),fol=FOL[pg]||pg.replace(/^.*\//,''),L=mgOnPage(pg);
  $('#mgTtl').textContent=_t('mg_title')+': '+fol;const tot=MG.length,ok=MG.filter(x=>x.st==='ok').length;$('#mgCnt').textContent=_t('mg_cnt',{a:ok,b:tot});
  const T=t=>_t('mg_t_'+t),H=h=>_t('mg_h_'+h);
  $('#mgList').innerHTML=L.length?L.map(x=>`<div class="mgIt${MGV.sel===x.id?' sel':''}${x.st==='ok'?' ok':x.st==='q'?' q':''}" data-id="${esc(x.id)}">
    <div class="mgRow"><b class="mgId">${esc(x.id)}</b><select data-f="type">${MGT.map(t=>`<option value="${t}"${x.type===t?' selected':''}>${esc(T(t))}</option>`).join('')}</select>
    <select data-f="hand">${MGH.map(h=>`<option value="${h}"${x.hand===h?' selected':''}>${esc(H(h))}</option>`).join('')}</select>
    <span class="grow"></span><button data-a="ok" class="${x.st==='ok'?'on':''}" title="${esc(_t('st_ok_t'))}">✓</button><button data-a="q" class="${x.st==='q'?'on':''}" title="${esc(_t('st_q_t'))}">?</button></div>
    <input data-f="t" lang="${esc(lang)}" value="${esc(x.t||'')}" placeholder="${esc(_t('mg_t_ph'))}" spellcheck="false">
    ${x.en||x.per?`<div class="mgSrc mut">${esc([x.per,x.en].filter(Boolean).join(' — '))}${x.ref?' · '+esc(x.ref):''}</div>`:''}
    <div class="mgRow"><input data-f="note" value="${esc(x.note||'')}" placeholder="${esc(_t('note_ph'))}" spellcheck="false"><button data-a="box" title="${esc(_t('mg_box_t'))}">${x.box?'▭':'＋▭'}</button><button data-a="del" title="${esc(_t('mg_del_t'))}">🗑</button></div></div>`).join(''):`<p class="mut">${esc(_t('mg_none'))}</p>`;
  const cv=$('#mgCv'),wrap=$('#mgView');let I0;try{I0=await img(P[0])}catch(e){return}
  const W=wrap.clientWidth,Hh=wrap.clientHeight,s=Math.min(W/I0.width,Hh/I0.height)*MGV.z;cv.width=I0.width*s;cv.height=I0.height*s;MGV.s=s;MGV.I0=I0;mgPaint()}
function mgPaint(){const {I0,s}=MGV,g=$('#mgCv').getContext('2d');g.setTransform(s,0,0,s,0,0);g.drawImage(I0,0,0);
  for(const x of mgOnPage(MGV.pg)){if(!x.box)continue;const [a,b,c,d]=x.box,sel=MGV.sel===x.id;g.lineWidth=(sel?4:2)/s;g.strokeStyle=x.st==='ok'?'#2a8a3a':x.st==='q'?'#d08a00':'#c0392b';g.strokeRect(a,b,c-a,d-b);
    g.fillStyle=g.strokeStyle;g.font=`${Math.round(14/s)}px sans-serif`;g.fillText(x.id,a,b-4/s)}
  if(MGV.drag&&MGV.drag.r){const r=MGV.drag.r;g.lineWidth=2/s;g.strokeStyle='#2f5d8a';g.setLineDash([6/s,4/s]);g.strokeRect(r[0],r[1],r[2]-r[0],r[3]-r[1]);g.setLineDash([])}}
function mgXY(e){const r=$('#mgCv').getBoundingClientRect();return [(e.clientX-r.left)/MGV.s,(e.clientY-r.top)/MGV.s]}
function mgNew(){const l=CL(),id='m'+Date.now().toString(36);const x={id,pg:MGV.pg,fol:(FOL[MGV.pg]||'').split(' ')[0],type:'other',hand:'orig',t:'',st:'',note:'',box:null};MG.push(x);mgDirty=true;touch();MGV.sel=id;MGV.wantBox=id;mgDraw();$('#mgMsg').textContent=_t('mg_draw');$('#mgMsg').hidden=false}
function mgInit(){$('#bMarg').onclick=mgOpen;$('#mgClose').onclick=mgClose;$('#mgPrev').onclick=()=>mgNav(-1,$('#mgUn').checked);$('#mgNext').onclick=()=>mgNav(1,$('#mgUn').checked);$('#mgAdd').onclick=mgNew;
  $('#mgIn').onclick=()=>{MGV.z=Math.min(4,MGV.z*1.3);mgDraw()};$('#mgOut').onclick=()=>{MGV.z=Math.max(.5,MGV.z/1.3);mgDraw()};
  $('#mgGo').onclick=()=>{const k=LN.findIndex(l=>l.pg===MGV.pg);mgClose();if(k>=0)go(k,true)};
  const list=$('#mgList');
  list.addEventListener('click',e=>{const it=e.target.closest('.mgIt');if(!it)return;const x=MG.find(y=>y.id===it.dataset.id);if(!x)return;const a=e.target.closest('[data-a]');
    if(!a){if(MGV.sel!==x.id){MGV.sel=x.id;list.querySelectorAll('.mgIt').forEach(n=>n.classList.toggle('sel',n.dataset.id===x.id));mgPaint()}return}
    const A=a.dataset.a;if(A==='ok'||A==='q'){x.st=x.st===A?'':A}else if(A==='box'){MGV.sel=x.id;MGV.wantBox=x.id;$('#mgMsg').textContent=_t('mg_draw');$('#mgMsg').hidden=false;mgPaint();return}
    else if(A==='del'){if(!confirm(_t('mg_del_c',{id:x.id})))return;MG=MG.filter(y=>y!==x)}mgDirty=true;touch();mgDraw()});
  list.addEventListener('change',e=>{const f=e.target.dataset.f;if(!f)return;const x=MG.find(y=>y.id===e.target.closest('.mgIt').dataset.id);x[f]=e.target.value;mgDirty=true;touch();if(f!=='t'&&f!=='note')mgDraw()});
  list.addEventListener('input',e=>{const f=e.target.dataset.f;if(f!=='t'&&f!=='note')return;const x=MG.find(y=>y.id===e.target.closest('.mgIt').dataset.id);x[f]=e.target.value;mgDirty=true;touch()});
  list.addEventListener('focusin',e=>{if(e.target.dataset.f==='t'&&typeof kbOpen==='function')kbOpen(e.target)});
  const cv=$('#mgCv');
  cv.addEventListener('mousedown',e=>{const p=mgXY(e);MGV.drag={p,r:null}});
  addEventListener('mousemove',e=>{if(!MGV||!MGV.drag)return;const p=mgXY(e),q=MGV.drag.p;if(Math.abs(p[0]-q[0])*MGV.s<5&&Math.abs(p[1]-q[1])*MGV.s<5)return;MGV.drag.r=[Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.max(p[0],q[0]),Math.max(p[1],q[1])];mgPaint()});
  addEventListener('mouseup',e=>{if(!MGV||!MGV.drag)return;const d=MGV.drag;MGV.drag=null;
    if(d.r){let id=MGV.wantBox||MGV.sel;if(!id){mgNew();id=MGV.sel}const x=MG.find(y=>y.id===id);if(x){x.box=d.r.map(Math.round);x.pg=MGV.pg;mgDirty=true;touch()}MGV.wantBox=null;$('#mgMsg').hidden=true;mgDraw();return}
    const [px,py]=d.p,hit=mgOnPage(MGV.pg).find(x=>x.box&&px>=x.box[0]&&px<=x.box[2]&&py>=x.box[1]&&py<=x.box[3]);if(hit){MGV.sel=hit.id;mgDraw();const n=$('#mgList').querySelector(`[data-id="${CSS.escape(hit.id)}"]`);if(n)n.scrollIntoView({block:'nearest'})}else mgPaint()});
  addEventListener('keydown',e=>{if(!MGV||$('#marg').hidden)return;if(e.key==='Escape'){if(MGV.wantBox){MGV.wantBox=null;$('#mgMsg').hidden=true}else mgClose();e.preventDefault();e.stopPropagation()}
    else if(!/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)&&(e.key==='PageDown'||e.key==='PageUp')){mgNav(e.key==='PageDown'?1:-1,$('#mgUn').checked);e.preventDefault()}},true);
  addEventListener('resize',()=>{if(MGV)mgDraw()})}

/* ---------- библейский указатель: Евангелие → глава → лист в A, B, C (по @vv всех рукописей группы) ---------- */
const VCH=[28,16,24,21],BIXC={};
function vvPages(txt){const P=[];let f='';for(const l of String(txt||'').split('\n')){if(l.startsWith('@folio '))f=l.slice(7).trim();else if(l.startsWith('@vv ')){const r=vvRange(l.slice(4).trim());if(r)P.push({f,r})}}return P}
async function bixData(){const g=(META.group||'').split(/\s+/),grp=g[0],cur=g[1]||'';const ms=g.length>=2?grpMs():[cur||'·'];const D={};
  for(const m of ms){if(m===cur||ms.length===1){const P=[];const S=pageStarts();for(const i of S){const r=vvRange(VV[LN[i].pg]);if(r)P.push({f:(FOL[LN[i].pg]||'').replace(/\s*\(.*$/,''),r,i})}D[m]=P;continue}
    if(!BIXC[grp+m])BIXC[grp+m]=SRC.text(`projects/${grp}-${m}/text.txt`).then(t=>vvPages(t).map(x=>({f:x.f.replace(/\s*\(.*$/,''),r:x.r}))).catch(()=>[]);D[m]=await BIXC[grp+m]}
  return {ms,D,cur,grp}}
function bixFind(P,b,c){const a=vNum(b,c,1),z=vNum(b,c+1,0);let k=P.find(x=>x.r.s<=a&&a<=x.r.e);if(k)return {x:k,full:1};k=P.find(x=>x.r.s>a&&x.r.s<=z);return k?{x:k,full:0}:null}
async function bixOpen(){const el=$('#bix');el.hidden=false;$('#bixBody').innerHTML='<p class="mut">…</p>';const {ms,D,cur}=await bixData();
  const BN=VBL[UIL]||VBL.en;let h='<table class="bixT"><thead><tr><th></th>'+ms.map(m=>`<th class="${m===cur?'on':''}">${m}</th>`).join('')+'</tr></thead>';
  VCH.forEach((n,b)=>{if(!ms.some(m=>(D[m]||[]).some(x=>x.r.b0===b||x.r.b1===b)))return;h+=`<tbody><tr class="bk"><th colspan="${ms.length+1}">${esc(BN[b])}</th></tr>`;
    for(let c=1;c<=n;c++){h+=`<tr><th>${c}</th>`+ms.map(m=>{const f=bixFind(D[m]||[],b,c);return f?`<td><a data-bm="${m}" data-bq="${VB[b]} ${c}:1" class="${f.full?'':'part'}" title="${esc(f.full?'':_t('bix_part'))}">${esc(f.x.f||'?')}</a></td>`:'<td class="mut">—</td>'}).join('')+'</tr>'}
    h+='</tbody>'});
  $('#bixBody').innerHTML=h+'</table><p class="mut sm">'+esc(_t('bix_note'))+'</p>'}
function bixGo(m,q){const g=(META.group||'').split(/\s+/);$('#bix').hidden=true;if(!g[1]||m===g[1]){if(CK)ckVerse(q);else goVerse(q);return}
  if(dirty&&!confirm(_t('c_leave')))return;try{sessionStorage.setItem('cl_vgo',q)}catch(_){}openProject(g[0]+'-'+m)}
function bixInit(){$('#bBix').onclick=bixOpen;$('#bixX').onclick=()=>$('#bix').hidden=true;$('#bixBody').onclick=e=>{const a=e.target.closest('[data-bm]');if(a)bixGo(a.dataset.bm,a.dataset.bq)};
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('#bix').hidden){$('#bix').hidden=true;e.stopPropagation()}},true)}
/* ---------- телефон: режим «проверка» — строка снимка крупно, строка текста, ✓ ? ✎, свайпы, словарь по слову ---------- */
let CK=null;
const ckDone=l=>l.st==='ok'||l.st==='q';
function ckOpen(){if(!LN.length)return;try{document.activeElement&&document.activeElement.blur()}catch(e){}if(MODE==='blk'&&BPEND)commitBlock(true);else commitLine(true);PEND=false;
  CK={z:1,px:0,full:false,only:ls.get('cl_ck_only',false),s:1};ls.set('cl_ck',1);$('#ck').hidden=false;document.body.classList.add('ckOn');$('#ckOnly').checked=CK.only;ckShow()}
function ckClose(){ckEdEnd(false);$('#ck').hidden=true;document.body.classList.remove('ckOn','anaOn');CK=null;ls.set('cl_ck',0);go(pos,true)}
function ckToast(t){const e=$('#ckMsg');e.textContent=t;e.hidden=false;clearTimeout(ckToast.h);ckToast.h=setTimeout(()=>e.hidden=true,1600)}
function ckNav(d){ckEdEnd(true);let i=pos+d;if(CK.only)while(i>=0&&i<LN.length&&ckDone(LN[i]))i+=d;if(i<0||i>=LN.length){ckToast(_t(CK.only?'ck_none':'ck_end'));return}pos=i;CK.z=1;CK.px=0;autosave();ckShow(d)}
function ckVerse(q){const cur=vvHere(),t=vParse(q,cur?cur.b0:0);if(!t){ckToast('?');return}const T=vNum(t.b,t.c,t.v),S=pageStarts();let best=-1,bs=-1;
  for(const i of S){const r=vvRange(VV[LN[i].pg]);if(!r)continue;if(r.s<=T&&T<=r.e){best=i;break}if(r.s<=T&&r.s>bs){bs=r.s;best=i}}if(best<0){ckToast('—');return}pos=best;CK.z=1;CK.px=0;ckShow()}
function ckShow(d){const l=LN[pos];if(!l)return;const r=vvRange(VV[l.pg]);
  $('#ckWhere').textContent=where(l);$('#ckVv').textContent=r?vLbl(r.b0,r.c0,r.v0)+'–'+(r.b1!==r.b0?vLbl(r.b1,r.c1,r.v1):r.c1!==r.c0?r.c1+':'+r.v1:r.v1):'';
  const n=LN.length,a=LN.filter(ckDone).length;$('#ckProg').textContent=_t('ck_prog',{a,n});$('#ckBar').style.width=(100*a/n).toFixed(1)+'%';
  const g=(META.group||'').split(/\s+/);$('#ckSib').innerHTML=g.length>=2?grpMs().map(x=>`<button data-ck-sib="${x}" class="${x===g[1]?'on':''}">${x}</button>`).join(''):'';
  const t=$('#ckTxt');t.dir=dirOf(l.t);t.lang=lang;t.innerHTML=l.t.split(/(\s+)/).map(w=>WCH.test(w)?`<span class="w" data-w="${esc(w.replace(/[፠-፨.,;:·܀-܍]+$/,''))}">${esc(w)}</span>`:esc(w)).join('')||'&nbsp;';
  $('#ckOrig').innerHTML=l.t!==l.o?esc(_t('orig'))+' <del>'+esc(l.o)+'</del>':'';
  document.querySelectorAll('#ck [data-ck-st]').forEach(b=>b.classList.toggle('on',b.dataset.ckSt===l.st));
  const nt=$('#ckNote');nt.hidden=!(l.st==='q'||l.note);nt.value=l.note||'';
  const P=pgs(l);$('#ckPh').hidden=P.length<2;$('#ckPh').textContent='📷 '+(Math.min(PH[l.pg]||0,P.length-1)+1)+'/'+P.length;
  $('#ckFull').classList.toggle('on',!!CK.full);
  if(d){const s=$('#ckView');s.classList.remove('ckL','ckR');void s.offsetWidth;s.classList.add(d>0?'ckL':'ckR')}
  ckDraw()}
async function ckDraw(){const l=LN[pos],cv=$('#ckCv'),W=$('#ckImg').clientWidth||320,dpr=devicePixelRatio||1,msg=$('#ckImgMsg');let I0;
  try{msg.hidden=true;I0=await img(ph(l))}catch(e){msg.hidden=false;msg.textContent=e.message;cv.style.height='0';return}if(!CK||LN[pos]!==l)return;
  const a=getLay(l),ang=angOf();let x0,x1,y0,y1,yc=null,lh=0;
  if(a&&a.ys&&a.ys.length){const j=Math.min(l.j,a.ys.length-1),[L,R]=lineLR(a,j);lh=lhOf(a);yc=(L[1]+R[1])/2;
    if(!CK.full){x0=Math.min(L[0],R[0])-lh*.5;x1=Math.max(L[0],R[0])+lh*.5;y0=yc-lh*1.6;y1=yc+lh*1.6}}
  if(x0==null){[x0,y0,x1,y1]=pageBox(l,I0);const mx=(x1-x0)*.03;x0-=mx;x1+=mx}
  if(!a||!a.ys){msg.hidden=false;msg.textContent=_t('ck_nolay')}
  const cw=(x1-x0)/CK.z,cx=Math.max(x0+cw/2,Math.min(x1-cw/2,(x0+x1)/2+CK.px));CK.px=cx-(x0+x1)/2;x0=cx-cw/2;x1=cx+cw/2;
  let s=W/(x1-x0);let H=(y1-y0)*s;const maxH=Math.max(140,innerHeight*(CK.full?.55:.4));
  if(H>maxH){if(CK.full&&CK.z<=1.02){s=maxH/(y1-y0);const w2=W/s,m=(x0+x1)/2;x0=m-w2/2;x1=m+w2/2}else{const hh=maxH/s,m=yc??(y0+y1)/2;let a0=m-hh/2;if(CK.full)a0=Math.max(y0,Math.min(y1-hh,a0));y0=a0;y1=a0+hh}H=maxH}CK.s=s;
  cv.style.width=W+'px';cv.style.height=H+'px';cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);
  const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.fillStyle='#222';g.fillRect(0,0,W,H);g.imageSmoothingQuality='high';
  g.setTransform(dpr*s,0,0,dpr*s,-x0*dpr*s,-y0*dpr*s);drawRot(g,I0,ang);g.setTransform(dpr,0,0,dpr,0,0);
  if(yc!=null){const b0=(yc-lh*.62-y0)*s,b1=(yc+lh*.62-y0)*s;g.fillStyle='rgba(20,20,20,.42)';g.fillRect(0,0,W,Math.max(0,b0));g.fillRect(0,b1,W,H-b1);g.strokeStyle='#5b9bd5';g.lineWidth=2;g.beginPath();g.moveTo(0,b0);g.lineTo(W,b0);g.moveTo(0,b1);g.lineTo(W,b1);g.stroke()}}
function ckSt(s){const l=LN[pos];l.st=l.st===s?'':s;if(!l.st)l.an=0;touch();if(l.st==='ok'){ckShow();setTimeout(()=>{if(CK)ckNav(1)},220)}else{ckShow();if(l.st==='q')$('#ckNote').focus()}}
function ckEd(){const l=LN[pos],e=$('#ckEdT');e.value=l.t;e.lang=lang;e.dir=dirOf(l.t);$('#ckEd').hidden=false;$('#ckTxt').hidden=true;document.body.classList.add('ckEdOn');e.focus();if(typeof kbOpen==='function')kbOpen(e)}
function ckEdEnd(save){const b=$('#ckEd');if(!b||b.hidden)return;if(save){const l=LN[pos],v=$('#ckEdT').value.replace(/\s*\n\s*/g,' ').trim();if(v!==l.t){l.t=v;touch()}}b.hidden=true;$('#ckTxt').hidden=false;document.body.classList.remove('ckEdOn');if(typeof kbClose==='function'&&$('#kbp')&&!$('#kbp').hidden)kbClose();if(CK)ckShow()}
function ckInit(){const v=$('#ckImg'),t=$('#ckTxt');
  $('#bCk').onclick=ckOpen;$('#ckX').onclick=ckClose;$('#ckPrev').onclick=()=>ckNav(-1);$('#ckNext').onclick=()=>ckNav(1);
  document.querySelectorAll('#ck [data-ck-st]').forEach(b=>b.onclick=()=>ckSt(b.dataset.ckSt));$('#ckEdB').onclick=ckEd;$('#ckEdOk').onclick=()=>ckEdEnd(true);$('#ckEdNo').onclick=()=>ckEdEnd(false);
  $('#ckNote').oninput=deb(()=>{const l=LN[pos];if(l){l.note=$('#ckNote').value;touch()}},400);
  $('#ckOnly').onchange=e=>{CK.only=e.target.checked;ls.set('cl_ck_only',CK.only);if(CK.only&&ckDone(LN[pos]))ckNav(1)};
  $('#ckFull').onclick=()=>{CK.full=!CK.full;CK.z=1;CK.px=0;ckShow()};$('#ckPh').onclick=()=>{const l=LN[pos],P=pgs(l);PH[l.pg]=((PH[l.pg]||0)+1)%P.length;touch();ckShow()};
  $('#ckBix').onclick=bixOpen;$('#ckSave').onclick=()=>save();
  $('#ckGo').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();ckVerse(e.target.value);e.target.value='';e.target.blur()}};
  $('#ckSib').onclick=e=>{const b=e.target.closest('[data-ck-sib]');if(!b||b.classList.contains('on'))return;const g=(META.group||'').split(/\s+/)[0],r=vvRange(VV[LN[pos].pg]);
    try{sessionStorage.setItem('cl_vgo',r?VB[r.b0]+' '+r.c0+':'+r.v0:'')}catch(_){}ls.set('cl_ck',1);openProject(g+'-'+b.dataset.ckSib)};
  t.onclick=e=>{const w=e.target.closest('.w');if(!w)return;t.querySelectorAll('.w.on').forEach(x=>x.classList.remove('on'));w.classList.add('on');curWord=w.dataset.w;wordPanel(w.dataset.w);document.body.classList.add('anaOn')};
  /* жесты: щипок — масштаб, протяжка (при увеличении) — сдвиг, свайп — соседняя строка, двойное касание — ×2.5 */
  let T0=null,last=0;const dist=e=>Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
  const sw=el=>{el.addEventListener('touchstart',e=>{if(e.touches.length===2&&el===v){T0={p:1,d:dist(e),z:CK.z}}else if(e.touches.length===1){T0={x:e.touches[0].clientX,y:e.touches[0].clientY,px:CK.px,mx:0}}},{passive:true});
    el.addEventListener('touchmove',e=>{if(!T0||!CK)return;if(T0.p&&e.touches.length===2){CK.z=Math.max(1,Math.min(5,T0.z*dist(e)/T0.d));ckDraw();e.preventDefault();return}
      if(e.touches.length!==1||T0.p)return;const dx=e.touches[0].clientX-T0.x;T0.mx=Math.max(T0.mx,Math.abs(dx));if(el===v&&CK.z>1.02){CK.px=T0.px-dx/CK.s;ckDraw();e.preventDefault()}},{passive:false});
    el.addEventListener('touchend',e=>{if(!T0||!CK)return;const o=T0;T0=null;if(o.p||e.touches.length)return;const ch=e.changedTouches[0],dx=ch.clientX-o.x,dy=ch.clientY-o.y;
      if(!(el===v&&CK.z>1.02)&&Math.abs(dx)>60&&Math.abs(dx)>1.5*Math.abs(dy)){ckNav(dx<0?1:-1);return}
      if(el===v&&o.mx<8&&Math.abs(dy)<8){const n=Date.now();if(n-last<320){CK.z=CK.z>1.05?1:2.5;CK.px=0;ckDraw();last=0}else last=n}})};
  sw(v);sw(t);
  document.addEventListener('keydown',e=>{if(!CK||$('#ck').hidden||/INPUT|TEXTAREA/.test((e.target||{}).tagName||''))return;if(e.key==='ArrowRight'||e.key==='ArrowDown'){ckNav(1);e.preventDefault()}else if(e.key==='ArrowLeft'||e.key==='ArrowUp'){ckNav(-1);e.preventDefault()}});
  addEventListener('resize',deb(()=>{if(CK)ckDraw()},150))}
function ckAfterOpen(){if(ls.get('cl_ck',0)&&matchMedia('(max-width:760px)').matches)ckOpen()}
/* переход к соседней колонке (на телефоне нет стрелок ↑/↓) */
function goCol(d){if(!LN.length)return;if(MODE==='blk'&&BPEND)commitBlock(true);const [a,b]=pageRange(pos);let i=d>0?b+1:a-1;if(i<0||i>=LN.length)return;if(d<0)i=pageRange(i)[0];go(i,true);if(!matchMedia('(pointer: coarse)').matches)actF()}
return function start(){applyI18n();setI();bind();try{mobInit()}catch(e){}try{vvInit()}catch(e){}try{mgInit()}catch(e){console.error(e)}try{$('#bColPrev').onclick=()=>goCol(-1);$('#bColNext').onclick=()=>goCol(1)}catch(e){}try{bixInit();ckInit()}catch(e){console.error(e)}show('#login');const m=location.hash.match(/reset=([A-Za-z0-9]+)/);if(m){RESET=m[1];tab('new');return}const t=ls.get('cl_sess');if(t)session(t)};

})();
