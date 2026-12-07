import re,glob,json,os,shutil
R='/home/claude/lexeikon'; P='/home/claude/collexeikon/projects/dict-check'
os.makedirs(P+'/img',exist_ok=True)
S=1.2; LH=32
out=['# ColLexEikôn — проверка словарей: сомнительные чтения (?Lê)',
'# Gismondi, Linguae syriacae grammatica et chrestomathia cum glossario (1900), глоссарий с. 3–67',
'# Каждая строка — одна строка источника с пометкой сомнения; заголовок колонки — словарная статья.',
'# (?) — после сомнительного слова. ✓ — чтение верно (пометки снимаются) · правка текста — исправление · ? — сомнение остаётся',
'@title Проверка словарей — Gismondi: сомнительные чтения','@lang syr']
lay={};pages=set();n=0;seen={};refs=[]
for f in sorted(glob.glob(f'{R}/tools/gis/src/p*.txt')):
    p=int(re.search(r'p(\d+)',f).group(1)); L=open(f).read().split('\n')
    scan=json.load(open(f'{R}/tools/gis/scan/g{p:04d}.json'))
    rows=[]
    i=0
    while i<len(L):
        if not L[i].startswith('= '): i+=1; continue
        hw=L[i][2:].split(' | ')[0]; j=i+1; body=[]
        while j<len(L) and not L[j].startswith('= '):
            if L[j].strip(): body.append((j+1,L[j]))
            j+=1
        fr=scan.get(f'{hw}|{p}',[])
        if fr and any('?Lê' in t for _,t in body):
            pg,c=fr[0].split(':'); x0,y0,x1,y1=map(int,c.split(','))
            npr=max(1,round((y1-y0)/LH)); nb=len(body)
            dl=[(k,ln,t) for k,(ln,t) in enumerate(body) if '?Lê' in t]
            for m,(k,ln,t) in enumerate(dl):
                idx=min(npr-1,int(k*npr/nb))
                y=(y0+4+LH/2+idx*LH)*S
                pre,_,rest=t.partition(' ')
                words=[w for w in re.findall(r'(\S+?)\(\?Lê\)',rest)]
                col=hw+(f' ({m+1})' if len(dl)>1 else '')
                while (pg,col) in seen: col+="'"
                seen[(pg,col)]=1
                rows.append((pg,y,col,rest.replace('(?Lê)','(?)'),f'{p}:{ln}:{pre}',words,(x0,x1)))
        i=j
    for pg,y,col,txt,ref,words,(x0,x1) in sorted(rows,key=lambda r:(r[0],r[6][0]>300,r[1])):
        pages.add(pg)
        out+=['',f'@page img/{pg}.webp',f'@folio Gismondi p. {int(pg[1:])}',f'@col {col}',txt]
        lay[f'img/{pg}.webp|{col}']={'x0':round(x0*S)-6,'x1':round(x1*S)+6,'ys':[round(y)],'lh':40}
        n+=1
        refs.append({'ref':ref,'o':txt})
open(P+'/text.txt','w').write('\n'.join(out)+'\n')
json.dump(lay,open(P+'/layout.json','w'),ensure_ascii=False,indent=1)
json.dump(refs,open(P+'/refs.json','w'),ensure_ascii=False,indent=0)
for pg in sorted(pages): shutil.copy(f'{R}/data/gis-scan/{pg}.webp',f'{P}/img/{pg}.webp')
print(n,len(pages))
