"""Original combat Foley. Rebuild with Python, NumPy and FFmpeg (libvorbis)."""
from pathlib import Path
import numpy as np
import subprocess

out=Path(__file__).resolve().parents[1]/'sfx'
out.mkdir(exist_ok=True)
sr=44100
pi=np.pi
# Duration including reflections. Each family has three independent takes.
lengths={'bow':.37,'blade':.36,'sword':.54,'tide':.57,'fork':.48,'gun':.72,'thorn':.53,
         'wood':.29,'steel':.48,'flesh':.28,'crush':.46,'stone':.43,'pierce':.34,
         'guard':.44,'shatter':.64,'rush':.35,'land':.24,'step':.16,'reload':.34,
         'crest':.73,'spray':.62,'blast':.86,'heal':.82,'cross':.52,'shield':.52,
         'pull':.25,'charge':.67,'finish':.99,'fall':.96,'coin':.35,'danger':.24}

def make(key,take):
    rng=np.random.default_rng(70891+100*list(lengths).index(key)+take)
    rand=rng.uniform
    detune=[1.,.945,1.061][take]*rand(.99,1.01)
    t=np.arange(round(sr*lengths[key]))/sr
    signal=np.zeros(len(t))
    def add(at,decay,amp,voice,rise=.0005):
        i=int(at*sr);x=t[:len(t)-i]
        if len(x)<2:return
        signal[i:]+=amp*voice[:len(x)]*(1-np.exp(-x/rise))*np.exp(-x/decay)
    def tone(at,f,decay,amp,bend=0,speed=.016,rise=.00045):
        phase=2*pi*detune*(f*t+bend*speed*(1-np.exp(-t/speed)))
        add(at,decay,amp,np.sin(phase),rise)
    def grit(at,lo,hi,decay,amp,rise=.00045):
        f=np.fft.rfftfreq(len(t),1/sr)/detune
        mask=(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**4)
        v=np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t)))*mask,n=len(t))
        add(at,decay,amp,v/np.std(v),rise)
    def ring(at,f,amp,decay,ratios=(1,1.48,2.71,4.16,5.63,7.89)):
        for j,r in enumerate(ratios):
            tone(at+rand(0,.002),f*r*rand(.996,1.004),decay/(1+j*.27),amp/(1+.65*j),f*.014)
    def thud(at,f=80,amp=1,decay=.057):
        tone(at,f,decay,amp,2.4*f,.011)
        grit(at,74,465,decay*.8,amp*.57)
        grit(at,520,4800,.009,amp*.35)
    def air(at,span,base,amp):
        # Offset filtered gusts rise in succession, then recede behind the strike.
        for dt,band,v in [(0,.39,.65),(.19,1,1),(.37,2.65,.44),(.56,.54,.53)]:
            grit(at+span*dt,base*band*.44,base*band,span*.22,v*amp,span*.14)
    def drops(at,span,count,amp):
        for _ in range(count):
            f=rand(410,2250);d=rand(.004,.024)
            tone(at+rand(0,span),f,d,amp*rand(.3,1),-f*.43,d,.002)
    def click(at,f,amp):
        grit(at,1400,10500,.006,.53*amp);ring(at,f,amp,.019);thud(at,221,.4*amp,.016)
    if key=='danger':
        # A short rising shell whistle above the bass of the artillery.
        air(0,.119,3400,.27)
        for at,f in [(0,784),(.068,1175)]:
            tone(at,f,.042,.81,-f*.17,.016,.003)
            tone(at,f*2.012,.022,.21,-f*.27,.012,.002)
            grit(at,1950,4600,.009,.15)
    elif key=='bow':
        grit(0,1800,9900,.012,.54);thud(0,148,.69,.022)
        for j in range(1,11):tone(.002,214*j*(1+.0007*j*j),.075/(1+j*.14),.78/j,25*j,.013)
        air(.006,.134,3100,.39);grit(.012,300,770,.052,.23)
    elif key=='pull':
        grit(0,330,2500,.077,.28,.022)
        for j in range(6):click(.012+.013*j,480+52*j,.1+rand(0,.14))
    elif key in ('blade','cross','sword','fork'):
        deep=key=='sword';n=3 if key=='fork' else (2 if key=='cross' else 1)
        for j in range(n):
            a=j*(.084 if key=='cross' else .039)
            air(a,.19 if deep else .125,1050 if deep else 2450,.89)
            grit(a+.026,3100,9000,.048,.12,.01)
            ring(a+.032,367 if deep else (773 if key=='fork' else 1130),.22,.103)
            thud(a+.046,86 if deep else 167,.78 if deep else .37,.036)
        if key=='fork':drops(.055,.18,31,.117)
    elif key in ('gun','blast'):
        close=key=='gun';thud(.001,61 if close else 47,1.45,.134)
        grit(.001,930,9900,.016,.83);grit(.003,108,1320,.087,1.21)
        grit(.035,40,185,.153,.78,.018);grit(.052,218,2800,.115,.38,.014)
        if close:
            ring(.004,324,.53,.072);click(.102,723,.47);click(.153,497,.32)
        else:
            for i in range(24):grit(rand(.055,.32),1200,rand(2300,10400),.008,rand(.045,.23))
    elif key=='reload':
        click(.001,416,.71);grit(.018,712,3632,.045,.45,.021);click(.086,618,1);click(.119,382,.84);thud(.126,98,.81)
    elif key in ('wood','flesh','pierce','crush','stone','steel','step','land'):
        f={'wood':139,'flesh':92,'pierce':126,'crush':61,'stone':77,'steel':113,'step':172,'land':99}[key]
        thud(0,f,1.16,.09 if key=='crush' else .046)
        if key in ('step','land'):
            grit(.008,300,2400,.021,.38);grit(.021,2400,6800,.019,.19,.006)
            if key=='land':thud(.037,109,.52,.032)
        elif key=='steel':ring(.002,712,.49,.127);ring(.007,1579,.34,.087);grit(0,3800,11000,.015,.28)
        elif key in ('wood','pierce'):
            ring(.003,326,.68,.036,(1,1.63,2.32,4.13));grit(0,1910,8100,.014,.48)
            if key=='pierce':grit(.021,1400,5900,.036,.25);ring(.012,1050,.25,.057)
        else:
            grit(.003,180,1250,.035,.54);grit(.006,1030,4600,.017,.33)
            for _ in range(11 if key=='stone' else 4):click(rand(.015,.103),rand(262,1150),rand(.04,.18))
            if key=='crush':grit(.02,40,190,.08,.61);thud(.029,89,.7)
    elif key in ('shield','guard','shatter'):
        thud(0,90,.88);ring(.003,504,.64,.117);ring(.002,1204,.36,.081)
        if key=='shatter':
            grit(0,2200,10500,.043,.45)
            for _ in range(35):
                f=rand(1110,6200);a=rand(.004,.235)
                tone(a,f,rand(.014,.056),rand(.07,.27),.026*f);grit(a,3000,9700,.003,.093)
        elif key=='shield':air(0,.22,1240,.65);ring(.059,740,.45,.14,(1,1.5,2,3))
    elif key in ('tide','crest','spray','rush','charge'):
        if key=='rush':
            air(0,.157,1280,1.04);grit(.008,55,310,.062,.76,.014);grit(.057,2900,10700,.049,.11)
        elif key=='spray':
            thud(0,73,1.21,.082);grit(0,260,2720,.113,.58);grit(.011,2200,8400,.108,.21,.018);drops(.006,.22,76,.23)
        else:
            air(0,.29,1230,.65);drops(.01,.26,48,.21);grit(0,120,513,.121,.43,.027)
            if key=='charge':ring(.027,246,.43,.22,(1,1.51,2,2.996));click(.006,915,.4)
            if key=='crest':thud(.06,59,.91,.11);ring(.023,182,.46,.176,(1,1.5,2.01,3,4.02))
            if key=='tide':tone(.004,612,.092,.41,-318,.06,.011)
    elif key in ('thorn','heal'):
        air(0,.16,2020,.54);grit(0,3500,8300,.094,.12)
        for _ in range(19):grit(rand(0,.19),1540,7300,.012,rand(.025,.13))
        for i,f in enumerate([587,880,1174] if key=='heal' else [1108,659]):ring(.009+i*.07,f,.36,.171,(1,2,3.02,4.96))
    else:
        notes={'finish':[220,330,440,659],'fall':[196,146.83,98],'coin':[1319,1976]}[key]
        if key!='coin':thud(0,59,1,.139);air(0,.41,730,.51)
        for i,f in enumerate(notes):ring(.009+i*(.062 if key=='coin' else .087),f,.54,.08 if key=='coin' else .174,(1,2,3.01,4.14))
    # Short stereo reflections preserve the centered transient and mono compatibility.
    signal=np.tanh(signal/(np.percentile(np.abs(signal),99.8)*.91+1e-7))
    channels=[]
    for side in (-1,1):
        ir=np.zeros(int(sr*.21));ir[0]=1
        for delay,g in [(.009,.14),(.021,-.095),(.039,.08),(.061,.057)]:ir[int(sr*(delay+side*rand(.0003,.0029)))]=g
        tail=np.arange(len(ir))/sr
        ir+=rng.normal(size=len(ir))*.006*np.exp(-tail/.061)*(tail>.015)
        n=len(signal)+len(ir)-1
        track=np.fft.irfft(np.fft.rfft(signal,n)*np.fft.rfft(ir,n),n)[:len(signal)]
        channels.append(track)
    stereo=np.array(channels).T
    stereo[-882:]*=np.linspace(1,0,882)[:,None]
    stereo*=min(.65/np.max(abs(stereo)),.156/np.sqrt(np.mean(stereo**2)))
    return stereo.astype('<f4')

if __name__=='__main__':
    for name in lengths:
        for i in range(3):
            data=make(name,i)
            subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(sr),'-ac','2','-i','-','-c:a','libvorbis','-q:a','5',str(out/f'{name}{i}.ogg')],input=data.tobytes(),check=True)
    print(len(lengths)*3,'stereo sounds',sum(f.stat().st_size for f in out.glob('*.ogg')),'bytes')
