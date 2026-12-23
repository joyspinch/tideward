from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
root=Path(__file__).resolve().parents[1]/'assets'
# Four 1024 x 256 periodic surface strips. Separate colour UV patches occupy the lower half.
H,W=256,1024
y,x=np.mgrid[:H,:W];s=x/W;t=y/H
tex=Image.new('RGB',(1024,2048));rng=np.random.default_rng(632)
pi=np.pi
for i in range(4):
    phase=s*8%1
    band=np.abs(phase*2-1)
    def bevel(distance,size):
        return .20*np.exp(-((distance-size)/size)**2)-.27*np.exp(-((distance+size)/size)**2)
    if i==0:
        # Etched diamonds and two thin raised borders, avoiding vertical streaks on metal.
        r=.87+.09*np.cos(2*pi*(s*3+t*.1))+.08*np.sin(2*pi*t)
        r+=bevel(t-.16,.027)-bevel(t-.84,.027)
        r+=bevel(np.abs(t-.5)+.32*band-.32,.033)
        r+=.22*np.exp(-((t-.50)**2+(band*.48)**2)/.009)
    elif i==1:
        r=.84+.11*np.cos(s*pi*16+t*1.2)+.03*np.sin(s*pi*56+t*2)
        r+=bevel(t-.18-.12*band,.029)-bevel(t-.82+.12*band,.029)
        r+=.035*np.cos((s*82+t*15)*2*pi)
    elif i==2:
        u=s+.014*np.sin(4*pi*s+4*t)+.008*t
        r=.86+.11*np.cos(2*pi*u*9)+.05*np.cos(2*pi*u*29)+.04*np.cos(2*pi*u*37)
        r+=.13*np.exp(-((t-.59+.08*np.cos(2*pi*s*4))/.08)**2)
    else:
        r=.90+.08*np.sin(pi*2*s*6)+.18*(band<.12)-.15*(band>.91)+.06*np.sin((s*26+t*2)*2*pi)
    r+=rng.normal(0,.007,x.shape)
    tex.paste(Image.fromarray(np.clip(r*255,0,255).astype('uint8')).convert('RGB'),(0,i*256))
# Nine 3D faces. Work in the same head-local units as Forge.Face. Leave a
# guard strip at tile edges for bilinear interpolation across the atlas.
styles=[
    # skin, iris, eye tilt, opening
    ('ffd3b8','35b4de',.52,1.13),  # archer
    ('f5bfa7','b889ff',.67,.98),  # night
    ('ce8963','47e0dc',.29,.81),  # king
    ('ffc491','37bbad',.34,1.28),
    ('e4a57c','92d64a',.49,1.11),
    ('f8d3c0','62dbff',.54,1.04),
    ('efb798','fdad5c',.42,1.24),
    ('eba182','ff7041',.73,.99),
    ('c58863','beef78',.24,1.16)]
def rgb(code):return np.array(list(bytes.fromhex(code)),dtype=float)
N=1024
h,d=np.mgrid[:N,:N].astype('float32');h=13-(h+.5)*26/N;d=(d+.5)*24/N-12
u=np.abs(d)
for idx,(skin,iris,tilt,opening) in enumerate(styles):
    def spot(x,y,w,l):return np.exp(-((u-x)/w)**2-((h-y)/l)**2)
    def sat(v):return np.clip(v,0,1)
    def paint(alpha,color):
        alpha=sat(alpha)[:,:,None];face[:]+=alpha*(color-face)
    face=np.empty((N,N,3),np.float32);face[:]=rgb(skin)
    paint(.38*(u/11)**3+.21*sat((-h-6)/5)+.33*sat((h-3)/5),rgb('923d45'))
    paint(.17*spot(0,0,6,9)+.21*spot(5.2,-1.8,2,1.4),rgb('ffe4c7'))
    paint(.30*spot(6,-2.5,3.05,1.83)+.13*spot(0,-2.8,1.8,.85),rgb('ed615d'))
    paint(.23*spot(1.43,-1.5,.81,2.3)+.29*spot(0,-3.77,1.15,.41),rgb('943342'))
    paint(.19*spot(0,-.65,.38,2.3)+.38*spot(0,-2.29,.54,.28),rgb('fff2d7'))
    paint(.61*spot(1.03,-3.3,.37,.123),rgb('6a2934'))
    # Lower lip contact shadow. The mouth itself moves with the expression.
    paint(.23*spot(0,-6.93,1.93,.27),rgb('602536'))
    # Shadowed sockets, almond openings and a dark limbal ring around the iris.
    opening*=1.12
    z=(u-4.25)/2.65; center=.78+tilt*z
    curve=sat(1-z*z)**.72
    top=center+opening*curve*(1-.12*z);bottom=center-opening*.79*curve
    paint(.46*spot(4.65,2.15,3.36,1.23)+.14*spot(5.22,.1,3.2,1.02),rgb('723142'))
    paint(.48*sat(1-z*z)*np.exp(-((h-top-.71)/.127)**2),rgb('6b3141'))
    # Lids and brows live in FaceRig. Only the orbital shading stays on the face.
    paint(.16*sat(1-z*z)*np.exp(-((h-bottom+.34)/.22)**2),rgb('ae5e56'))
    # Identity details: freckles, tide markings, gilt motes and cheek paint.
    img=Image.fromarray(np.clip(face,0,255).astype('uint8'));pen=ImageDraw.Draw(img)
    for sign in [-1,1]:
        def pt(x,y):return ((.5+sign*x/24)*N,(.5-y/26)*N)
        def poly(points,c):pen.polygon([pt(*p) for p in points],fill='#'+c)
        def gem(x,y,w,l,c):poly([(x-w,y),(x,y+l),(x+w,y),(x,y-l)],c)
        if idx==3:
            for k in range(12):
                cx,cy=pt(3.3+k*.36,-1.1-((17*k+3)%11)*.124);rad=2+k%4
                pen.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),'#ae5942')
        if idx in (4,5,7):
            col=['ffe095','66c8df','901338'][[4,5,7].index(idx)]
            poly([(4.9,-1.21),(8.48,.04),(6.8,-1.48),(5.25,-1.52)],col)
            gem(6.28,-2.15,.32,.52,col)
        if idx==6:
            gem(5.63,-1.44,.53,.79,'ffdb82');gem(6.68,-.86,.23,.42,'fffaca')
        if idx==8:
            for j in range(3):gem(4.9+j*.95,-1.35+j*.34,.21,.36,'fff6ab')
        if idx==2:poly([(4.4,-2.5),(7.6,-1.32),(7.5,-1.74)],'e3a580')
    left=round(idx%3*1024/3);right=round((idx%3+1)*1024/3)
    top=round(idx//3*1024/3);bottom=round((idx//3+1)*1024/3)
    tex.paste(img.resize((right-left,bottom-top),Image.Resampling.LANCZOS),(left,1024+top))
tex.save(root/'filigree.png')
# An eight by four unit window per iris. The lids clip this curved surface
# geometrically, so the pupils keep their shape as the opening narrows.
eyes=Image.new('RGB',(768,384))
h,d=np.mgrid[:384,:768].astype('float32');h=2-(h+.5)/96;d=(d+.5)/96-4
for idx,(_,iris,_,opening) in enumerate(styles):
    face=np.empty((*h.shape,3),np.float32);face[:]=rgb('fff6e8')
    rad=np.hypot(d,h*.95)/(opening*1.07);theta=np.arctan2(h,d)
    paint(.25*sat((np.abs(d)-1.45)/1.45),rgb('cf7575'))
    disk=rad<1
    paint(disk,rgb('14142a'))
    rays=.07*np.sin(theta*29+rad*3)+.045*np.sin(theta*53-rad*5)
    paint(disk*sat((.91-rad)*9)*sat(.54-.65*h+rays),rgb(iris))
    paint(disk*(.51+rays)*np.exp(-((rad-.68)/.12)**2)*sat(-h*2),rgb('fffad1'))
    paint(disk*sat((.49-rad)*22),rgb('0c0b1e'))
    paint(.38*disk*np.exp(-((h-.49)/.27)**2),rgb('848eb3'))
    paint(sat(18*(.246-np.hypot(d+.33,h-.33))),rgb('ffffff'))
    paint(sat(22*(.118-np.hypot(d-.24,h+.56))),rgb('fff7bd'))
    face[:36,:36]=255
    patch=Image.fromarray(np.clip(face,0,255).astype('uint8'))
    eyes.paste(patch.resize((256,128),Image.Resampling.LANCZOS),(idx%3*256,idx//3*128))
eyes.save(root/'eyes.png')
# Layered, soft-edged contact shadows in place of stacked circles.
y,x=np.mgrid[-128:128,-128:128]/128
rgba=np.zeros((256,256,4),'uint8');rgba[:,:,:3]=(4,11,27)
rgba[:,:,3]=np.clip((1-np.sqrt(x*x+y*y))*230,0,255)**1.0
Image.fromarray(rgba).save(root/'shadow.png')
