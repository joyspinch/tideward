"""Verify the single-file ZIP at three sizes on isolated desktops, with only Windows on PATH."""
from pathlib import Path
import sys, math, tempfile, zipfile, os, uuid, msvcrt, win32service,win32con,win32process,win32event
from PIL import Image,ImageChops,ImageStat,ImageDraw,ImageFont
build=Path(__file__).resolve().parents[2]/'build'
def ridge_preview():
    # Matched pairs, cropped from the full 200% renders without scaling UI.
    strip=Image.new('RGB',(1480,930),'#091c2a')
    draw=ImageDraw.Draw(strip)
    font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts/msyhbd.ttc'),25)
    for col,title in enumerate(('隐藏岩柱','开启岩柱')):
        draw.text((374+732*col,29),title,anchor='mm',font=font,fill=('#b1c8d2','#f6d79e')[col])
        for row,(k,x,y) in enumerate(((77,16,224),(78,759,125))):
            with Image.open(build/f'ridge{k+(0 if col else 7)}.png') as im:
                tile=im.crop((x,y,x+1448,y+856)).resize((724,428),Image.Resampling.LANCZOS)
                strip.paste(tile,(12+col*732,56+row*436))
    strip.save(build.parent/'preview/ridges.jpg',quality=96,subsampling=0)

def check_dais(frame,scale):
    # Project the bronze band independently. Some samples are occluded by
    # the tower or the hero. A missing decal leaves only the painted stones.
    hits=0
    for j in range(64):
        a=2*math.pi*(j+.5)/64
        x=155*math.cos(a)
        z=24+155*math.sin(a)
        depth=1-(z*.66143783+.42*.75)*1.31/1950
        u=round((640+1.31*x/depth)*scale/100)
        v=frame.height-round((360-1.31*(z*.75-.42*.66143783)/depth)*scale/100)
        t=round(3*scale/100)
        patch=frame.crop((u-t,v-t,u+t+1,v+t+1)).convert('RGB')
        samples=(patch.getpixel((i,j)) for i in range(patch.width) for j in range(patch.height))
        hits+=any(r-b>53 and r-g>11 and r>118 and g>90 for r,g,b in samples)
    assert hits>=54,(scale,hits)

def check_lane(frame,scale,software):
    # Independent ground projection of two 30-unit offsets halfway between
    # the heroes. Probe both edges in the original full-resolution image.
    norm=math.hypot(220,90)
    for sign in (-1,1):
        x=2400+sign*30*90/norm
        z=2265+sign*30*220/norm
        depth=1 if software else 1-(z-2240)*1.69*0.66143783/1950
        px=round((640+(x-2400)*1.69/depth)*scale/100)
        py=frame.height-round((360-(z-2240)*1.69*0.75/depth)*scale/100)
        r=round(4*scale/100)
        pixels=frame.crop((px-r,py-r,px+r+1,py+r+1)).convert('RGB')
        samples=(pixels.getpixel((i,j)) for i in range(pixels.width) for j in range(pixels.height))
        assert sum(red>227 and 60<green<132 and blue<105 for red,green,blue in samples)>=4,(scale,software,px,py)

compare_sun='--compare-sun' in sys.argv
frames=102

def capture(out,scale,sw,standard=False):
    name='TidewardVerify'+uuid.uuid4().hex
    desk=win32service.CreateDesktop(name,0,win32con.GENERIC_ALL,None)
    try:
        si=win32process.STARTUPINFO();si.lpDesktop=name
        assert si.lpDesktop.startswith('TidewardVerify')
        prefix=str(out/f'screen{scale}_{sw}_{int(standard)}_')
        env={**os.environ,'PATH':os.environ['SystemRoot']+'\\System32;'+os.environ['SystemRoot'],'TIDE_CAPTURE':prefix,'TIDE_IMPACTS':'0','TIDE_GALLERY':'0','TIDE_REPLAY':'0','TIDE_SCALE':str(scale),'TIDE_SOFTWARE':str(sw)}
        env['TIDE_REVIEW']='1'
        verify=compare_sun and not sw
        # Require a positive shader selection on both runs. Otherwise an
        # automatic fallback could silently compare the standard path to itself.
        with open(prefix+'render.log','wb') as log,open(os.devnull,'rb') as null:
            if verify:
                env.update(TIDE_STANDARD_GPU=str(int(standard)),TIDE_TIMING='1')
                si.dwFlags|=win32con.STARTF_USESTDHANDLES
                si.hStdInput=msvcrt.get_osfhandle(null.fileno())
                si.hStdOutput=si.hStdError=msvcrt.get_osfhandle(log.fileno())
                for handle in (si.hStdInput,si.hStdOutput):os.set_handle_inheritable(handle,True)
            p,thread,_,_=win32process.CreateProcess(str(out/'Tideward.exe'),None,None,None,verify,win32con.CREATE_NO_WINDOW,env,str(out),si)
        thread.Close()
        try:
            if win32event.WaitForSingleObject(p,90000)!=win32event.WAIT_OBJECT_0:
                win32process.TerminateProcess(p,1);win32event.WaitForSingleObject(p,5000);raise TimeoutError()
            status=win32process.GetExitCodeProcess(p)
            assert status==0,(scale,sw,hex(status),len(list(out.glob(Path(prefix).name+'*.bmp'))))
            if verify:
                expected=b'sun fallback' if standard else b'sun ready'
                assert expected in Path(prefix+'render.log').read_bytes().splitlines(),(scale,expected)
        finally:p.Close()
    finally:
        desk.CloseDesktop()
        del desk
    return prefix

def check_sun(prefix,reference,scale):
    # Compare native RGB pixels before resizing. Ignore the Windows title bar.
    # Full shadows remain enabled in the reference, only the shader changes.
    peak=0
    worst=0.0
    for k in range(frames):
        with Image.open(prefix+str(k)+'.bmp') as current,Image.open(reference+str(k)+'.bmp') as original:
            assert current.size==original.size
            w,h=current.size
            rect=(0,h-w*9//16,w,h)
            diff=ImageChops.difference(current.crop(rect).convert('RGB'),original.crop(rect).convert('RGB'))
            error=sum(ImageStat.Stat(diff).mean)/3
            maximum=max(hi for lo,hi in diff.getextrema())
            assert error<0.01 and maximum<=3,('sun',scale,k,error,maximum)
            peak=max(peak,maximum)
            worst=max(worst,error)
    print('Sun / standard GPU',scale,frames,'pairs, worst mean',worst,'peak channel',peak,flush=True)

with tempfile.TemporaryDirectory(dir=build) as folder:
    out=Path(folder)
    with zipfile.ZipFile(build.parent/'Tideward-Windows.zip') as z:
        assert z.namelist()==['Tideward.exe']
        z.extract('Tideward.exe',out)
    for scale,sw in [(100,1),(100,0),(150,0),(200,0)]:
        prefix=capture(out,scale,sw)
        if compare_sun and not sw:
            reference=capture(out,scale,sw,standard=True)
            check_sun(prefix,reference,scale)
        for k in range(frames):
            with Image.open(prefix+str(k)+'.bmp') as im:
                w,h=im.size
                assert w==1280*scale//100 and h>=720*scale//100,(w,h)
                assert len(im.resize((128,72)).getcolors(10000))>80
                if k>=95:
                    scene=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB')
                    if k==95:
                        pool=scene
                        pixels=(scene.getpixel((x,y)) for x in range(490,790) for y in range(100,411))
                        assert sum(b>200 and r>140 and b-g>45 for r,g,b in pixels)>280,('missing crown',scale,sw)
                    if k==96:
                        assert delta(pool.crop((280,220,840,535)),scene.crop((280,220,840,535)))>3
                    if k==97:
                        assert delta(pool.crop((1078,9,1272,38)),scene.crop((1078,9,1272,38)))>5
                    if k==100:
                        score=scene.crop((735,2,830,27))
                        assert sum(n for n,(r,g,b) in score.getcolors(2500) if r>190 and g>140 and b<145)>45,('core timer',scale,sw)
                    if k==101:
                        for x,(red,green,blue) in [(419,(0,1,1)),(610,(1,1,0)),(820,(1,0,1))]:
                            r,g,b=scene.getpixel((x,434))
                            assert (int(r>160),int(g>165),int(b>180))==(red,green,blue),('core damage',scale,sw,x,r,g,b)
                    if k in (98,99):
                        pixels=[scene.getpixel((x,y)) for x in range(1070,1274) for y in range(451,479)]
                        if k==98:
                            assert sum(r<140 and g>180 and b>200 for r,g,b in pixels)>100,('escort banner',scale,sw)
                            ring=(scene.getpixel((x,y)) for x in range(1167,1192) for y in range(584,609))
                            assert sum(r<130 and g>200 and b>215 for r,g,b in ring)>40,('escort ring',scale,sw)
                        else:
                            assert sum(r>195 and g>150 and b<145 for r,g,b in pixels)>100,('siege handoff',scale,sw)
                if k in (93,94):
                    scene=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB')
                    if k==93:push=scene
                    else:
                        # Same mid tower, with and without a living-hero advantage.
                        assert delta(push.crop((1070,451,1274,479)),scene.crop((1070,451,1274,479)))>10
                        x,y=1072+int(793*4/24),512+int(245*16/3/24)
                        ring=(push.getpixel((x+i,y+j)) for i in range(-14,15) for j in range(-14,15)
                              if 10**2<=i*i+j*j<=14**2)
                        assert sum(r>195 and g>150 and b<145 for r,g,b in ring)>40,('missing push marker',scale,sw)
                if 90<=k<=92:
                    scene=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB')
                    x,y=(685,232) if sw else (691,208)
                    badge=scene.crop((x-65,y-11,x+65,y+11))
                    pixels=(badge.getpixel((i,j)) for j in range(22) for i in range(130))
                    if k==90:outside=badge
                    if k==91:
                        assert delta(outside,badge)>20,('missing siege badge',scale,sw)
                        assert sum(r>195 and g>150 and b<145 for r,g,b in pixels)>150
                    if k==92:
                        assert sum(r>195 and g<155 and b<160 for r,g,b in pixels)>150
                if 63<=k<=68 and not sw:check_dais(im,scale)
                if k in (51,55,56):
                    check_lane(im,scale,sw)
                    ground=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB').crop((528,358,715,485))
                    if k==51:original=ground
                    if k==55:economy=ground
                    if k==56:
                        delta=lambda a,b:sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
                        print('Shadow toggle / restored mean error',delta(original,economy),delta(original,ground),flush=True)
                        assert delta(original,ground)<0.2
                        assert delta(original,economy)<0.2 if sw else delta(original,economy)>3
                if k==1:im.crop((0,h-w*9//16,w,h)).resize((1280,720)).save(build/f'standalone{scale}_{sw}.png')
                if k>=22:im.crop((0,h-w*9//16,w,h)).resize((1280,720)).save(build/f'aim{k}_{scale}_{sw}.png')
                if scale==200 and k in (48,49,54,72,76):
                    im.crop((0,h-w*9//16,w,h)).save(build/f'grove{k}.png')
                if scale==200 and 77<=k<90:
                    im.crop((0,h-w*9//16,w,h)).save(build/f'ridge{k}.png')
                if k in (77,78,79,84,85,86,87,88,89):
                    image=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB')
                    if k==77:ridges=[]
                    if k<=79:ridges.append(image)
                    elif k==88:
                        change=delta(image.crop((70,70,685,490)),ridges[0].crop((70,70,685,490)))
                        print('Simplified shadows',change,flush=True)
                        assert change==0 if sw else change>0.25,(scale,sw,k,change)
                    elif k in (87,89):
                        assert ImageChops.difference(ridges[0],image).getbbox() is None,'ridge reset'
                    else:
                        diff=ImageChops.difference(ridges[k-84],image)
                        change=sum(ImageStat.Stat(diff.crop((80,75,1040,555))).mean)/3
                        print('Ridge change',k,change,flush=True)
                        assert change==0 if sw else change>0.5,(scale,sw,k,change)
                        if k==84:
                            assert diff.crop((872,105,1160,475)).getbbox() is None,'ridge over lane'
                if 72<=k<=75:
                    field=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).convert('RGB').crop((418,65,953,330))
                    if k==72:forest=field
                    if k in (73,74):
                        change=delta(forest,field)
                        print('Forest motion' if k==73 else 'Forest lighting',change,flush=True)
                        assert change<0.1 if sw else change>0.35
                    if k==75:assert ImageChops.difference(forest,field).getbbox() is None,'forest reset'
                if 57<=k<=62:
                    image=im.crop((0,h-w*9//16,w,h)).convert('RGB')
                    if k in (57,60):baseline=image
                    if k==58:assert ImageChops.difference(baseline,image).getbbox() is None,'hidden enemy revealed'
                    if k==59:assert delta(baseline.resize((1280,720)).crop((460,145,820,495)),image.resize((1280,720)).crop((460,145,820,495)))>4
                    if k==61:
                        diff=ImageChops.difference(baseline,image).resize((1280,720))
                        ripple=sum(ImageStat.Stat(diff.crop((760,460,910,555))).mean)/3
                        path=sum(ImageStat.Stat(diff.crop((805,90,985,155))).mean)/3
                        assert path<0.1 and (ripple<0.1 if sw else ripple>0.5),(path,ripple)
                        print('River / dry path mean delta',ripple,path,flush=True)
                    if k==62:assert ImageChops.difference(baseline,image).getbbox() is None,'river reset'
                if 33<=k<38 and scale==200:
                    if k==33:skills=Image.new('RGB',(1432,5*236),'#071a28')
                    skills.paste(im.crop((0,h-228,1432,h)),(0,236*(k-33)))
                if 38<=k<42:
                    zone=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).crop((16,202,1264,534))
                    if k==39:rest=zone
                    if k==40:fade=zone
                    if k==41:
                        diff=lambda a:sum(ImageStat.Stat(ImageChops.difference(a,zone)).mean)
                        assert diff(rest)>diff(fade)>0.1,(scale,sw,diff(rest),diff(fade))
                if 43<=k<=45:
                    scene=im.crop((0,h-w*9//16,w,h)).resize((1280,720)).crop((560,115,875,485))
                    if k==43:standing=scene
                    if k==44:breaking=scene
                    if k==45:
                        assert all(sum(ImageStat.Stat(ImageChops.difference(a,scene)).mean)>10 for a in (standing,breaking))
        if scale==200:
            ridge_preview()
            skills.save(build.parent/'preview/skill-progression.jpg',quality=96,subsampling=0)
        print(frames,'isolated portable captures',w,h,'scale',scale,'software',sw,flush=True)
