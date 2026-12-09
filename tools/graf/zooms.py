import sys
sys.path.insert(0,'/home/claude/graf_tools')
from seg import render
from PIL import Image
P=int(sys.argv[1]); spec=sys.argv[2:]   # y:x0:x1
im=render(P); parts=[]
for s in spec:
    y,x0,x1=[int(v) for v in s.split(':')]
    c=im.crop((x0,y-25,x1,y+80)); parts.append(c.resize((c.width*2,c.height*2)))
W=max(p.width for p in parts); H=sum(p.height for p in parts)
S=Image.new('L',(W,H),255); y=0
for p in parts: S.paste(p,(0,y)); y+=p.height
S.save('/home/claude/graf_in/z.png')
