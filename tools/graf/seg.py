"""Graf: page segmentation. usage: seg.py P [P2...] -> prints entry-start lines; saves page image for reading"""
import sys, subprocess, numpy as np, json, os
from PIL import Image
D='/home/claude/graf_in'
def render(P):
    f=f'{D}/r{P:03d}.png'
    if not os.path.exists(f):
        subprocess.run(['ddjvu','-format=tiff',f'-page={P+7}',f'{D}/g.djvu',f'{D}/tmp.tif'],check=True)
        Image.open(f'{D}/tmp.tif').convert('L').save(f)
    return Image.open(f)
def lines(P):
    im=render(P); a=np.array(im)<128; H,W=a.shape
    rows=a.sum(1); ink=rows>2
    L=[];y=0
    while y<H:
        if ink[y]:
            y0=y
            while y<H and ink[y]: y+=1
            L.append([y0,y])
        y+=1
    # merge fragments closer than 6 px (diacritics)
    M=[]
    for l in L:
        if M and l[0]-M[-1][1]<8 and (l[1]-l[0]<18 or M[-1][1]-M[-1][0]<18): M[-1][1]=l[1]
        else: M.append(l)
    M=[l for l in M if l[1]-l[0]>8]
    # split two text lines glued by tall diacritics
    S=[]
    for y0,y1 in M:
        if y1-y0>120:
            r=rows[y0+40:y1-40]; c=y0+40+int(r.argmin()); S+= [[y0,c],[c,y1]]
        else: S.append([y0,y1])
    M=S
    out=[]
    for y0,y1 in M:
        cs=a[y0:y1].sum(0); win=np.convolve(cs,np.ones(20),'same'); cols=np.where(win>=60)[0]
        if len(cols)==0: continue
        out.append({'y0':y0,'y1':y1,'x0':int(cols.min()),'x1':int(cols.max()),'h':y1-y0})
    return out,W,H
def page(P):
    L,W,H=lines(P)
    body=[l for l in L[1:] if l['x1']-l['x0']>40]   # drop running head and specks
    gaps=[body[i+1]['y0']-body[i]['y1'] for i in range(len(body)-1)]
    mg=sorted(gaps)[len(gaps)//2] if gaps else 0
    fn=len(body)
    for i in range(len(body)-1):
        if body[i+1]['y0']<H*0.55 or gaps[i]<30: continue
        rest=body[i+1:]
        pit=[rest[j+1]['y0']-rest[j]['y0'] for j in range(len(rest)-1)]
        small=(pit[0]<62 and sorted(pit)[len(pit)//2]<60) if pit else rest[0]['h']<46
        if (gaps[i]>max(40,mg*1.35) if len(rest)==1 else small): fn=i+1; break
    text,notes=body[:fn],body[fn:]
    xs=sorted(l['x0'] for l in text); m=xs[max(0,len(xs)//10)]
    if sum(x<m+45 for x in xs)>0.8*len(xs) and xs[0]<m-60: m=xs[0]   # page of mostly continuation lines
    for l in text: l['start']=l['x0']<m+45
    return text,notes,W,H
if __name__=='__main__':
    for a in sys.argv[1:]:
        P=int(a); t,n,W,H=page(P)
        print(P,'lines',len(t),'starts',sum(l['start'] for l in t),'notes',len(n), [ (l['y0'],l['x0'],'S' if l['start'] else '') for l in t])
