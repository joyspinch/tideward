from pathlib import Path
from PIL import Image
import os,subprocess
root=Path(__file__).resolve().parents[2]
exe=root/'build/Tideward.exe'
shots=root/'build/check'
subprocess.run([exe],env={**os.environ,'TIDE_CAPTURE':str(shots)},check=True,timeout=50,cwd=root.parent)
for i,stage in enumerate(['menu','match','pause','result','base','river','tower','scoreboard','shop','asymmetric','full','heroes','profile','backs','relics','loadouts','forge','recipe','crafted','draft','roster','duo']):
    src=shots.with_name('check'+str(i)+'.bmp');assert src.stat().st_mtime>=exe.stat().st_mtime
    with Image.open(src) as im:
        w,h=im.size
        assert w>=800 and h>=450 and len(im.resize((128,72)).getcolors(10000))>80
        im.crop((0,max(0,h-round(w*9/16)),w,h)).save(root/'preview'/(stage+'.png'))
        print(stage,im.size)


lineup=Image.new('RGB',(1920,1440))
for j,name in enumerate(('heroes','profile','backs')):
    with Image.open(root/'preview'/(name+'.png')) as image:
        strip=image.resize((1920,1080),Image.Resampling.LANCZOS).crop((0,210,1920,690))
        lineup.paste(strip,(0,j*480))
lineup.save(root/'preview/lineup.jpg',quality=97)
