"""Inlaid brass and enamel frames, drawn at 3x the logical HUD size."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,math
S=3;root=Path(__file__).resolve().parents[1]/'assets'
def points(a):return [(round(x*S),round(y*S)) for x,y in a]
def line(a,c,w=1):draw.line(points(a),c,round(w*S),joint='curve')
def poly(a,c):draw.polygon(points(a),c)
def start(w,h):
 global img,draw
 img=Image.new('RGBA',(w*S,h*S));draw=ImageDraw.Draw(img)
def inlay(verts):
 w,h=img.size
 mask=Image.new('L',(w,h));ImageDraw.Draw(mask).polygon(points(verts),247)
 y,x=np.mgrid[:h,:w]/S
 noise=np.random.default_rng(99).normal(0,1.45,(h,w))
 g=np.clip(1-y*S/h,0,1)**2*12+noise+np.sin(x*.093+y*.052)*.9
 panel=Image.fromarray(np.clip(np.stack([7+g*.47,22+g*1.5,36+g*1.7],axis=2),0,255).astype('uint8'))
 img.paste(panel,(0,0),mask)
 line(verts+[verts[0]],'#070d17',6);line(verts+[verts[0]],'#93652f',3);line(verts+[verts[0]],'#e7c37d',1.1)
def diamond(x,y,r):
 for k,c in [(1.4,'#111622'),(1.1,'#dfb976'),(.83,'#0d5360'),(.48,'#60ebe3')]:
  a=k*r;poly([(x-a,y),(x,y-1.29*a),(x+a,y),(x,y+1.29*a)],c)
def finish(name):
 shade=Image.new('RGBA',img.size,'#000917');shade.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(3*S)))
 shade.alpha_composite(img);shade.save(root/(name+'.png'))
start(1068,132)
inlay([(5,130),(5,45),(24,26),(315,26),(335,12),(703,12),(722,26),(1047,26),(1061,41),(1061,130)])
for x in [335,720,978]:
 line([(x,36),(x,118)],'#3a5464',2);line([(x,45),(x,110)],'#a38958',.8);diamond(x,76,3.5)
for flip in [1,-1]:
 for j in range(3):
  line([(519+flip*(163-j*18),16+j*3),(519+flip*(55-j*7),16+j*3),(519+flip*(40-j*6),21+j*3),(519+flip*11,21+j*3)],['#efcf8a','#927346','#456273'][j],1.1)
 line([(519+flip*16,11),(519+flip*9,16),(519,16)],'#ffdc8c',1.5)
diamond(519,19,6)
for r,c in [(47,'#040e1a'),(45.5,'#c39753'),(44,'#263949'),(42,'#ebc987')]:
 draw.ellipse(points([(51-r,78-r),(51+r,78+r)]),fill=c)
line([(105,66),(312,66)],'#436570',1)
finish('enamel')
start(446,66)
inlay([(9,-6),(437,-6),(437,13),(413,44),(282,44),(266,52),(180,52),(164,44),(33,44),(9,13)])
for flip in (-1,1):
 line([(223+flip*42,47),(223+flip*62,37),(223+flip*100,37)],'#be9e65',1)
 line([(223+flip*44,48),(223+flip*110,48),(223+flip*123,43)],'#d3b27a',1)
 diamond(223+flip*45,46,3.6)
finish('crown')
