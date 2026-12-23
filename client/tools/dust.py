"""Build a small, deterministic strip of translucent stone dust for tower collapses."""
from pathlib import Path
import numpy as np
from PIL import Image

size=96
y,x=np.mgrid[-1:1:complex(size),-1:1:complex(size)]
rng=np.random.default_rng(2589)
noise=np.zeros_like(x)
for cells,weight in ((5,.52),(10,.28),(20,.15),(40,.05)):
    field=Image.fromarray(rng.normal(size=(cells,cells)).astype('float32'))
    noise+=np.asarray(field.resize((size,size),Image.Resampling.BICUBIC))*weight
radius=np.hypot(x,y)
alpha=np.clip(1-radius**1.5,0,1)**2*np.clip(.79+noise*.55,0,1)
color=np.array([212,185,149])+np.clip(-y*49+noise*29,-62,42)[:,:,None]
frames=[np.dstack((color,alpha*(i+1)*17)) for i in range(8)]
out=Path(__file__).resolve().parents[1]/'assets/dust.png'
Image.fromarray(np.hstack(frames).astype('uint8')).save(out)
