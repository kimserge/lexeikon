/* LexEikôn on-screen keyboards for editing pages (desktop layout + touch keyboard with ◀ ▶, undo, Enter).
   Copied from proj.html; the host page defines $, esc, ls, I (kbd, kbClose, space, bksp) and lname(), and may set window.EKB_CFG before loading:
   sel – fields that use the keyboard (their lang attribute selects the layout), fields – fields Enter cycles through,
   scroller – element to scroll so the field stays above the keyboard, kbb – handle the .kbb[data-kb] toggle buttons. */
const EKL=['syr','gez','ka','grc','la','hy','ar','cop'];
const EKB=Object.assign({sel:'input[data-f=f],input[data-f=l]',fields:'input,textarea',scroller:null,kbb:true},window.EKB_CFG||{});
if(!document.getElementById('kbp'))document.body.insertAdjacentHTML('beforeend','<div class="kb" id="kbp" hidden><div class="kh" id="kbh"></div><div id="kb"></div></div>');
if(!document.getElementById('mkb'))document.body.insertAdjacentHTML('beforeend','<div class="mkb" id="mkb" hidden></div>');
/* ---- on-screen keyboards (ported from the main app: desktop #kb, touch #mkb) ---- */
const LS={get:(k,d)=>ls.get('lexkb_'+k,d),set:(k,v)=>ls.set('lexkb_'+k,v)},trCfg={syr:'sci'};
let KT=null;const KQ=()=>KT,kDeb=()=>{if(KT)KT.dispatchEvent(new Event('input',{bubbles:true}))};
const COARSE=matchMedia('(pointer: coarse)').matches;let mkbL='tr',kbLang='tr',gezBase=null,gezSel=null;
const KBL={
 tr:['Translit',['q w e r t y u i o p','a s d f g h j k l ł','z x c v b n m ʒ ə'],'ʾ ʿ',0,'tr2','š̱'],
 tr2:['Translit',['̄ ̈ ̌ ̇ ̣ ̱ ́ ̀ ̂ ̆','̃ ̊ ̧ ̨ ̋ ̑ ̥ ̮ ̰ ̤ ̭ ̦','ʰ ʷ ð þ ŋ ɣ χ ħ ʃ ɛ ɔ θ'],'',0,'tr','ab'],
 syr:['ܣܘܪܝܝܐ',['ܐ ܒ ܓ ܕ ܗ ܘ ܙ ܚ \u070F','ܛ ܝ ܟ ܠ ܡ ܢ ܣ','ܥ ܦ ܨ ܩ ܪ ܫ ܬ \u0307'],'\u0730 \u0733 \u0736 \u073A \u073D',1,'syr2','ܐܳ'],
 syr2:['ܣܘܪܝܝܐ',['\u0730 \u0731 \u0732 \u0733 \u0734 \u0735 \u0736 \u0737 \u0738 \u0739 \u0303 \u0330','\u073A \u073B \u073C \u073D \u073E \u073F \u0740 \u0741 \u0742 \u0308 \u0307 \u0323 \u0331','܀ ܁ ܂ ܃ ܄ ܅ ܆ ܇ ܈ ܉ \u0304'],'',1,'syr','ܐ'],
 gez:['ግዕዝ',['ሀ ለ ሐ መ ሠ ረ ሰ ቀ ቈ በ','ተ ኀ ኈ ነ አ ከ ኰ ወ ዐ ዘ የ','ደ ገ ጐ ጠ ጰ ጸ ፀ ፈ ፐ'],'',0,'gez2','ቡ'],
 gez2:['ግዕዝ',['@forms','፡ ። ፣ ፤ ፥ ፦ ፧ ፨','፩ ፪ ፫ ፬ ፭ ፮ ፯ ፰ ፱ ፲'],'',0,'gez','ሀለ'],
 ka:['ქართული',['ა ბ გ დ ე ვ ზ თ ი კ ლ','მ ნ ო პ ჟ რ ს ტ უ ფ ქ','ღ ყ შ ჩ ც ძ წ ჭ ხ ჯ ჰ'],'',0,'ka2','Ⴀ'],
 ka2:['ႵႠႰႧႳႪႨ',['Ⴀ Ⴁ Ⴂ Ⴃ Ⴄ Ⴅ Ⴆ Ⴡ Ⴇ Ⴈ Ⴉ Ⴊ', 'Ⴋ Ⴌ Ⴢ Ⴍ Ⴎ Ⴏ Ⴐ Ⴑ Ⴒ Ⴣ Ⴓ Ⴔ', 'Ⴕ Ⴖ Ⴗ Ⴘ Ⴙ Ⴚ Ⴛ Ⴜ Ⴝ Ⴞ Ⴤ Ⴟ'],'|Ⴠ Ⴥ',0,'ka','ა'],
 grc:['Ἑλληνική',['ς ε ρ τ υ θ ι ο π','α σ δ φ γ η ξ κ λ','ζ χ ψ ω β ν μ'],'',0,'grc2','῾´'],
 grc2:['Ἑλληνική',['᾿ ῾ ´ ` ῀ ͺ ¨','\u0304 \u0306 · ; ’ ʹ ͵','ϝ ϛ ϙ ϟ ϡ ϳ'],'',0,'grc','αβ'],
 la:['Latina',['q w e r t y u i o p','a s d f g h j k l','z x c v b n m'],''],
 hy:['Հայերեն',['ա բ գ դ ե զ է ը թ ժ ի լ','խ ծ կ հ ձ ղ ճ մ յ ն շ ո','չ պ ջ ռ ս վ տ ր ց ւ փ ք'],'օ|ֆ',0,'hy2','՞«'],
 hy2:['Հայերեն',['՛ ՜ ՞ ՟ ՚ ՙ','։ ՝ ֊ « » և','ﬓ ﬔ ﬕ ﬖ ﬗ'],'',0,'hy','աբ'],
 ar:['العربية',['ض ص ث ق ف غ ع ه خ ح ج','ش س ي ب ل ا ت ن م ك ط','ئ ء ؤ ر ى ة و ز ظ د ذ'],'',1,'ar2','ـَ'],
 ar2:['العربية',['\u064E \u064F \u0650 \u0652 \u0651 \u064B \u064C \u064D','\u0670 \u0653 \u0654 \u0655 ٱ آ أ إ','، ؛ ؟ ٭ ـ'],'',1,'ar','اب'],
 he:['עברית',['א ב ג ד ה ו ז ח ט','י כ ך ל מ ם נ ן ס','ע פ ף צ ץ ק ר ש ת'],'',1,'he2','אָ'],
 he2:['עברית',['\u05B7 \u05B8 \u05B6 \u05B5 \u05B4 \u05B9 \u05BB \u05B0','\u05B2 \u05B1 \u05B3 \u05BC \u05C1 \u05C2 \u05BF','־ ׳ ״ ׃'],'',1,'he','אב'],
 cu:['словѣньскꙑ',['й ц у к е н г ш щ з х ъ','ф ы в а п р о л д ж э ѣ','я ч с м и т ь б ю і ѵ ѳ'],'|ѧ ѡ',0,'cu2','ѫ́:','cu3','Ⰰ'],
 cu2:['словѣньскꙑ',['ѣ і ї ѵ ѳ ѡ ѿ ѕ ꙁ ꙋ ѹ ꙑ','ѧ ѫ ѩ ѭ ꙗ ѥ ѯ ѱ ҁ ꙇ ѻ ꙍ','\u0483 \u0487 \u0484 \u0301 \u0300 \u0486 \u0485 \u0311 ё'],'',0,'cu','АБ'],
 cu3:['ⱄⰾⱁⰲⱑⱀⱐⱄⰽⱏⰹ',['ⰰ ⰱ ⰲ ⰳ ⰴ ⰵ ⰶ ⰷ ⰸ ⰹ ⰻ ⰼ','ⰽ ⰾ ⰿ ⱀ ⱁ ⱂ ⱃ ⱄ ⱅ ⱆ ⱇ ⱈ','ⱋ ⱌ ⱍ ⱎ ⱏ ⱐ ⱑ ⱓ ⱔ ⱘ ⱚ ⱛ'],'ⱉ|ⱗ ⱙ',0,null,null,'cu','АБ'],
 cop:['Ⲙⲉⲧⲣⲉⲙⲛⲭⲏⲙⲓ',['ⲁ ⲃ ⲅ ⲇ ⲉ ⲍ ⲏ ⲑ ⲓ ⲕ ⲗ','ⲙ ⲛ ⲝ ⲟ ⲡ ⲣ ⲥ ⲧ ⲩ ⲫ','ⲭ ⲯ ⲱ ϣ ϥ ϧ ϩ ϫ ϭ ϯ'],'',0,'cop2','⳾'],
 cop2:['Ⲙⲉⲧⲣⲉⲙⲛⲭⲏⲙⲓ',['\u0300 \u0305 \u2CEF \u2CF0 \u2CF1 \u0304 \u0307 \u0308','⳹ ⳺ ⳻ ⳼ ⳽ ⳾ ⳿ ·',''],'',0,'cop','ⲁⲃ']};
const gezE=()=>{const q=KQ(),a=q.selectionStart??q.value.length,c=q.value.slice(0,a).slice(-1),x=c?c.charCodeAt(0):0;return String.fromCharCode(((x>=0x1200&&x<=0x137F)?x&~7:0x1200)+4)};
const kBase=l=>l.replace(/[23]$/,'');
const GLT={'ⰰ':'a','ⰱ':'b','ⰲ':'v','ⰳ':'g','ⰴ':'d','ⰵ':'e','ⰶ':'ž','ⰷ':'ʒ','ⰸ':'z','ⰹ':'ï','ⰻ':'i','ⰼ':'ǵ','ⰽ':'k','ⰾ':'l','ⰿ':'m','ⱀ':'n','ⱁ':'o','ⱂ':'p','ⱃ':'r','ⱄ':'s','ⱅ':'t','ⱆ':'u','ⱇ':'f','ⱈ':'x','ⱉ':'ō','ⱋ':'št','ⱌ':'c','ⱍ':'č','ⱎ':'š','ⱏ':'ŭ','ⱐ':'ĭ','ⱑ':'ě','ⱓ':'ju','ⱔ':'ę','ⱘ':'ǫ','ⱚ':'θ','ⱛ':'ü','ⱗ':'ję','ⱙ':'jǫ'};
const kGl=c=>GLT[c]?`<span class="gl">${c}<small>${GLT[c]}</small></span>`:null;
const gezForms=()=>{const q=KQ(),a=q.selectionStart??q.value.length,c=q.value.slice(0,a).slice(-1),x=c?c.charCodeAt(0):0,b=(x>=0x1200&&x<=0x137F)?x&~7:0x1200;const o=[];for(let k=0;k<8;k++){const ch=String.fromCharCode(b+k);if(/\p{L}/u.test(ch))o.push(ch)}return o};

const kbEx=l=>l==='tr'?(trCfg.syr==='alt'?'ʔ ʕ':'ʾ ʿ'):KBL[l][2];
const KBO=['tr','syr','gez','ka','grc','hy','ar','he','cop','cu'];
const KDIA={'᾿':'\u0313','῾':'\u0314','´':'\u0301','`':'\u0300','῀':'\u0342','ͺ':'\u0345','¨':'\u0308'};
const kMark=c=>!!KDIA[c]||/^\p{M}$/u.test(c);
/* огласовка на клавише — крупно, на линии (татвиль) почти во всю ширину клавиши, без согласной */
/* знак рисуется на холсте: линия во всю ширину, знак крупно над ней (надстрочный) или под ней (подстрочный); размер — от шрифта Noto Sans Syriac */
const VKC={};let VKF=0;
function vkInk(c){/* знак рисуется на пробном холсте и обрезается по чернилам — одинаково во всех браузерах */const S=320,o=document.createElement('canvas');o.width=S;o.height=S;const g=o.getContext('2d',{willReadFrequently:true});
  g.font="120px 'Noto Sans Syriac','Noto Sans',serif";g.fillStyle='#000';g.fillText(' '+c,110,200);const d=g.getImageData(0,0,S,S).data;let x0=S,y0=S,x1=-1,y1=-1;
  for(let y=0;y<S;y++)for(let x=0;x<S;x++)if(d[(y*S+x)*4+3]>40){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y}return x1<0?null:{o,x0,y0,x1,y1,above:(y0+y1)/2<200-30}}
function vkImg(c){if(VKC[c])return VKC[c];if(!VKF){const z=vkInk('ܳ');if(!z)return null;VKF=32/(z.y1-z.y0+1)}const k=vkInk(c);if(!k)return null;
  const W=180,H=110,ly=H*.5,gap=6,cv=document.createElement('canvas');cv.width=W;cv.height=H;const g=cv.getContext('2d');
  g.strokeStyle='#777';g.lineWidth=4;g.lineCap='round';g.beginPath();g.moveTo(10,ly);g.lineTo(W-10,ly);g.stroke();
  let w=(k.x1-k.x0+1)*VKF,h=(k.y1-k.y0+1)*VKF;const f=Math.min(1,(W-24)/w,(ly-gap-4)/h);w*=f;h*=f;const x=(W-w)/2,y=k.above?ly-gap-h:ly+gap;
  g.globalAlpha=.8;g.drawImage(k.o,k.x0,k.y0,k.x1-k.x0+1,k.y1-k.y0+1,x,y,w,h);g.globalAlpha=1;return VKC[c]=cv.toDataURL()}
const vkey=c=>{const u=vkImg(c);return u?`<img class="vki" src="${u}" alt="${c}">`:`<span class="vk"> ${c}</span>`};
if(document.fonts&&document.fonts.load)document.fonts.load("40px 'Noto Sans Syriac'",'ܐܰ').then(()=>{for(const k in VKC)delete VKC[k];VKF=0;if(typeof renderKb==='function'&&$('#kbp')&&!$('#kbp').hidden)renderKb()}).catch(()=>{});
const kLab=(c,l)=>c==='\u070F'?'<span class="sam" title="U+070F">\u070F\u0721\u072A</span>':KDIA[c]?c:/^\p{M}$/u.test(c)?(/[\u0600-\u074F]/.test(c)||kBase(l)==='syr'?vkey(c):'\u25CC'+c):c;
function kbKeys(str,gez,l){return str?str.split(' ').map(c=>`<button type="button" class="${kMark(c)?'dm':''}${/^[ʾʿʔʕ]$/.test(c)?' ap':''}" ${gez?'data-g':'data-c'}="${c}">${kGl(c)||kLab(c,l)}</button>`).join(''):''}
function kbType(c){const q=KQ();c=KDIA[c]||c;if(kMark(c)){const a=q.selectionStart??q.value.length;if(!a)return;q.value=q.value.slice(0,a)+c+q.value.slice(a);const pre=q.value.slice(0,a+c.length).normalize('NFC');q.value=pre+q.value.slice(a+c.length);q.setSelectionRange(pre.length,pre.length);kDeb()}else insert(c)}
function kbBack(){const q=KQ(),a=q.selectionStart??q.value.length,b=q.selectionEnd??a;if(a!==b||!a){backspace();return}const d=[...q.value.slice(0,a).normalize('NFD')];d.pop();const pre=d.join('').normalize('NFC');q.value=pre+q.value.slice(a);q.setSelectionRange(pre.length,pre.length);kDeb()}
const PK={
 he:{')':'א','(':'ע',a:'א',b:'ב',g:'ג',d:'ד',h:'ה',v:'ו',z:'ז',x:'ח',y:'ט',i:'י',k:'כ',l:'ל',m:'מ',n:'נ',s:'ס',e:'ע',p:'פ',c:'צ',q:'ק',r:'ר',w:'ש',t:'ת',j:'י',u:'ו',o:'ע',f:'פ'},
 syr:{')':'ܐ',"'":'ܐ','(':'ܥ','"':'ܥ',b:'ܒ',g:'ܓ',d:'ܕ',h:'ܗ',w:'ܘ',z:'ܙ',x:'ܚ',T:'ܛ',y:'ܝ',k:'ܟ',l:'ܠ',m:'ܡ',n:'ܢ',s:'ܣ',S:'ܫ',p:'ܦ',c:'ܨ',q:'ܩ',r:'ܪ',t:'ܬ',v:'ܫ',f:'ܦ',a:'\u0730',A:'\u0733',o:'\u0733',e:'\u0736',i:'\u073A',u:'\u073D',j:'\u0304','-':'\u0331',':':'\u0308','=':'\u070F','~':'\u0303','_':'\u0330','`':'\u0307'},
 ar:{')':'ا','(':'ع',a:'ا',b:'ب',t:'ت',T:'ث',j:'ج',x:'ح',X:'خ',d:'د',D:'ذ',r:'ر',z:'ز',s:'س',S:'ش',c:'ص',C:'ض',y:'ط',Y:'ظ',g:'غ',f:'ف',q:'ق',k:'ك',l:'ل',m:'م',n:'ن',h:'ه',w:'و',W:'ؤ',i:'ي',"'":'ء',I:'ئ',A:'ى',H:'ة',e:'ع',u:'و',o:'ع',v:'و',p:'ب'},
 ka:{a:'ა',b:'ბ',g:'გ',d:'დ',e:'ე',v:'ვ',z:'ზ',T:'თ',i:'ი',k:'კ',l:'ლ',m:'მ',n:'ნ',o:'ო',p:'პ',J:'ჟ',r:'რ',s:'ს',t:'ტ',u:'უ',f:'ფ',q:'ქ',R:'ღ',y:'ყ',S:'შ',C:'ჩ',c:'ც',Z:'ძ',w:'წ',W:'ჭ',x:'ხ',j:'ჯ',h:'ჰ'},
 hy:{a:'ա',b:'բ',g:'գ',d:'դ',e:'ե',E:'է',z:'զ',Z:'ժ',y:'յ',Y:'ը',i:'ի',l:'լ',L:'ղ',x:'խ',c:'ծ',C:'ց',k:'կ',K:'ք',h:'հ',D:'ձ',m:'մ',n:'ն',s:'ս',S:'շ',o:'ո',O:'օ',q:'չ',Q:'ճ',p:'պ',P:'փ',j:'ջ',R:'ռ',r:'ր',v:'վ',t:'տ',T:'թ',w:'ւ',f:'ֆ'},
 cop:{a:'ⲁ',b:'ⲃ',g:'ⲅ',d:'ⲇ',e:'ⲉ',z:'ⲍ',E:'ⲏ',T:'ⲑ',i:'ⲓ',k:'ⲕ',l:'ⲗ',m:'ⲙ',n:'ⲛ',X:'ⲝ',o:'ⲟ',p:'ⲡ',r:'ⲣ',s:'ⲥ',t:'ⲧ',u:'ⲩ',f:'ⲫ',x:'ⲭ',P:'ⲯ',w:'ⲱ',S:'ϣ',F:'ϥ',H:'ϧ',h:'ϩ',j:'ϫ',c:'ϭ',q:'ϯ',y:'ⲩ',v:'ⲃ'},
 gez:{h:'ሀ',l:'ለ',H:'ሐ',m:'መ',S:'ሠ',r:'ረ',s:'ሰ',q:'ቀ',Q:'ቈ',b:'በ',t:'ተ',x:'ኀ',X:'ኈ',n:'ነ',')':'አ',k:'ከ',K:'ኰ',w:'ወ','(':'ዐ',z:'ዘ',y:'የ',d:'ደ',g:'ገ',G:'ጐ',T:'ጠ',P:'ጰ',c:'ጸ',D:'ፀ',f:'ፈ',p:'ፐ'}};
const PKT={L:'ł',Z:'ʒ',E:'ə'},PKTB={')':'ʾ','(':'ʿ'};
const PGV={a:0,u:1,i:2,A:3,e:4,o:6};
const PKL={};for(const [L,m] of Object.entries(PK)){PKL[L]={};for(const [k,v] of Object.entries(m))if(!PKL[L][v])PKL[L][v]=k}
const PCR=[['KeyQ','KeyW','KeyE','KeyR','KeyT','KeyY','KeyU','KeyI','KeyO','KeyP','BracketLeft','BracketRight'],['KeyA','KeyS','KeyD','KeyF','KeyG','KeyH','KeyJ','KeyK','KeyL','Semicolon','Quote','Backslash'],['KeyZ','KeyX','KeyC','KeyV','KeyB','KeyN','KeyM','Comma','Period','Slash']];
const PCN=c=>({BracketLeft:'[',BracketRight:']',Semicolon:';',Quote:"'",Backslash:'\\',Comma:',',Period:'.',Slash:'/',Backquote:'`'})[c]||(/^Key/.test(c)?c.slice(3).toLowerCase():/^Digit/.test(c)?c.slice(5):c);
const CUP={Backslash:'ѣ',Slash:'і',Digit1:'ѵ',Digit2:'ѳ',Digit3:'ѧ',Digit4:'ѡ',Digit5:'ѫ',Digit6:'ѯ',Digit7:'ѱ',Digit8:'ѕ',Digit9:'ꙋ',Digit0:'ѿ'};
const isAux=l=>kBase(l)!==l;
function auxMap(l){const [, rows,,rtl]=KBL[l],m={};rows.forEach((r,i)=>{if(!r||r==='@forms'||!PCR[i])return;let ks=r.split(' ').filter(Boolean);if(rtl)ks=ks.reverse();ks.forEach((c,j)=>{if(PCR[i][j])m[PCR[i][j]]=c})});return m}
function gezVow(k){const o=PGV[k],q=KQ(),a=q.selectionStart??q.value.length,pc=a?q.value.charCodeAt(a-1):0;
  if(pc>=0x1200&&pc<=0x137F&&(pc&7)===5){const tg=(pc&~7)+o;if([0x1249,0x124E,0x124F,0x12B1,0x12B6,0x12B7,0x1289,0x128E,0x128F,0x1291,0x1296,0x1297].includes(tg))return true;q.value=q.value.slice(0,a-1)+String.fromCharCode((pc&~7)+o)+q.value.slice(a);q.setSelectionRange(a,a);kDeb()}else insert(String.fromCharCode(0x12A0+o));return true}
const GEZ2N={Digit1:'፩',Digit2:'፪',Digit3:'፫',Digit4:'፬',Digit5:'፭',Digit6:'፮',Digit7:'፯',Digit8:'፰',Digit9:'፱',Digit0:'፲'},
 GEZ2P={Semicolon:'፡',Period:'።',Comma:'፣',Quote:'፤',Slash:'፥',BracketLeft:'፦',BracketRight:'፨'},GEZ2Q='፧',GEZVK=['a','u','i','⇧a','e','','o',''];
function physOn(){if(COARSE||$('#kbp').hidden)return false;const l=kbLang;return isAux(l)||l==='cu'||l==='tr'||!!PK[l]}
function physType(e){if(!physOn())return false;const l=kbLang,k=e.key;
  if(l==='gez2'){if(e.key==='?'){kbType(GEZ2Q);return true}if(!e.shiftKey&&(GEZ2N[e.code]||GEZ2P[e.code])){kbType(GEZ2N[e.code]||GEZ2P[e.code]);renderKb();return true}if(e.key in PGV){gezVow(e.key);renderKb();return true}return false}
  if(isAux(l)){if(e.shiftKey)return false;const c=auxMap(l)[e.code];if(!c)return false;kbType(c);return true}
  if(l==='cu'){const c=CUP[e.code];if(!c||e.shiftKey)return false;insert(c);return true}
  if(l==='tr'){const c=PKTB[e.key]?PKTB[e.key]:e.shiftKey&&/^Key[A-Z]$/.test(e.code)?PKT[e.code.slice(3)]:null;if(!c)return false;insert(c);return true}
  if([...k].length!==1)return false;
  if(l!=='gez'){const c=PK[l][k];if(!c)return false;insert(c);return true}
  if(k in PGV)return gezVow(k);
  const c=PK.gez[k];if(!c)return false;insert(String.fromCharCode(c.charCodeAt(0)+5));return true}
const BSI='<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M9 5h11v14H9l-6-7z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9l5 6M17 9l-5 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
function kbFit(){const k=$('#kb');if($('#kbp').hidden)return;const R=[...k.querySelectorAll('.kbr')];if(!R.length)return;const W=R[0].clientWidth||k.clientWidth,G=4;let u=60;if(W<120){k.style.removeProperty('--u');requestAnimationFrame(()=>{if(R[0].clientWidth>=120)kbFit()});return}
  for(const r of R){const B=[...r.querySelectorAll(':scope>button,:scope>.sh0,:scope>.kin>.kk')];const un=B.reduce((n,b)=>n+(b.classList.contains('sp')?7.6:b.classList.contains('sh')||b.classList.contains('shf')||b.classList.contains('sh0')?2.2:b.classList.contains('bs')||b.classList.contains('gl')?1.6:1),0);u=Math.min(u,(W-G*(B.length-1))/un)}
  if(!(u>=14))u=14;k.style.setProperty('--u',Math.floor(u*10)/10+'px');const sk=()=>{const kk=k.querySelector('.kbr .kk');if(kk)k.style.setProperty('--kw',kk.getBoundingClientRect().width+'px')};sk();requestAnimationFrame(sk)}
addEventListener('resize',()=>kbFit());
const PCK=c=>({BracketLeft:'[',BracketRight:']',Semicolon:';',Quote:"'",Backslash:'\\',Comma:',',Period:'.',Slash:'/'})[c]||c.slice(3).toLowerCase();
function kbRows(l){const [,rows]=KBL[l],L=kBase(l),M=PK[l];if(isAux(l)||!M)return null;
  const used=new Set(),F=[];for(const cs of PCR)for(const c of cs){const k=PCK(c);for(const kk of /^[a-z]$/.test(k)?[k,k.toUpperCase()]:[k]){const m=M[kk];if(m&&PKL[L][m]===kk&&!used.has(m)){used.add(m);F.push({c:m,k:kk===k?k:'⇧'+k})}}}
  for(const [kk,m] of Object.entries(M))if(!used.has(m)&&PKL[L][m]===kk&&!/^[a-zA-Z()]$/.test(kk)){used.add(m);F.push({c:m,k:kk})}
  const all=[...rows.join(' ').split(' '),...(KBL[l][2]||'').replace('|',' ').split(' ')].filter(x=>x&&x!=='@forms');for(const c of all)if(!used.has(c)&&/\p{L}/u.test(c)&&!(L==='he'&&/[ךםןףץ]/.test(c))){used.add(c);F.push({c,k:PKL[L][c]||''})}
  const N=F.length,n2=Math.max(1,Math.round((N+6.4)/3)),n1=Math.max(1,n2-2);return [F.slice(0,n1),F.slice(n1,n1+n2),F.slice(n1+n2)]}
function kbKey(o,l){return `<span class="kk"><button type="button" class="${kMark(o.c)?'dm':''}" data-c="${o.c}">${o.k?`<span class="pk">${esc(o.k)}</span>`:''}${kGl(o.c)||kLab(o.c,l)}</button></span>`}
let kbUp=false;
/* EKB_CFG.gezRow: верхняя строка эфиопской клавиатуры — обычно цифры и основная пунктуация, после согласной — её формы по порядкам */
const GEZTOP='፩ ፪ ፫ ፬ ፭ ፮ ፯ ፰ ፱ ፲ ፳ ፻',GEZPN='፡ ። ፣ ፤ ፥ ፦ ፧';
function gezTop(){const q=KQ();let ks;
  if(gezSel!=null&&q){const a=q.selectionStart??q.value.length,x=(q.value.slice(0,a).slice(-1)||' ').charCodeAt(0);
    if((x&~7)===gezSel){const o=[];for(let k=0;k<8;k++){const ch=String.fromCharCode(gezSel+k);if(/\p{L}/u.test(ch))o.push(ch)}
      ks=o.map(c=>`<span class="kk kf"><button type="button" data-c="${c}" data-r="1"><span class="pk">${(c.charCodeAt(0)&7)+1}</span>${c}</button></span>`)}}
  if(!ks)ks=GEZTOP.split(' ').map(c=>`<span class="kk kn"><button type="button" data-c="${c}">${c}</button></span>`);
  ks=ks.concat(GEZPN.split(' ').map(c=>`<span class="kk kp"><button type="button" data-c="${c}">${c}</button></span>`));
  return `<div class="kbr ktop"><div class="kin">${ks.join('')}</div></div>`}
/* EKB_CFG.syrRow: верхняя строка сирийской клавиатуры — после буквы огласовки, иначе пунктуация.
   Западная система: 1–5 надстрочные, Shift+1–5 подстрочные; восточная: 1–6 точечные огласовки; 6–9 (зап.) / 7–0 (вост.) — quššāyā, rukkākhā, seyāmē, linea occultans (подстрочная) */
const SYRW=['ܰ','ܳ','ܶ','ܺ','ܽ'],SYRWB=['ܱ','ܴ','ܷ','ܻ','ܾ'],SYRE=['ܲ','ܵ','ܸ','ܹ','ܼ','ܿ'],SYRX=['݁','݂','̈','̱'],SYRPN='܀ ܁ ܂ ܃ ܄ ܅ ܆ ܇ ܈ ܉';
let syrSel=false,syrEast=!!ls.get('lexkb_syrEast',false);
const syrLast=()=>{const q=KQ();if(!q)return '';const a=q.selectionStart??q.value.length;return q.value.slice(0,a).replace(/[\u0730-\u074A\u0308\u0304\u0307\u0323]+$/,'').slice(-1)};
const SYRLET=/[ܐ-ܯݍ-ݏ]/;
function syrKeys(){/* [метка клавиши, знак]: точка над буквой U+0307 (о над вавом, ж.р. над хе) и под буквой U+0323 — на своих цифрах */const K=[],DA='̇',DB='̣';
  /* одинаково в обеих системах: 6 / ⇧6 — точка над / под буквой, 7 / ⇧7 — quššāyā / rukkāḵā, 0 / ⇧0 — seyame / linea occultans */
  if(syrEast)K.push(['1','\u0732'],['2','\u0735'],['3','\u0738'],['⇧3','\u0739'],['4','\u073C'],['5','\u073F']);
  else{SYRW.forEach((v,i)=>K.push([String(i+1),v]));SYRWB.forEach((v,i)=>K.push(['⇧'+(i+1),v]))}
  K.push(['6',DA],['⇧6',DB],['7','\u0741'],['⇧7','\u0742'],['0','\u0308'],['⇧0','\u0331']);return K}
function syrTop(){let ks;const L=syrLast();
  const SYL={ru:['Зап.','Вост.'],en:['West','East'],de:['West','Ost'],fr:['Occ.','Or.'],it:['Occ.','Or.']}[(document.documentElement.lang||'en').slice(0,2)]||['West','East'];
  const sw=`<span class="kk kp ksys"><button type="button" class="fn" data-syrsys="1" title="${syrEast?'ܡܕܢܚܝܐ':'ܡܥܪܒܝܐ'}">${SYL[syrEast?1:0]}</button></span>`;
  if(syrSel&&SYRLET.test(L))ks=syrKeys().map(([k,v])=>`<span class="kk kf"><button type="button" data-c="${v}" title="${L}${v}"><span class="pk">${k}</span>${vkey(v)}</button></span>`);
  else ks=SYRPN.split(' ').map(c=>`<span class="kk kp"><button type="button" data-c="${c}">${c}</button></span>`);
  return `<div class="kbr ktop" dir="ltr"><div class="kin">${sw+ks.join('')}</div></div>`}
function syrAfter(){if(!EKB.syrRow||kBase(kbLang)!=='syr'||$('#kbp').hidden)return;const prev=syrSel;syrSel=SYRLET.test(syrLast());if(prev!==syrSel)renderKb()}
/* цифры на физической клавиатуре — выбор порядка (геэз 1–8) / огласовки (сирийский; Shift — подстрочные) */
function topDigit(e){const m=(e.code||'').match(/^(?:Digit|Numpad)([0-9])$/);if(!m)return false;const q=KQ();if(!q)return false;if(kBase(kbLang)==='syr')syrSel=SYRLET.test(syrLast());if(kBase(kbLang)==='gez'){const b=q.selectionStart??q.value.length,y=(q.value.slice(0,b).slice(-1)||' ').charCodeAt(0);gezSel=(y>=0x1200&&y<=0x135A&&/\p{L}/u.test(String.fromCharCode(y)))?(y&~7):null}const n=+m[1],d=n===0?10:n;
  if(kBase(kbLang)==='gez'&&gezSel!=null&&(!e.shiftKey||kbLang!=='gez2')&&d<=8){const a=q.selectionStart??q.value.length,x=(q.value.slice(0,a).slice(-1)||' ').charCodeAt(0);
    if((x&~7)!==gezSel)return false;const ch=String.fromCharCode(gezSel+d-1);if(!/\p{L}/u.test(ch))return true;q.value=q.value.slice(0,a-1)+ch+q.value.slice(a);q.setSelectionRange(a,a);kDeb();gezSel=null;renderKb();return true}
  if(EKB.syrRow&&kBase(kbLang)==='syr'&&syrSel){const lab=(e.shiftKey?'⇧':'')+String(n),k=syrKeys().find(x=>x[0]===lab);if(!k)return false;insert(k[1]);syrSel=SYRLET.test(syrLast());renderKb();return true}
  return false}
/* ряд порядков следует за курсором: щелчок, стрелки, выделение */
{let t=null;document.addEventListener('selectionchange',()=>{if(!KT||document.activeElement!==KT)return;clearTimeout(t);t=setTimeout(()=>{try{gezAfter()}catch(e){}},40)})}
function gezAfter(){syrAfter();if(!EKB.gezRow||kBase(kbLang)!=='gez'||$('#kbp').hidden)return;const q=KQ();if(!q)return;
  const a=q.selectionStart??q.value.length,x=(q.value.slice(0,a).slice(-1)||' ').charCodeAt(0),prev=gezSel;
  gezSel=(x>=0x1200&&x<=0x135A&&/\p{L}/u.test(String.fromCharCode(x)))?(x&~7):null;if(prev!==gezSel)renderKb()}
function kbNext(){const cur=kBase(kbLang),A1=KBL[cur][4],A2=KBL[cur][6];return kbLang===cur?A1:kbLang===A1&&A2?A2:cur}
function renderKb(){
  if($('#kbp').hidden)return;const k=$('#kb');
  if(!KBL[kbLang])kbLang='tr';
  const cur=kBase(kbLang),[nm,rows,,rtl,alt,albl,alt2,albl2]=KBL[kbLang],d=rtl?' dir="rtl"':'',xs=(kbEx(kbLang)||'').replace('|',' ').trim();
  const pr=kbRows(kbLang);let R;
  if(kbLang==='gez2'){const sp='<span class="kk kbsp" aria-hidden="true"></span>';
    R=[Object.entries(GEZ2N).map(([c,ch])=>kbKey({c:ch,k:PCN(c)},kbLang)),
       gezForms().map((c,j)=>`<span class="kk"><button type="button" data-c="${c}" data-r="1">${GEZVK[(c.charCodeAt(0))&7]?`<span class="pk">${GEZVK[(c.charCodeAt(0))&7]}</span>`:''}${c}</button></span>`),
       [sp,sp,sp,...Object.entries(GEZ2P).map(([c,ch])=>kbKey({c:ch,k:PCN(c)},kbLang)),kbKey({c:GEZ2Q,k:'?'},kbLang)]]}
  else if(pr)R=pr.map(r=>r.map(o=>kbKey(o,kbLang)));
  else{const am=isAux(kbLang)?auxMap(kbLang):null,lb={};if(am)for(const [c,ch] of Object.entries(am))lb[ch]=PCN(c);if(kbLang==='cu')for(const [c,ch] of Object.entries(CUP))lb[ch]=PCN(c);if(kbLang==='tr')for(const [c,ch] of Object.entries(PKT))lb[ch]='⇧'+c.toLowerCase();if(kbLang==='tr')for(const [c,ch] of Object.entries(PKTB))lb[ch]=c;
    R=rows.map(r=>r==='@forms'?gezForms().map(c=>`<span class="kk"><button type="button" data-c="${c}" data-r="1">${c}</button></span>`):(r?r.split(' ').filter(Boolean).map(c=>kbKey({c,s:null,k:lb[c]||''},kbLang)):[]));
    if(xs&&!isAux(kbLang)){const t=R[1].length<=R[2].length?1:2;R[t].push(...xs.split(' ').map(c=>kbKey({c,s:null,k:lb[c]||''},kbLang)))}}
  const A1=KBL[cur][4],A2=KBL[cur][6],nx=kbNext(),nl=nx===cur?(KBL[kbLang][5]||KBL[cur][0]):nx===A2?KBL[cur][7]:(cur==='gez'?gezE()+'፥':KBL[cur][5]);
  const shL=`<button type="button" class="fn shf${kbUp?' on':''}" data-shift="1" title="Shift"><span class="shk">⇧ Shift</span></button>`;
  const shR=A1?`<button type="button" class="fn sh" data-alt="${nx}" title="Shift ⇧"><span class="shl">${esc(nl)}</span><span class="shk">Shift ⇧</span></button>`:'<span class="sh0"></span>';
  let h=R.map((r,i)=>`<div class="kbr"><div class="kin"${pr?'':d}${i===0||i===2?` style="flex:${r.length} 1 0"`:''}>${r.join('')}</div>${i===0?`<button type="button" class="fn bs" style="flex:2 1 0;max-width:none" data-bs="1" title="${esc(I.bksp.replace('⌫','').trim())}">${BSI}</button>`:''}</div>`).join('');
  if(EKB.gezRow&&kBase(kbLang)==='gez'&&kbLang!=='gez2')h=gezTop()+h;
  if(EKB.syrRow&&kBase(kbLang)==='syr'&&kbLang!=='syr2')h=syrTop()+h;
  h=h.replace(/(<div class="kbr">)(?![\s\S]*<div class="kbr">)/,'$1'+shL).replace(/<\/div><\/div>$/,'</div>'+shR+'</div>');
  h+=`<div class="kbr k4"><button type="button" class="fn gl" data-a="gl" title="🌐"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" fill="none" stroke="currentColor" stroke-width="1.8"/></svg><span>${esc(cur==='tr'?'Translit':cur==='cu'?'Slav.':lname(cur))}</span></button><button type="button" class="fn sp" data-c=" " title="${esc(I.space)}"><bdi>${esc(nm)}</bdi></button><button type="button" class="fn ar" data-mv="-1" title="←">←</button><button type="button" class="fn ar" data-mv="1" title="→">→</button></div>`;
  k.innerHTML=h;k.dir='ltr';k.dataset.l=kBase(kbLang);k.classList.toggle('up',kbUp);kbFit();
}

function insert(c){const q=KQ();if(!q)return;const a=q.selectionStart??q.value.length,b=q.selectionEnd??a;q.value=q.value.slice(0,a)+c+q.value.slice(b);q.setSelectionRange(a+c.length,a+c.length);kDeb()}
function backspace(){const q=KQ();if(!q)return;const a=q.selectionStart??q.value.length,b=q.selectionEnd??a;if(a!==b){q.value=q.value.slice(0,a)+q.value.slice(b);q.setSelectionRange(a,a)}else if(a>0){const s=[...q.value.slice(0,a)];s.pop();const p=s.join('');q.value=p+q.value.slice(a);q.setSelectionRange(p.length,p.length)}kDeb()}
/* ===== визуальный курсор: ← и → всегда ведут влево и вправо по экрану, буква за буквой (буква вместе со своими огласовками),
   в сирийском, иврите, арабском и в смешанной строке; Shift — выделение так же. Курсор не прыгает: позиция на экране запоминается. ===== */
const VC_R=/[\p{Script=Syriac}\p{Script=Arabic}\p{Script=Hebrew}\p{Script=Thaana}]/u,VC_M=/[\p{M}‍]/u,VC_L=/[\p{L}\p{N}]/u;
function visGeo(q){const v=q.__raw?q.__raw():q.value,n=v.length,cs=getComputedStyle(q),m=document.createElement('div');
  for(const p of ['fontFamily','fontSize','fontWeight','fontStyle','fontVariant','fontFeatureSettings','letterSpacing','wordSpacing','lineHeight','textTransform','textIndent','tabSize','paddingTop','paddingRight','paddingBottom','paddingLeft','borderTopWidth','borderRightWidth','borderBottomWidth','borderLeftWidth','boxSizing','direction','textAlign','unicodeBidi'])m.style[p]=cs[p];
  const qr=q.getBoundingClientRect();Object.assign(m.style,{position:'fixed',left:'0',top:'0',visibility:'hidden',borderStyle:'solid',width:qr.width+'px',whiteSpace:q.tagName==='TEXTAREA'?'pre-wrap':'pre',overflowWrap:'break-word',wordBreak:cs.wordBreak});
  const t=document.createTextNode(v+'​');m.appendChild(t);document.body.appendChild(m);const R=document.createRange(),pr=cs.direction==='rtl';
  const sd=k=>{const c=v[k];return VC_R.test(c)?1:VC_L.test(c)?-1:0},dirAt=j=>{const s=sd(j);if(s)return s>0;let a=0,b=0;for(let k=j-1;k>=0&&v[k]!=='\n';k--){a=sd(k);if(a)break}for(let k=j+1;k<n&&v[k]!=='\n';k++){b=sd(k);if(b)break}return a&&a===b?a>0:pr};
  const mr=m.getBoundingClientRect(),x0=pr?mr.right-parseFloat(cs.paddingRight)-parseFloat(cs.borderRightWidth):mr.left+parseFloat(cs.paddingLeft)+parseFloat(cs.borderLeftWidth);
  const rectOf=(a,b)=>{R.setStart(t,a);R.setEnd(t,b);const rs=[...R.getClientRects()].filter(r=>r.height>0);return rs[0]||null},C=[];
  const empty=j=>{const r=rectOf(j,j+1);if(r)C.push({k0:j,k1:j,xL:x0,xR:x0,y:Math.round(r.top+r.height/2),e:1})};
  let j=0;while(j<n){const ch=v[j];if(ch==='\n'){if(j===0||v[j-1]==='\n')empty(j);j++;continue}
    let k=j+1;if(/[\ud800-\udbff]/.test(ch))k++;while(k<n&&VC_M.test(v[k]))k++;
    if(ch!=='‎'&&ch!=='‏'){const r=rectOf(j,k);if(r&&r.width>=0.5)C.push({k0:j,k1:k,xL:r.left,xR:r.right,y:Math.round(r.top+r.height/2),rtl:dirAt(j)})}j=k}
  if(n===0||v[n-1]==='\n')empty(n);
  m.remove();return {C,v,pr}}
const vcL=c=>c.e?c.k0:c.rtl?c.k1:c.k0,vcR=c=>c.e?c.k0:c.rtl?c.k0:c.k1;
const vcRaw=(q,k)=>{if(!q.__raw)return k;const r=q.__raw();let i=0,c=0;while(i<r.length&&(c<k||r[i]==='‎')){if(r[i]!=='‎')c++;i++}return i};
const vcCln=(q,G,k)=>q.__raw?k-(G.v.slice(0,k).match(/‎/g)||[]).length:k;
/* где на экране стоит курсор в позиции p (сырой индекс): сначала запомненное место, потом — край предыдущей буквы */
function vcPos(q,G,p,cl){if(q.__vp===cl&&q.__vv===G.v&&q.__vx!=null)return {x:q.__vx,y:q.__vy};
  /* начало и конец строки — у её края на экране (как после Home / End) */
  {const st=p===0||G.v[p-1]==='\n',en=p===G.v.length||G.v[p]==='\n';if(st!==en){const L=G.C.filter(c=>!c.e&&(st?c.k0>=p:c.k1<=p)&&!G.v.slice(Math.min(p,c.k0),Math.max(p,c.k1)).includes('\n'));
    if(L.length){const y=st?L.reduce((a,c)=>c.k0<a.k0?c:a).y:L.reduce((a,c)=>c.k1>a.k1?c:a).y,M=L.filter(c=>Math.abs(c.y-y)<4),left=(st&&!G.pr)||(en&&G.pr);
      return {x:left?Math.min(...M.map(c=>c.xL)):Math.max(...M.map(c=>c.xR)),y}}}}
  let c=G.C.find(c=>!c.e&&c.k1===p);if(c)return {x:c.rtl?c.xL:c.xR,y:c.y};c=G.C.find(c=>c.k0===p);if(c)return {x:c.e?c.xL:c.rtl?c.xR:c.xL,y:c.y};
  c=G.C.find(c=>c.k0<p&&c.k1>p);return c?{x:(c.xL+c.xR)/2,y:c.y}:null}
function visTo(q,cl,d,G){G=G||visGeo(q);if(!G.C.length)return null;const p=vcRaw(q,cl),cur=vcPos(q,G,p,cl);if(!cur)return null;
  const same=c=>Math.abs(c.y-cur.y)<4,line=G.C.filter(same),ys=[...new Set(G.C.map(c=>c.y))].sort((a,b)=>a-b);let r=null;
  const mid=c=>(c.xL+c.xR)/2;
  if(d==='L'){let b=null;for(const c of line){if(c.e)continue;if(mid(c)<cur.x-0.5&&(!b||mid(c)>mid(b)))b=c}
    if(b)r={i:vcL(b),x:b.xL,y:b.y};else{const ny=G.pr?ys.find(y=>y>cur.y+3):[...ys].reverse().find(y=>y<cur.y-3);if(ny!=null){const L=G.C.filter(c=>Math.abs(c.y-ny)<4);const m=L.reduce((a,c)=>!a||c.xR>a.xR?c:a,null);r={i:vcR(m),x:m.xR,y:m.y}}}}
  else{let b=null;for(const c of line){if(c.e)continue;if(mid(c)>cur.x+0.5&&(!b||mid(c)<mid(b)))b=c}
    if(b)r={i:vcR(b),x:b.xR,y:b.y};else{const ny=G.pr?[...ys].reverse().find(y=>y<cur.y-3):ys.find(y=>y>cur.y+3);if(ny!=null){const L=G.C.filter(c=>Math.abs(c.y-ny)<4);const m=L.reduce((a,c)=>!a||c.xL<a.xL?c:a,null);r={i:vcL(m),x:m.xL,y:m.y}}}}
  if(r){r.raw=r.i;r.i=vcCln(q,G,r.i)}return r}
function vcSet(q,a,b,dir,to){if(document.activeElement!==q)q.focus({preventScroll:true});
  /* в смешанной строке ставим курсор точно у той буквы, куда пришли (до или после скрытой метки LRM), — без «невидимых» шагов */
  if(to&&to.raw!=null&&q.__setRaw&&a===b)q.__setRaw(to.raw,to.raw,dir);else q.setSelectionRange(a,b,dir);if(to){q.__vp=to.i;q.__vx=to.x;q.__vy=to.y;q.__vv=q.__raw?q.__raw():q.value}}
function visCaret(q,d){if(!q)return;const G=visGeo(q);
  if(q.selectionStart!==q.selectionEnd){/* выделение — свернуть к его левому или правому краю на экране */const s=q.selectionStart,e=q.selectionEnd,A=vcPos(q,G,vcRaw(q,s),-1),Z=vcPos(q,G,vcRaw(q,e),-1);
    let c=d==='R'?e:s;if(A&&Z&&Math.abs(A.y-Z.y)<4)c=(d==='R')===(A.x>Z.x)?s:e;const P=c===s?A:Z;vcSet(q,c,c,'none',P?{i:c,x:P.x,y:P.y}:null);return}
  const to=visTo(q,q.selectionStart,d,G);if(to)vcSet(q,to.i,to.i,'none',to)}
function caret(d){visCaret(KQ(),d)}
/* ===== смешанная строка (латиница + сирийский): выделение как в обычном тексте слева направо — сплошной полосой по экрану =====
   выделенное — буквы, чьи середины лежат между началом и концом полосы; удаление, замена набором, копирование и вырезание работают с ними */
function vsOn(q){return !!q.__raw}
function vsClear(q){if(q&&q.__vs){q.__vs=null;q.classList.remove('vsel');const b=document.getElementById('vsBand');if(b)b.hidden=true}}
function vsSel(q,G){const v=q.__vs;if(!v)return [];const a=Math.min(v.ax,v.fx),b=Math.max(v.ax,v.fx);return G.C.filter(c=>!c.e&&Math.abs(c.y-v.y)<4&&(c.xL+c.xR)/2>a&&(c.xL+c.xR)/2<b).sort((x,y)=>x.k0-y.k0)}
function vsDraw(q){let b=document.getElementById('vsBand');if(!b){b=document.createElement('div');b.id='vsBand';b.style.cssText='position:fixed;pointer-events:none;background:rgba(56,132,255,.32);border-radius:2px;z-index:5';document.body.appendChild(b)}
  const v=q.__vs;if(!v||v.ax===v.fx){b.hidden=true;return}const r=q.getBoundingClientRect(),cs=getComputedStyle(q),G=visGeo(q),C=G.C.find(c=>Math.abs(c.y-v.y)<4);const lh=C?C.y:0;
  const h=parseFloat(cs.fontSize)*1.35,x1=Math.min(v.ax,v.fx)+r.left-q.scrollLeft,x2=Math.max(v.ax,v.fx)+r.left-q.scrollLeft,yc=r.top+(C?C.y:r.height/2);
  Object.assign(b.style,{left:x1+'px',width:(x2-x1)+'px',top:(yc-h/2)+'px',height:h+'px'});b.hidden=false}
function vsText(q){const G=visGeo(q),S=vsSel(q,G);return S.map(c=>G.v.slice(c.k0,c.k1)).join('').replace(/‎/g,'')}
function vsDelete(q){const G=visGeo(q),S=vsSel(q,G);if(!S.length){vsClear(q);return null}const v=G.v;let out='',k=0;for(const c of S){out+=v.slice(k,c.k0);k=c.k1}out+=v.slice(k);
  const at=vcCln(q,G,S[0].k0);vsClear(q);q.value=out.replace(/‎/g,'');q.setSelectionRange(at,at);q.__vp=null;return at}
function vsShift(q,d){const G=visGeo(q);const foc=q.selectionStart;if(!q.__vs){const P=vcPos(q,G,vcRaw(q,foc),foc);if(!P)return;q.__vs={ax:P.x,fx:P.x,y:P.y}}
  const to=visTo(q,foc,d,G);if(!to)return;q.__vs.fx=to.x;q.__vs.y=to.y;q.__setRaw(to.raw,to.raw,'none');q.__vp=to.i;q.__vx=to.x;q.__vy=to.y;q.__vv=q.__raw();q.classList.add('vsel');vsDraw(q)}
document.addEventListener('keydown',e=>{const q=e.target;if(!q||!q.__vs)return;
  if(e.key==='Backspace'||e.key==='Delete'){e.preventDefault();e.stopImmediatePropagation();vsDelete(q);q.dispatchEvent(new Event('input',{bubbles:true}));return}
  if(e.key.length===1&&!e.ctrlKey&&!e.metaKey&&!e.altKey){vsDelete(q);return}/* сам набор вставит браузер на месте удалённого */
  if((e.metaKey||e.ctrlKey)&&(e.key==='c'||e.key==='x')){const t=vsText(q);try{navigator.clipboard.writeText(t)}catch(_){}e.preventDefault();e.stopImmediatePropagation();if(e.key==='x'){vsDelete(q);q.dispatchEvent(new Event('input',{bubbles:true}))}return}
  if(e.key==='Shift'||((e.key==='ArrowLeft'||e.key==='ArrowRight')&&e.shiftKey&&!e.metaKey))return;vsClear(q)},true);
for(const ev of ['mousedown','blur'])document.addEventListener(ev,e=>{if(e.target&&e.target.__vs)vsClear(e.target)},true);
addEventListener('scroll',()=>{const q=document.activeElement;if(q&&q.__vs)vsDraw(q)},true);addEventListener('resize',()=>{const q=document.activeElement;if(q&&q.__vs)vsDraw(q)});
/* край строки на экране: side 'L' / 'R' — левый или правый край текущей строки; 'S' / 'E' — начало / конец по направлению абзаца */
function visEdge(q,side,ext){if(!q)return;const G=visGeo(q);if(!G.C.length){q.setSelectionRange(0,0);return}if(side==='S')side=G.pr?'R':'L';if(side==='E')side=G.pr?'L':'R';
  const back=q.selectionDirection==='backward',anc=back?q.selectionEnd:q.selectionStart,foc=back?q.selectionStart:q.selectionEnd,cur=vcPos(q,G,vcRaw(q,foc),foc)||{y:G.C[0].y};
  const L=G.C.filter(c=>Math.abs(c.y-cur.y)<4);if(!L.length)return;const c=side==='L'?L.reduce((a,c)=>c.xL<a.xL?c:a):L.reduce((a,c)=>c.xR>a.xR?c:a);
  const to={i:vcCln(q,G,side==='L'?vcL(c):vcR(c)),x:side==='L'?c.xL:c.xR,y:c.y};if(!ext)vcSet(q,to.i,to.i,'none',to);else if(to.i<anc)vcSet(q,to.i,anc,'backward',to);else vcSet(q,anc,to.i,'forward',to)}
/* Home / End и Cmd+← / Cmd+→ в полях с письмом справа налево */
document.addEventListener('keydown',e=>{const q=e.target;if(!q||!(q.tagName==='TEXTAREA'||(q.tagName==='INPUT'&&/^(text|search|)$/i.test(q.getAttribute('type')||''))))return;if(e.altKey||e.ctrlKey||!VC_R.test(q.value))return;
  let s=null;if(!e.metaKey&&(e.key==='Home'||e.key==='End'))s=e.key==='Home'?'S':'E';else if(e.metaKey&&(e.key==='ArrowLeft'||e.key==='ArrowRight'))s=e.key==='ArrowLeft'?'L':'R';if(!s)return;
  e.preventDefault();e.stopImmediatePropagation();visEdge(q,s,e.shiftKey)},true);
/* физические стрелки ← → (и Shift — выделение) в полях с письмом справа налево */
document.addEventListener('keydown',e=>{if((e.key!=='ArrowLeft'&&e.key!=='ArrowRight')||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;const q=e.target;
  if(!q||!(q.tagName==='TEXTAREA'||(q.tagName==='INPUT'&&/^(text|search|)$/i.test(q.getAttribute('type')||''))))return;if(!VC_R.test(q.value))return;
  e.preventDefault();e.stopImmediatePropagation();const d=e.key==='ArrowRight'?'R':'L';if(!e.shiftKey){if(q.__vs){const v=q.__vs,G=visGeo(q),xx=d==='L'?Math.min(v.ax,v.fx):Math.max(v.ax,v.fx);vsClear(q);/* свернуть выделение к его краю */const C=G.C.filter(c=>!c.e&&Math.abs(c.y-v.y)<4);const c=C.reduce((a,c)=>{const ex=d==='L'?c.xL:c.xR;return !a||Math.abs(ex-xx)<Math.abs(a.ex-xx)?{c,ex}:a},null);if(c){const raw=d==='L'?vcL(c.c):vcR(c.c);vcSet(q,vcCln(q,G,raw),vcCln(q,G,raw),'none',{i:vcCln(q,G,raw),raw,x:c.ex,y:c.c.y})}return}visCaret(q,d);return}
  if(vsOn(q)){vsShift(q,d);return}
  const back=q.selectionDirection==='backward',anc=back?q.selectionEnd:q.selectionStart,foc=back?q.selectionStart:q.selectionEnd,to=visTo(q,foc,d);if(!to)return;
  const sv=[q.__vp,q.__vx,q.__vy];if(to.i<anc)vcSet(q,to.i,anc,'backward',to);else vcSet(q,anc,to.i,'forward',to)},true);
/* щелчок мышью или правка текста — забыть запомненное место курсора */
for(const ev of ['mousedown','input'])document.addEventListener(ev,e=>{const q=e.target;if(q&&'__vp' in q)q.__vp=null},true);
$('#kb').addEventListener('mousedown',e=>{if(e.target.closest('button'))e.preventDefault()});
$('#kb').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
  if(b.dataset.k){kbLang=b.dataset.k;gezBase=null;renderKb();return}
  if(b.dataset.alt){kbLang=b.dataset.alt;gezBase=null;renderKb();return}
  if(b.dataset.shift){kbUp=!kbUp;renderKb();return}
  if(b.dataset.syrsys){syrEast=!syrEast;ls.set('lexkb_syrEast',syrEast);renderKb();return}
  if(b.dataset.a==='gl'){const m=$('#kb .lmenu');if(m){m.remove();return}const cur=kBase(kbLang);b.insertAdjacentHTML('afterend',`<div class="lmenu">${KBO.map(l=>`<button type="button" data-k="${l}" class="${l===cur?'on':''}"><bdi>${esc(KBL[l][0])}</bdi><span>${esc(l==='tr'?'':l==='cu'?'Slav.':(EKL.includes(l)?lname(l):''))}</span></button>`).join('')}</div>`);return}
  if(b.dataset.mv){caret(b.dataset.mv==='-1'?'L':'R');return}
  if(b.dataset.r){const q=KQ(),a=q.selectionStart??q.value.length,c=q.value.slice(0,a).slice(-1),x=c?c.charCodeAt(0):0;if(x>=0x1200&&x<=0x137F&&(x&~7)===(b.dataset.c.charCodeAt(0)&~7)){q.value=q.value.slice(0,a-1)+b.dataset.c+q.value.slice(a);q.setSelectionRange(a,a);kDeb()}else kbType(b.dataset.c);kbLang=kBase(kbLang);gezSel=null;renderKb();return}
  if(b.dataset.bs){kbBack();return}
  if(b.dataset.c!=null){if(kbUp&&b.closest('.kk')){const u=b.dataset.c.toUpperCase();kbUp=false;kbType(u);renderKb();return}kbType(b.dataset.c);gezAfter();if(kbLang==='gez'){const g=$('#kb .sh .shl');$('#kb').querySelectorAll('.sh .shl').forEach(x=>x.textContent=gezE()+'፥')}}
});
{let sh=null;document.addEventListener('keydown',e=>{if(e.key==='Shift'&&!e.repeat)sh=e.code;else sh=null},true);document.addEventListener('keyup',e=>{if(e.key!=='Shift'||sh!==e.code){sh=null;return}sh=null;if(COARSE||$('#kbp').hidden)return;const cur=kBase(kbLang),[,,,,alt,,alt2]=KBL[cur];if(e.code!=='ShiftRight'||!alt)return;kbLang=kbNext();gezBase=null;renderKb()},true)}

/* undo for the touch keyboard: a snapshot of the field before every key */
const KUNDO=new WeakMap();
function undoPush(){const q=KQ();if(!q)return;let a=KUNDO.get(q);if(!a)KUNDO.set(q,a=[]);const s={v:q.value,s:q.selectionStart,e:q.selectionEnd};const l=a[a.length-1];if(!l||l.v!==s.v)a.push(s);if(a.length>300)a.shift()}
function undoPop(){const q=KQ();if(!q)return;const a=KUNDO.get(q);if(!a||!a.length)return;let s=a.pop();while(s&&s.v===q.value&&a.length)s=a.pop();if(!s||s.v===q.value)return;q.value=s.v;if(document.activeElement!==q)q.focus({preventScroll:true});q.setSelectionRange(s.s,s.e);kDeb()}
const MKB_SYR_EXTRA=['̈','̱'];   /* seyame, linea occultans: on the main Syriac layer */
const MKBCTX=()=>true,BRKLEG=()=>(I.e_leg||I.bleg||'');
/* bracket layer of the touch keyboard (markup used in the entry text), with labels from the legend */
let mkbBr=false;
const BRP=[['{','}'],['[[',']]'],['⟨','⟩'],['⟦','⟧'],['(',')']];
function brkLabels(){const leg=String(BRKLEG()||''),o={};for(const[a,b]of BRP){const i=leg.indexOf(a+'…'+b);if(i<0)continue;const m=leg.slice(i+a.length+b.length+1).match(/^\s*[—–-]?\s*([^,;]+)/);if(m)o[a]=m[1].trim()}return o}
function brkHtml(){const L=brkLabels();return `<div class="brk">${BRP.map(([a,b])=>`<button type="button" data-a="br" data-o="${esc(a)}" data-z="${esc(b)}"><b>${esc(a)} … ${esc(b)}</b><small>${esc(L[a]||'')}</small></button>`).join('')}</div><div class="brk one">${BRP.flat().map(c=>`<button type="button" data-a="br1" data-s="${esc(c)}">${esc(c)}</button>`).join('')}<button type="button" data-a="br1" data-s=" " class="spc">␣</button><button type="button" class="bsk" data-a="bs" aria-label="⌫">⌫</button></div>`}
function brWrap(o,z){const q=KQ();if(!q)return;undoPush();const a=q.selectionStart??q.value.length,b=q.selectionEnd??a,v=q.value;q.value=v.slice(0,a)+o+v.slice(a,b)+z+v.slice(b);const p=a===b?a+o.length:b+o.length+z.length;q.setSelectionRange(p,p);kDeb()}
function mkbDraw(){mkbDraw0();if(mkbBr&&MKBCTX()){const t=$('#mkb .mtop');$('#mkb').innerHTML=(t?t.outerHTML:'')+brkHtml()}}
function mkbDraw0(){const [nm,rows,,rtl,alt,albl,alt2,albl2]=KBL[mkbL],ex=kbEx(mkbL),d=rtl?' dir="rtl"':'';const K=c=>`<button type="button" class="${kMark(c)?'dm':''}${/^[ʾʿʔʕ]$/.test(c)?' ap':''}" data-c="${c}">${kGl(c)||kLab(c,mkbL)}</button>`,ks=x=>x?x.split(' ').map(K).join(''):'';
  {const xs=ex?ex.replace('|',' ').trim().split(/\s+/).filter(Boolean):[],n=xs.length,cs=getComputedStyle($('#mkb')),kw=parseFloat(cs.getPropertyValue('--kw'))||34,fw=parseFloat(cs.getPropertyValue('--fw'))||46,g=parseFloat(cs.getPropertyValue('--g'))||5,R0=(alt?fw+g:0)+(alt2?kw*1.3+2+g:0),Sk=k=>Math.max(fw+k*(kw+g),R0+(n-k)*(kw+g)-(alt||alt2?0:g));const Dk=k=>Math.abs(fw+k*(kw+g)-(R0+(n-k)*(kw+g)-(alt||alt2?0:g)));let h=n;for(let k=n;k>=0;k--)if(Dk(k)<Dk(h)-8)h=k;const SW=Sk(h),WL=fw+h*(kw+g),WR=Math.max(0,R0+(n-h)*(kw+g)-(alt||alt2?0:g));
  $('#mkb').innerHTML=mkbTop()+rows.map((r,i)=>`<div class="r"><div class="ks"${d}>${r==='@forms'?gezForms().map(c=>`<button type="button" data-c="${c}" data-r="1">${c}</button>`).join(''):ks(i===1&&mkbL==='syr'?MKB_SYR_EXTRA[0]+' '+r+' '+MKB_SYR_EXTRA[1]:r)}</div>${i===2?'<button type="button" class="f bs" data-a="bs" aria-label="⌫"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M9 5h11v14H9l-6-7z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9l5 6M17 9l-5 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button>':''}</div>`).join('')+`<div class="r rb" style="--L:${WL}px;--R:${WR}px"><div class="sl"><button type="button" class="f" data-a="gl" aria-label="🌐"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button>${xs.slice(0,h).map(K).join('')}</div><button type="button" class="sp" data-c=" "><bdi>${esc(nm)}</bdi>${(()=>{const b=kBase(mkbL),c=b==='cu'?'Slav.':EKL.includes(b)?lname(b):'';return c?'<span style="margin-inline-start:.35em">('+esc(c)+')</span>':''})()}</button><div class="sr">${xs.slice(h).map(K).join('')}${alt?`<button type="button" class="alt${kBase(mkbL)==='gez'?' gzk':''}" data-a="alt" aria-label="${esc(albl)}">${esc(mkbL==='gez'?gezE()+'፥':albl)}</button>`:''}${alt2?`<button type="button" class="alt wide" data-a="alt2" aria-label="${esc(albl2)}"><span class="gl">${esc(albl2)}<small style="color:inherit;opacity:.85">${alt2==='cu3'?(UIL==='ru'?'Глаг':'Glag'):(UIL==='ru'?'Кир':'Cyr')}</small></span></button>`:''}</div></div>`}}
function mkbAct(b){if(!b)return;if(b.dataset.a!=='gl'&&b.dataset.a!=='pick')$('#mkb .lmenu')?.remove();b.classList.add('tap');setTimeout(()=>b.classList.remove('tap'),120);const q=KQ();if(!q)return;if(document.activeElement!==q)q.focus({preventScroll:true});
  if(b.dataset.a==='undo'){undoPop();return}
  if(b.dataset.a==='brt'){mkbBr=!mkbBr;mkbDraw();return}
  if(b.dataset.a==='br'){brWrap(b.dataset.o,b.dataset.z);return}
  if(b.dataset.a==='br1'){undoPush();insert(b.dataset.s);return}
  
  if(b.dataset.a==='enter'){if(q.tagName==='TEXTAREA'){undoPush();insert('\n');q.dispatchEvent(new Event('input',{bubbles:true}))}else{const F=[...document.querySelectorAll(EKB.fields)],k=F.indexOf(q);if(k>=0&&F[k+1])F[k+1].focus()}return}
  if(b.dataset.a==='bs'||b.dataset.c!=null)undoPush();
  if(b.dataset.a==='mv'){caret(b.dataset.d);return}
  if(b.dataset.a==='hide'){mkbOff(true);return}
  if(b.dataset.a==='gl'){const m=$('#mkb .lmenu');if(m){m.remove();return}const cur=kBase(mkbL);$('#mkb').insertAdjacentHTML('beforeend',`<div class="lmenu">${KBO.map(l=>`<button type="button" data-a="pick" data-l="${l}" class="${l===cur?'on':''}"><bdi>${esc(KBL[l][0])}</bdi><span>${esc(l==='tr'?'':l==='cu'?'Slav.':(EKL.includes(l)?lname(l):''))}</span></button>`).join('')}</div>`);return}
  if(b.dataset.a==='pick'){mkbL=b.dataset.l;mkbDraw();return}
  if(b.dataset.a==='alt'){mkbL=KBL[mkbL][4];mkbDraw();return}
  if(b.dataset.a==='alt2'){mkbL=KBL[mkbL][6];mkbDraw();return}
  if(b.dataset.a==='bs'){kbBack();gezUpd();return}
  if(b.dataset.r){const q=KQ(),a=q.selectionStart??q.value.length,c=q.value.slice(0,a).slice(-1),x=c?c.charCodeAt(0):0;if(x>=0x1200&&x<=0x137F&&(x&~7)===(b.dataset.c.charCodeAt(0)&~7)){q.value=q.value.slice(0,a-1)+b.dataset.c+q.value.slice(a);q.setSelectionRange(a,a);kDeb()}else kbType(b.dataset.c);mkbL=kBase(mkbL);mkbDraw();return}
  if(b.dataset.c!=null)kbType(b.dataset.c);gezUpd()}
function gezUpd(){if(mkbL!=='gez')return;const k=$('#mkb .gzk');if(k)k.textContent=gezE()+'፥'}
let mkbT=0;
let spX=null;
$('#mkb').addEventListener('touchstart',e=>{e.preventDefault();mkbT=Date.now();const t=e.changedTouches[0],b=document.elementFromPoint(t.clientX,t.clientY)?.closest('#mkb button');if(b&&b.classList.contains('sp')){spX=t.clientX;b.classList.add('tap');return}mkbAct(b)},{passive:false});
$('#mkb').addEventListener('touchend',e=>{if(spX==null)return;const dx=e.changedTouches[0].clientX-spX;spX=null;$('#mkb .sp')?.classList.remove('tap');if(Math.abs(dx)>30){const c=kBase(mkbL),n=KBO.length;mkbL=KBO[(KBO.indexOf(c)+(dx<0?1:n-1))%n];mkbDraw()}else{undoPush();kbType(' ')}},{passive:true});
$('#mkb').addEventListener('pointerdown',e=>e.preventDefault());
$('#mkb').addEventListener('mousedown',e=>e.preventDefault());
$('#mkb').addEventListener('click',e=>{if(Date.now()-mkbT<800)return;mkbAct(e.target.closest('button'))});

const ARW=d=>`<button type="button" class="mvb" data-a="mv" data-d="${d}" aria-label="${d==='L'?'←':'→'}">${d==='L'?'◀':'▶'}</button>`;
function mkbTop(){return `<div class="mtop"><button type="button" class="mvb ue" data-a="undo" aria-label="↶"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M9 14 4 9l5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 9h10a6 6 0 0 1 0 12h-3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button><button type="button" class="mvb ue brt${mkbBr?' on':''}" data-a="brt" aria-label="{ }">{ }</button><span class="sep"></span><span class="mvs">${ARW('L')}${ARW('R')}</span><span class="sep"></span><button type="button" class="mvb ue" data-a="enter" aria-label="↵"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M20 5v7a3 3 0 0 1-3 3H5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path d="m9 11-4 4 4 4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button><button type="button" class="lnk" data-a="hide">${esc(I.kbClose)}</button></div>`}
const kbFld=x=>!!(x&&x.matches&&x.matches(EKB.sel)&&KBL[x.lang]);
const EKBV='1.42';
const kbTop=()=>`<span>${esc(I.kbd)} · ${esc(lname(kBase(kbLang)==='tr'?'tr':kBase(kbLang)))} <small style="opacity:.45">kb ${EKBV}${EKB.syrRow||EKB.gezRow?'':' · no-top'}</small></span><button type="button" class="lnk" data-kx="1">${esc(I.kbClose)}</button>`;
function kbOpen(x){KT=x;const l=x.lang;if(kBase(kbLang)!==l){kbLang=l;gezBase=null}$('#kbp').hidden=false;$('#kbh').innerHTML=kbTop();renderKb();markKb();kbScroll()}
function kbOff(){$('#kbp').hidden=true;markKb()}
let mkbNo=new WeakSet();   /* fields where the user switched to the system keyboard */
function mkbOn(x){KT=x;mkbNo.delete(x);x.inputMode='none';const l=x.lang;if(kBase(mkbL)!==l)mkbL=l;mkbDraw();const k=$('#mkb');k.hidden=false;document.body.classList.add('mkbo');document.documentElement.style.setProperty('--mkbh',k.offsetHeight+'px');markKb();kbScroll()}
function mkbOff(sys){const k=$('#mkb');k.hidden=true;document.body.classList.remove('mkbo');if(sys&&KT){mkbNo.add(KT);KT.inputMode='';KT.blur();setTimeout(()=>KT&&KT.focus(),50)}markKb()}
function markKb(){const on=COARSE?!$('#mkb').hidden:!$('#kbp').hidden;document.querySelectorAll('.kbb').forEach(b=>b.classList.toggle('on',on&&b.parentNode.querySelector('input,textarea')===KT))}
function kbScroll(){requestAnimationFrame(()=>{if(!KT)return;const r=KT.getBoundingClientRect(),p=COARSE?$('#mkb'):$('#kbp'),kh=p.hidden?innerHeight:p.getBoundingClientRect().top;if(r.bottom>kh-16||r.top<0)(EKB.scroller&&$(EKB.scroller)||window).scrollBy({top:r.bottom-(kh-80),behavior:'smooth'})})}
document.addEventListener('focusin',e=>{const x=e.target;if(!x.closest||x.closest('#kbp,#mkb'))return;
  if(kbFld(x)){KT=x;if(COARSE){if(!mkbNo.has(x))mkbOn(x);return}if(!$('#kbp').hidden)kbOpen(x);return}
  if(x.matches('input,textarea,select,[contenteditable]')){if(COARSE)mkbOff();else kbOff()}});
document.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||e.isComposing||!KT||e.target!==KT)return;if(topDigit(e)){e.preventDefault();return}if(physType(e)){e.preventDefault();gezAfter()}});
$('#kbh').addEventListener('mousedown',e=>{if(e.target.closest('button'))e.preventDefault()});
$('#kbh').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.mv){caret(b.dataset.mv==='-1'?'L':'R');return}if(b.dataset.kx){kbOff();if(KT)KT.focus({preventScroll:true})}});
addEventListener('resize',()=>{if(!$('#mkb').hidden){mkbDraw();document.documentElement.style.setProperty('--mkbh',$('#mkb').offsetHeight+'px')}});

if(EKB.kbb){document.addEventListener('mousedown',e=>{if(e.target.closest&&e.target.closest('.kbb[data-kb]'))e.preventDefault()});
  document.addEventListener('click',e=>{const k=e.target.closest&&e.target.closest('.kbb[data-kb]');if(!k)return;const inp=k.parentNode.querySelector('input,textarea');if(!inp)return;
    if(COARSE){if(!$('#mkb').hidden&&KT===inp){mkbOff(true);return}inp.blur();mkbOn(inp);inp.focus({preventScroll:true});return}
    if(!$('#kbp').hidden&&KT===inp){kbOff();inp.focus();return}kbOpen(inp);inp.focus({preventScroll:true})})}
/* ввод с системной раскладки, вставка, перемещение курсора — обновить верхнюю строку */
document.addEventListener('input',e=>{if(KT&&e.target===KT)gezAfter()});document.addEventListener('keyup',e=>{if(KT&&e.target===KT&&/^(Arrow|Home|End|Page|Backspace|Delete)/.test(e.key))gezAfter()});document.addEventListener('mouseup',e=>{if(KT&&e.target===KT)setTimeout(gezAfter,0)});
