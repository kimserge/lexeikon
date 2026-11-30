from PIL import Image;import numpy as np,sys
def segment(path):
    im=np.array(Image.open(path).convert('L'));H,W=im.shape
    d=im<150
    # gutter: find vertical rule near middle
    def run(x):
        c=d[:,x];best=cur=0
        for v in c:
            cur=cur+1 if v else 0;best=max(best,cur)
        return best
    rr=[(run(x),x) for x in range(int(W*.42),int(W*.58))]
    gx=max(rr)[1]
    res=[]
    # text starts right under the running head (its height varies from page to page): first full-width line
    rf=d[:,int(W*.01):int(W*.99)].sum(1);top=int(H*.085);y=int(H*.01)
    while y<int(H*.12) and rf[y]<=10: y+=1
    if y<int(H*.12):
        while y<int(H*.14) and rf[y]>3: y+=1
        if y<int(H*.14): top=y+2
    for x0,x1 in [(int(W*.008),gx-4),(gx+5,int(W*.992))]:
        rs=d[:,x0:x1].sum(1);lines=[];inl=False
        for y in range(top,int(H*.985)):
            if rs[y]>3 and not inl: inl=True;s=y
            elif rs[y]<=3 and inl:
                inl=False
                if y-s>6: lines.append([s,y])
        L=[]
        for s,e in lines:
            cs=d[s:e,x0:x1].sum(0)
            # the column rule: a thin solid stroke at the left edge followed by a gap (a bold letter stem has no gap)
            k=0
            while k<8 and cs[k]==0: k+=1
            w=0
            while k+w<len(cs) and cs[k+w]>=0.8*(e-s): w+=1
            if 0<w<=4 and k+w+2<len(cs) and cs[k+w]==0 and cs[k+w+1]==0: cs[:k+w]=0
            xs=np.where(cs>2)[0]
            if not len(xs):continue
            if xs[-1]-xs[0]<60:continue   # skip tiny (signature marks)
            L.append([s,e,int(xs[0])+x0])
        ys=np.array([l[0] for l in L],float);xs=np.array([l[2] for l in L],float)
        r=np.array([xs[i]-np.median(xs[max(0,i-6):i+7]) for i in range(len(L))])
        starts=[i for i in range(0,len(L)) if r[i]<-8]   # line 0 is text too (the running head is above the crop)
        # runs of one-line entries ('X — см. Y.') have no outdent against their neighbours: a line at the column's
        # margin starts an entry when ordinary lines of the column are indented (local skew allowed via a window)
        for i in range(len(L)):
            w=xs[max(0,i-12):i+13]; m=np.percentile(w,10); ind=np.median(w)
            if ind-m>12 and xs[i]<=m+4 and i not in starts: starts.append(i)
        starts.sort()
        res.append(dict(x0=x0,x1=x1,lines=L,starts=starts))
    return W,H,gx,res
if __name__=='__main__':
    W,H,gx,R=segment(sys.argv[1]);print(W,H,gx)
    for c in R: print(len(c['lines']),[c['lines'][i][0] for i in c['starts']])
