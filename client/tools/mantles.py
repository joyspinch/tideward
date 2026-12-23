"""Faction brocade for the 7 hero mantles. Tile order matches Cloak.Build."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

atlas=Image.new('RGB',(2048,2048))
y,x=np.mgrid[:512,:512]; s=(x-256)/252; t=(y-4)/504
mask=np.cos(s*13+t*.7)
weave=np.sin((x+y)*1.5)*np.cos(.8*(x-y))
for side in range(2):
    for hero in range(7):
        im=Image.new('RGB',(1024,1024),'#ba1e35' if side else '#1955ba')
        d=ImageDraw.Draw(im)
        shade='#510d2a' if side else '#081f54'; gold='#ffc457'; light='#fff5bc'; deep='#341c32'
        accent=['#bcffff','#98eaff','#5cfff6','#e1a3ff','#f7ffff','#fff586','#5bffac'][hero]
        def poly(pts,c,outline=0):
            q=[(512+2*a,2*b) for a,b in pts];d.polygon(q,c)
            if outline:d.line(q+q[:1],deep,2*outline,joint='curve')
        def line(pts,c,w):d.line([(512+2*a,2*b) for a,b in pts],c,2*w,joint='curve')
        def drop(a,b,w,h,c,edge=0):poly([(a,b-h),(a+w,b),(a,b+h),(a-w,b)],c,edge)
        def mirror(pts,c,edge=0):
            for sign in [-1,1]:poly([(sign*a,b) for a,b in pts],c,edge)
        # Velvet panels and brocade hem, isolated from the motif by a dark keyline.
        mirror([(219,0),(256,0),(256,512),(0,512),(0,488),(109,440),(162,452),(215,400)],shade)
        mirror([(172,0),(215,0),(207,348),(135,418),(175,330)],'#90153c' if side else '#123a8d')
        for sign in [-1,1]:
            hem=[(sign*a,b) for a,b in [(235,0),(235,428),(167,481),(114,467),(0,499)]]
            line(hem,deep,22);line(hem,gold,13);line([(a-3*sign,b-4) for a,b in hem],light,4)
            line([(sign*a,b) for a,b in [(211,0),(211,377),(171,420),(114,408),(0,468)]],gold,5)
            drop(sign*170,444,23,24,gold,4);drop(sign*170,444,11,13,accent)
            drop(sign*211,266,13,30,gold,4);drop(sign*211,266,5,15,light)
            for i in range(4):drop(sign*(44+i*19),451-i*8,4,6,light)
        # V-shaped yoke, chain, and throat clasp
        poly([(-217,0),(217,0),(210,88),(0,201),(-210,88)],shade)
        for i in (0,1):line([(-214,60+i*22),(0,165+i*22),(214,60+i*22)],gold,7-i*3)
        drop(0,150,51,68,gold,8);drop(0,150,31,46,deep);drop(0,150,23,36,accent);drop(-6,141,9,16,light)
        if hero==0: # feathered arrow
            for j in range(3):
                a=172-j*27;b=220+j*59
                mirror([(24,b+44),(a,b-28),(a-31,b+21),(24,b+67)],light if j==0 else gold,6)
            poly([(0,181),(66,270),(14,248),(10,402),(0,441),(-10,402),(-14,248),(-66,270)],gold,6)
            drop(0,236,17,29,accent)
        elif hero==1: # battlements on a shield
            poly([(-144,201),(-76,225),(0,201),(76,225),(144,201),(119,338),(0,431),(-119,338)],gold,7)
            poly([(-120,233),(-74,250),(0,221),(74,250),(120,233),(99,325),(0,405),(-99,325)],shade)
            poly([(-77,259),(-44,259),(-44,285),(-19,285),(-19,252),(19,252),(19,285),(44,285),(44,259),(77,259),(53,331),(0,379),(-53,331)],light)
            drop(0,330,21,36,shade);drop(0,330,11,23,accent)
        elif hero==2: # breaking wave
            for j in range(2):
                a=np.linspace(0,4.64,96)+j*np.pi; r=np.linspace(26,153,96);width=24*np.sin(np.linspace(0,np.pi,96))**.7
                pts=[(v*np.cos(b),305+v*.85*np.sin(b)) for v,b in zip(np.r_[r+width,(r-width)[::-1]],np.r_[a,a[::-1]])]
                poly(pts,light if j else accent,6)
            drop(0,305,22,35,gold,4)
            for u in [-1,1]:drop(151*u,300,20,42,gold,5)
        elif hero==3: # twin crescents
            mirror([(15,204),(159,170),(98,236),(34,260),(137,330),(160,411),(98,362),(-89,255)],accent,8)
            mirror([(98,236),(144,196),(73,240),(-97,353),(-139,384)],light)
            drop(0,288,45,54,gold,6);drop(0,288,23,31,shade)
        elif hero==4: # royal trident
            mirror([(10,324),(83,291),(99,241),(71,257),(140,173),(157,267),(130,246),(110,314),(8,363)],gold,7)
            poly([(0,175),(55,259),(18,238),(15,390),(0,442),(-15,390),(-18,238),(-55,259)],light,7)
            drop(0,338,44,46,gold,6);drop(0,338,26,29,shade);drop(0,338,17,22,accent)
        elif hero==5: # fireburst
            mirror([(0,423),(100,370),(155,290),(90,316),(136,198),(47,263),(0,172)],gold,7)
            mirror([(0,398),(83,329),(36,341),(74,264),(11,298),(0,232)],shade)
            drop(0,335,42,47,accent,4);drop(0,335,17,24,light)
        else: # opening fern
            for j in range(3):
                b=188+75*j; a=162-26*j
                mirror([(10,b+101),(43,b+38),(a,b-12),(a-42,b+57)],accent if j!=1 else gold,7)
                mirror([(10,b+105),(28,b+77),(a-28,b+13),(52,b+78)],light)
            drop(0,315,18,131,gold,4);drop(0,254,32,55,accent,6);drop(0,254,9,31,light)
        rgb=np.asarray(im.resize((512,512),Image.Resampling.LANCZOS),dtype=float)
        sheen=1.11-.095*mask+.055*np.cos(11*s-3*t)+.022*weave-.22*np.exp(-t*6)-.09*s*s
        rgb=rgb*sheen[:,:,None]+np.maximum(0,-mask[:,:,None])**4*[5,11,17]
        tile=Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
        atlas.paste(tile,(hero%4*512,(side*2+hero//4)*512))
atlas.save(Path(__file__).resolve().parents[1]/'assets/mantles.png')
