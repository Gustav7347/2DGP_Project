"""Pull every hero sheet's material colours (tunic navy, sash red, straw hat, cloak) to the idle sheet's
means. Each pixel close to one material's mean in its own sheet is shifted by (idle mean - sheet mean),
faded out with colour distance so edges between materials blend. Writes <sheet>-tone.png next to the
original and repoints the JSON entries; originals are left untouched.
usage: python tools/hero_tone.py [--dry]"""
import json,math,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent))
import hero_consistency as H
import motion_audit as M

ROOT=Path(__file__).resolve().parents[1]/'assets'/'player'
JSONS=[ROOT/'v14'/'animations.json',ROOT/'v14'/'air-cuts.json']
REACH=60.   # colour distance over which the shift fades to zero

def frame_pixels(anim):
    for im,f in M.frames_of(anim):
        yield im

def means(anims):
    acc={k:[0,0,0,0] for k in H.MATS}
    for a in anims:
        for im in frame_pixels(a):
            px=im.load()
            for y in range(im.height):
                for x in range(im.width):
                    p=px[x,y]
                    for k,f in H.MATS.items():
                        if f(p):s=acc[k];s[0]+=p[0];s[1]+=p[1];s[2]+=p[2];s[3]+=1;break
    return {k:(s[0]/s[3],s[1]/s[3],s[2]/s[3]) for k,s in acc.items() if s[3]}

def tone(sheet,own,target):
    out=sheet.copy();px=out.load()
    shifts={k:tuple(target[k][i]-own[k][i] for i in range(3)) for k in own if k in target}
    for y in range(out.height):
        for x in range(out.width):
            p=px[x,y]
            if p[3]==0:continue
            hard=next((k for k,f in H.MATS.items() if k in shifts and f(p)),None)
            if hard:
                s=shifts[hard];px[x,y]=tuple(max(0,min(255,round(p[i]+s[i]))) for i in range(3))+(p[3],);continue
            best=None
            for k,m in own.items():
                d=math.dist(p[:3],m)
                if d<REACH and (best is None or d<best[0]):best=(d,k)
            if not best:continue
            w=1-best[0]/REACH;s=shifts[best[1]]
            px[x,y]=tuple(max(0,min(255,round(p[i]+s[i]*w))) for i in range(3))+(p[3],)
    return out

def main(dry):
    docs=[(p,json.loads(p.read_text('utf-8'))) for p in JSONS]
    anims={};[anims.update(d.get('animations',d)) for p,d in docs]
    target=means([anims['idle']])
    byfile={}
    for n,a in anims.items():
        if n=='idle':continue
        byfile.setdefault(a['file'],[]).append(n)
    for file,names in byfile.items():
        own=means([anims[n] for n in names])
        gap=max(math.dist(own[k],target[k]) for k in own if k in target)
        print(f'{file:36s} {",".join(names):28s} max gap {gap:5.1f}')
        if dry or gap<6:continue
        new=file if file.endswith('-tone.png') else file[:-4]+'-tone.png'   # later passes refine our own output
        tone(Image.open(ROOT/file).convert('RGBA'),own,target).save(ROOT/new)
        for p,d in docs:
            A=d.get('animations',d)
            for n in names:
                if n in A:A[n]['file']=new
    if not dry:
        for p,d in docs:p.write_text(json.dumps(d,ensure_ascii=False,indent=1),'utf-8')

if __name__=='__main__':main('--dry' in sys.argv)
