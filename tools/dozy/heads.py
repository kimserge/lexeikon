import sys,subprocess,os
from PIL import Image, ImageDraw, ImageFont
FNT=ImageFont.load_default(size=44)
import numpy as np
# heads.py vol page col -> sheet of each text line's start (first ~38% of column), 600dpi
vol,p,c=sys.argv[1],int(sys.argv[2]),sys.argv[3]
hr='/tmp/hr_%s_%d.png'%(vol,p)
if not os.path.exists(hr): subprocess.run(['pdftoppm','-f',str(p),'-l',str(p),'-r','600','-png','-singlefile','%s.pdf'%vol,hr[:-4]],check=True)
I=Image.open(hr).convert('L'); W,H=I.size; a=(np.array(I)<110)
lo,hi=int(W*.4),int(W*.6); rule=lo+int(np.argmax(a[int(H*.2):int(H*.9),lo:hi].sum(0)))
x0,x1=(int(W*.02),rule-15) if c=='L' else (rule+8,int(W*.97))
col=a[:,x0:x1].copy(); vr=col[int(H*.1):int(H*.9)].mean(0)>.25; col[:,vr]=False
import scipy.ndimage as nd
col=col&~nd.binary_opening(col,structure=np.ones((60,1)))
prof=col.sum(1)>3
# bands
bands=[];y=int(H*.06)
while y<int(H*.97):
    if prof[y]:
        s=y
        while y<H and prof[y]: y+=1
        bands.append([s,y])
    y+=1
# attach small (diacritic) bands to a neighbouring text line
big=[b for b in bands if b[1]-b[0]>=34]; M=[list(b) for b in big]
for b in bands:
    if b[1]-b[0]>=34 or not M: continue
    nxt=[m for m in M if m[0]>=b[1]]; prv=[m for m in M if m[1]<=b[0]]
    if nxt and nxt[0][0]-b[1]<45: t=nxt[0]
    elif prv and b[0]-prv[-1][1]<30: t=prv[-1]
    else: continue
    t[0]=min(t[0],b[0]); t[1]=max(t[1],b[1])
import json; os.makedirs('bands',exist_ok=True)
json.dump({'W':W,'H':H,'x0':x0,'x1':x1,'bands':M},open('bands/%s_%d_%s.json'%(vol,p,c),'w'))
w=int((x1-x0)*float(os.environ.get("HW",".42"))); parts=[]
for i,(s,e) in enumerate(M):
    cr=Image.fromarray((~col[max(0,s-12):e+12,:w]*255).astype('uint8')) if False else I.crop((x0,max(0,s-15),x0+w,e+15))
    parts.append((i,cr))
hh=sum(p[1].height+6 for p in parts); O=Image.new('L',(w+60,hh),255); d=ImageDraw.Draw(O); y=0
for i,cr in parts: O.paste(cr,(60,y)); d.text((2,y+2),str(i),fill=0,font=FNT); y+=cr.height+6
O=O.resize((O.width//2,O.height//2))
O.save('/tmp/h_%s_%d_%s.png'%(vol,p,c)); print(len(M),O.size)
