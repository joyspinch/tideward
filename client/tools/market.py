from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
root=Path(__file__).resolve().parents[2]
out=root/'client/assets'
for name,rows in [('champions',1),('trade',3)]:
    image=Image.open(root/'source'/(name+'.png')).convert('RGB')
    w,h=image.width/3,image.height/rows
    for i in range(3*rows):
        x,y=(i%3)*w,(i//3)*h
        tile=image.crop((round(x)+3,round(y)+3,round(x+w)-3,round(y+h)-3))
        if rows==1:
            face=ImageOps.fit(tile,(256,256),Image.Resampling.LANCZOS)
            mask=Image.new('L',(1024,1024));ImageDraw.Draw(mask).ellipse((0,0,1023,1023),fill=255)
            face.putalpha(mask.resize(face.size,Image.Resampling.LANCZOS));face.save(out/f'hero{i+2}.png')
        else: ImageOps.fit(tile,(160,160),Image.Resampling.LANCZOS).save(out/f'item{i+1}.png')
# Software mode reuses the eight-direction animation sheets with class-specific colour accents.
import numpy as np
for team in range(2):
    for base,dest,tint in [(2,7,(162,70,243)),(3,8,(255,192,75)),(2,9,(255,93,36)),(5,10,(72,255,156))]:
        pixels=np.array(Image.open(out/f'u{team}{base}.png').convert('RGBA'))
        rgb=pixels[:,:,:3]; gray=(rgb.min(axis=2)>80)&(rgb.max(axis=2)-rgb.min(axis=2)<49)
        rgb[gray]=rgb[gray].astype(float)*np.array(tint)/255
        Image.fromarray(pixels).save(out/f'u{team}{dest}.png')
# First row is the relic set, followed by Q and R icons for styles 2, 3 and 4.
relics=Image.open(root/'source/relics.png').convert('RGB')
for i in range(9):
    x,y=i%3*relics.width//3,i//3*relics.height//3
    cell=relics.crop((x+3,y+3,x+relics.width//3-3,y+relics.height//3-3))
    cell.resize((160,160),Image.Resampling.LANCZOS).save(out/f'arc{i}.png')
faces=Image.open(root/'source/duo.png').convert('RGB')
spells=Image.open(root/'source/duospells.png').convert('RGB')
for i in range(2):
    x=i*faces.width//2
    face=ImageOps.fit(faces.crop((x+4,4,x+faces.width//2-4,faces.height-4)),(256,256),Image.Resampling.LANCZOS)
    face.putalpha(mask.resize(face.size,Image.Resampling.LANCZOS));face.save(out/f'hero{i+5}.png')
for i in range(8):
    x,y=i%4*spells.width//4,i//4*spells.height//2
    spells.crop((x+5,y+5,x+spells.width//4-5,y+spells.height//2-5)).resize((160,160),Image.Resampling.LANCZOS).save(out/f'duo{i}.png')
