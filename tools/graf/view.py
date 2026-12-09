import sys
sys.path.insert(0,'/home/claude/graf_tools')
from seg import render
from PIL import Image
P=int(sys.argv[1]); im=render(P); W,H=im.size
im=im.crop((150,150,W-120,H-80))
w,h=im.size; mid=h//2
for k,(a,b) in enumerate([(0,mid+60),(mid-60,h)]):
    c=im.crop((0,a,w,b)); c=c.resize((1150,int(c.height*1150/w)))
    c.save(f'/home/claude/graf_in/v{P:03d}{"ab"[k]}.png')
