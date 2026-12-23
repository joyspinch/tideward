"""Exercise this build's own Win32 client without moving the desktop pointer."""
import ctypes as ct,subprocess,time,os,sys
from pathlib import Path
from ctypes import wintypes as w
from PIL import ImageGrab,Image
root=Path(__file__).resolve().parents[2]; u=ct.windll.user32
u.SetThreadDpiAwarenessContext(ct.c_void_p(-4))
u.GetDpiForWindow.argtypes=[w.HWND]
exe=root/'build/Tideward.exe';temp=root/'build/qa';temp.mkdir(exist_ok=True)
timing='--timing' in sys.argv
drag=timing and '--drag' in sys.argv
pan=timing and ('--pan' in sys.argv or drag)
full=timing and ('--full' in sys.argv or pan)
entry=timing and '--entry' in sys.argv
if entry and full:raise ValueError('choose either --entry or --full')
if timing and '--isolated' in sys.argv:
    # The child and its game inherit a private desktop. Window captures on
    # inactive desktops can be black, so Standalone.py handles pixel checks.
    import uuid,win32service,win32con,win32process,win32event
    name='TidewardTiming'+uuid.uuid4().hex
    desk=win32service.CreateDesktop(name,0,win32con.GENERIC_ALL,None)
    try:
        info=win32process.STARTUPINFO();info.lpDesktop=name
        output=temp/'benchmark.log'
        args=[sys.executable,'-B',str(Path(__file__).resolve()),'--timing','--private']
        if full:args.append('--full')
        if pan:args.append('--drag' if drag else '--pan')
        if entry:args.append('--entry')
        env=dict(os.environ)
        child,thread,_,_=win32process.CreateProcess(sys.executable,subprocess.list2cmdline(args),None,None,False,
            win32con.CREATE_NO_WINDOW,env,str(root),info)
        thread.Close()
        try:
            if win32event.WaitForSingleObject(child,100000)!=win32event.WAIT_OBJECT_0:raise TimeoutError('timing test')
            code=win32process.GetExitCodeProcess(child)
        finally:child.Close()
        print(output.read_text(encoding='utf-8'))
    finally:desk.CloseDesktop()
    sys.exit(code)
if timing and '--private' in sys.argv:
    sys.stdout=sys.stderr=(temp/'benchmark.log').open('w',encoding='utf-8')
log=(temp/'timing.log').open('wb') if timing else None
p=subprocess.Popen([exe],cwd=temp,stdout=log,env={**os.environ,'ZAN_GAME_DATA_DIR':str(temp),'TIDE_TIMING':'1' if timing else '0'})
hwnd=0
@ct.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
def check(handle,_):
    global hwnd
    pid=w.DWORD();u.GetWindowThreadProcessId(handle,ct.byref(pid));s=ct.create_unicode_buffer(256);u.GetWindowTextW(handle,s,256)
    if pid.value==p.pid and 'TIDEWARD' in s.value and u.IsWindowVisible(handle):hwnd=handle
    return True

def post(msg,key,lp=0):
    assert u.PostMessageW(hwnd,msg,key,lp)
def key(k): post(256,k,1);post(257,k,0xC0000001)
def click(x,y,right=False):
    pos=int(x*scale)+(int(bar+y*scale)<<16);post(512,0,pos);time.sleep(.12);post(516 if right else 513,2 if right else 1,pos);time.sleep(.1);post(517 if right else 514,0,pos);time.sleep(.25)
def shot(s):
    time.sleep(.45)
    if timing and '--private' in sys.argv:return
    im=ImageGrab.grab(window=hwnd);assert im.width>=800
    im.thumbnail((860,540));im.save(temp/(s+'.png'));return im
def capture_client():
    for _ in range(12):
        img=ImageGrab.grab(window=hwnd).convert('RGB')
        if img.size==(round(scale*1280),round(scale*720)+bar):return img
        time.sleep(.2)
    raise AssertionError(f'Window capture size {img.size}, minimized={u.IsIconic(hwnd)}')

def closeup():
    click(870,245);click(820,394);click(820,442);key(13);time.sleep(1.7)
    for i in range(14):
        post(522,120<<16,(500<<16)+500);time.sleep(.06)
    time.sleep(.4)
    img=capture_client()
    img.crop((0,bar,img.width,img.height)).save(root/'preview/zoom.png')

def gallery():
    from PIL import ImageChops, ImageStat
    def photo(name):
        time.sleep(.48)
        img=capture_client();img=img.crop((0,bar,img.width,img.height))
        img.save(root/'preview'/f'{name}.png')
        return img.resize((1280,720))
    def changed(a,b):
        crop=ImageChops.difference(a,b).crop((435,128,845,580))
        assert sum(ImageStat.Stat(crop).mean)>12
    click(870,245);click(965,97);time.sleep(1.2)
    a=photo('gallery');click(135,153);b=photo('archer');changed(a,b)
    def pos(x):return int(scale*x)+(int(bar+scale*360)<<16)
    post(513,1,pos(455));time.sleep(.1)
    for x in range(465,766,10):post(512,1,pos(x));time.sleep(.017)
    post(514,0,pos(765));c=photo('mantle');changed(b,c)
    for i in range(3):post(522,120<<16,pos(600));time.sleep(.06)
    d=photo('inspect');changed(c,d)
    click(1124,224);key(84);key(70);e=photo('gait');changed(d,e)
    key(32);key(82);key(39);shot('galleryAttack');key(27);time.sleep(.55)
    def selected(i):
        img=capture_client();x=int((295+i*115)*scale);y=bar+int(174*scale)
        assert any(r>190 and g>140 and b<155 for _,(r,g,b) in img.crop((x,y-2,x+5,y+5)).getcolors()),'draft choice'
    selected(5);key(73);time.sleep(.24);key(55);time.sleep(.25);click(1140,550);time.sleep(.4);selected(6)
    click(641,580);time.sleep(.95);key(27);shot('galleryStart')
    print('Gallery controls, cancel, accept and battle launch exercised')

def direct_entry():
    # Enter as soon as the window is visible. Check the first match and a
    # return to the lobby so a partly primed scene cannot be mistaken for a new one.
    for n in (1,2):
        started=time.monotonic();key(13)
        logged=False
        deadline=started+15
        while time.monotonic()<deadline and p.poll() is None:
            lines=(temp/'timing.log').read_text().splitlines()
            games=[i for i,s in enumerate(lines) if s.startswith('match ')]
            if len(games)==n:
                count=sum(s.startswith('frame ') for s in lines[games[-1]:])
                if count and not logged:
                    print(f'entry #{n} key to first frame log={round((time.monotonic()-started)*1000)}ms')
                    logged=True
                if count>=12:break
            time.sleep(.01)
        else:raise RuntimeError(f'match {n} failed to render')
        if n==1:
            key(27);time.sleep(.25);key(72);time.sleep(.3)

def pan_map():
    # Sweep the bases, river and outer lanes twice, then return to the player.
    points=[(1108,675),(1236,549),(1108,549),(1236,675),(1108,675)]
    def pos(x,y):return int(x*scale)+(int(bar+y*scale)<<16)
    post(513,1,pos(*points[0]))
    start=time.monotonic()
    for a,b in zip(points[:-1]*2,points[1:]*2):
        for j in range(1,81):
            start+=.025
            time.sleep(max(0,start-time.monotonic()))
            # On an inactive desktop Windows can immediately post a leave event
            # for synthetic moves. Repeat the press for the legacy comparison.
            post(512 if drag else 513,1,pos(*(x+(y-x)*j/80 for x,y in zip(a,b))))
            # The SDK coalesces adjacent motion events. Keep the simulated
            # position separate from WM_MOUSELEAVE on an inactive desktop.
            if drag:post(257,135,0xC0000001)  # unused F24 release
    post(514,0,pos(*points[-1]))
    key(32)

def benchmark():
    click(870,250);click(820,395);click(820,442);click(778,489);key(13)
    if full:
        # Select full lighting manually with the same keys a player uses.
        time.sleep(2.55);key(119);key(119);time.sleep(.45)
    else:time.sleep(3)
    if pan:pan_map()
    else:
        key(32);time.sleep(.5)
        click(1172,607,True)
        time.sleep(12)
        key(87);key(81);key(82);shot('battle')
    # The host caps catch-up after long frames. Wait for simulation time,
    # with a separate wall-clock deadline if a match pauses or stalls.
    deadline=time.monotonic()+42
    while time.monotonic()<deadline and p.poll() is None:
        ticks=[int(s.split()[1]) for s in (temp/'timing.log').read_text().splitlines()
               if s.startswith('frame ') and len(s.split())==3]
        if ticks and ticks[-1]>=1100:break
        time.sleep(.5)
    shot('late')

def dpi_changes():
    # Only notify this test instance. Do not alter the user's display settings.
    global bar,scale
    def switch(percent,width=1280,height=720):
        global bar,scale
        dpi=96*percent//100
        suggested=w.RECT(60,80,1436,880)  # intentionally different from the target size
        u.SendMessageW.argtypes=(ct.c_void_p,ct.c_uint,ct.c_size_t,ct.c_void_p)
        ct.windll.kernel32.SetLastError(0)
        u.SendMessageW(hwnd,0x02E0,dpi | dpi<<16,ct.byref(suggested))
        assert ct.windll.kernel32.GetLastError()==0
        bar=32*percent//100; scale=percent/100
        for _ in range(60):
            time.sleep(.05);r=wintypes_rect()
            if (r.right,r.bottom)==(round(width*scale),round(height*scale)+bar):break
        print(f'{percent}% {r.right}x{r.bottom} including {bar}px title',flush=True)
        assert (r.right,r.bottom)==(round(width*scale),round(height*scale)+bar)
        time.sleep(.32)
    def wintypes_rect():
        rect=w.RECT();assert u.GetClientRect(hwnd,ct.byref(rect));return rect
    # Start in a known position so the test is independent of previous window placement.
    u.SetWindowPos(hwnd,0,60,80,0,0,0x15)
    for i,pct in enumerate((100,125,150,175,200,150)):
        switch(pct);hero=5+i%2;click(295+115*hero,247);click(819,394);click(819,442)
        img=capture_client();img.save(temp/f'dpi{pct}.png')
        # Selected card has a solid gold upper border. Confirm the hit landed on the intended hero.
        x=int((295+hero*115)*scale); y=bar+int(174*scale)
        assert any(r>190 and g>140 and b<155 for _,(r,g,b) in img.crop((x,y-2,x+5,y+5)).getcolors()),'hero selection'
    click(641,580);time.sleep(1.2);switch(125);key(80);shot('dpiShop');key(27);key(27);shot('dpiPause')
    switch(200);click(635,548);time.sleep(.45);shot('dpiResume');key(27);key(72);time.sleep(.6)
    # Remember a hand-resized non-16:9 client across a round trip.
    u.SetWindowPos(hwnd,0,60,80,2000,bar+1280,0x14);time.sleep(.5)
    switch(100,1000,640);switch(150,1000,640);switch(200,1000,640);switch(150,1000,640);shot('dpiCustom')

def inputs():
    global scale
    click(870,246);click(985,240,True);click(580,394);click(818,439);click(778,490);click(897,395,True);click(937,443,True);shot('roster25');click(641,580);time.sleep(2)
    key(80);click(920,292,True);click(902,292);click(740,289);key(56);shot('shopBuy');click(740,490);shot('craftDenied');key(27);key(84);shot('potion')
    post(256,9,1);shot('board25');post(257,9,0xC0000001)
    key(27);key(72);time.sleep(.4);key(55);key(219);key(189);shot('keys14');click(870,240,True);click(824,394);click(824,442);click(925,580);shot('training');key(13);time.sleep(1.5)
    key(88);click(842,676);click(928,675);post(512,0,int(460*scale)+(int(bar+400*scale)<<16));shot('aimRelic')
    key(27);shot('cancelAim');click(928,675);click(460,400);shot('activateRelic');key(80);key(86);shot('duplicate');key(27)
    key(32);time.sleep(.6);click(1152,588)
    post(256,71,1);time.sleep(.3);post(256,71,0x40000001);shot('camp');post(257,71,0xC0000001)
    key(71);click(1172,606);shot('river')
    key(32);time.sleep(.5);key(80);shot('shop');key(27);time.sleep(.3);shot('home')
    post(256,9,1);shot('board');post(257,9,0xC0000001)
    click(1139,562,True);time.sleep(1.2);shot('march')
    post(522,120<<16,(500<<16)+500);time.sleep(.2);post(522,120<<16,(500<<16)+500);shot('zoom')
    click(650,235,True);key(70);key(81);key(87);key(69);key(82);time.sleep(.45);shot('moving');key(27);shot('paused');key(72);shot('back')
    key(76);time.sleep(.2)
    for percent in [125,150,200]:
        scale=percent/100
        u.SetWindowPos(hwnd,0,60,80,int(1280*scale),bar+int(720*scale),0x14);time.sleep(.75)
        click(640,240);click(550,492);click(500,395);click(820,440);shot("select"+str(percent));key(13);time.sleep(1.0);key(27);shot('test'+str(percent));key(72);time.sleep(.75)

try:
    for i in range(120):
        u.EnumWindows(check,0)
        if hwnd:break
        if p.poll()!=None:raise Exception('unexpected exit '+str(p.returncode))
        time.sleep(.1)
    assert hwnd
    if not entry:time.sleep(.7)
    bar=round(32*u.GetDpiForWindow(hwnd)/96);print('DPI',u.GetDpiForWindow(hwnd),'title',bar)
    r=w.RECT();u.GetClientRect(hwnd,ct.byref(r));print('Client',r.right,r.bottom)
    scale=r.right/1280
    if "--dpi" in sys.argv:dpi_changes()
    elif "--zoom" in sys.argv:closeup()
    elif "--gallery" in sys.argv:gallery()
    elif entry:direct_entry()
    elif timing:benchmark()
    else:inputs()
finally:
    if hwnd:post(16,0)
    try:print('Exit',p.wait(6))
    except subprocess.TimeoutExpired:p.terminate()
    if log:log.close()
assert p.returncode==0
if timing:
    lines=(temp/'timing.log').read_text().splitlines()
    games=[i for i,s in enumerate(lines) if s.startswith('match ')]
    for n,pos in enumerate(games,1):
        end=games[n] if n<len(games) else len(lines)
        intervals=[int(s.split()[2]) for s in lines[pos:end] if s.startswith('frame ')]
        assert len(intervals)>=12, 'incomplete entry'
        dt=intervals[0]
        print(f'{lines[pos]} #{n} first callback interval={dt}ms')
    if entry:
        assert len(games)==2 and all(lines[i]=='match 3v3' for i in games)
        sys.exit(0)
    assert 'match 5v5' in lines, 'unexpected roster'
    if pan:
        assert 'cameraCorners 15' in lines, 'drag did not render all four corners'
    if full:
        assert [s for s in lines if s.startswith('lighting ')]==['lighting off','lighting full'], 'F8 selection failed'
        assert not any(s.startswith('simplified ') for s in lines), 'unexpected automatic reduction'
    records=[tuple(map(int,s.split()[1:])) for s in lines if s.startswith('frame ')]
    if full:
        expected=sum(100<=tick<1100 for tick,dt in records)
        assert f'shadowFrames {expected}' in lines, 'missing dynamic shadows during measurement'
    for line in lines:
        if not line.startswith('frame '):print(line)
    assert records and records[-1][0]>=1100, 'did not reach 22 seconds of play'
    for lo,hi in [(100,600),(600,1100)]:
        times=sorted(dt for tick,dt in records if lo<=tick<hi)
        assert sum(times)>9000, 'incomplete timing run'
        print(f'{lo/50:g}–{hi/50:g}s  frames={len(times)}  fps={1000*len(times)/sum(times):.1f}  p95={times[int(.95*len(times))]}ms  max={max(times)}ms  stalls>=350ms={sum(t>=350 for t in times)}')


