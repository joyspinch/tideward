"""Bake soft radial light, subpixel streaks and a short contact flare for each impact palette."""
from pathlib import Path
import numpy as np
from PIL import Image

assets=Path(__file__).resolve().parents[1]/'assets'
y,x=np.mgrid[-1:1:384j,-1:1:384j]
r=np.hypot(x,y)
for i,color in enumerate(((38,199,255),(255,104,40),(161,92,255),(66,253,189),(255,186,57))):
    for kind in ('glint','aura'):
        a=np.exp(-4.4*r*r)*.28+np.exp(-7*r)*.53
        core=np.exp(-85*r*r)
        if kind=='glint':
            for angle,length,width,weight in ((.18,.78,.014,1), (1.74,.55,.012,.92),(-.68,.42,.018,.51),(1,.36,.014,.6)):
                u=x*np.cos(angle)+y*np.sin(angle);v=y*np.cos(angle)-x*np.sin(angle)
                core+=weight*np.exp(-abs(u)/length*1.7-abs(v)/width)
            a+=core
        else:
            a*=.77
        rgb=np.array(color)+(255-np.array(color))*np.clip(core*1.75,0,1)[:,:,None]
        alpha=255*np.clip(a,0,1)*np.clip(5*(1-r),0,1)
        Image.fromarray(np.dstack((rgb,alpha)).astype('uint8')).save(assets/f'{kind}{i}.png')
