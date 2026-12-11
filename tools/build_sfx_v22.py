"""Combat SFX v22: a new set with its own character.

v21 leaned on the same sword pack for every role. v22 gives each role one signature:
  swing   = blade drawn from the scabbard (Kenney drawKnife) + short pitched air, the third cut low and long
  hit     = dull body thud (Kenney impactSoft) + cleaver bite (chop) + low boom on the finisher
  parry   = bright struck bell (Kenney impactBell) with a long shimmering steel tail + sub kick on the perfect parry
  clash   = flat steel plate (impactPlate), no tail: a block, not a parry
  counter = rising air -> heavy bite -> bell tail
  hurt    = muffled thud + cloth, darker than any hit we deal
  reward  = blade sheathed with a soft bell
All sources are CC0 and already in the repo. DSP helpers come from build_sfx_v21 (pure Python, no numpy).
usage: python tools/build_sfx_v22.py   -> writes assets/audio/sfx-v22-*.wav
"""
import sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_sfx_v21 as v
from build_sfx_v21 import (AUDIO,R,n,trim,speed,gain,mix,lowpass,highpass,fade,whoosh,ring,thump,click,
                           active_rms,norm,read,write,decode,ROOT)


def sources(tmp):
    z={'impact':AUDIO/'source-presentation-v2-kenney-impact.zip','rpg':AUDIO/'source-presentation-v2-kenney-rpg.zip',
       'ninja':ROOT/'verification'/'external-sfx'/'sword_-_starninjas.zip'}
    want={**{f'draw{i}':('rpg',f'Audio/drawKnife{i}.ogg') for i in (1,2,3)},
          **{f'bell{i}':('impact',f'Audio/impactBell_heavy_00{i}.ogg') for i in range(5)},
          **{f'plate{i}':('impact',f'Audio/impactPlate_medium_00{i}.ogg') for i in range(3)},
          'plate_h':('impact','Audio/impactPlate_heavy_002.ogg'),
          **{f'soft{i}':('impact',f'Audio/impactSoft_heavy_00{i}.ogg') for i in range(3)},
          'soft_m':('impact','Audio/impactSoft_medium_001.ogg'),
          'chop':('rpg','Audio/chop.ogg'),'cloth2':('rpg','Audio/cloth2.ogg'),'cloth4':('rpg','Audio/cloth4.ogg'),
          'latch':('rpg','Audio/metalLatch.ogg'),'sw5':('ninja','sword - StarNinjas/sword.5.ogg')}
    paths={}
    for k,(pack,name) in want.items():
        with zipfile.ZipFile(z[pack]) as f:
            dst=Path(tmp)/(k+'.ogg');dst.write_bytes(f.read(name));paths[k]=dst
    return decode(paths)


def shimmer(dur,f0,seed=0):
    """Long steel tail: two close partial sets beat against each other."""
    a=ring(dur,f0,partials=((1,1.,1.4),(2.76,.45,1.0),(5.4,.22,.6)),seed=seed)
    b=ring(dur,f0*1.006,partials=((1,.8,1.4),(2.76,.35,1.0)),seed=seed+5)
    return [x+y for x,y in zip(a,b)]


def build(S):
    out={}
    # swings: drawn blade over air. 1 light, 2 a touch higher, 3 slow and low.
    for i,(src,pitch,dur,lo,hi) in enumerate((('draw1',1.12,.19,500,2600),('draw2',1.22,.18,600,3000),('draw3',.86,.30,260,1700))):
        blade=fade(highpass(speed(trim(S[src]),pitch),700)[:n(dur)],release=.05)
        air=lowpass(whoosh(dur,lo,hi,peak=.30 if i<2 else .45,seed=20+i),4200)
        cloth=highpass(trim(S['cloth2' if i<2 else 'cloth4']),400)
        out[f'swing-{i+1}']=fade(mix(dur+.03,(air,0,1.1),(blade,.0,.65),(cloth,0,.14)),release=.06)
    # hits: thud carries the weight, chop gives the edge, finisher adds a boom.
    for i in range(3):
        bite=fade(highpass(speed(trim(S['chop']),1.15-.08*i),600)[:n(.11)],release=.04)
        thud=lowpass(trim(S[f'soft{i}']),1500)
        boom=thump(.30,90,38) if i==2 else thump(.16,140-20*i,55)
        out[f'hit-{i+1}']=fade(mix(.30+.08*(i==2),(click(seed=30+i),0,.45),(bite,0,.85),(thud,.003,1.),
                                   (boom,.002,.55+.35*(i==2))),release=.09)
    # parries: bell strike + long shimmer. parry-1 (perfect) adds a sub kick and a brighter strike.
    def parry(bell,f0,dur,kick,seed):
        strike=fade(trim(S[bell]),release=.08)
        tail=shimmer(dur,f0,seed=seed)
        latch=highpass(trim(S['latch']),1500)[:n(.05)]
        layers=[(click(.008,seed=seed),0,1.),(latch,0,.35),(strike,0,.9),(tail,.004,.26)]
        if kick:layers.append((thump(.16,130,48),0,.6))
        return fade(mix(dur+.02,*layers),release=.18)
    out['parry-1']=parry('bell1',2380,.62,True,41)
    out['parry-3']=parry('bell3',2050,.48,False,43)
    # clash: a plate block with no singing tail.
    plate=fade(trim(S['plate0']),release=.06)
    out['clash']=fade(mix(.26,(click(seed=50),0,.8),(plate,0,1.),(lowpass(trim(S['sw5']),3000)[:n(.1)],.003,.25),
                          (thump(.10,160,70),0,.35)),release=.08)
    # counter: the heavy bite lands on the frame it is played (no lead-in), then air tears off and a bell rings.
    air=lowpass(whoosh(.18,3200,500,peak=.12,seed=60),5000)
    out['counter']=fade(mix(.50,(out['hit-3'],0,1.),(air,.005,.5),(shimmer(.42,1760,seed=61),.012,.16)),release=.14)
    # hurt: muffled and dark.
    out['hurt']=fade(mix(.26,(lowpass(trim(S['soft_m']),900),0,1.),(thump(.18,85,40),0,.7),
                         (highpass(trim(S['cloth4']),300),0,.12)),release=.07)
    # plain (late) block: short, dull plate with a clipped ring — clearly less than a perfect parry's bell.
    out['block']=fade(mix(.21,(click(seed=80),0,.7),(lowpass(fade(trim(S['plate_h']),release=.05),2600),0,1.),
                          (ring(.16,1450,seed=81),.003,.10),(thump(.09,150,70),0,.35)),release=.07)
    # enemy thrust: a thin, fast hiss so a spear thrust never sounds like the player's own cuts.
    hiss=highpass(whoosh(.13,1800,6500,peak=.25,seed=90),1200)
    out['enemy-thrust']=fade(mix(.15,(hiss,0,1.),(highpass(speed(trim(S['draw3']),1.5),1500)[:n(.08)],0,.35)),release=.04)
    # reward pick: sheathe + soft bell.
    sheathe=fade(speed(trim(S['draw2']),.8)[:n(.25)],release=.08)
    out['reward']=fade(mix(.7,(sheathe,0,.8),(lowpass(trim(S['bell2']),3500),.16,.45),(shimmer(.5,1320,seed=70),.17,.10)),release=.2)
    return out


ROLE_REF={**v.ROLE_REF,'reward':'presentation-v2-select.wav','block':'external-parry-2.wav','enemy-thrust':'external-swing-2.wav'}


def main():
    with tempfile.TemporaryDirectory() as tmp:S=sources(tmp)
    for k,x in build(S).items():
        ref=active_rms(read(AUDIO/ROLE_REF[k]))
        x=norm(x,ref);write(AUDIO/f'sfx-v22-{k}.wav',x)
        print(f'sfx-v22-{k}.wav  {len(x)/R:.3f}s  rms {active_rms(x):.3f} (ref {ref:.3f})  peak {max(abs(s) for s in x):.2f}')


if __name__=='__main__':main()
