# recompute S (scan fragment) lines of ths-src from detected paragraph indents
import sys,re,glob,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from indents import analyse
SRC='/home/claude/collexeikon/lexeikon/ths-src'
PAGES=[(543,'r1057',.35,{'a':[2951],'b':[1670,1970]}),(544,'r1059',.068,{})]
PAGES+=[(f,'r%d'%(1057+2*(f-543)),.068,{}) for f in ()]
segs=[]  # list of ('start'|'pre', rid, box)
for f,rid,top,skip in PAGES:
    w,h,o=analyse(f,top)
    T=lambda v:int(round(v*1000/w))
    for c in 'ab':
        x0,x1,res=o[c]; st=[a for a,b,l,d in res if 30<d<110 and a not in skip.get(c,[])]
        res=[r for r in res if r[1]-r[0]>=20]; first=res[0][0]; last=res[-1][1]
        bx=lambda ya,yb:'%s:%d,%d,%d,%d'%(rid,T(x0-22),T(ya-9),T(x1+18),T(yb-3))
        if not st or st[0]-first>15: segs.append(('pre',bx(first,(st[0]-6) if st else last+8)))
        for i,y in enumerate(st): segs.append(('start',bx(y,(st[i+1]-6) if i+1<len(st) else last+8)))
        print(f,c,'starts',len(st))
arts=[]
for p in sorted(glob.glob(SRC+'/c*.txt')):
    L=open(p,encoding='utf8').read().split('\n'); arts+=[(p,i) for i,l in enumerate(L) if l.startswith('= ')]
boxes=[];
for kind,b in segs:
    if kind=='start': boxes.append([b])
    elif boxes: boxes[-1].append(b)
print('articles',len(arts),'boxes',len(boxes))
assert len(arts)==len(boxes)
files={}
for (p,i),b in zip(arts,boxes): files.setdefault(p,[]).append((i,b))
for p,lst in files.items():
    L=open(p,encoding='utf8').read().split('\n'); k=0
    out=[];cur=None;q=dict(lst)
    for i,l in enumerate(L):
        if i in q: cur=q[i]
        if l.startswith('S '): l='S '+';'.join(cur)
        out.append(l)
    open(p,'w',encoding='utf8').write('\n'.join(out))
