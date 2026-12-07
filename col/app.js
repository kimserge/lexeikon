/* ColLexEikôn — сверка чтений рукописи по фотографиям.
   Глобальные $, esc, ls, I, lname нужны клавиатуре LexEikôn (ekb.js); всё остальное — внутри замыкания. */
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ls={get:(k,d)=>{try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},
  set:(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},del:k=>{try{localStorage.removeItem(k)}catch(e){}}};
const I={kbd:'Клавиатура',kbClose:'скрыть',space:'пробел',bksp:'⌫'};
const LNAME={tr:'транслитерация',syr:'сирийский',gez:'геэз',ka:'грузинский',grc:'греческий',la:'латынь',hy:'армянский',ar:'арабский',he:'иврит',cop:'коптский',cu:'церковнославянский'};
const lname=l=>LNAME[l]||l;

const appStart=(()=>{
const VER='1.7';
const LEX='https://kimserge.github.io/lexeikon/data/';
const API='https://lexeikon-projects.revsergeykim.workers.dev';
const RTL=new Set(['syr','ar','he']);

/* ---------- словари LexEikôn по языкам: [файл, сокращение, название, включён по умолчанию] ---------- */
const DREG={
 syr:[['syr','LS','Lexidion Syriacum',1],['psm','PSm','Payne Smith, Compendious Syriac Dictionary',1],['brk','Brk','Brockelmann, Lexicon Syriacum',1],['gis','Gis','Gismondi, Glossarium',1],['cos','Cos','Costaz',0],['jas','Jas','Jastrow (17 МБ)',0]],
 gez:[['dil','Dil','Dillmann, Lexicon Linguae Aethiopicae',1],['gez','Chr','Dillmann, Chrestomathia: glossarium',1],['rai','Rai','Raineri, Dizionario geʿez–italiano',1]],
 ka:[['ka','Ser','Серебряков, Древнегрузинско-русский словарь',1],['agwb','AGWB','Gippert, AGWB',1],['kac','Chub','Чубинашвили 1887',0],['tch','Tch','Чубинов 1840 (16 МБ)',0]],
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
function reloadApp(){if(PEND&&!confirm('Строка изменена и не сохранена. Обновить программу всё равно? (черновик строки пропадёт)'))return;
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
    async blob(p){const f=M[p];if(!f)throw new Error('нет файла '+p);return f},
    async put(p,content){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}));
      a.download=p.replace(/\//g,'_');document.body.appendChild(a);a.click();a.remove();await sleep(400)}};
}

/* ---------- вход ---------- */
async function login(){const nick=$('#lgNick').value.trim(),pass=$('#lgPass').value,m=$('#lgMsg');
  if(!nick||!pass){m.className='msg err';m.textContent='Введите ник (или e-mail) и пароль LexEikôn.';return}
  m.className='msg';m.textContent='Вход…';
  try{const r=await fetch(API+'/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,password:pass})});
    if(r.status===401){m.className='msg err';m.textContent='Неверный ник или пароль.';return}
    if(!r.ok){m.className='msg err';m.textContent='Сервер недоступен ('+r.status+').';return}
    const j=await r.json();ls.set('cl_sess',j.token);$('#lgPass').value='';await session(j.token)}
  catch(e){m.className='msg err';m.textContent='Ошибка сети: '+e.message}}
function tab(t){document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',b.dataset.tab===t));$('#fIn').hidden=t!=='in';$('#fReg').hidden=t!=='reg';$('#fReq').hidden=t!=='req';$('#fFor').hidden=t!=='for';$('#fNew').hidden=t!=='new';$('.tabs').hidden=['req','for','new'].includes(t);$('#lgMsg').textContent=''}
async function session(tok){const m=$('#lgMsg'),s=wsSource(tok);
  const r=await s.call('/col/me').catch(()=>null);
  if(!r||r.status===401){ls.del('cl_sess');show('#login');tab('in');return}
  if(r.status===403){const j=await r.json().catch(()=>({}));show('#login');tab('req');SRC=s;
    $('#rqTxt').textContent=j.status==='pending'?'Ваша заявка ждёт одобрения администратора. Как только доступ откроют, придёт письмо.':j.status==='rejected'||j.status==='revoked'?'Доступ к ColLexEikôn закрыт администратором. Можно подать заявку ещё раз.':'Ваша учётная запись LexEikôn ещё не допущена к ColLexEikôn. Подайте заявку — администратор её рассмотрит.';
    $('#rqGo').hidden=j.status==='pending';$('#rqNote').parentNode.hidden=j.status==='pending';return}
  if(!r.ok){show('#login');tab('in');m.className='msg err';m.textContent='Сервер ColLexEikôn недоступен ('+r.status+').';return}
  const j=await r.json();s.user=j.nick;s.admin=!!j.admin;SRC=s;projects()}
async function register(){const m=$('#lgMsg'),nick=$('#rgNick').value.trim().toLowerCase(),email=$('#rgMail').value.trim(),password=$('#rgPass').value,note=$('#rgNote').value.trim();
  m.className='msg';m.textContent='Регистрация…';
  try{const r=await fetch(API+'/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,email,password,lang:'ru'})});
    const j=await r.json().catch(()=>({}));
    if(!r.ok){m.className='msg err';m.textContent={nick:'Ник: латиница, цифры, - и _, от 3 до 24 знаков.',email:'Проверьте e-mail.',password:'Пароль — не короче 8 знаков.',taken:'Такой ник уже занят (если это вы — войдите).'}[j.error]||('Ошибка ('+r.status+').');return}
    ls.set('cl_sess',j.token);await wsSource(j.token).call('/col/request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({note})});
    $('#rgPass').value='';await session(j.token)}
  catch(e){m.className='msg err';m.textContent='Ошибка сети: '+e.message}}
async function forgot(){const m=$('#lgMsg'),nick=$('#fgNick').value.trim();if(!nick)return;m.className='msg';m.textContent='Отправляю…';
  try{await fetch(API+'/reset-request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick,back:location.origin+location.pathname})});
    m.textContent='Если такая учётная запись есть, на её e-mail ушло письмо со ссылкой (действует 1 час). Проверьте и папку «Спам».'}catch(e){m.className='msg err';m.textContent='Ошибка сети: '+e.message}}
let RESET=null;
async function newPass(){const m=$('#lgMsg'),password=$('#npPass').value;m.className='msg';m.textContent='Сохраняю…';
  try{const r=await fetch(API+'/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:RESET,password})});const j=await r.json().catch(()=>({}));
    if(!r.ok){m.className='msg err';m.textContent=j.error==='password'?'Пароль — не короче 8 знаков.':j.error==='expired'?'Ссылка устарела или уже использована — запросите новую.':'Ошибка ('+r.status+').';return}
    RESET=null;history.replaceState(null,'',location.pathname);ls.set('cl_sess',j.token);$('#npPass').value='';await session(j.token)}catch(e){m.className='msg err';m.textContent='Ошибка сети: '+e.message}}
async function requestAccess(){const r=await SRC.call('/col/request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({note:$('#rqNote').value.trim()})}).catch(()=>null);
  if(r&&r.ok)session(ls.get('cl_sess'));else{$('#lgMsg').className='msg err';$('#lgMsg').textContent='Не удалось отправить заявку.'}}
/* администратор: заявки и доступ */
async function admPanel(){const box=$('#adm');box.hidden=!(SRC&&SRC.admin);if(box.hidden)return;const ul=$('#admList');
  const r=await SRC.call('/col/admin/users').catch(()=>null);if(!r||!r.ok){ul.innerHTML='<li class="mut">не удалось загрузить список</li>';return}
  const L=await r.json(),SN={pending:'ждёт',approved:'допущен',rejected:'отклонён',revoked:'доступ закрыт'};
  ul.innerHTML=L.length?L.map(u=>`<li><b>${esc(u.nick)}</b><span class="mut">${esc(u.email)}</span><span class="st ${u.status}">${SN[u.status]||u.status}</span><span class="grow"></span>
    ${u.status!=='approved'?`<button data-adm="approve" data-n="${esc(u.nick)}" class="pri">одобрить</button>`:''}${u.status==='pending'?`<button data-adm="reject" data-n="${esc(u.nick)}">отклонить</button>`:''}${u.status==='approved'?`<button data-adm="revoke" data-n="${esc(u.nick)}">закрыть доступ</button>`:''}
    ${u.note?`<span class="note">${esc(u.note)}</span>`:''}</li>`).join(''):'<li class="mut">заявок пока нет</li>'}
async function admAct(a,nick){if(a!=='approve'&&!confirm((a==='reject'?'Отклонить заявку ':'Закрыть доступ для ')+nick+'?'))return;
  const r=await SRC.call('/col/admin/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nick})}).catch(()=>null);if(!r||!r.ok)alert('Не получилось.');admPanel()}
function logout(){const t=ls.get('cl_sess');if(t)fetch(API+'/logout',{method:'POST',headers:{Authorization:'Bearer '+t}}).catch(()=>{});ls.del('cl_sess');SRC=null;show('#login');tab('in')}

async function projects(){show('#plist');$('#plRepo').textContent=SRC.repo;$('#plUser').textContent=SRC.user;const ul=$('#plItems'),m=$('#plMsg');ul.innerHTML='';m.textContent='Загрузка…';
  try{const [P,R]=await Promise.all([SRC.list('projects'),SRC.list('results')]);const rs=new Set(R.filter(x=>x.type==='dir').map(x=>x.name));
    const D=P.filter(x=>x.type==='dir');m.textContent=D.length?'':'Проектов пока нет: создайте папку projects/<имя>/ с text.txt и фотографиями.';
    admPanel();ul.innerHTML=D.map(x=>`<li data-p="${esc(x.name)}"><b>${esc(x.name)}</b><span class="mut">${rs.has(x.name)?'есть сохранённая сверка':'новый'}</span></li>`).join('')}
  catch(e){m.className='msg err';m.textContent=e.message}}

/* ---------- разбор text.txt ----------
   # комментарий · @title … · @lang syr|gez|… · @page путь/к/фото.jpg · @col a · остальные непустые строки — строки рукописи */
let FOL={};
function parseText(src){const meta={title:'',lang:'syr'},L=[];let pg='',col='';FOL={};
  for(const raw of String(src).replace(/^﻿/,'').split(/\r?\n/)){const s=raw.trim();if(!s||s.startsWith('#'))continue;
    const m=s.match(/^@(\w+)\s*(.*)$/);if(m){const k=m[1].toLowerCase(),v=m[2].trim();if(k==='page'){pg=v;col=''}else if(k==='col')col=v;else if(k==='folio')FOL[pg]=v;else meta[k]=v;continue}
    L.push({pg,col,o:s,t:s,st:'',note:'',w:{}})}
  renum(L);return {meta,L}}
function renum(L=LN){const cnt={};for(const l of L){l.k=l.pg+'|'+l.col;l.j=cnt[l.k]=(cnt[l.k]??-1)+1}for(const l of L)l.n=cnt[l.k]+1}
/* несколько фото одной страницы: @page a.jpg | b.jpg | c.jpg */
const pgs=l=>l.pg.split(/\s*\|\s*/).filter(Boolean);
let PH={};const ph=l=>{const P=pgs(l);return P[Math.min(PH[l.pg]||0,P.length-1)]||''};
const lk=l=>ph(l)+'|'+l.col;
/* авторазметка (autolayout.json): страница p=[x0,y0,x1,y1], колонки c=[[x0,x1,[ys]]…] — используется, пока колонка не размечена вручную */
function autoLay(l){const A=AUTO[ph(l)];if(!A||!A.c||!A.c.length)return null;const ci=l.col==='b'?1:l.col==='c'?2:0,C=A.c[Math.min(ci,A.c.length-1)];
  const ys=C[2].slice();if(!ys.length)return null;const sp=ys.length>1?(ys[ys.length-1]-ys[0])/(ys.length-1):40;while(ys.length<l.n)ys.push(Math.round(ys[ys.length-1]+sp));
  return {x0:C[0],x1:C[1],ys,auto:true}}
const layOwn=()=>Object.fromEntries(Object.entries(LAY).filter(([k,v])=>!v.auto));
function getLay(l){if(!LAY[lk(l)]){const z=autoLay(l);if(z)LAY[lk(l)]=z}const a=LAY[lk(l)];if(a&&a.auto&&a.ys.length<l.n){const sp=lhOf(a);while(a.ys.length<l.n)a.ys.push(Math.round(a.ys[a.ys.length-1]+sp))}if(a&&a.top!=null&&a.bot!=null&&a.ys&&a.ys.length!==l.n){const lh=(a.bot-a.top)/l.n;a.ys=Array.from({length:l.n},(_,i)=>Math.round(a.top+lh*(i+.5)))}return a}
function exportText(){const o=[];if(META.title)o.push('@title '+META.title);o.push('@lang '+lang);let pg=null,col=null;
  for(const l of LN){if(l.pg!==pg){o.push('','@page '+l.pg);if(FOL[l.pg])o.push('@folio '+FOL[l.pg]);pg=l.pg;col=''}if(l.col!==col){o.push('@col '+l.col);col=l.col}o.push(l.t)}return o.join('\n')+'\n'}
const where=l=>FOL[l.pg]?FOL[l.pg]+(l.col?' '+l.col:'')+', '+(l.j+1):(pgs(l)[0]||'').replace(/^.*\//,'').replace(/\.[a-z0-9]+$/i,'').replace(/=.*$/,'')+(l.col?' '+l.col:'')+', '+(l.j+1);
/* перелистывание: по страницам (листам) и переход к листу по новой или старой фолиации */
function pageStarts(){const r=[];let p=null;LN.forEach((l,i)=>{if(l.pg!==p){r.push(i);p=l.pg}});return r}
function goPage(d){const S=pageStarts();let k=0;for(let i=0;i<S.length;i++)if(S[i]<=pos)k=i;
  const t=d<0&&pos>S[k]?k:k+d;go(S[Math.max(0,Math.min(S.length-1,t))],true);$('#cur').focus()}
function goFolio(q){q=String(q||'').trim().toLowerCase().replace(/\s+/g,' ');if(!q)return;const S=pageStarts();
  const old=/^ag\b/.test(q),m=q.replace(/^ag\s*(i{1,3}|iv)?\s*,?\s*/,'').match(/^(\d+)\s*([rv]?)/);
  let hit=-1;
  if(m){const n=+m[1],sd=m[2];for(const i of S){const f=(FOL[LN[i].pg]||'').toLowerCase();
      const mm=old?f.match(/ag\s*[iv]+,\s*(\d+)([rv]?)/):f.match(/^(\d+)([rv]?)/);
      const ph=old?null:(LN[i].pg.match(/A-(\d{3})(r|v)?/i)||[]);
      const N=mm?+mm[1]:(ph[1]?+ph[1]:NaN),SD=mm?mm[2]:(ph[2]||'');
      if(N===n&&(!sd||!SD||SD===sd)){hit=i;break}}}
  if(hit<0)for(const i of S)if(((FOL[LN[i].pg]||'')+' '+LN[i].pg).toLowerCase().includes(q)){hit=i;break}
  if(hit<0){$('#goF').classList.add('bad');setTimeout(()=>$('#goF').classList.remove('bad'),900);return}
  go(hit,true);$('#goF').value='';$('#cur').focus()}

/* ---------- открыть проект ---------- */
async function openProject(id,base){PID=id;PMP=null;const B=base??`projects/${id}/`;SRC.base=B;
  show('#work');$('#pTitle').textContent='загрузка…';
  const txt=await SRC.text(B+'text.txt');if(txt==null){alert('Нет файла '+B+'text.txt');return projects()}
  const P=parseText(txt);META=P.meta;LN=P.L;lang=(META.lang||'syr').toLowerCase();
  LAY=JSON.parse(await SRC.text(B+'layout.json')||'{}');try{AUTO=JSON.parse(await SRC.text(B+'autolayout.json')||'{}')}catch(e){AUTO={}}
  const resP=SRC.kind==='gh'?`results/${id}/collation.json`:'collation.json';
  let col=null;try{col=JSON.parse(await SRC.text(resP)||'null')}catch(e){}
  if(!col&&SRC.kind==='local'){try{col=JSON.parse(await SRC.text(`results/${id}/collation.json`)||'null')}catch(e){}}
  COLTS=0;PH={};if(col&&Array.isArray(col.lines)&&col.lines.length&&col.lines.every(x=>x.pg!=null)){LN=fromFull(col.lines);pos=col.pos||0;COLTS=col.ts||0;PH=col.ph||{}}
  else if(col&&Array.isArray(col.lines)){applyLines(col.lines);pos=col.pos||0;COLTS=col.ts||0;PH=col.ph||{};
    if(col.lines.length!==LN.length)alert('Внимание: в сохранённой сверке '+col.lines.length+' строк, а в text.txt — '+LN.length+'. Строки сопоставлены по исходному тексту там, где это возможно.')}
  const dr=ls.get(dkey());if(dr&&dr.ts>COLTS&&confirm('Есть несохранённая локальная версия работы ('+new Date(dr.ts).toLocaleString()+'). Восстановить её?')){if(dr.full)LN=fromFull(dr.full);else applyLines(dr.lines);pos=dr.pos||0;PH=dr.ph||PH;if(dr.lay){LAY=dr.lay;layDirty=true}dirty=true}
  $('#pTitle').textContent=(META.title||id)+' · '+lname(lang)+' · '+LN.length+' стр.';
  const dir=RTL.has(lang)?'rtl':'ltr';for(const s of ['#cur','#hl','#rPrev','#rNext','#root'])$(s).dir=dir;$('#cur').lang=lang;$('#root').lang=lang;
  zoom=ls.get('cl_zoom_'+id,1);buildDchk();go(Math.min(pos,LN.length-1),true);setSave();
  if(typeof kbOpen==='function'&&!matchMedia('(pointer: coarse)').matches)kbOpen($('#cur'));$('#cur').focus()}
function applyLines(A){const used=new Set();
  A.forEach((a,i)=>{const x=Array.isArray(a)?{t:a[0],st:a[1],note:a[2],w:a[3],o:a[4]}:a;let l=LN[i];
    if(x.o!=null&&(!l||l.o!==x.o)){const k=LN.findIndex((y,j)=>!used.has(j)&&y.o===x.o);l=k>=0?LN[k]:null;if(k>=0)used.add(k)}else used.add(i);
    if(!l)return;if(x.t!=null)l.t=x.t;l.st=x.st||'';l.note=x.note||'';l.w=x.w||{}})}
function fromFull(A){const L=A.map(x=>({pg:x.pg,col:x.col||'',o:x.o??x.t,t:x.t??x.o,st:x.st||'',note:x.note||'',w:x.w||{}}));renum(L);return L}
const dkey=()=>'cl_draft_'+(SRC.repo||'local')+'_'+PID;

/* ---------- навигация и отрисовка строк ---------- */
/* правка строки: черновик в поле, в работу попадает по «💾 строка»; при уходе со строки — вопрос */
let PEND=false;
function markPend(){const c=$('#cur'),l=LN[pos];PEND=!!l&&c.value!==l.t;c.classList.toggle('pend',PEND);$('#bLine').disabled=!PEND}
function commitLine(quiet){const c=$('#cur'),l=LN[pos];if(!l)return;if(c.value!==l.t){l.t=c.value;touch();srvSave();if(!quiet)setSave('строка сохранена · '+(SRC.kind==='gh'?'на сервер — через 20 с':'в браузере'))}PEND=false;c.classList.remove('pend');$('#bLine').disabled=true}
function askLine(){if(!PEND)return true;const c=$('#cur'),l=LN[pos];
  if(confirm('Сохранить изменения в строке '+where(l)+'?\n\nбыло:  '+l.t+'\nстало: '+c.value+'\n\nОК — сохранить, Отмена — не сохранять')){commitLine(true);return true}
  PEND=false;c.classList.remove('pend');return true}
const srvSave=deb(()=>{if(dirty&&SRC.kind==='gh'&&!PEND)save(true)},20000);
function go(i,force){if(!LN.length)return;i=Math.max(0,Math.min(LN.length-1,i));if(i!==pos)askLine();PEND=false;$('#cur').classList.remove('pend');$('#bLine')&&($('#bLine').disabled=true);const same=i===pos&&!force;pos=i;
  const l=LN[pos],c=$('#cur');c.value=l.t;c.classList.toggle('ch',l.t!==l.o);
  rowHtml($('#rPrev'),LN[pos-1]);rowHtml($('#rNext'),LN[pos+1]);$('#lnCur').textContent=where(l);
  $('#note').value=l.note||'';stBtns();origLine();
  if(!same){c.focus({preventScroll:true});c.setSelectionRange(0,0);curWord=null}
  drawImg(!force);caretWord();autosave()}
function rowHtml(el,l){if(!l){el.innerHTML='<span class="ln"></span><span class="tx"> </span>';el.onclick=null;return}
  el.innerHTML=`<span class="ln">${esc(where(l))}</span><span class="tx">${esc(l.t)}</span><span class="st ${l.st}">${l.st==='ok'?'✓':l.st==='q'?'?':''}</span>`;
  el.onclick=()=>go(LN.indexOf(l))}
function stBtns(){const s=LN[pos].st;document.querySelectorAll('[data-st]').forEach(b=>b.classList.toggle('on',!!s&&b.dataset.st===s))}
function origLine(){const l=LN[pos];$('#orig').innerHTML=l.t!==l.o?'исходное: <del>'+esc(l.o)+'</del>':''}
function setSt(s){commitLine(true);LN[pos].st=s;stBtns();touch()}

/* ---------- слово под курсором ---------- */
const WCH=/[\p{L}\p{M}\p{N}ʾʿ]/u;
function caretWord(){const c=$('#cur'),s=c.value,p=c.selectionStart??0;let a=p,b=p;
  while(a>0&&WCH.test(s[a-1]))a--;while(b<s.length&&WCH.test(s[b]))b++;
  if(a===b){while(b<s.length&&!WCH.test(s[b]))b++;a=b;while(b<s.length&&WCH.test(s[b]))b++}
  curA=a;curB=b;const w=s.slice(a,b);
  $('#hl').innerHTML=esc(s.slice(0,a))+(w?'<mark>'+esc(w)+'</mark>':'')+esc(s.slice(b))+' ';$('#hl').scrollLeft=c.scrollLeft;
  if(w!==curWord){curWord=w;wordPanel(w)}}

/* ---------- правая панель: анализ формы и словари ---------- */
let wTok=0;
async function wordPanel(w){const t=++wTok,l=LN[pos];$('#wForm').textContent=w||'—';$('#ana').value=(w&&l.w&&l.w[w])||'';$('#ana').disabled=!w;
  $('#sugg').innerHTML='';$('#cands').innerHTML='';if(!w){$('#dres').innerHTML='';return}
  const {cands,sugg}=await analyse(w);if(t!==wTok)return;
  $('#sugg').innerHTML=sugg.map(s=>`<button type="button" data-sg="${esc(s)}" title="вставить в анализ">${esc(s)}</button>`).join('');
  rootLock=false;await showCands(cands,t)}
async function showCands(cands,t){await loadChecked();if(t!==wTok)return;
  const hits=cands.map(c=>({c,n:lookup(c).length}));const best=hits.find(h=>h.n)||hits[0];
  $('#cands').innerHTML=hits.map(h=>`<button type="button" data-cd="${esc(h.c)}" class="${h.n?'hit':''}${h===best?' on':''}" title="${h.n?h.n+' статей':'нет в словарях'}">${esc(h.c)}</button>`).join('');
  if(!rootLock){$('#root').value=best?best.c:'';showDict(best?best.c:'')}}

/* --- нормализация ключей --- */
const GEZ8=c=>c.replace(/[ሀ-ፗ]/g,x=>String.fromCharCode(x.charCodeAt(0)&~7));
function kn(s,L=lang){s=String(s??'').replace(/^\d+\./,'').normalize('NFC');
  switch(L){case 'syr':return s.replace(/[^ܐ-ܯݍ-ݏ]/g,'');
    case 'gez':return s.replace(/[^ሀ-፿]/g,'').replace(/[፡-፿]/g,'');
    case 'he':return s.replace(/[֑-ׇ]/g,'').replace(/[^א-ת]/g,'').replace(/[ךםןףץ]/g,c=>({'ך':'כ','ם':'מ','ן':'נ','ף':'פ','ץ':'צ'})[c]);
    case 'ar':return s.replace(/[ً-ْٰـ]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ؤ/g,'و').replace(/ئ/g,'ي').replace(/ء/g,'').replace(/[^ء-ي]/g,'');
    default:return s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[^\p{L}]/gu,'')}}
async function getDict(id){if(DICT[id])return DICT[id];const d=await mget(LEX+id+'.json');if(!d||!d.entries)return DICT[id]={id,E:[],ix:new Map(),bad:true};
  const ix=new Map(),ix8=new Map(),L=d.lang||lang;d.entries.forEach((e,i)=>{for(const h of String(e[0]).split(/\s*[,/]\s*/)){const k=kn(h,L);if(!k)continue;(ix.get(k)||ix.set(k,[]).get(k)).push(i);if(L==='gez'){const k8=GEZ8(k);(ix8.get(k8)||ix8.set(k8,[]).get(k8)).push(i)}}});
  return DICT[id]={id,L,E:d.entries,ix,ix8}}
const dOn=()=>{const def=(DREG[lang]||[]).filter(d=>d[3]).map(d=>d[0]);return new Set(ls.get('cl_dicts_'+lang,def))};
async function loadChecked(){const on=dOn();const ids=(DREG[lang]||[]).filter(d=>on.has(d[0])).map(d=>d[0]);
  const lab=id=>document.querySelector(`#dchk label[data-d="${id}"]`);ids.forEach(id=>{if(!DICT[id])lab(id)?.classList.add('ld')});
  await Promise.all(ids.map(id=>getDict(id).then(()=>lab(id)?.classList.remove('ld'))));return ids}
function lookup(root){const on=dOn(),k=kn(root),R=[];if(!k)return R;
  for(const [id,ab] of DREG[lang]||[]){const d=DICT[id];if(!on.has(id)||!d)continue;let hit=d.ix.get(k)||[];if(!hit.length&&lang==='gez')hit=d.ix8.get(GEZ8(k))||[];
    for(const i of hit.slice(0,8))R.push({id,ab,e:d.E[i]})}return R}
function buildDchk(){const on=dOn();$('#dchk').innerHTML=(DREG[lang]||[]).map(([id,ab,nm])=>`<label data-d="${id}" title="${esc(nm)}"><input type="checkbox" value="${id}"${on.has(id)?' checked':''}> ${esc(ab)}</label>`).join('')||'<span class="mut">для этого языка словарей нет</span>';
  $('#xl').innerHTML=(XLINK[lang]||[]).concat([['LexEikôn','https://kimserge.github.io/lexeikon/']]).map(([n,u])=>`<a href="${u}" target="_blank" rel="noopener">${esc(n)}</a>`).join(' · ')}
function fmt(raw){return esc(raw).replace(/\x12[^\x13]*\x13|\x14[^\x15]*\x15/g,'').replace(/\x02([^\x03]*)\x03/g,'<i>$1</i>').replace(/\x06([^\x07]*)\x07/g,'<b>$1</b>')
  .replace(/\x04([^\x05]*)\x05/g,'<span class="ex">$1</span>').replace(/\x0b([^\x0c]*)\x0c/g,'<span class="rf">$1</span>').replace(/[\x00-\x08\x0b-\x1f]/g,'')}
async function showDict(root){const el=$('#dres');if(!root){el.innerHTML='';return}await loadChecked();
  let R=lookup(root),ft=false;
  if(!R.length){/* нет заголовка — ищем в тексте статей (производные внутри гнезда) */const on=dOn(),k=kn(root);ft=true;
    if(k.length>=2)for(const [id,ab] of DREG[lang]||[]){const d=DICT[id];if(!on.has(id)||!d)continue;let n=0;
      for(const e of d.E){const T=String(e[1]).replace(/[\x00-\x1f]/g,' ').split(/[\s\u1360-\u1368,;.:()\[\]{}·]+/);if(T.some(x=>x&&kn(x)===k)){R.push({id,ab,e});if(++n>=4)break}}}}
  el.innerHTML=R.length?(ft?'<div class="none">точного заголовка нет; найдено в тексте статей:</div>':'')+R.map(r=>`<div class="de"><div class="dh"><small>${esc(r.ab)}</small><b>${esc(String(r.e[0]).replace(/^\d+\./,''))}</b></div><div class="dt cut">${fmt(r.e[1])}</div></div>`).join('')
    :'<div class="none">В отмеченных словарях не найдено.</div>'}

/* --- анализ формы: кандидаты в леммы/корни и подсказки --- */
async function analyse(w){const f=kn(w),C=[],S=[];const add=x=>{x=kn(x);if(x&&!C.includes(x))C.push(x)};
  if(lang==='gez'){const G=await mget(LEX+'lem/gez.json');const fm=w.replace(/[፡\s]/g,'');
    const PM=await projMorph();for(const x of (PM&&PM[fm])||[]){S.push(x);const m=x.match(/\(([^()]+)\)\s*$/);if(m)add(m[1])}
    for(const lem of (G&&G.F[fm])||[]){add(lem);for(const e of G.L[lem]||[])if(e[0]===fm)S.push(`${e[1]} — ${e[2]} (${lem})`)}add(fm)}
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
async function img(pg){if(!IMG[pg])IMG[pg]=SRC.blob(SRC.base+pg).then(b=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(new Error('не читается '+pg));i.src=URL.createObjectURL(b)}));return IMG[pg]}
let yNow=null,kNow=null,anim=0;
const lhOf=a=>a.ys.length>1?(a.ys[a.ys.length-1]-a.ys[0])/(a.ys.length-1):(a.lh||((a.bot-a.top)||60));
async function drawImg(animate){const l=LN[pos],msg=$('#imgMsg'),cv=$('#cv');const P=pgs(l),pi=Math.min(PH[l.pg]||0,P.length-1);$('#pgLbl').textContent=(FOL[l.pg]?FOL[l.pg]+' · ':'')+ph(l).replace(/^.*\//,'')+(l.col?' · кол. '+l.col:'');const bp=$('#bPh');bp.hidden=P.length<2;bp.textContent='📷 '+(pi+1)+'/'+P.length;
  let I0;try{msg.hidden=true;I0=await img(ph(l))}catch(e){cv.width=0;cv.height=0;cv.style.height='120px';msg.hidden=false;msg.textContent=e.message;return}
  if(LN[pos]!==l)return;const a=getLay(l),K=lk(l);
  if(FULL&&(!a||!a.ys)){kNow=null;fullPage(I0,null);return}
  if(!a||!a.ys||a.ys.length<l.n){kNow=null;const W=$('#imgBox').clientWidth,s=Math.min(W/I0.width,innerHeight*.42/I0.height);paint(I0,0,0,I0.width,I0.height,W,I0.height*s,s,null);
    msg.hidden=false;msg.textContent=a?'Число строк в разметке не совпадает с текстом ('+(a.ys||[]).length+' / '+l.n+') — разметьте колонку заново.':'Колонка не размечена: нажмите «⬚ разметка» и обведите текст колонки от верха первой строки до низа последней ('+l.n+' стр.).';return}
  $('#pgLbl').title=a.auto?'Авторазметка: если строка на фото не та, поправьте ▲▼ или «⬚ разметка»':'';if(a.auto&&!/авторазм/.test($('#pgLbl').textContent))$('#pgLbl').textContent+=' · авторазметка';
  const target=a.ys[l.j];if(animate&&kNow===K&&yNow!=null&&Math.abs(target-yNow)<lhOf(a)*4){const y0=yNow,t0=performance.now(),id=++anim;
    const step=t=>{if(id!==anim)return;const k=Math.min(1,(t-t0)/180),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;yNow=y0+(target-y0)*e;frame(I0,a);if(k<1)requestAnimationFrame(step)};requestAnimationFrame(step)}
  else{anim++;yNow=target;kNow=K;frame(I0,a)}}
/* границы страницы на снимке: авторазметка + ручные колонки этого снимка */
function pageBox(l,I0){const P=ph(l),A=AUTO[P];let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
  if(A&&A.p){[x0,y0,x1,y1]=A.p}
  for(const [k,v] of Object.entries(LAY))if(k.startsWith(P+'|')&&v&&!v.auto&&v.ys&&v.ys.length){const h=lhOf(v);x0=Math.min(x0,v.x0);x1=Math.max(x1,v.x1);y0=Math.min(y0,v.ys[0]-h);y1=Math.max(y1,v.ys[v.ys.length-1]+h)}
  return isFinite(x0)?[x0,y0,x1,y1]:[0,0,I0.width,I0.height]}
function fullPage(I0,a){const l=LN[pos],W=$('#imgBox').clientWidth,[x0,y0,x1,y1]=pageBox(l,I0),pw=(x1-x0)*1.08,phh=(y1-y0)*1.06,px=Math.max(0,(x0+x1)/2-pw/2),py=Math.max(0,(y0+y1)/2-phh/2);
  const s=Math.min(W/pw,innerHeight*.6/phh);paint(I0,px,py,pw,phh,pw*s,phh*s,s,false);if(!a||!a.ys)return;
  const g=$('#cv').getContext('2d'),lh=lhOf(a),y=(yNow??a.ys[l.j])-lh/2;g.fillStyle='rgba(91,155,213,.18)';g.fillRect((a.x0-px)*s,(y-py)*s,(a.x1-a.x0)*s,lh*s);
  g.strokeStyle='#2f6fb0';g.lineWidth=2;g.strokeRect((a.x0-px)*s,(y-py)*s,(a.x1-a.x0)*s,lh*s)}
function frame(I0,a){if(FULL)return fullPage(I0,a);let X0=a.x0,X1=a.x1;if(VIEW==='page'){const b=pageBox(LN[pos],I0);X0=Math.min(X0,b[0]);X1=Math.max(X1,b[2])}
  const W=$('#imgBox').clientWidth,lh=lhOf(a),cx=(X0+X1)/2,sw=(X1-X0)*1.06/zoom,sh=3*lh;
  const s=Math.min(W/sw,innerHeight*.45/sh);paint(I0,cx-sw/2,yNow-sh/2,sw,sh,sw*s,sh*s,s,true)}
function paint(I0,sx,sy,sw,sh,dw,dh,s,band){const cv=$('#cv'),dpr=devicePixelRatio||1;cv.style.width=dw+'px';cv.style.height=dh+'px';cv.width=Math.round(dw*dpr);cv.height=Math.round(dh*dpr);
  const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.fillStyle='#222';g.fillRect(0,0,dw,dh);g.imageSmoothingQuality='high';
  g.drawImage(I0,sx,sy,sw,sh,0,0,dw,dh);if(!band)return;const t=dh/3;g.fillStyle='rgba(20,20,20,.38)';g.fillRect(0,0,dw,t);g.fillRect(0,2*t,dw,t);
  g.strokeStyle='#5b9bd5';g.lineWidth=2;g.beginPath();g.moveTo(0,t);g.lineTo(dw,t);g.moveTo(0,2*t);g.lineTo(dw,2*t);g.stroke()}
function shiftLine(d){const l=LN[pos],a=getLay(l);if(!a||!a.ys)return;const st=lhOf(a)/10*d;
  if($('#lyAll').checked)for(let j=l.j;j<a.ys.length;j++)a.ys[j]+=st;else a.ys[l.j]+=st;a.auto=false;layDirty=true;yNow=a.ys[l.j];kNow=lk(l);img(ph(l)).then(I0=>frame(I0,a));touch()}

/* ---------- разбивка текста на строки рукописи ---------- */
/* разрез у курсора: знаки препинания (፡ ። …) остаются в конце первой части */
function cut(t,p){const m=t.slice(p).match(/^[\s\u1360-\u1368.,;:·܀-܍]*/)[0];return [(t.slice(0,p)+m).replace(/\s+$/,''),t.slice(p+m.length).replace(/^\s+/,'')]}
function splitLine(){commitLine(true);const c=$('#cur'),l=LN[pos],p=c.selectionStart??l.t.length;let a,b;[a,b]=cut(l.t,p);if(!b||!a)return;
  const same=l.t===l.o;l.t=a;if(same)l.o=a;LN.splice(pos+1,0,{pg:l.pg,col:l.col,o:same?b:'',t:b,st:'',note:'',w:{}});renum();touch();go(pos+1,true)}
function joinNext(){commitLine(true);const l=LN[pos],n=LN[pos+1];if(!n)return;const same=l.t===l.o&&n.t===n.o,p=l.t.length;
  l.t=(l.t+' '+n.t).trim();l.o=same?l.t:(l.o+' '+n.o).trim();if(n.note)l.note=(l.note?l.note+'; ':'')+n.note;Object.assign(l.w,n.w);
  if(n.k!==l.k&&n.n===1){n.t=n.o='';n.note='';n.w={}}else LN.splice(pos+1,1);renum();touch();go(pos,true);$('#cur').setSelectionRange(p,p)}
/* остаток строки — в начало следующей страницы/колонки */
function pushNextPage(){commitLine(true);const c=$('#cur'),l=LN[pos],p=c.selectionStart??l.t.length;let i=pos+1;while(i<LN.length&&LN[i].k===l.k)i++;
  const n=LN[i];if(!n){alert('Дальше страниц нет.');return}const [a,b]=cut(l.t,p);if(!b)return;
  const same=l.t===l.o,ns=n.t===n.o;l.t=a;if(same)l.o=a;n.t=(b+' '+n.t).trim();if(ns&&same)n.o=n.t;
  /* строки, ставшие лишними, убрать: если после курсора текущей страницы осталось пустое */
  renum();touch();go(pos,true)}
function delLine(){commitLine(true);const l=LN[pos];if(l.t.trim()){if(!confirm('Удалить строку вместе с текстом?'))return}if(l.n===1){l.t=l.o='';go(pos,true);touch();return}LN.splice(pos,1);renum();touch();go(Math.min(pos,LN.length-1),true)}
function nextPhoto(d=1){const l=LN[pos],P=pgs(l);if(P.length<2)return;PH[l.pg]=((PH[l.pg]||0)+d+P.length)%P.length;kNow=null;touch();drawImg(false)}

/* ---------- разметка колонки ---------- */
let CAL=null;
async function calOpen(){const l=LN[pos];let I0;try{I0=await img(ph(l))}catch(e){alert(e.message);return}
  const s=Math.min(1,(innerWidth-30)/I0.width);CAL={l,I0,s,r:null,drag:null};const cv=$('#calCv');cv.width=I0.width*s;cv.height=I0.height*s;
  $('#calInfo').textContent=`${ph(l)}${l.col?' · колонка '+l.col:''}: обведите текст от верха первой строки до низа последней (${l.n} стр.). Колёсико — прокрутка.`;
  const a=LAY[lk(l)];if(a)CAL.r={x0:a.x0,x1:a.x1,top:a.top??a.ys[0]-lhOf(a)/2,bot:a.bot??a.ys[a.ys.length-1]+lhOf(a)/2};
  $('#cal').hidden=false;$('#calOk').disabled=!CAL.r;calPaint()}
function calPaint(){const {I0,s,l,r}=CAL,g=$('#calCv').getContext('2d');g.drawImage(I0,0,0,I0.width*s,I0.height*s);
  for(const k in LAY){if(k===lk(l)||!k.startsWith(ph(l)+'|'))continue;const a=LAY[k];g.setLineDash([6,4]);g.strokeStyle='#999';g.strokeRect(a.x0*s,(a.top??a.ys[0])*s,(a.x1-a.x0)*s,((a.bot??a.ys[a.ys.length-1])-(a.top??a.ys[0]))*s)}
  g.setLineDash([]);if(!r)return;const x0=Math.min(r.x0,r.x1),x1=Math.max(r.x0,r.x1),t=Math.min(r.top,r.bot),b=Math.max(r.top,r.bot);
  g.strokeStyle='#e0442b';g.lineWidth=2;g.strokeRect(x0*s,t*s,(x1-x0)*s,(b-t)*s);const lh=(b-t)/l.n;g.strokeStyle='rgba(47,93,138,.8)';g.lineWidth=1;
  for(let i=0;i<l.n;i++){const y=(t+lh*(i+.5))*s;g.beginPath();g.moveTo(x0*s,y);g.lineTo(x1*s,y);g.stroke()}}
function calXY(e){const r=$('#calCv').getBoundingClientRect();return [(e.clientX-r.left)/CAL.s,(e.clientY-r.top)/CAL.s]}
function calDone(ok){if(ok&&CAL.r){const r=CAL.r,{l}=CAL,x0=Math.min(r.x0,r.x1),x1=Math.max(r.x0,r.x1),t=Math.min(r.top,r.bot),b=Math.max(r.top,r.bot),lh=(b-t)/l.n;
    LAY[lk(l)]={x0:Math.round(x0),x1:Math.round(x1),top:Math.round(t),bot:Math.round(b),ys:Array.from({length:l.n},(_,i)=>Math.round(t+lh*(i+.5)))};layDirty=true;touch();kNow=null}
  $('#cal').hidden=true;CAL=null;drawImg(false);$('#cur').focus()}

/* ---------- сохранение ---------- */
function touch(){dirty=true;setSave();autosave()}
const autosave=deb(()=>{if(!PID)return;ls.set(dkey(),{ts:Date.now(),pos,ph:PH,full:LN.map(l=>({pg:l.pg,col:l.col,o:l.o,t:l.t,st:l.st,note:l.note,w:l.w})),lay:layDirty?layOwn():null})},700);
function setSave(t){$('#saveSt').textContent=t||(dirty?'есть несохранённые изменения':COLTS?'сохранено '+new Date(COLTS).toLocaleString('ru-RU'):'')}
function collation(){return {app:'ColLexEikôn',ver:VER,project:PID,title:META.title||PID,lang,user:SRC.user||'',ts:Date.now(),pos,
  ph:PH,lines:LN.map(l=>{const o={pg:l.pg,col:l.col,o:l.o,t:l.t};if(l.st)o.st=l.st;if(l.note)o.note=l.note;if(l.w&&Object.keys(l.w).length)o.w=l.w;return o})}}
function report(c){const N=LN.length,ok=LN.filter(l=>l.st==='ok').length,q=LN.filter(l=>l.st==='q').length,ch=LN.filter(l=>l.t!==l.o);
  const cell=s=>String(s||'').replace(/\|/g,'\\|');
  let r=`# Сверка: ${META.title||PID}\n\nColLexEikôn v${VER} · ${new Date(c.ts).toLocaleString('ru-RU')} · ${c.user}\n\nСтрок: ${N} · сверено ✓ ${ok} · сомнительно ? ${q} · исправлено ${ch.length}\n`;
  r+='\n## Исправленные чтения\n\n| место | было | стало | примечание |\n|---|---|---|---|\n'+(ch.map(l=>`| ${where(l)} | ${cell(l.o)} | ${cell(l.t)} | ${cell(l.note)} |`).join('\n')||'| — | | | |')+'\n';
  const dq=LN.filter(l=>l.st==='q'||(l.note&&l.t===l.o));
  r+='\n## Сомнительные места и примечания\n\n'+(dq.map(l=>`- **${where(l)}** ${l.st==='q'?'(?)':''} ${l.t}${l.note?' — '+l.note:''}`).join('\n')||'—')+'\n';
  const wa=LN.filter(l=>l.w&&Object.keys(l.w).length);
  r+='\n## Грамматический анализ форм\n\n'+(wa.map(l=>Object.entries(l.w).map(([w,a])=>`- ${where(l)}: *${w}* — ${a}`).join('\n')).join('\n')||'—')+'\n';return r}
async function save(auto){if(!LN.length)return;if(PEND&&!auto)commitLine(true);const b=$('#bSave');b.disabled=true;setSave('сохраняю…');
  try{const c=collation(),msg=`ColLexEikôn: ${PID} — ${c.user} ${new Date(c.ts).toISOString().slice(0,16)}`;
    const R=SRC.kind==='gh'?`results/${PID}/`:'';
    await SRC.put(R+'collation.json',JSON.stringify(c,null,1),msg);await SRC.put(R+'text.txt',exportText(),msg);await SRC.put(R+'report.md',report(c),msg);
    if(layDirty){await SRC.put(SRC.kind==='gh'?SRC.base+'layout.json':'layout.json',JSON.stringify(layOwn(),null,1),msg+' (разметка)');layDirty=false}
    dirty=false;COLTS=c.ts;ls.del(dkey());setSave(SRC.kind==='gh'?'сохранено в '+R:'файлы скачаны')}
  catch(e){setSave('ошибка: '+e.message);if(!auto)alert('Не сохранилось: '+e.message+'\nРабота сохранена локально в браузере; попробуйте ещё раз.')}
  b.disabled=false}

function viewBtns(){$('#bView').textContent=VIEW==='col'?'↔ по колонке':'↔ по странице';$('#bFull').textContent=FULL?'☰ 3 строки':'▣ вся страница';$('#bView').disabled=FULL}
/* ---------- события ---------- */
function bind(){
  $('#lgGo').onclick=login;$('#bLine').onclick=()=>{commitLine();$('#cur').focus()};
  $('#bView').onclick=()=>{VIEW=VIEW==='col'?'page':'col';ls.set('cl_view',VIEW);viewBtns();kNow=null;drawImg(false);$('#cur').focus()};
  $('#bFull').onclick=()=>{FULL=!FULL;viewBtns();kNow=null;drawImg(false);$('#cur').focus()};viewBtns();
  document.querySelectorAll('[data-act=upd]').forEach(b=>b.onclick=reloadApp);
  addEventListener('beforeunload',e=>{if(PEND||dirty){e.preventDefault();e.returnValue=''}});$('#goF').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();goFolio(e.target.value)}};$('#rgGo').onclick=register;$('#lgForgot').onclick=()=>{$('#fgNick').value=$('#lgNick').value;tab('for')};$('#fgGo').onclick=forgot;$('#npGo').onclick=newPass;$('#npPass').onkeydown=e=>{if(e.key==='Enter')newPass()};$('#rqGo').onclick=requestAccess;$('#rgNote').onkeydown=e=>{if(e.key==='Enter')register()};$('#lgPass').onkeydown=e=>{if(e.key==='Enter')login()};
  $('#lgLocal').onclick=()=>$('#lgDir').click();
  $('#lgDir').onchange=e=>{const F=[...e.target.files];if(!F.length)return;SRC=localSource(F);SRC.user='local';
    const T=Object.keys(SRC.M).filter(p=>/(^|\/)text\.txt$/.test(p)&&!/^results\//.test(p));
    if(!T.length){alert('В папке нет text.txt');return}
    const pick=T.length===1?T[0]:prompt('Какой проект открыть?\n'+T.join('\n'),T[0]);if(!pick)return;
    const base=pick.replace(/text\.txt$/,''),id=(base.match(/projects\/([^/]+)\/$/)||[])[1]||(F[0].webkitRelativePath||'').split('/')[0]||'local';openProject(id,base)};
  document.addEventListener('click',e=>{const t=e.target.closest('[data-tab],[data-adm],[data-act],[data-p],[data-nav],[data-st],[data-ly],[data-zm],[data-sg],[data-cd],[data-pg]');if(!t)return;const d=t.dataset;
    if(d.tab){tab(d.tab);return}if(d.adm){admAct(d.adm,d.n);return}
    if(d.act==='logout')logout();else if(d.act==='projects'){if(dirty&&!confirm('Есть несохранённые изменения (они останутся в браузере). Выйти к списку проектов?'))return;SRC.kind==='gh'?projects():location.reload()}
    else if(d.pg)goPage(+d.pg);else if(d.p)openProject(d.p);else if(d.nav)go(pos+ +d.nav);else if(d.st!=null&&t.closest('.lctl')){setSt(d.st);$('#cur').focus()}
    else if(d.ly)shiftLine(+d.ly);else if(d.zm){zoom=Math.max(.4,Math.min(4,zoom*(+d.zm>0?1.2:1/1.2)));ls.set('cl_zoom_'+PID,zoom);drawImg(false)}
    else if(d.sg){const a=$('#ana');a.value=(a.value?a.value+'; ':'')+d.sg;a.dispatchEvent(new Event('input'))}
    else if(d.cd){rootLock=true;$('#root').value=d.cd;document.querySelectorAll('#cands button').forEach(b=>b.classList.toggle('on',b===t));showDict(d.cd)}});
  const c=$('#cur');
  c.addEventListener('input',()=>{const l=LN[pos];c.classList.toggle('ch',c.value!==l.o);markPend();caretWord()});
  for(const ev of ['keyup','click','focus','select'])c.addEventListener(ev,caretWord);
  document.addEventListener('selectionchange',()=>{if(document.activeElement===c)caretWord()});
  c.addEventListener('scroll',()=>{$('#hl').scrollLeft=c.scrollLeft});
  c.addEventListener('keydown',e=>{if(e.isComposing)return;
    if(e.key==='Enter'&&e.shiftKey){e.preventDefault();splitLine()}
    else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='j'){e.preventDefault();joinNext()}
    else if(e.altKey&&e.key==='Enter'){e.preventDefault();pushNextPage()}
    else if(e.altKey&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();nextPhoto(e.key==='ArrowRight'?1:-1)}
    else if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();commitLine(true);setSt('ok');go(pos+1)}
    else if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='s'){e.preventDefault();e.stopPropagation();commitLine()}
    else if(e.key==='Enter'&&!e.shiftKey&&!e.altKey){e.preventDefault();go(pos+1)}
    else if(e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){e.preventDefault();shiftLine(e.key==='ArrowUp'?-1:1)}
    else if(!e.ctrlKey&&!e.metaKey&&e.key==='ArrowDown'){e.preventDefault();go(pos+1)}
    else if(!e.ctrlKey&&!e.metaKey&&e.key==='ArrowUp'){e.preventDefault();go(pos-1)}
    else if(e.key==='PageDown'){e.preventDefault();goPage(1)}else if(e.key==='PageUp'){e.preventDefault();goPage(-1)}});
  $('#note').addEventListener('input',e=>{LN[pos].note=e.target.value;touch()});
  $('#ana').addEventListener('input',e=>{const l=LN[pos],w=curWord;if(!w)return;l.w=l.w||{};const v=e.target.value.trim();if(v)l.w[w]=e.target.value;else delete l.w[w];touch()});
  $('#root').addEventListener('input',deb(e=>{rootLock=true;document.querySelectorAll('#cands button').forEach(b=>b.classList.toggle('on',b.dataset.cd===kn($('#root').value)));showDict($('#root').value)},350));
  $('#dchk').addEventListener('change',()=>{ls.set('cl_dicts_'+lang,[...document.querySelectorAll('#dchk input:checked')].map(x=>x.value));const w=curWord;curWord=null;if(w!=null){const r=rootLock?$('#root').value:null;wordPanel(w).then(()=>{if(r){rootLock=true;$('#root').value=r;showDict(r)}})}});
  $('#bRevert').onclick=()=>{const l=LN[pos];if(l.t===l.o)return;l.t=l.o;go(pos,true);touch()};
  $('#bKb').onclick=()=>{if(typeof kbOpen==='function')kbOpen($('#cur'));$('#cur').focus()};
  $('#bSave').onclick=save;$('#bCal').onclick=calOpen;$('#bPh').onclick=()=>nextPhoto(1);$('#bSplit').onclick=()=>{splitLine();$('#cur').focus()};$('#bJoin').onclick=()=>{joinNext();$('#cur').focus()};$('#bPush').onclick=()=>{pushNextPage();$('#cur').focus()};$('#bDel').onclick=()=>{delLine();$('#cur').focus()};
  addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.key.toLowerCase()==='s'&&!$('#work').hidden){e.preventDefault();save()}if(e.key==='Escape'&&CAL)calDone(false)});
  addEventListener('resize',deb(()=>{if(!$('#work').hidden&&LN.length)drawImg(false)},150));
  addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
  const cv=$('#calCv');
  cv.addEventListener('mousedown',e=>{const [x,y]=calXY(e);CAL.drag=[x,y];CAL.r={x0:x,x1:x,top:y,bot:y};calPaint()});
  addEventListener('mousemove',e=>{if(!CAL||!CAL.drag)return;const [x,y]=calXY(e);Object.assign(CAL.r,{x1:x,bot:y});calPaint()});
  addEventListener('mouseup',()=>{if(!CAL||!CAL.drag)return;CAL.drag=null;const r=CAL.r;$('#calOk').disabled=!(Math.abs(r.x1-r.x0)>10&&Math.abs(r.bot-r.top)>10)});
  $('#calOk').onclick=()=>calDone(true);$('#calNo').onclick=()=>calDone(false);
}

return function start(){bind();show('#login');const m=location.hash.match(/reset=([A-Za-z0-9]+)/);if(m){RESET=m[1];tab('new');return}const t=ls.get('cl_sess');if(t)session(t)};
})();
