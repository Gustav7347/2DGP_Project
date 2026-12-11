"""Combat SFX v21: layered swing / hit / parry / clash / counter / hurt.

Sources (all CC0, already in the repo): StarNinjas sword pack (verification/external-sfx),
Kenney Impact + RPG Audio zips, qubodup / colorsCrimsonTears PCM copies (source-game-*.wav).
Synth layers (air whoosh, steel ring, body thump, click) are generated here. Pure Python, no numpy.
Each output is loudness-matched (RMS) to the file it replaces so the mixer levels stay valid.
usage: python tools/build_sfx_v21.py            -> writes assets/audio/sfx-v21-*.wav
"""
import array,contextlib,ctypes,math,os,random,sys,tempfile,wave,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];AUDIO=ROOT/'assets'/'audio';R=44100

def decode(paths):
    os.environ['SDL_AUDIODRIVER']='dummy'
    with contextlib.redirect_stdout(sys.stderr):
        from pico2d import pico2d as p
    p.SDL_Init(p.SDL_INIT_AUDIO);p.Mix_OpenAudio(R,p.AUDIO_S16LSB,2,1024);out={}
    try:
        for k,path in paths.items():
            c=p.Mix_LoadWAV(str(path).encode('utf8'))
            if not c:raise RuntimeError('cannot decode '+str(path))
            raw=array.array('h',ctypes.string_at(c.contents.abuf,c.contents.alen));p.Mix_FreeChunk(c)
            out[k]=[(raw[i]+raw[i+1])/65536 for i in range(0,len(raw)-1,2)]
    finally:p.Mix_CloseAudio();p.SDL_Quit()
    return out

def sources(tmp):
    z={'ninja':ROOT/'verification'/'external-sfx'/'sword_-_starninjas.zip',
       'impact':AUDIO/'source-presentation-v2-kenney-impact.zip','rpg':AUDIO/'source-presentation-v2-kenney-rpg.zip'}
    want={**{f'sw{i}':('ninja',f'sword - StarNinjas/sword.{i}.ogg') for i in range(1,7)},
          **{f'metal_m{i}':('impact',f'Audio/impactMetal_medium_00{i}.ogg') for i in range(5)},
          **{f'metal_h{i}':('impact',f'Audio/impactMetal_heavy_00{i}.ogg') for i in range(3)},
          **{f'punch{i}':('impact',f'Audio/impactPunch_medium_00{i}.ogg') for i in range(3)},
          'punch_h':('impact','Audio/impactPunch_heavy_001.ogg'),
          'slice1':('rpg','Audio/knifeSlice.ogg'),'slice2':('rpg','Audio/knifeSlice2.ogg'),
          'cloth1':('rpg','Audio/cloth1.ogg'),'cloth3':('rpg','Audio/cloth3.ogg')}
    paths={}
    for k,(pack,name) in want.items():
        with zipfile.ZipFile(z[pack]) as f:
            dst=Path(tmp)/(k+'.ogg');dst.write_bytes(f.read(name));paths[k]=dst
    for k,n in (('rpgslash','source-game-rpg-slash.wav'),('swordhit','source-game-sword.wav'),
                *((f'meat{i}',f'source-game-cut-{i}.wav') for i in (1,2,3))):paths[k]=AUDIO/n
    return decode(paths)

# ---- DSP helpers -------------------------------------------------------------
def n(sec):return int(sec*R)
def silence(sec):return [0.]*n(sec)
def trim(x):
    i=next((i for i,v in enumerate(x) if abs(v)>.02),0);return x[i:]
def speed(x,s):
    out=[];t=0.
    while t<len(x)-1:i=int(t);f=t-i;out.append(x[i]*(1-f)+x[i+1]*f);t+=s
    return out
def gain(x,g):return [v*g for v in x]
def mix(length,*layers):
    out=[0.]*n(length)
    for x,delay,g in layers:
        d=n(delay)
        for i,v in enumerate(x):
            if d+i<len(out):out[d+i]+=v*g
    return out
def lowpass(x,fc):
    a=1-math.exp(-2*math.pi*fc/R);y=0.;o=[]
    for v in x:y+=a*(v-y);o.append(y)
    return o
def highpass(x,fc):
    lp=lowpass(x,fc);return [a-b for a,b in zip(x,lp)]
def fade(x,attack=.002,release=.04):
    a,r=n(attack),n(release);x=x[:]
    for i in range(min(a,len(x))):x[i]*=i/a
    for i in range(min(r,len(x))):x[-1-i]*=i/r
    return x
def rms(x):return math.sqrt(sum(v*v for v in x)/max(1,len(x)))
def active_rms(x):
    pk=max(abs(v) for v in x);return rms([v for v in x if abs(v)>pk*.05] or x)

# ---- synth layers --------------------------------------------------------------
def whoosh(dur,lo,hi,peak=.4,seed=0):
    rnd=random.Random(seed);m=n(dur);o=[];y1=y2=0.
    for i in range(m):
        t=i/m;fc=lo+(hi-lo)*math.sin(math.pi*min(1,t/peak*.5)) if t<peak else hi-(hi-lo)*(t-peak)/(1-peak)
        a=1-math.exp(-2*math.pi*fc/R);w=rnd.uniform(-1,1)
        y1+=a*(w-y1);y2+=a*(y1-y2)            # 2-pole low-pass that sweeps
        env=(t/peak)**1.6 if t<peak else ((1-t)/(1-peak))**2.2
        o.append((y1-y2*.6)*env)
    return o
def ring(dur,f0,partials=((1,1.,.9),(2.41,.55,.6),(3.93,.35,.42),(5.6,.2,.3)),seed=0):
    rnd=random.Random(seed);m=n(dur);ph=[rnd.random()*6.28 for _ in partials];o=[]
    for i in range(m):
        t=i/R;v=0.
        for (k,amp,dec),p in zip(partials,ph):
            f=f0*k;v+=amp*math.exp(-t/(dec*dur*.5))*math.sin(2*math.pi*f*t+p+ .6*math.sin(2*math.pi*7*t))
        o.append(v)
    return o
def thump(dur,f_hi,f_lo):
    m=n(dur);o=[];ph=0.
    for i in range(m):
        t=i/m;f=f_lo+(f_hi-f_lo)*math.exp(-t*6);ph+=2*math.pi*f/R;o.append(math.sin(ph)*math.exp(-t*5))
    return o
def click(dur=.012,seed=0):
    rnd=random.Random(seed);m=n(dur);return highpass([rnd.uniform(-1,1)*(1-i/m)**3 for i in range(m)],2500)

PEAK=.47   # tests/test_assets: every combat file peaks under 15729/32768
def norm(x,target):
    """Match the replaced file's loudness, soft-limiting peaks (tanh) instead of clipping them."""
    x=gain(x,target/active_rms(x));knee=PEAK*.6
    def lim(v):
        a=abs(v)
        if a<=knee:return v
        return math.copysign(knee+(PEAK-knee)*math.tanh((a-knee)/(PEAK-knee)),v)
    return [lim(v) for v in x]

# ---- recipes ------------------------------------------------------------------
def build(S):
    out={}
    swing_src=('sw4','sw6','sw3');pitch=(1.,1.07,.93)
    for i in range(3):
        air=lowpass(whoosh(.20,300,1800+250*i,peak=.38,seed=i),5000)
        blade=speed(trim(S[swing_src[i]]),pitch[i])
        cloth=highpass(trim(S['cloth1' if i!=1 else 'cloth3']),300)
        out[f'swing-{i+1}']=fade(mix(.22,(air,0,1.),(blade,.004,.75),(cloth,0,.18)),release=.06)
    for i in range(3):
        slash=fade(highpass(trim(S['rpgslash']),900)[:n(.09)],release=.03)
        meat=trim(S[f'meat{i+1}'])
        body=thump(.14,150-15*i,52)
        punch=lowpass(trim(S[f'punch{i}']),2200)
        out[f'hit-{i+1}']=fade(mix(.26+.03*i,(click(seed=i),0,.5),(slash,0,.7),(meat,.006,.9),(punch,.004,.55),(body,.002,.6+.1*i)),release=.08)
    def clash(seed,f0,metal,heavy=False):
        st=fade(trim(S[metal]),release=.06);hit=fade(trim(S['swordhit'])[:n(.12)],release=.05)
        r=ring(.42 if heavy else .34,f0,seed=seed)
        return fade(mix(.44 if heavy else .36,(click(seed=seed+7),0,.9),(st,0,.8),(hit,.002,.45),(r,.003,.22),
                        *(((thump(.12,120,55),0,.45),) if heavy else ())),release=.10)
    out['parry-1']=clash(1,1870,'metal_m1');out['parry-3']=clash(3,2150,'metal_m4')
    out['clash']=clash(2,1580,'metal_m2')
    out['counter']=fade(mix(.42,(out['hit-3'],0,1.),(ring(.36,1320,seed=9),.01,.16),(thump(.2,110,40),0,.7)),release=.1)
    out['hurt']=fade(mix(.22,(lowpass(trim(S['punch_h']),1800),0,1.),(thump(.14,95,45),0,.6),(highpass(trim(S['cloth3']),300),0,.15)),release=.06)
    return out

ROLE_REF={'swing-1':'external-swing-1.wav','swing-2':'external-swing-2.wav','swing-3':'external-swing-3.wav',
          'hit-1':'external-impact-1.wav','hit-2':'external-impact-2.wav','hit-3':'external-impact-3.wav',
          'parry-1':'external-parry-1.wav','parry-3':'external-parry-3.wav','clash':'external-parry-2.wav',
          'counter':'external-impact-3.wav','hurt':'external-impact-2.wav'}

def read(path):
    with wave.open(str(path)) as w:
        a=array.array('h',w.readframes(w.getnframes()));ch=w.getnchannels()
    return [sum(a[i:i+ch])/ch/32768 for i in range(0,len(a),ch)]
def write(path,x):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(R)
        w.writeframes(array.array('h',(max(-32767,min(32767,int(v*32767))) for v in x)).tobytes())

def main():
    with tempfile.TemporaryDirectory() as tmp:S=sources(tmp)
    for k,x in build(S).items():
        ref=active_rms(read(AUDIO/ROLE_REF[k]))
        x=norm(x,ref);write(AUDIO/f'sfx-v21-{k}.wav',x)
        print(f'sfx-v21-{k}.wav  {len(x)/R:.3f}s  rms {active_rms(x):.3f} (ref {ref:.3f})  peak {max(abs(v) for v in x):.2f}')

if __name__=='__main__':main()
