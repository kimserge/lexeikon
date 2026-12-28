import sys, numpy as np
from PIL import Image
def analyse(f,top=.03):
    im=np.array(Image.open('full/t1_%04d.png'%f).convert('L')); h,w=im.shape; ink=im<110
    cs=ink[int(.15*h):int(.95*h)].sum(0); mid=int(.4*w)+int(np.argmax(cs[int(.4*w):int(.6*w)]))
    K=100; c=np.cumsum(np.vstack([np.zeros((1,w),int),ink.astype(int)]),0); full=np.zeros_like(ink); full[:h-K]=(c[K:h]-c[:h-K])>=K-4
    c2=np.cumsum(np.vstack([np.zeros((K,w),int),full.astype(int)]),0); rule=(c2[K:K+h]-c2[:h])>0
    rule=rule|np.roll(rule,2,1)|np.roll(rule,-2,1); ink=ink&~rule
    out={}
    for name,(a,b) in (('a',(int(.03*w),mid-12)),('b',(mid+12,int(.97*w)))):
        cp=ink[int(.1*h):int(.96*h),a:b].sum(0); xs=np.where(cp>0.02*h)[0]; x0,x1=a+xs[0],a+xs[-1]
        sub=ink[:,x0:x1+1]; rp=sub.sum(1).astype(float)
        rs=np.convolve(rp,np.ones(5)/5,'same'); on=rs>45
        L=[];y=int(top*h)
        while y<h:
            if on[y]:
                y2=y
                while y2<h and on[y2]: y2+=1
                if y2-y>=10:
                    n=max(1,round((y2-y)/56)) if y2-y>78 else 1
                    for i in range(n): L.append((y+(y2-y)*i//n, y+(y2-y)*(i+1)//n))
                y=y2
            else: y+=1
        res=[]
        for y0,y1 in L:
            row=sub[y0+3:y1-3].sum(0) if y1-y0>12 else sub[y0:y1].sum(0); xi=np.where(row>0)[0]
            if not len(xi): continue
            lx=xi[0]
            for x in xi:
                if (row[x:x+14]>0).sum()>=6: lx=x;break
            res.append([y0,y1,int(lx)])
        # local baseline
        lx=np.array([r[2] for r in res]); 
        for i,r in enumerate(res):
            nb=np.sort(lx[max(0,i-7):i+8]); base=nb[1] if len(nb)>2 else nb[0]
            r.append(int(r[2]-base))
        out[name]=(int(x0),int(x1),res)
    return w,h,out
if __name__=='__main__':
    w,h,o=analyse(int(sys.argv[1]))
    for n,(x0,x1,res) in o.items():
        I=[(a,d) for a,b,l,d in res if 30<d<110]
        print(n,x0,x1,'lines',len(res),'indents',len(I)); print('  ',[a for a,d in I]); print('   far',[(a,d) for a,b,l,d in res if d>=110])
