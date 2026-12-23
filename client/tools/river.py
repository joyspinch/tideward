import numpy as np
from PIL import Image, ImageFilter, ImageDraw
import gzip


def river(src, dest):
    # The atlas has unequal ground scales. Sample one texel per 5 world units.
    with Image.open(src/'reef.png') as im:
        rgb=np.asarray(im.convert('RGB').resize((960,960),Image.Resampling.BOX),dtype='i2')
    r,g,b=rgb.transpose(2,0,1)
    z,x=np.ogrid[:960,:960]
    pool=(g-r>29)&(b-r>38)&(b>=g-11)&(g>70)&(abs(z-.98*x+10)<86)
    # Close gaps left by painted whitecaps, then shrink away from the banks.
    wet=Image.fromarray(pool.astype('uint8')*255).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(9))
    # Exclude isolated blue highlights on cliff faces and pine trees.
    for point in ((210,205),(384,363),(568,557),(790,719)):
        assert wet.getpixel(point)==255
        ImageDraw.floodfill(wet,point,128)
    wet=wet.point(lambda k:255 if k==128 else 0)
    depth=np.zeros((960,960),dtype='uint8')
    for i in range(40):
        depth+=np.asarray(wet)//255*5
        wet=wet.filter(ImageFilter.MinFilter(3))
    samples=np.pad(depth,((2,2),(2,2))).reshape(241,4,241,4).mean(axis=(1,3)).round().astype('uint8')
    samples[[0,-1],:]=0
    samples[:,[0,-1]]=0
    assert samples[91,96]>60 and samples[139,142]>50 and samples[114,120]==0
    (dest/'shore.gz').write_bytes(gzip.compress(samples.tobytes(),mtime=0))

    # Tileable, warped ridge noise. U follows the current, V crosses it.
    rng=np.random.default_rng(392)
    v,u=np.mgrid[0:256,0:256]/256
    def field(w,h,s,t):
        knots=rng.uniform(-1,1,(h,w))
        x,y=(s%1)*w,(t%1)*h
        i,j=x.astype(int),y.astype(int)
        a,b=x-i,y-j
        a,b=a*a*(3-2*a),b*b*(3-2*b)
        return ((1-a)*knots[j,i]+a*knots[j,(i+1)%w])*(1-b)+((1-a)*knots[(j+1)%h,i]+a*knots[(j+1)%h,(i+1)%w])*b
    t=v+.027*field(8,8,u,v)+.01*field(21,20,u,v)+.0035*field(43,41,u,v)
    wave=field(9,25,u,t)+.34*field(22,44,u,t)
    crest=np.maximum(0,1-np.abs(wave)/.21)**2
    light=np.clip(crest*(.7+field(7,9,u,v)),0,1)
    tile=np.empty((256,256,4),dtype='uint8')
    tile[:,:,:3]=np.where((light>.06)[:,:,None],[201,255,249],[6,85,109])
    tile[:,:,3]=np.clip(10+wave*17+light*182,0,200).astype('uint8')//8*8
    Image.fromarray(tile).save(dest/'current.png',optimize=True)

    # Veins in the slate follow its bedding, with sparse patches of lichen.
    v,u=np.mgrid[0:128,0:128]/128
    rough=field(41,55,u,v)*.4+field(76,94,u,v)*.35+field(14,16,u,v)*.25
    seam=field(5,9,u,v+.018*rough)+.09*rough
    tone=197+36*field(7,11,u,v)+54*rough-94*np.maximum(0,1-abs(seam)*14)
    tone+=47*np.maximum(0,1-abs(seam-.10)*14)
    moss=field(8,9,u,v)+rough*.82
    rgb=np.repeat(tone[:,:,None],3,axis=2)
    rgb[moss>.74]*=[1.09,1.04,.48]
    rgb[moss>1.04]=[250,255,121]
    tile=np.clip(rgb,0,255).astype('uint8')//12*12
    Image.fromarray(tile).save(dest/'slate.png',optimize=True)
