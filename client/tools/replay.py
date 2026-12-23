"""Record six six-second encounters using fixed simulation ticks at normal speed."""
import subprocess, os, tempfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
exe=root/'build/Tideward.exe'
with tempfile.TemporaryDirectory(dir=root/'build') as folder:
    env={**os.environ, 'TIDE_SCALE':'100','TIDE_CAPTURE':str(Path(folder)/'view'),'TIDE_REPLAY':'1'}
    subprocess.run([exe],env=env,check=True,cwd=folder,timeout=100)
    frames=sorted(Path(folder).glob('view*.bmp'))
    assert len(frames)==900,len(frames)
    with Image.open(frames[0]) as first:
        top=first.height-720
        assert top>=0 and first.width==1280,first.size
    board=Image.new('RGB',(1440,900))
    for i,idx in enumerate([0,24,32,38,48,61,72,89,150,176,184,192,210,223,232,256]):
        with Image.open(Path(folder)/f'view{idx}.bmp') as frame:
            crop=frame.crop((460,top+205,820,top+430));board.paste(crop,(i%4*360,i//4*225))
    board.save(root/'build/motion.jpg',quality=95)
    with Image.open(Path(folder)/'view410.bmp') as frame:
        frame.crop((0,top,1280,top+720)).save(root/'preview/middle.png')
    for idx,name in [(350,'crossing'),(494,'camps'),(216,'night'),(683,'artillery'),(832,'garden')]:
        with Image.open(Path(folder)/f'view{idx}.bmp') as frame:
            frame.crop((0,top,1280,top+720)).save(root/'preview'/(name+'.png'))
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','25','-i',str(Path(folder)/'view%d.bmp'),'-vf',f'crop=1280:720:0:{top}','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(root/'preview/duel.mp4')],check=True)

scenes=Image.new('RGB',(1920,1080))
for i,scene in enumerate(('draft','shop','artillery','garden')):
    with Image.open(root/'preview'/f'{scene}.png') as image:
        scenes.paste(image.resize((960,540),Image.Resampling.LANCZOS),(i%2*960,i//2*540))
scenes.save(root/'preview/scenes.jpg',quality=96)
