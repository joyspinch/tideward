"""Paint a single conifer bough for the layered 3D trees."""
from PIL import Image,ImageDraw
from pathlib import Path
import random,math
rand=random.Random(183);img=Image.new('RGBA',(768,768),(24,61,50,0));draw=ImageDraw.Draw(img)
def color(base,brightness):return tuple(min(255,int(c*brightness)) for c in base)+(255,)
def leaf(x,y,dx,dy,w,light):
    l=math.hypot(dx,dy);nx=-dy*w/l;ny=dx*w/l
    p=[(x,y),(x+dx*.54+nx,y+dy*.54+ny),(x+dx,y+dy),(x+dx*.63-nx,y+dy*.63-ny)]
    draw.polygon(p,color((24,68,64),light))
    draw.polygon(p[:3],color((51,105,78),light))
    draw.line([(x+dx*.45,y+dy*.45),p[2]],color((115,152,88),light*.89),max(1,int(w*.16)))
for row in range(24):
    y=22+row*27;x=384+math.sin(row*.48)*12
    for side in (-1,1):
        dx=side*(286-row*11+rand.uniform(-26,22));dy=rand.uniform(95,153)-row*1.7
        light=rand.uniform(.78,1.24)*(.66+row*.017)
        leaf(x,y,dx,dy,41,light)
        for i in range(9):
            k=i*.108;u=x+dx*k;v=y+dy*k
            for a in [-1,1]:
                leaf(u,v,side*rand.uniform(30,74)*(1.2-row*.024),rand.uniform(41,88)*a+34,rand.uniform(11,22),light*rand.uniform(.69,1.26))
    leaf(x-17,y,rand.uniform(-28,40),rand.uniform(63,104),28,1.24)
img.resize((256,256),Image.Resampling.LANCZOS).save(Path(__file__).resolve().parents[1]/'assets/spruce.png')
