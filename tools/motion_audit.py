"""Audit every hero animation frame by frame, the way the game draws it (anchor on the player's position).

Per frame: figure size (straw-hat width), torso thickness (navy cloth just above the sash) against the idle
hero, where the hat and sash sit relative to the anchor, and how far the head jumps from the previous frame
in screen px. Writes one contact sheet per animation (frames aligned on the anchor, ground line, flags) and
prints a table. Flags are hints for a human look, not verdicts.
usage: py -3 tools/motion_audit.py OUT_DIR
"""
import json,sys
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SETS=[ROOT/'assets/player/v14/animations.json',ROOT/'assets/player/v14/air-cuts.json']
DISPLAY=148


def hat_tan(p):r,g,b,a=p;return a>128 and r>130 and r-b>40 and r>=g
def navy(p):r,g,b,a=p;return a>128 and b>r and b>60 and r<110
def red(p):r,g,b,a=p;return a>128 and r>110 and g<80 and b<80 and r-g>50


def hat(img):
    """(centre x, top y, width) of the straw hat: the widest tan row in the top 30% of the figure."""
    px=img.load();bb=img.getbbox();best=(0,None,None);top=None
    for y in range(bb[1],bb[1]+int((bb[3]-bb[1])*.3)):
        xs=[x for x in range(img.width) if hat_tan(px[x,y])]
        if len(xs)<3:continue
        top=y if top is None else top
        if xs[-1]-xs[0]>best[0]:best=(xs[-1]-xs[0],(xs[0]+xs[-1])/2,y)
    return (best[1],top,best[0]) if best[1] is not None else (None,None,0)


def sash(img):
    px=img.load();pts=[(x,y) for y in range(img.height) for x in range(img.width) if red(px[x,y])]
    rows=Counter(p[1] for p in pts);good=[y for y,n in rows.items() if n>=8]
    if not good:return None
    top=min(good);band=[p for p in pts if top<=p[1]<top+12]
    return sum(p[0] for p in band)/len(band),sum(p[1] for p in band)/len(band)


def torso(img,sy):
    px=img.load();rows=[y for y in range(int(sy)-35,int(sy)-4,3) if 0<=y<img.height]
    return round(sum(sum(navy(px[x,y]) for x in range(img.width)) for y in rows)/max(1,len(rows)))


def load(path):
    d=json.loads(path.read_text('utf-8'));return d.get('animations',d)


def frames_of(anim):
    sheet=Image.open(ROOT/'assets/player'/anim['file']).convert('RGBA');out=[]
    for f in anim['frames']:
        x,y,w,h=f['rect'];out.append((sheet.crop((x,y,x+w,y+h)),f))
    return out


def measure(img,f):
    ax,ay=f['anchor'];hx,hy,hw=hat(img);s=sash(img);bb=img.getbbox()
    return dict(hat_w=hw,hat_x=None if hx is None else hx-ax,hat_y=None if hy is None else hy-ay,
                sash_x=None if s is None else s[0]-ax,torso=None if s is None else torso(img,s[1]),
                air=ay-bb[3])


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    anims={}
    for path in SETS:anims.update(load(path))
    idle=[measure(i,f) for i,f in frames_of(anims['idle'])]
    HW=sum(m['hat_w'] for m in idle)/len(idle);TT=sum(m['torso'] for m in idle if m['torso'])/len(idle)
    print(f'idle: hat width {HW:.0f}, torso {TT:.0f} (reference px)')
    report={}
    for name,anim in anims.items():
        sc=DISPLAY/anim['referenceBodyHeight'];fr=frames_of(anim);rows=[];prev=None
        for i,(img,f) in enumerate(fr):
            m=measure(img,f);flags=[]
            if m['hat_w'] and abs(m['hat_w']/HW-1)>.10:flags.append(f"size {m['hat_w']/HW:.0%}")
            if m['torso'] is not None and m['torso']<.7*TT:flags.append(f"thin {m['torso']/TT:.0%}")
            if prev and m['hat_x'] is not None and prev['hat_x'] is not None:
                dx=(m['hat_x']-prev['hat_x'])*sc;dy=(m['hat_y']-prev['hat_y'])*sc;m['jump']=round((dx*dx+dy*dy)**.5,1)
                if m['jump']>14:flags.append(f"head jump {m['jump']:.0f}px")
            m['flags']=flags;rows.append(m);prev=m
        report[name]=rows
        # contact sheet: anchor of every frame on one point, as in game
        cw=240;H=300;sheet=Image.new('RGB',(cw*len(fr),H+40),(48,50,62));d=ImageDraw.Draw(sheet)
        for i,((img,f),m) in enumerate(zip(fr,rows)):
            small=img.resize((max(1,int(img.width*sc)),max(1,int(img.height*sc))),Image.LANCZOS)
            ax,ay=f['anchor'];gx=i*cw+cw//2;gy=H-20
            d.line((i*cw,gy,i*cw+cw,gy),fill=(130,70,70));d.line((gx,gy-6,gx,gy+6),fill=(90,160,90))
            sheet.paste(small,(int(gx-ax*sc),int(gy-ay*sc)),small)
            d.text((i*cw+4,4),f"{i+1} {f['durationMs']}ms",fill=(255,230,120))
            for k,t in enumerate(m['flags']):d.text((i*cw+4,H-10+k*12),t,fill=(255,120,120))
        sheet.save(out/f'{name}.png')
        flagged=[(i+1,m['flags']) for i,m in enumerate(rows) if m['flags']]
        print(f"{name:10s} {len(fr)} frames  hat {[m['hat_w'] for m in rows]}  torso {[m['torso'] for m in rows]}")
        for i,fl in flagged:print(f"           frame {i}: {', '.join(fl)}")
    (out/'audit.json').write_text(json.dumps(report,indent=1),'utf-8')


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'verification/motion-audit')
