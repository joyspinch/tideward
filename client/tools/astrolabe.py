"""A nautical astrolabe for the live model viewer, in logical screen units."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from math import cos,sin,pi

w,h=2560,1440
y,x=np.mgrid[:h,:w].astype('float32')/2
r=np.hypot((x-640)/390,(y-322)/372)
beam=np.exp(-r*r*1.6)+.16*np.exp(-((y-550)/125)**2)
beam+=.022*np.sin(29*np.arctan2(x-580,y+345))*np.exp(-r*r)
shade=Image.fromarray(np.clip([3,12,25]+beam[:,:,None]*[19,68,79],0,255).astype('uint8'))
d=ImageDraw.Draw(shade,'RGBA'); brass=(255,207,124); blue=(117,237,247)
def ray(angle,r):return (1280+2*r*sin(angle),680-2*r*cos(angle))
def orbit(r,c,weight=2):d.ellipse((1280-2*r,680-2*r,1280+2*r,680+2*r),outline=c,width=weight)
for rad,opacity in [(242,43),(248,39),(276,90),(283,62),(295,24),(326,17),(395,11)]:orbit(rad,brass+(opacity,))
for j in range(144):
    a=j*pi/72
    d.line([ray(a,252),ray(a,272 if j%6==0 else 264 if j%3==0 else 259)],brass+((116 if j%6==0 else 48),),3)
    if j%18==0:
        d.polygon([ray(a,305),ray(a-.045,276),ray(a,249),ray(a+.045,276)],(9,32,45,255),outline=brass+(144,),width=3)
        d.polygon([ray(a,287),ray(a-.016,276),ray(a,265),ray(a+.016,276)],blue+(125,))
for j in range(300):
    a=j*2.4;px,py=ray(a,166+(j*148.71)%265);radius=j%3+1
    d.ellipse((px-radius,py-radius,px+radius,py+radius),blue+(26+j%65,))
for i in (-1,1):
    px=1280+i*755
    for j in range(5):d.line([(px+i*j*8,156+j*9),(px+i*j*8,1284-j*9)],brass+(64 if j==0 else 18,),2)
    for py in (154,720,1286):d.polygon([(px,py-18),(px-7,py),(px,py+18),(px+7,py)],brass+(175,))
shade.save(Path(__file__).resolve().parents[1]/'assets/astrolabe.png')
