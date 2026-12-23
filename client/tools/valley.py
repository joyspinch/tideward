from PIL import Image,ImageDraw
from pathlib import Path
root=Path(__file__).resolve().parents[2]
# Percentages in a square ground plane, projected vertically to 75%.
upper=[(14,86),(15,69),(19,53),(24,39),(33,27),(46,21),(61,17),(74,15),(86,14)]
lower=[(100-x,100-y) for x,y in upper[::-1]]
links=[[(15,69),(30,66),(41,57),(50,50),(57,41),(66,30),(74,15)],[(19,53),(32,48),(41,57),(47,68),(47,81)],[(53,19),(52,32),(57,41),(68,52),(81,47)],[(24,39),(32,48),(50,50),(68,52),(76,61)],[(33,27),(44,36),(50,50),(56,64),(67,73)],[(30,66),(39,74),(47,81)],[(53,19),(61,26),(66,30)]]
river=[(0,12),(20,23),(33,27),(40,41),(50,50),(59,59),(67,73),(80,77),(100,88)]
if __name__=='__main__':
    im=Image.new('RGB',(1600,1600),'#173b37');d=ImageDraw.Draw(im)
    def disk(x,y,r,c):d.ellipse(((x-r)*16,(y-r)*16,(x+r)*16,(y+r)*16),c)
    def path(nodes,width,c):
        d.line([(x*16,y*16) for x,y in nodes],c,width*16,joint='curve')
        for x,y in nodes:disk(x,y,width/2,c)
    path(river,9,'#238c98')
    for track in links:path(track,4,'#818e5c')
    for track in (upper,lower):
        path(track,10,'#708451');path(track,7,'#baa782')
        for k in [2,6]:disk(*track[k],5,'#afa07f')
    for x,y in [(14,86),(86,14),(50,50)]:disk(x,y,8 if x!=50 else 5,'#c5b890')
    im.resize((1600,1200)).save(root/'source/valley-ref.png')
