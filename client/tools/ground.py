"""Merge four overlapping hand-painted quarters, preserving the calibrated ground plane."""
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageEnhance
root=Path(__file__).resolve().parents[2]
src=root/'source'
W,H=2280,1710
Y,X=np.mgrid[:H,:W].astype(np.float32)

def ramp(p,t):
    return np.clip(.5+(p-t)/52,0,1)

def grade(a):
    return np.clip(a,0,255).astype('uint8')

def gray(im):
    return cv.GaussianBlur(cv.resize(cv.cvtColor(im,cv.COLOR_BGR2GRAY),(760,570)),(7,7),2)

world=np.zeros((3060,4080,3),np.float32)
base=cv.imread(str(src/'valley.png'))
for i in range(4):
    x=i%2*1800;y=i//2*1350
    ref=base[y*4//5:y*4//5+1368,x*4//5:x*4//5+1824]
    tile=cv.imread(str(src/f'field{i}.png'))
    assert tile is not None
    tile=cv.resize(tile,(W,H),interpolation=cv.INTER_CUBIC)
    flow=cv.calcOpticalFlowFarneback(gray(ref),gray(tile),None,.5,4,39,4,7,1.5,0)
    flow=cv.resize(cv.GaussianBlur(flow,(51,51),11),(W,H))*3
    tile=cv.remap(tile,X+flow[:,:,0],Y+flow[:,:,1],cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    # Wavy transition avoids a straight cut through grass and stone.
    ax=ramp(X+x+np.sin((Y+y)/51)*16,2050);ay=ramp(Y+y+np.sin((X+x)/45)*18,1558)
    weight=(ax if x else 1-ax)*(ay if y else 1-ay)
    world[y:y+H,x:x+W]+=tile*weight[:,:,None]
# Keep bright highlights on units readable against the sunlit road.
val=Image.fromarray(cv.cvtColor(grade(world*[.93,.88,.845]),cv.COLOR_BGR2RGB))
val=ImageEnhance.Color(val).enhance(.83)
from causeway import causeway
val=causeway(val)
val.save(root/'client/assets/reef.png')
ImageEnhance.Brightness(val.resize((480,480),Image.Resampling.LANCZOS)).enhance(.78).save(root/'client/assets/mini.png')
val.resize((1200,900),Image.Resampling.LANCZOS).save(root/'preview/valley.jpg',quality=95)



