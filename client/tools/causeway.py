"""Re-use the painted east causeway along the surveyed centre lane in Valley."""
from pathlib import Path
import re, cv2 as cv
import numpy as np
from PIL import Image

def causeway(source):
    path=Path(__file__).resolve().parents[1]/'src/Valley.zan'
    text=path.read_text('utf8')
    def points(key):
        part=text.split(' '+key+'=new int[]{')[1].split('}')[0]
        return np.array([int(a) for a in re.findall(r'\d+',part)],np.float32).reshape(-1,2)
    p=points('mid'); east=points('east')
    original=np.array(source); result=original.copy()
    # Sample the arc in unprojected world coordinates so paving stones retain their shape.
    factor=np.array([1,.75],np.float32)
    def curve(nodes):
        nodes=nodes/factor
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(nodes,axis=0),axis=1))]
        def get(q):
            x=np.linspace(0,s[-1],int(s[-1]*2))
            v=np.array([np.interp(x,s,nodes[:,k]) for k in range(2)],np.float32).T
            v=cv.GaussianBlur(v,(1,151),28)
            t=np.gradient(v,axis=0);t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),.00001)
            return v[q], t[q]
        return s,get
    s,mid=curve(p); a,road=curve(east)
    coords,dirs=mid(slice(None));lookup=np.linspace(0,s[-1],len(coords))
    start,end=a[4]+74,a[8]-4
    for y in range(64,2880,96):
        yy,xx=np.mgrid[y:y+96,450:3600].astype(np.float32)/3.4
        yy/=.75
        idx=np.interp(xx-yy,coords[:,0]-coords[:,1],np.arange(len(coords))).astype(int)
        for n in range(3):
            l=(xx-coords[idx,0])*dirs[idx,0]+(yy-coords[idx,1])*dirs[idx,1]
            idx=np.clip(idx+np.rint(l*2).astype(int),0,len(coords)-1)
        d=(yy-coords[idx,1])*dirs[idx,0]-(xx-coords[idx,0])*dirs[idx,1]
        u=lookup[idx]; r=(u+85)%(2*(end-start));r=start+np.minimum(r,2*(end-start)-r)
        b,t=road(np.rint(r*2).astype(int))
        rx=b[:,:,0]-t[:,:,1]*d;ry=b[:,:,1]+t[:,:,0]*d
        tile=cv.remap(original,rx*3.4,ry*2.55,cv.INTER_CUBIC)
        # Broken turf edges and separate cooler inner paving distinguish the lane.
        edge=48+1.6*np.sin(u*.32)+1.1*np.cos(u*.61)
        alpha=np.clip((edge-np.abs(d))/10,0,1)*np.clip((np.minimum(u,s[-1]-u)-83)/10,0,1)
        alpha*=np.clip((np.abs(u-s[8])-57)/9,0,1)
        patch=result[y:y+96,450:3600]; w=alpha[:,:,None]
        patch[:]=np.clip(tile*[.90,.96,1.05]*w+patch*(1-w),0,255).astype('uint8')
    # Inlay the original circular stone tower foundations over the new path.
    for k,j in [(4,4),(12,12)]:
        x,y=np.rint(p[k]*3.4).astype(int); sx,sy=np.rint(east[j]*3.4).astype(int)
        dy,dx=np.mgrid[-150:150,-200:200].astype(np.float32)
        stone=cv.remap(original,int(sx)+dx*1.09,int(sy)+dy*1.09,cv.INTER_CUBIC)
        w=np.clip((188-np.hypot(dx,dy/.75))/12,0,1)[:,:,None]
        patch=result[y-150:y+150,x-200:x+200]
        patch[:]=(stone*w+patch*(1-w)).astype('uint8')
    return Image.fromarray(result)

