"""Combat SFX v23: recorded sword material instead of synthesis.

v21/v22 leaned on synthesized rings and whooshes layered over UI-ish Kenney sources; the user did not
like how they sounded. v23 is built almost entirely from recorded sword combat material:
  Chequered Ink "400+ Sounds Pack" + "96 Extra SFX" (CC0, rated 5.0 / 44 ratings on itch.io)
  Hove Audio "Sword Combat Sound Effects Pack FREE VERSION" (itch.io, tagged Royalty Free;
  the author states no credit is necessary; no licence file in the zip)
Both zips live in verification/external-sfx (git-ignored); only the finished wavs ship.
Hove files open with ~0.2 s of silence, so every source is trimmed relative to its own peak:
the hit lands on the frame the game plays it.
usage: python tools/build_sfx_v23.py   -> writes assets/audio/sfx-v23-*.wav
"""
import sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_sfx_v22 as v22
from build_sfx_v21 import (R,n,speed,mix,lowpass,highpass,fade,active_rms,norm,read,write,decode,ROOT,AUDIO,thump)

EXT=ROOT/'verification'/'external-sfx'
HOVE='Sword Combat Sound Effects Pack FREE VERSION/'
WANT={
    # Chequered Ink (CC0)
    'slice':('ci','Weapons/sword_slice.wav'),'light':('ci','Weapons/sword_light.wav'),
    'clash1':('ci','Weapons/sword_clash.wav'),'clash2':('ci','Weapons/sword_clash_2.wav'),
    'unsheath':('ci','Weapons/sword_unsheath.wav'),'tap':('ci','Materials/metal_blunt_tap.wav'),
    'clang':('ci','Materials/metal_clang.wav'),'swipe':('ci','Combat and Gore/swipe.wav'),
    'whoosh1':('ci','Other/whoosh_1.wav'),'whoosh2':('ci','Other/whoosh_2.wav'),
    'punch2':('ci','Combat and Gore/punch_2.wav'),'punch3':('ci','Combat and Gore/punch_3.wav'),
    'splat':('ci','Combat and Gore/splat_quick.wav'),
    'muffled':('cx','hit_muffled.wav'),'dull':('cx','impact_heavy_dull_2.wav'),
    # Hove Audio
    'stab1':('hv',HOVE+'Main Sounds/Sword Stabs/Base Stabs/WEAPSwrd_SwordStab_HoveAud_SwordCombat_11.wav'),
    'stab2':('hv',HOVE+'Main Sounds/Sword Stabs/Base Stabs/WEAPSwrd_SwordStab_HoveAud_SwordCombat_01.wav'),
    'stab3':('hv',HOVE+'Main Sounds/Sword Stabs/Base Stabs/WEAPSwrd_SwordStab_HoveAud_SwordCombat_17.wav'),
    'ringstab':('hv',HOVE+'Main Sounds/Sword Stabs/Stab w:Ring/WEAPSwrd_SwordStabwRing_HoveAud_SwordCombat_01.wav'),
    'metal3':('hv',HOVE+'Main Sounds/Sword Collisions/Base Metal/WEAPSwrd_BaseMetal_HoveAud_SwordCombat_03.wav'),
    'metal6':('hv',HOVE+'Main Sounds/Sword Collisions/Base Metal/WEAPSwrd_BaseMetal_HoveAud_SwordCombat_06.wav'),
    'ring1':('hv',HOVE+'Ring FX/MAGShim_Ring_HoveAud_SwordCombat_01.wav'),
    'hwhoosh':('hv',HOVE+'Whooshes/WHSH_Whoosh_HoveAud_SwordCombat_26.wav'),
}
ZIPS={'ci':EXT/'chequered-ink-400-sounds-cc0.zip','cx':EXT/'chequered-ink-96-extra-cc0.zip',
      'hv':EXT/'hove-audio-sword-combat-free.zip'}

FROM_PEAK={'metal3','metal6','stab1','stab2','stab3','ringstab'}


def sources(tmp):
    paths={}
    for k,(pack,name) in WANT.items():
        with zipfile.ZipFile(ZIPS[pack]) as z:
            dst=Path(tmp)/(k+'.wav');dst.write_bytes(z.read(name));paths[k]=dst
    S=decode(paths)
    for k,x in S.items():                     # level every source to peak 1, then cut the lead-in
        pk=max(abs(s) for s in x) or 1.;x=[s/pk for s in x]
        if k in FROM_PEAK:   # multi-part recordings: the strike is the loudest point, not the first sound
            i=max(range(len(x)),key=lambda j:abs(x[j]));S[k]=x[max(0,i-n(.012)):]
        else:
            i=next(i for i,s in enumerate(x) if abs(s)>.12);S[k]=x[max(0,i-n(.002)):]
    return S


def cut(x,dur,release=.05):return fade(x[:n(dur)],release=release)


def build(S):
    out={}
    # swings: real blade swishes. 1 = quick slice, 2 = lighter and a touch higher, 3 = heavy, lower and longer.
    out['swing-1']=fade(mix(.26,(cut(S['slice'],.26,.08),0,1.),(cut(lowpass(S['swipe'],3000),.18),0,.35)),release=.06)
    out['swing-2']=fade(mix(.24,(cut(speed(S['light'],1.06),.24,.08),0,1.),(cut(lowpass(S['whoosh1'],2500),.18),0,.3)),release=.06)
    out['swing-3']=fade(mix(.36,(cut(S['hwhoosh'],.34,.10),0,.9),(cut(speed(S['slice'],.86),.34,.10),.01,.8)),release=.08)
    # hits: recorded blade-into-body stabs, each with a different weight layer; the finisher adds a dull boom.
    weight={'stab1':('punch2',.45),'stab2':('splat',.40),'stab3':('dull',.70)}
    for i,k in enumerate(('stab1','stab2','stab3')):
        w,g=weight[k]
        out[f'hit-{i+1}']=fade(mix(.34+.06*(i==2),(cut(S[k],.34+.06*(i==2),.09),0,1.),(cut(lowpass(S[w],2400),.22),0,g),
                                   *(((thump(.22,95,40),0,.45),) if i==2 else ())),release=.09)
    # parries: two recorded blade-on-blade collisions with the pack's own steel ring under them.
    ring=highpass(S['ring1'],900)
    out['parry-1']=fade(mix(.62,(cut(S['metal3'],.55,.16),0,1.),(cut(S['clash1'],.22),0,.45),(cut(ring,.6,.2),.02,.55),
                            (thump(.14,130,50),0,.35)),release=.18)
    out['parry-3']=fade(mix(.48,(cut(S['metal6'],.45,.14),0,1.),(cut(S['clash2'],.2),0,.4),(cut(ring,.45,.16),.02,.4)),release=.15)
    # clash (our cut meets a guard): short, dry, no ring.
    out['clash']=fade(mix(.26,(cut(S['clash2'],.24,.07),0,1.),(cut(lowpass(S['tap'],3000),.14),0,.5)),release=.07)
    # late block: duller and shorter than any parry.
    out['block']=fade(mix(.22,(cut(lowpass(S['clang'],2600),.2,.07),0,1.),(cut(S['tap'],.12),0,.6)),release=.06)
    # counter: the stab with its own ring tail, plus the finisher's weight.
    out['counter']=fade(mix(.55,(cut(S['ringstab'],.55,.18),0,1.),(cut(lowpass(S['dull'],2400),.24),0,.6),
                            (thump(.2,100,40),0,.4)),release=.15)
    # hurt: muffled body hit, darker than anything the player deals.
    out['hurt']=fade(mix(.26,(cut(lowpass(S['muffled'],1600),.24),0,1.),(cut(lowpass(S['punch3'],1200),.22),0,.6)),release=.07)
    # enemy thrust: thin fast air so it never sounds like the player's own cuts.
    out['enemy-thrust']=fade(mix(.18,(cut(highpass(S['whoosh2'],1500),.18,.05),0,1.)),release=.04)
    # reward: blade drawn with a faint ring.
    out['reward']=fade(mix(.7,(cut(S['unsheath'],.55,.15),0,1.),(cut(ring,.6,.25),.12,.3)),release=.2)
    return out


ROLE_REF=v22.ROLE_REF


def main():
    with tempfile.TemporaryDirectory() as tmp:S=sources(tmp)
    for k,x in build(S).items():
        ref=active_rms(read(AUDIO/ROLE_REF[k]))
        x=norm(x,ref);write(AUDIO/f'sfx-v23-{k}.wav',x)
        print(f'sfx-v23-{k}.wav  {len(x)/R:.3f}s  rms {active_rms(x):.3f} (ref {ref:.3f})  peak {max(abs(s) for s in x):.2f}')


if __name__=='__main__':main()
