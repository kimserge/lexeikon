"""Dozy, Supplément aux dictionnaires arabes (1881) -> data/dozy.json (+ scans).
src/pNNNN.txt (printed page NNNN of vol. I):
  '@L3 HW<TAB>text'   main entry starting on band 3 of the left column (R = right column)
  '> form | text'     word of the root (sub-entry)
  '& text'            continuation of the previous line (text running over a column or page break)
  '+ text'            new paragraph of the main entry (e.g. a verb stem: '+ {IV} …')
  {Siglum loc}        source reference (grey, technical); {(berb.)} language label; {V} verb stem
  _x_                 italic in the book (printed upright in LexEikôn)
bands/T1_<pdfpage>_<L|R>.json  text-line bands (tools/dozy/heads.py), 600 dpi.
"""
import re,glob,json,os,sys,subprocess
H=re.compile(r'[ً-ْٰ]')
OFF={1:42}            # pdf page = printed page + OFF[vol]
ROOT=os.path.dirname(os.path.abspath(__file__)); REPO=os.path.dirname(os.path.dirname(ROOT))
LOC=r'(?:\s*(?:[IVX]+,\s*)?(?:p\.\s*)?\d+(?:\s?[a-f](?![a-zé]))?(?:,\s*(?:l\.\s*)?\d+(?:\s?[a-f](?![a-zé]))?)*(?:\s+a f\.)?)?'
STEM={'II','III','IV','V','VI','VII','VIII','IX','X','XI'}
def inl(s):
    s=re.sub(r'_([^_]+)_',r'\1',s)
    def br(m):
        a,loc=m.group(1),m.group(2)
        if a.startswith('(') or a==')' or a in STEM: return '\x02'+a+'\x03'+loc
        return '\x0b'+a+loc+'\x0c'
    return re.sub(r'\{([^}]*)\}('+LOC+')',br,s)
def senses(t): return [x for x in inl(t).split(' — ')]
AR1=r'[\u0621-\u0652\u0670\u0671\u067e\u0686\u06a4\u06af]{2,}(?:⟨\?⟩)?'
def variants(line):
    """'\x06مُوَرَّب\x07 ou مُوَرَّبِى _…_' -> the second spelling after «ou»/«et» is a form too"""
    m=re.match(r'^(\x06[^\x07]*\x07)((?:\s*,?\s*\x02(?:et|ou)\x03 \x06[^\x07]*\x07)*)',line)
    pre=''
    if line.startswith('\ue050'): pre,line='\ue050',line[1:]
    m=re.match(r'^(\x06[^\x07]*\x07)((?:\s*,?\s*\x02(?:et|ou)\x03 \x06[^\x07]*\x07)*)',line)
    if not m: return pre+line
    head,rest=pre+line[:m.end()],line[m.end():]
    while True:
        v=re.match(r'^(\s*,?\s*)(et|ou) ('+AR1+r')(?=$|[\s,.;:(])',rest)
        if not v: break
        head+=v.group(1)+'\x02'+v.group(2)+'\x03 \x06'+v.group(3)+'\x07'; rest=rest[v.end():]
    return head+rest

def key(h): return H.sub('',h).replace('ّ','').replace('⟨?⟩','').strip()
def bands(vol,pdfp,c):
    return json.load(open(os.path.join(ROOT,'bands','T%d_%d_%s.json'%(vol,pdfp,c))))
E=[];starts=[]
for f in sorted(glob.glob(os.path.join(ROOT,'src','p*.txt'))):
    pg=int(f[-8:-4]); vol=1
    for l in open(f,encoding='utf-8').read().split('\n'):
        if not l.strip(): continue
        if l.startswith('& '):
            T=[x for x in E if x['end'] is None][-1]
            S=senses(l[2:]); last=T['lines'][-1]; pre='\uE050' if last.startswith('\uE050') else ''
            if S[0]: T['lines'][-1]=last+' '+S[0]
            T['lines']+=[pre+x for x in S[1:]]; continue
        if l.startswith('+ '):
            E[-1]['lines']+=senses(l[2:]); continue
        if l.startswith('> '):
            a,b=l[2:].split(' | ',1); S=senses(b)
            E[-1]['lines'].append(variants('\x06'+a+'\x07'+('' if S[0].startswith(('.',',')) else ' ')+S[0]))
            E[-1]['lines']+=[''+x for x in S[1:]]
            continue
        m=re.match(r'@([LR])(\d+)(?:-(\d+))?(\^?) ',l)
        if not m: sys.exit('no band mark: '+l[:40])
        l=l[m.end():]; hw,t=(l.split('\t',1)+[''])[:2]
        S=senses(t) if t.strip() else ['']
        first=variants('\x06'+hw+'\x07'+('' if not S[0] or S[0].startswith(('.',',')) else ' ')+S[0])
        E.append({'hw':key(hw),'pg':pg,'vol':vol,'start':(vol,pg,m.group(1),int(m.group(2))),'end':int(m.group(3)) if m.group(3) else None,'up':bool(m.group(4)),'lines':[first]+S[1:]})
# scan fragments: from an entry's first band to the band before the next entry
def order(vol,pg,c,i): return (vol,pg,0 if c=='L' else 1,i)
for k,e in enumerate(E):
    a=e['start']; nx=[x for x in E[k+1:] if x['end'] is None]; b=nx[0]['start'] if nx else None
    fr=[]; vol,pg,c,i=a
    while True:
        try: J=bands(vol,pg+OFF[vol],c)
        except FileNotFoundError: break
        B=J['bands']; W=J['W']
        j0=i; j1=len(B); stop=False
        if b and (b[0],b[1],b[2])==(vol,pg,c) and b[3]>j0: j1=b[3]; stop=True
        if e['end'] is not None and (vol,pg,c)==a[:3]: j1=e['end']; stop=True
        if b and (b[0],b[1])==(vol,pg) and c=='R' and b[2]=='L': stop=True
        if j1>j0:
            y0=B[j0][0]-12-(150 if e.get('up') and not fr else 0); y1=B[j1-1][1]+12
            fr.append('d%d%04d:%d,%d,%d,%d'%(vol,pg,max(0,J['x0']*1000//W-(25 if c=='L' else 8)),y0*1000//W,J['x1']*1000//W,y1*1000//W))
        if stop: break
        if c=='L': c='R'
        else: pg+=1; c='L'
        i=0
        if not b and pg>e['pg']: break
    e['scan']=';'.join(fr); e['pgs']=sorted({int(x[2:6]) for x in fr})
out=[]
for e in E:
    t='\n'.join(e['lines'])+'\n\x0bp. %s\x0c\x12%s\x13'%('%d–%d'%(e['pgs'][0],e['pgs'][-1]) if len(e['pgs'])>1 else e['pg'],e['scan'])
    out.append([e['hw'],t])
json.dump({'id':'b-dozy','name':'Dozy, Supplément aux dictionnaires arabes','lang':'ar','entries':out},open(os.path.join(REPO,'data','dozy.json'),'w'),ensure_ascii=False,separators=(',',':'))
print(len(out),'entries')
# scans: 1200 px wide webp per printed page
if '--scans' in sys.argv:
    pdf=sys.argv[sys.argv.index('--scans')+1]; os.makedirs(os.path.join(REPO,'data','dozy-scan'),exist_ok=True)
    for vol,pg in sorted({(e['vol'],p) for e in E for p in e['pgs']}):
        dst=os.path.join(REPO,'data','dozy-scan','d%d%04d.webp'%(vol,pg))
        if os.path.exists(dst): continue
        subprocess.run(['pdftoppm','-f',str(pg+OFF[vol]),'-l',str(pg+OFF[vol]),'-scale-to-x','1200','-scale-to-y','-1','-png','-singlefile',pdf,'/tmp/dz'],check=True)
        from PIL import Image; Image.open('/tmp/dz.png').convert('RGB').save(dst,'WEBP',quality=72)
