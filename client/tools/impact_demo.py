"""Capture the 50 Hz impact demo on an isolated Windows desktop, without changing focus."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
import numpy as np
import win32con
import win32event
import win32process
import win32service
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[2]
build=root/'build'
exe=build/'Tideward.exe'
falls='--fall' in sys.argv
siege='--siege' in sys.argv
convoy='--convoy' in sys.argv
battery='--battery' in sys.argv
footwork='--footwork' in sys.argv
volley='--volley' in sys.argv
shore='--shore' in sys.argv
telegraph='--telegraph' in sys.argv
prefix='siege' if siege else ('fall' if falls else 'fx')
if convoy:prefix='convoy'
if battery:prefix='battery'
if footwork:prefix='footwork'
if volley:prefix='volley'
if telegraph:prefix='telegraph'
if shore:prefix='shore'
movie='impacts.mp4' if prefix=='fx' else prefix+'.mp4'
with tempfile.TemporaryDirectory(dir=build) as folder:
    exe=Path(shutil.copyfile(exe,Path(folder)/'Tideward.exe'))
    name='TidewardEffects'+uuid.uuid4().hex
    desktop=win32service.CreateDesktop(name,0,win32con.GENERIC_ALL,None)
    try:
        startup=win32process.STARTUPINFO()
        startup.lpDesktop=name
        env={**os.environ,'TIDE_CAPTURE':str(Path(folder)/'fx'),'TIDE_SCALE':'100','TIDE_IMPACTS':'1'}
        env['TIDE_SHORE']='1' if shore else '0'
        env['TIDE_FALL']='1' if falls else '0'
        env['TIDE_SIEGE']='1' if siege else '0'
        env['TIDE_CONVOY']='1' if convoy else '0'
        env['TIDE_BATTERY']='1' if battery else '0'
        env['TIDE_TELEGRAPH']='1' if telegraph else '0'
        env['TIDE_VOLLEY']='1' if volley else '0'
        env['TIDE_FOOTWORK']='1' if footwork else '0'
        process,thread,_,_=win32process.CreateProcess(str(exe),None,None,None,False,win32con.CREATE_NO_WINDOW,env,str(folder),startup)
        thread.Close()
        try:
            if win32event.WaitForSingleObject(process,120000)!=win32event.WAIT_OBJECT_0:
                win32process.TerminateProcess(process,1)
                win32event.WaitForSingleObject(process,5000)
                raise TimeoutError('Impact recording timed out')
            status=win32process.GetExitCodeProcess(process)
            if status!=0:
                done=len(list(Path(folder).glob('fx*.bmp')))
                if done:shutil.copyfile(Path(folder)/f'fx{done-1}.bmp',build/f'{prefix}-last.bmp')
                raise RuntimeError(f'Recording exited with {status:#x} after {done} frames')
        finally:
            process.Close()
    finally:
        desktop.CloseDesktop()
    frames=list(Path(folder).glob('fx*.bmp'))
    if len(frames)!=600:
        raise RuntimeError(f'Expected 600 frames, got {len(frames)}')
    events=(Path(folder)/'fxevents.txt').read_text('utf-8-sig').splitlines()
    cues=[(int(row.split()[0]),row.split()[1][:-1]) for row in events]
    board=Image.new('RGB',(1440,2025))
    marks=[12,24,27,29,31,35,38,43,55,72,75,80,171,192,211,215,218,223,226,257,350,364,377,380,453,462,468,472,476,480,485,498,513,528,551,581]
    if falls:
        marks=[12,22,27,31,36,40,44,48,52,58,69,99,140,155,170,185,199,219,237,257,260,265,270,274,278,282,286,291,320,370,387,411,435,450,568,588]
    if siege:
        marks=[1,5,8,11,16,24,32,42,54,70,111,145,181,188,195,220,262,266,270,305,338,380,402,420,424,430,438,442,446,450,454,470,485,515,570,599]
        broken=next(t for t,k in cues if k=='shatter' and t>=180)
        marks[22:24]=[broken+7,broken+55]
    if convoy:
        wreck=next(t for t,k in cues if t<300 and k=='crush' and (t,'coin') in cues)
        broken=next(t for t,k in cues if k=='shatter' and t>=300)
        marks=[1,7,12,14,17,19,21,24,27,45,65,85,100,120,136,150,165,wreck+20,210,275,300,320,340,355,360,364,368,380,400,420,445,470,490,broken+24,540,578]
    if battery:
        marks=[1,8,12,16,20,24,31,36,48,54,62,75,95,112,140,180,205,235,255,266,279,288,306,327,350,367,385,406,418,423,431,448,464,500,544,580]
    if volley:
        marks=[base+n for base in (0,150,300,450) for n in (0,4,6,8,12,21,29,55,104)]
    if footwork:
        starts=[next(t for t,k in cues if t>=150*i and k==name) for i,name in enumerate(('sword','blade','fork'))]
        marks=[t+dt for t,interval in zip(starts,(35,21,33)) for dt in (-4,0,1,2,3,4,6,interval,interval+3)]
        marks.extend([starts[0]+41,starts[0]+44,500,515,530,543,555,570,590])
    if telegraph:
        marks=[15,24,31,36,41,62,80,106,137,165,176,182,188,196,204,221,238,260,276,315,321,332,351,372,383,390,397,410,430,453,461,473,485,500,526,558]
    if shore:
        marks=[base+n for base in (0,150,300,450) for n in (1,22,42,50,60,69,81,94,122)]
    for i,idx in enumerate(marks):
        with Image.open(Path(folder)/f'fx{idx}.bmp') as frame:
            if frame.width!=1280 or frame.height<720:raise ValueError(frame.size)
            top=frame.height-720
            frame=frame.crop((0,top,1280,top+720))
            board.paste(frame.crop((280,115,1000,565)).resize((360,225)),(i%4*360,i//4*225))
            if volley or shore or telegraph or footwork or falls or siege or convoy or battery or idx>=450 or idx in (12,29,31,35,38,43,72,215,223,226,364,377,380):frame.save(build/f'{prefix}{idx}.png')
    board.save(build/f'{prefix}sheet.jpg',quality=95)
    if volley or shore or siege or convoy or battery or footwork or telegraph:
        strip=Image.new('RGB',(1424,1024),'#0b1e2c')
        pen=ImageDraw.Draw(strip)
        font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts/msyhbd.ttc'),23)
        if volley:
            shots=((12,'逐浪弓手 · 松弦',290,62),(158,'炮手 · 后坐',290,65),
                   (300,'集火指令 · 起始站位',245,86),(329,'两翼散开 · 继续射击',245,86))
        elif shore:
            shots=((60,'穿过芦苇 · 草叶让路',290,90),(219,'焰壳浅滩 · 踏水突进',290,90),
                   (350,'碧壳浅滩 · 闪避反击',290,90),(472,'高手 5v5 · 河口交锋',290,90))
        elif siege:
            shots=((16,'兵线交锋',243,101),(266,'防御塔转火',265,98),
                   (broken+7,'晶石破裂',265,98),(broken+55,'塔基残骸',327,103))
        elif convoy:
            shots=((19,'重甲卫士与炮车',290,92),(wreck+20,'炮车解体',350,91),
                   (355,'曲射攻塔',365,68),(broken+24,'塔冠崩解',365,68))
        elif telegraph:
            shots=((24,'破浪箭 · 横移躲避',278,84),(176,'火力覆盖 · 连续落点',273,123),
                   (397,'怒海与叠浪 · 双向交锋',276,107),(473,'高手 5v5 · 优先预警',284,103))
        elif footwork:
            shots=((starts[0]+41,'剑盾 · 反手破盾',290,78),(starts[1]+24,'双刃 · 换手追击',290,78),
                   (starts[2]+3,'长戟 · 踏步直刺',290,78),(555,'前排接战',290,78))
        else:
            shots=((12,'塔弹在途 · 提前补刀',292,83),(279,'保护守方 · 转火英雄',280,75),
                   (406,'连续锁定 · 满层塔弹',280,75),(431,'踏水出塔 · 解除锁定',220,90))
        for i,(number,title,x,y) in enumerate(shots):
            left=8+(i%2)*708
            row_y=6+(i//2)*510
            pen.text((left+350,row_y+21),title,anchor='mm',font=font,fill='#f4d9a4')
            with Image.open(build/f'{prefix}{number}.png') as frame:
                strip.paste(frame.crop((x,y,x+700,y+460)),(left,row_y+43))
        strip.save(root/'preview'/f'{prefix}.jpg',quality=97,subsampling=0)
    if footwork:
        detail=Image.new('RGB',(1224,412),'#0b1e2c')
        pen=ImageDraw.Draw(detail)
        for col,(offset,label) in enumerate(((6,'第一击 · 护盾吸收'),(41,'第二击 · 护盾破裂'),(44,'破盾后 · 碎片飞散'))):
            x=6+406*col
            pen.text((x+200,24),label,anchor='mm',font=font,fill='#f4d9a4')
            with Image.open(build/f'footwork{starts[0]+offset}.png') as frame:
                detail.paste(frame.crop((528,124,928,484)),(x,46))
        detail.save(root/'preview/guard.jpg',quality=97,subsampling=0)
    if falls:
        strip=Image.new('RGB',(1478,782),'#0b1e2c')
        pen=ImageDraw.Draw(strip)
        font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts/msyhbd.ttc'),24)
        for col,label in enumerate(('致命一击','失衡倒地','落地停留','逐渐消散')):
            pen.text((190+366*col,34),label,anchor='mm',font=font,fill='#f4d9a4')
        for row,steps in enumerate(((27,40,99,170),(260,274,320,411))):
            for col,number in enumerate(steps):
                x,y=(((566,66),(626,102),(620,107),(620,107)),
                     ((463,92),(380,106),(361,181),(361,181)))[row][col]
                with Image.open(build/f'fall{number}.png') as frame:
                    strip.paste(frame.crop((x,y,x+360,y+350)),(10+366*col,66+356*row))
        strip.save(root/'preview/fall.jpg',quality=97,subsampling=0)
        for number,key in [(320,'recap'),(511,'death-shop'),(568,'revived')]:
            with Image.open(Path(folder)/f'fx{number}.bmp') as frame:
                frame.crop((0,top,1280,top+720)).save(build/f'{key}.png')
    # Mix the exact decoded embedded samples and event times without playing through the desktop.
    audio=np.zeros((12*44100,2),dtype=np.float64)
    last={}
    sounds=list(Path(folder).glob('fx*.wav'))
    centers={s.stem[2:] for s in sounds if '_' not in s.stem}
    expected={s.stem for s in (root/'client/sfx').glob('*.ogg')}
    assert centers==expected and len(centers)==93,centers^expected
    directions=set()
    levels={}
    previous_bytes=0
    for sound in sounds:
        with wave.open(str(sound),'rb') as source:
            assert (source.getframerate(),source.getnchannels(),source.getsampwidth())==(44100,2,2)
            pcm=np.frombuffer(source.readframes(source.getnframes()),dtype='<i2').astype('f8').reshape(-1,2)
            previous_bytes+=pcm.size*4
            assert 0.035<np.sqrt(np.mean(pcm**2))/32768<.25 and abs(pcm).max()<32767, sound
            assert np.std(pcm[:,0]-pcm[:,1])>20,sound
            left,right=np.sqrt(np.mean(pcm**2,axis=0))
            ratio=1.18/.68 if sound.stem.endswith('_l') else (.68/1.18 if sound.stem.endswith('_r') else 1)
            assert abs(left/right-ratio)<.01,(sound,left/right)
    sources,peak,loads=map(int,(Path(folder)/'fxcache.txt').read_text('utf-8-sig').split())
    assert 0<peak<=8*1024**2 and sources+peak<previous_bytes and 0<loads<=len(events)
    print('Raw audio sample bytes: eager',previous_bytes,'originals',sources,'cache peak',peak,'demo loads',loads)
    (build/f'{prefix}events.txt').write_text('\n'.join(events))
    for line in events:
        frame,key,gain,pan=line.split();frame=int(frame)
        directions.add(int(pan))
        levels[frame]=levels.get(frame,0)+int(gain)
        suffix={-1:'_l',0:'',1:'_r'}[int(pan)]
        last[key]=frame
        with wave.open(str(Path(folder)/f'fx{key}{suffix}.wav'),'rb') as source:
            if (source.getframerate(),source.getnchannels(),source.getsampwidth())!=(44100,2,2):
                raise ValueError(source.getparams())
            samples=np.frombuffer(source.readframes(source.getnframes()),dtype='<i2').reshape(-1,2)*float(gain)/100
            start=frame*882
            out=audio[start:start+len(samples)]
            out+=samples[:len(out)]
    assert (volley or shore or footwork or falls or siege or convoy or battery or directions=={-1,0,1}) and max(levels.values())<=120
    print(len(centers),'clips,',len(sounds)-len(centers),'directional variants, max frame gain',max(levels.values()))
    required={'fall','finish','land','heal'} if falls else {'rush','gun','bow','blast','cross','shatter'}
    if shore:
        required={'rush','land','danger','fork','bow','heal'}
        for t in (79,216,346):assert (t,'rush') in cues and (t+7,'land') in cues,cues
    if telegraph:
        required={'danger','blast','spray','heal','rush'}
        assert [t for t,k in cues if k=='danger' and t<150]==[21],cues
        assert [t for t,k in cues if k=='blast' and 150<=t<240]==[180,192,204],cues
        assert [t for t,k in cues if k=='danger' and 150<=t<240]==[162,186],cues
        assert (30,'rush') in cues and (37,'land') in cues and (334,'pierce') in cues,cues
    if volley:
        # Both opening duels target an armoured halberdier (steel contact).
        required={'bow','gun','steel','blast','reload'}
        for launch,weapon in ((6,'bow'),(156,'gun')):
            assert (launch,weapon) in cues and (launch+11,'steel') in cues,cues
        assert (167,'reload') in cues and (265,'blast') in cues,cues
        assert any(320<=t<336 and k in ('bow','gun') for t,k in cues),cues
    if footwork:
        required={'sword','fork','blade','guard','shatter','cross'}
        assert all((t+3,k) in cues for t,k in zip(starts,('guard','steel','steel'))),cues
        assert (starts[0]+38,'shatter') in cues,cues
    if battery:
        required={'bow','charge','coin','rush','danger','shield'}
        assert sum(t<200 and key=='coin' for t,key in cues)==3,cues
        alarms=[t for t,key in cues if key=='danger' and t>=200]
        exit_at=next(t for t,key in cues if key=='rush' and t>=200)
        assert len(alarms)==1 and sum(alarms[0]<t<exit_at and key=='charge' for t,key in cues)==4,cues
    if convoy:
        required={'gun','blast','bow','charge','coin','shatter','crush'}
        def times(name):return [t for t,k in cues if t>=300 and k==name]
        assert len(times('gun'))>=2 and len(times('gun'))==len(times('blast')),cues
        assert all(0<land-fire<=16 for fire,land in zip(times('gun'),times('blast'))),cues
        assert times('shatter')==times('blast')[-1:] and times('shatter')[0]+30 in times('crush'),cues
        assert any(t<300 and k=='crush' and (t,'coin') in cues for t,k in cues),cues
    if siege:
        required={'coin','charge','shatter','crush','tide'}
        breaks=[t for t,name in cues if name=='shatter']
        assert len(breaks)==1 and (breaks[0]+30,'crush') in cues
    if falls:
        impacts=[frame for frame,key in cues if key in ('finish','fall')]
        assert len(impacts)==2 and [frame for frame,key in cues if key=='land']==[frame+26 for frame in impacts]
    missing=required-{key[:-1] for key in last}
    if missing:raise RuntimeError(f'Missing sounds in {prefix}: {sorted(missing)}')
    if np.max(np.abs(audio))<1500:raise RuntimeError('Low mix level')
    audio[-1764:]*=np.linspace(1,0,1764)[:,None]
    print('Unscaled peak',np.max(np.abs(audio))/32768)
    audio*=min(1.0,30000/np.max(np.abs(audio)))
    mix=Path(folder)/'mix.wav'
    with wave.open(str(mix),'wb') as dest:
        dest.setparams((2,2,44100,len(audio),'NONE',''))
        dest.writeframes(audio.astype('<i2').tobytes())
    print(len(events),'sound events',list(last))
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','50','-i',str(Path(folder)/'fx%d.bmp'),'-i',str(mix),'-vf',f'crop=1280:720:0:{top}','-c:a','aac','-b:a','192k','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(root/'preview'/movie)],check=True)
print('Recorded 600 frames in an isolated desktop.')
