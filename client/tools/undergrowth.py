"""Small repeating material samples and coverage derived from the map painting."""
import gzip
import math
import random
import numpy as np
from PIL import Image, ImageDraw


def tile(grass):
    n=512
    rng=random.Random(581+grass)
    noise=np.random.default_rng(73+grass)
    y,x=np.mgrid[:n,:n]/n
    tone=np.zeros_like(x)
    for freq,weight in ((5,17),(10,11),(22,10),(64,7),(144,5),(512,4)):
        knots=noise.uniform(-1,1,(freq,freq))
        u=x*freq;v=y*freq
        i=u.astype(int);j=v.astype(int)
        a=u-i;b=v-j
        tone+=weight*((1-b)*((1-a)*knots[j,i]+a*knots[j,(i+1)%freq])+b*((1-a)*knots[(j+1)%freq,i]+a*knots[(j+1)%freq,(i+1)%freq]))
    base=(94,121,48) if grass else (165,141,99)
    sheet=Image.fromarray((base+tone[:,:,None]).astype('uint8')).resize((2*n,2*n))
    pen=ImageDraw.Draw(sheet)
    def paint(points,color):
        x,y=points[0]
        for dx in ((0,n) if x<42 else ((0,-n) if x>n-42 else (0,))):
            for dy in ((0,n) if y<42 else ((0,-n) if y>n-42 else (0,))):
                pen.polygon([(round(2*(a+dx)),round(2*(b+dy))) for a,b in points],color)
    for _ in range(310 if grass else 570):
        x,y=rng.randrange(n),rng.randrange(n)
        for j in range(rng.randrange(2,7)):
            xx=x+rng.uniform(-10,10);yy=y+rng.uniform(-7,7)
            r=1.3+rng.random()**4*6
            points=[(xx+r*math.cos(j*1.257),yy+r*.73*math.sin(j*1.257)) for j in range(5)]
            paint([(a+1,b+1.8) for a,b in points],(60,72,34) if grass else (106,85,57))
            paint(points,rng.choice([(80,98,34),(134,147,56)]) if grass else rng.choice([(147,117,78),(180,150,106),(194,165,120),(139,122,97)]))
            paint([points[2],points[3],points[4],(xx,yy-.12*r)],(168,178,66) if grass else (214,190,145))
    for _ in range(670 if grass else 52):
        x,y=rng.randrange(n),rng.randrange(n)
        for j in range(rng.randrange(4,10)):
            xx=x+rng.uniform(-8,8);yy=y+rng.uniform(-5,5)
            a=rng.uniform(-1.1,.9)+.42*math.sin(y*.049)
            length=rng.uniform(5,20);dx=math.sin(a)*length;dy=-math.cos(a)*length
            w=rng.uniform(1,3.4) if grass else .8
            paint([(xx,yy+1),(xx+dx-w,yy+dy*.79),(xx+1.4*w,yy+dy*.35)],(54,78,28) if grass else (118,90,58))
            tint=rng.choice([(116,141,47),(147,162,64),(174,183,78),(77,113,38)]) if grass else (211,167,91)
            paint([(xx,yy),(xx+dx,yy+dy),(xx+w+dx*.3,yy+dy*.43)],tint)
    return sheet.resize((n,n),Image.Resampling.LANCZOS)


def undergrowth(src,dest):
    with Image.open(src/'reef.png') as im:
        r,g,b=np.asarray(im.convert('RGB').resize((960,960),Image.Resampling.BOX),dtype='i2').transpose(2,0,1)
    # Reject blue water, grey stonework and deep pine shadows before averaging.
    grass=(g-r>9)&(g-b>33)&(g>68)&(r>40)
    path=(r-g>3)&(r-g<44)&(g-b>20)&(r>106)&(b<146)
    masks=[]
    for i,mask in enumerate((grass,path)):
        coverage=np.pad(mask,2).reshape(241,4,241,4).mean(axis=(1,3))
        alpha=np.clip((coverage-.1)*(.75 if i==0 else .83),0,1)
        alpha[[0,-1],:]=0;alpha[:,[0,-1]]=0
        assert 300<np.count_nonzero(alpha)<27000
        masks.append((alpha*255).round().astype('uint8').tobytes())
        tile(i==0).save(dest/('meadow.webp' if i==0 else 'loam.webp'),'WEBP',quality=87,method=5)
    (dest/'verge.gz').write_bytes(gzip.compress(b''.join(masks),mtime=0))
