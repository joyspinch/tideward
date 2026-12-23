"""Fifteen turns of the actual model gallery at 50 simulation ticks / second."""
import subprocess, os, tempfile, uuid, win32con, win32event, win32process, win32service
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
root=Path(__file__).resolve().parents[2]
portraits=os.getenv('TIDE_PORTRAITS')=='1'
expressions=os.getenv('TIDE_EXPRESSIONS')=='1'
heads=portraits or os.getenv('TIDE_HEADS')=='1'
if expressions and heads:raise ValueError('Select only one gallery recording mode')
with tempfile.TemporaryDirectory(dir=root/'build') as folder:
    path=Path(folder)
    env=dict(os.environ,TIDE_SCALE='200' if heads or expressions else '100',TIDE_CAPTURE=str(path/'view'),TIDE_GALLERY='1',TIDE_REPLAY='0',TIDE_SOFTWARE='0')
    env['TIDE_HEADS']='1' if heads else '0'
    exe=root/'build/Tideward.exe'
    name='TidewardGallery'+uuid.uuid4().hex
    desktop=win32service.CreateDesktop(name,0,win32con.GENERIC_ALL,None)
    try:
        startup=win32process.STARTUPINFO()
        startup.lpDesktop=name
        process,thread,_,_=win32process.CreateProcess(str(exe),None,None,None,False,win32con.CREATE_NO_WINDOW,env,str(folder),startup)
        thread.Close()
        try:
            if win32event.WaitForSingleObject(process,120000)!=win32event.WAIT_OBJECT_0:
                win32process.TerminateProcess(process,1)
                win32event.WaitForSingleObject(process,5000)
                raise TimeoutError('Gallery recording timed out')
            if win32process.GetExitCodeProcess(process)!=0:
                raise RuntimeError((win32process.GetExitCodeProcess(process),len(list(path.glob('view*.bmp')))))
        finally:
            process.Close()
    finally:
        desktop.CloseDesktop()
    if expressions:
        assert len(list(path.glob('view*.bmp')))==270
        board=Image.new('RGB',(1470,980),'#091d2c')
        pen=ImageDraw.Draw(board)
        font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts/msyhbd.ttc'),25)
        for i,label in enumerate(('待机','攻击','受击','眨眼')):
            pen.text((186+366*i,34),label,anchor='mm',font=font,fill='#f4d9a4')
        for k in range(270):
            with Image.open(path/f'view{k}.bmp') as img:
                assert img.width==2560 and img.height>=1440,img.size
                top=img.height-1440
                shot=img.crop((800,top+214,1760,top+934))
                scene,frame=divmod(k,90)
                marks=(5,41,61,(81,35,24)[scene])
                if frame in marks:
                    left,up=300,260
                    if frame==41:left,up=((223,342),(217,334),(304,245))[scene]
                    if frame==61:left,up=300,220
                    if frame==marks[3]:left=350 if scene==0 else 261
                    board.paste(shot.crop((left,up,left+360,up+300)),(6+marks.index(frame)*366,62+scene*306))
        board.save(root/'preview/expressions.jpg',quality=97,subsampling=0)
        subprocess.run(['ffmpeg','-v','error','-y','-framerate','25','-i',str(path/'view%d.bmp'),'-vf',f'crop=1200:900:680:{top+192}','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','14','-movflags','+faststart',str(root/'preview/expressions.mp4')],check=True)
        raise SystemExit(0)
    if heads:
        assert len(list(path.glob('view*.bmp')))==60
        dest=root/'build/heads'
        dest.mkdir(exist_ok=True)
        lineup=Image.new('RGB',(1500,900))
        for k in range(60):
            with Image.open(path/f'view{k}.bmp') as img:
                assert img.width==2560 and img.height>=1440,img.size
                img=img.crop((920,img.height-1336,1640,img.height-616))
                hero,angle=divmod(k,4)
                img.save(dest/f'{hero}-{angle}.png')
                if angle:
                    assert sum(ImageStat.Stat(ImageChops.difference(img,prev)).mean)>15
                if angle==1:
                    lineup.paste(img.resize((300,300),Image.Resampling.LANCZOS),(hero%5*300,hero//5*300))
                    if portraits and hero>=7:
                        img.crop((44,70,660,686)).resize((192,192),Image.Resampling.LANCZOS).save(root/f'client/assets/hero{hero}.png')
                prev=img
        lineup.save(root/'preview/heads.jpg',quality=96)
        raise SystemExit(0)
    assert len(list(path.glob('view*.bmp')))==1125
    board=Image.new('RGB',(15*360,4*440))
    for hero in range(15):
        for j,n in enumerate((2,24,43,62)):
            with Image.open(path/f'view{75*hero+n}.bmp') as img:
                top=img.height-720
                assert img.width==1280 and top>=0,img.size
                crop=img.crop((370,top+10,910,top+670)).resize((360,440),Image.Resampling.LANCZOS)
                if j:assert sum(ImageStat.Stat(ImageChops.difference(crop,last)).mean)>20
                board.paste(crop,(hero*360,j*440));last=crop
    board.crop((0,0,7*360,1760)).resize((1260,880)).save(root/'preview/armor.jpg',quality=96)
    board.crop((7*360,0,15*360,1760)).resize((1440,880)).save(root/'preview/expedition.jpg',quality=96)
    board.save(root/'build/gallery-board.jpg',quality=96)
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','25','-i',str(path/'view%d.bmp'),'-vf',f'crop=1280:720:0:{top}','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(root/'preview/gallery.mp4')],check=True)



