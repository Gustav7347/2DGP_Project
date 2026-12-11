"""Even out the brightness of every v14 hero frame (writes assets/player/v14even/, originals untouched).

The v14 clips were generated and toned separately, so the navy robe of one frame can be 20 % brighter than the
next (the run cycle flickers between a dark and a pale stride). The robe is in every pose and has one intended
colour, so its mean brightness is the ruler: each frame gets one RGB gain that brings its robe to the set's
median robe brightness. Gains are capped so a frame never changes by more than the cap.

Writes one PNG per source sheet as v14even/<sheet>.png and one clip JSON per clip as v14even/<clip>.json
(same rects, anchors, timing); config.HERO_ART='v14even' layers them over v14.

    python tools/hero_tone_even.py           # report only
    python tools/hero_tone_even.py --write
"""
from pathlib import Path
import colorsys, copy, json, statistics, sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PLAYER=ROOT/'assets'/'player'
OUT=PLAYER/'v14even'
CAP=.25


def clips():
    sys.path.insert(0,str(ROOT))
    from bladegame.artset import overlay
    art=lambda d,n:overlay(d,'player',n,'v14',ROOT/'assets')
    out=art(json.loads((PLAYER/'animations.json').read_text('utf-8')),'animations.json')['animations']
    out.update(art(json.loads((PLAYER/'air-cuts.json').read_text('utf-8')),'air-cuts.json'))
    return out


def robe(pixel):
    r,g,b,a=pixel
    if a<200:return None
    h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
    return v if .55<h<.78 and s>.12 and .12<v<.6 else None


def robe_level(cell):
    values=[v for v in map(robe,cell.getdata()) if v is not None]
    return statistics.mean(values) if len(values)>200 else None


def shade(pixel,gain):
    """Full gain on the dark cloth; fading to none on the bright straw, bandages and steel so they keep
    the same tone from frame to frame."""
    r,g,b,a=pixel
    v=max(r,g,b)/255
    k=1+(gain-1)*max(0.,min(1.,(.72-v)/.32))
    return min(255,round(r*k)),min(255,round(g*k)),min(255,round(b*k)),a


def main(write):
    data=clips();sheets={};levels={}
    for name,clip in data.items():
        image=sheets.setdefault(clip['file'],Image.open(PLAYER/clip['file']).convert('RGBA'))
        for i,f in enumerate(clip['frames']):
            x,y,w,h=f['rect'];levels[(name,i)]=robe_level(image.crop((x,y,x+w,y+h)))
    target=statistics.median(v for v in levels.values() if v)
    print(f'target robe brightness {target:.3f}')
    edited={file:image.copy() for file,image in sheets.items()}
    done=set()
    for name,clip in data.items():
        gains=[]
        for i,f in enumerate(clip['frames']):
            level=levels[(name,i)]
            gain=1. if not level else max(1-CAP,min(1+CAP,target/level))
            gains.append(gain)
            key=(clip['file'],tuple(f['rect']))
            if key in done or gain==1.:continue
            done.add(key)
            x,y,w,h=f['rect'];cell=sheets[clip['file']].crop((x,y,x+w,y+h))
            px=[shade(p,gain) for p in cell.getdata()]
            cell.putdata(px);edited[clip['file']].paste(cell,(x,y))
        print(f'{name:18}'+' '.join(f'{g:.2f}' for g in gains))
    if not write:return
    OUT.mkdir(exist_ok=True)
    for file,image in edited.items():image.save(OUT/(Path(file).stem+'.png'))
    for name,clip in data.items():
        clip=copy.deepcopy(clip);clip['file']='v14even/'+Path(clip['file']).stem+'.png'
        (OUT/f'{name}.json').write_text(json.dumps(clip,ensure_ascii=False,indent=1),'utf-8')
    print('written',OUT)


if __name__=='__main__':main('--write' in sys.argv)
