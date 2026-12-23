"""Shared 3 texels/world unit paving. V repeats along the path every 408 units."""
from pathlib import Path
import numpy as np
from PIL import Image


def paving(dest):
    for radial,name in ((False,'causeway'),(True,'dais')):
        path=dest/(name+'.webp')
        if path.exists() and path.stat().st_mtime_ns>=Path(__file__).stat().st_mtime_ns:continue
        rng=np.random.default_rng(855+radial)
        h,w=(1224,1224) if radial else (1224,816)
        # Pad by a whole small cell, then interpolate on a torus at the seam.
        def noise(n):
            field=rng.standard_normal((n,round(n*w/h))).astype('f')
            tile=np.pad(field,((n//8,n//8),(0,0)),mode='wrap')
            return np.asarray(Image.fromarray(tile).resize((w,h+2*round(h*(n//8)/n)),Image.Resampling.BICUBIC))[round(h*(n//8)/n):][:h]
        x=(np.arange(w,dtype='f')+.5-w/2)/3
        z=(np.arange(h,dtype='f')[:,None]+.5)/3
        fine=noise(512);grain=noise(192);pits=noise(70);cloud=noise(22)
        rough=.14*fine+.19*grain+.3*pits+.23*cloud
        edge=np.full_like(fine,500);shade=np.zeros_like(fine);gold=edge.copy()
        if radial:
            z=z-204;r=np.hypot(x,z);a=np.arctan2(z,x)/(np.pi*2)
            lo=0
            for k,(hi,n) in enumerate(((53,8),(61,12),(83,12),(119,16),(151,20),(160,24),(185,24),(193,24),(205,32))):
                sel=(r>=lo)&(r<hi);u=(a[sel]+1)*n+.5*(k%2)
                d=np.minimum(r[sel]-lo,hi-r[sel]);v=abs(u-u.round())*r[sel]*2*np.pi/n
                edge[sel]=np.minimum(np.minimum(d,v),.71*(v+d)-1.8)
                shade[sel]=rng.normal(0,6,n)[u.astype(int)%n]-(44 if k in (1,5,7) else 0)
                lo=hi
            q=np.abs((a*8+.5)%1-.5)*(np.pi/4)*r
            gold=np.minimum(abs(r-57),np.minimum(abs(r-155),abs(r-189)))
            gold=np.minimum(gold,abs(q*.9+abs(r-155)*.52-9))
            gold=np.minimum(gold,abs(q*.94+abs(r-155)*.4-4))
            alpha=np.clip((202-r)/11,0,1)
        else:
            # Staggered courses with a paired bronze fillet and an inlaid wave knot.
            for i,(lo,hi,n) in enumerate(zip((-136,-111,-99,-61,-21,21,61,99,111),(-111,-99,-61,-21,21,61,99,111,136),(8,6,7,6,6,7,6,6,8))):
                sel=(x>=lo)&(x<hi);u=(z*n/408+.46*(i%2)+i*.11)%n
                d=np.minimum(x[sel]-lo,hi-x[sel]);v=abs(u-u.round())*(408/n)
                edge[:,sel]=np.minimum(np.minimum(d,v),.71*(v+d)-2.5)
                shade[:,sel]=rng.normal(0,6,n)[u.astype(int)]-(36 if i in (1,7) else 0)
            along=abs((z+102)%204-102);across=abs(abs(x)-105)
            gold=np.minimum(abs(across-2.65)+0*along,abs(.58*along+.77*across-9))
            gold=np.minimum(gold,abs(.63*along+.76*across-4))
            alpha=np.clip((134-abs(x)+rough*2)/19,0,1)
        seam=edge+rough-.15
        stone=shade+fine*3.1+grain*3+pits*2+cloud*3+noise(9)*3.2
        stone-=79*np.exp(-(np.maximum(0,seam)/1.24)**2)
        stone+=26*np.exp(-((seam-2.05)/.62)**2)-8*np.exp(-((seam-3.7)/1.25)**2)
        stone-=np.maximum(0,grain+fine*.5-1.74)*17
        rgb=stone[:,:,None]+np.array([156,154,142],dtype='f')
        moss=(seam<1.8)&(pits+cloud+grain*.48>1.22)
        rgb[moss]*=[.8,.95,.56]
        rgb[gold<1.84]*=.54
        fill=gold<1.02
        rgb[fill]=[191,150,79]+(grain[fill]*7+fine[fill]*6+26*(1-gold[fill]))[:,None]
        rgba=np.dstack((rgb.clip(0,255),np.rint(alpha*15)*17)).astype('uint8')
        Image.fromarray(rgba).save(path,'WEBP',quality=85,method=5)
