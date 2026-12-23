"""Cut high density radial pavers around the mid-lane pickup. Coordinates in world units."""
import cv2 as cv
from pathlib import Path
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[1]/'assets'
n=2048
x=np.linspace(-224,224,n,dtype='f');y=x[:,None];r=np.hypot(x,y);a=np.arctan2(y,x)
rng=np.random.default_rng(51)
def noise(res):
    return cv.resize(rng.normal(0,1,(res,res)).astype('f'),(n,n),interpolation=cv.INTER_CUBIC)
crackle=noise(180)*.17+noise(462)*.09+noise(53)*.16
texture=noise(32)*4+noise(95)*2.2+noise(278)*3+noise(1024)*2.4
shade=np.zeros_like(r);dist=np.full_like(r,200);color=np.zeros((n,n,3),'f')
lo=0
for i,(hi,pieces) in enumerate([(23,1),(30,8),(55,8),(85,12),(115,16),(144,20),(154,24),(175,24),(188,16),(207,24),(218,32),(224,32)]):
    mask=(r>=lo)&(r<hi);k=(a[mask]/(np.pi*2)+1)*pieces+(i%2)*.5
    base=(152,151,139) if i not in (1,6,8,10) else (96,104,94)
    color[mask]=base
    d=np.minimum(hi-r[mask],r[mask]-lo) if i else hi-r[mask]
    if pieces>1:d=np.minimum(d,abs(k-np.round(k))*2*np.pi*r[mask]/pieces)
    shade[mask]=rng.normal(0,6,pieces)[np.floor(k).astype(int)%pieces];dist[mask]=d;lo=hi
edge=dist+crackle
shade+=texture-71*np.exp(-np.maximum(0,edge)**2/1.3)+19*np.exp(-((edge-2)/.65)**2)-12*np.exp(-((edge-4)/1.3)**2)
color+=shade[:,:,None]
def inlay(d,w):
    mask=d<w+1.2;color[mask]*=.46
    mask=d<w;color[mask]=np.array([203,158,78])+texture[mask,None]+(w-d[mask,None])*8
    mask=d<.44;color[mask]+=np.array([22,34,45])
for radius in [25,149,182,211]:inlay(abs(r-radius),1.25)
phi=(a+np.pi/8)%(np.pi/4)-np.pi/8
along=r*np.cos(phi);across=r*np.abs(np.sin(phi))
inlay(np.abs(across+np.abs(along-149)*.25-8),1.65)
inlay(np.abs(across+np.abs(along-149)*.39-4),.8)
inlay(np.abs(across+np.abs(along-29)*.24-5),1.05)
# Fade into the existing painted outer stones at the circumference.
alpha=np.clip((221-r)/11,0,1)
Image.fromarray(np.dstack([color.clip(0,255).astype('uint8'),(255*alpha).astype('uint8')])).save(root/'roundel.png')
