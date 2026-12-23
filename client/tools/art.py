from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageFilter,ImageOps,ImageEnhance
import numpy as np
import cv2
root=Path(__file__).resolve().parents[2]
src=root/'source';out=root/'client/assets'
L=Image.Resampling.LANCZOS

def open_art(name): return Image.open(src/(name+'.png')).convert('RGB')
def save(im,name):im.save(out/(name+'.png'))
def isolate(im):
    a=np.array(im); val=a.min(axis=-1)
    alpha=np.clip((248-val.astype('float32'))/26,0,1)
    # Preserve white highlights that are fully enclosed inside a costume.
    mask=(alpha<.32).astype('uint8'); cv2.floodFill(mask,None,(0,0),2)
    count, cc, stats, _ = cv2.connectedComponentsWithStats((mask==1).astype('uint8'))
    for i in range(1,count):
        if stats[i,4]<250:alpha[cc==i]=1
    rgb=np.clip(255-(255.-a)/np.maximum(.001,alpha[:,:,None]),0,255)
    im=Image.fromarray(np.dstack([rgb,alpha*255]).astype('uint8'))
    return im.crop(im.getbbox())

def red(im):
    hsv=cv2.cvtColor(np.array(im.convert('RGB')),cv2.COLOR_RGB2HSV)
    h,s,v=cv2.split(hsv); m=(h>79)&(h<141)&(s>22)
    h[m]=((h[m].astype('int32')-110)//3+179)%180;s[m]=np.minimum(255,s[m]*1.17)
    im2=Image.fromarray(cv2.cvtColor(cv2.merge([h,s,v]),cv2.COLOR_HSV2RGB));im2.putalpha(im.getchannel('A'));return im2

def actors(name,index):
    im=open_art(name);a=np.array(im);mask=(a.min(axis=-1)<199).astype('uint8')
    _,lab,stats,centers=cv2.connectedComponentsWithStats(cv2.dilate(mask,np.ones((3,3),'uint8')))
    boxes={}
    for idx,(x,y,w,h,area) in enumerate(stats):
        if idx==0 or area<2000:continue
        cx,cy=centers[idx];j=int(cx/409.6);i=int(cy/409.6)
        if (j,i) in boxes:print(name,'extra',j,i,w,h);continue
        boxes[j,i]=(x,y,w,h,idx)
    print(name,len(boxes))
    atlas=Image.new('RGBA',(5*256,8*256))
    for row in range(8):
        i=min(row,8-row)
        for j in range(5):
            x,y,w,h,idx=boxes[j,i]
            a0=max(0,x-3);b0=max(0,y-3);a1=x+w+3;b1=y+h+3
            data=a[b0:b1,a0:a1].copy();labels=lab[b0:b1,a0:a1]
            data[(labels!=idx)&(labels!=0)]=255
            actor=isolate(Image.fromarray(data));aw,ah=actor.size
            # Offset any extra reach of the weapon relative to the hips.
            center=np.nonzero(np.array(actor.getchannel('A'))[ah//3:ah*9//10]>140)[1].mean()
            scale=min(.62,226/ah,244/aw,126/max(1,aw-center),125/max(1,center))
            size=round(aw*scale),round(ah*scale)
            frame=Image.new('RGBA',(256,256));frame.alpha_composite(actor.resize(size,L),(round(128-center*scale),231-size[1]))
            if row>4: frame=ImageOps.mirror(frame)
            atlas.alpha_composite(frame,(j*256,row*256))
    aim=open_art(name+'aim');hw=aim.width//2
    for side in range(2):
        for time in range(2):
            x,y=side*hw,time*hw
            a=isolate(aim.crop((x,y,x+hw,y+hw)));a.thumbnail((232,224),L)
            pose=3+time;row=4*side
            atlas.paste((0,0,0,0),(pose*256,row*256,(pose+1)*256,(row+1)*256))
            atlas.alpha_composite(a,(pose*256+128-a.width//2,row*256+233-a.height))
    save(atlas,'u0'+str(index));save(red(atlas),'u1'+str(index))

for i,name in enumerate(['bow','guard','soldier','mage']):actors(name,i+2)
units=open_art('units')
for i,rect in enumerate([(0,730,820,1536),(1640,0,2304,807)]):
    im=isolate(units.crop(rect));im.thumbnail((384,384),L)
    stage=Image.new('RGBA',(384,384));stage.alpha_composite(im,((384-im.width)//2,384-im.height));save(stage,'u0'+str(i));save(red(stage),'u1'+str(i))
for name in ('icons','magic'):
    im=open_art(name);w=im.width//2
    for i in range(4):
        a=i%2*w;b=i//2*w;tile=im.crop((a+3,b+3,a+w-3,b+w-3))
        if name=='icons':save(tile.resize((180,180),L),'skill'+str(i))
        else:
            rgb=np.asarray(tile).astype('float32');alpha=rgb.max(axis=2);rgb=np.clip(rgb*255/np.maximum(1,alpha[:,:,None]),0,255)
            pic=Image.fromarray(np.dstack([rgb,alpha]).astype('uint8')).resize((440,440),L)
            save(pic,'fx'+str(i))
import ground
import finish
import spruce
import enamel
lobby=open_art('lobby');save(lobby,'lobby')
for i,box in enumerate([(275,83,617,425),(1571,81,1913,423)]):
    pic=lobby.crop(box).resize((256,256),L);mask=Image.new('L',(1024,1024));ImageDraw.Draw(mask).ellipse((1,1,1022,1022),255);pic.putalpha(mask.resize((256,256),L));save(pic,'hero'+str(i))
save(Image.open(out/'hero0.png'),'icon')
# Cutout of the blue crystal on the shrine, surrounded with a soft glow.
im=Image.open(out/'u00.png');gem=im.crop((135,0,247,185));m=Image.new('L',gem.size);ImageDraw.Draw(m).polygon([(58,0),(108,75),(58,182),(6,75)],255);gem.putalpha(Image.fromarray(np.minimum(np.array(m),np.array(gem.getchannel('A')))))
save(gem,'pearl')
# Transparent gold title at 2x resolution.
mask=Image.new('L',(1160,280));pen=ImageDraw.Draw(mask);font=ImageFont.truetype('C:/Windows/Fonts/STKAITI.TTF',218)
for i,c in enumerate('潮汐双塔'):pen.text((229+i*233,125),c,255,font,anchor='mm',stroke_width=2)
im=Image.new('RGBA',mask.size);sh=Image.new('RGBA',mask.size,'#020c18');sh.putalpha(mask.filter(ImageFilter.GaussianBlur(10)));im.alpha_composite(sh,(0,7));
for off,colour in [(6,'#553019'),(3,'#c18844'),(0,'#ffe8aa')]:
    plane=Image.new('RGBA',im.size,colour);plane.putalpha(mask)
    if off==0:
        data=np.array(plane);data[:,:,:3]=np.array([np.interp(np.arange(im.height),[20,100,191,260],v) for v in [[254,255,225,255],[210,252,169,217],[122,227,89,138]]]).T[:,None,:];plane=Image.fromarray(data)
    im.alpha_composite(plane,(0,off))
save(im,'title')


import market
import roundel
import mantles
import astrolabe
