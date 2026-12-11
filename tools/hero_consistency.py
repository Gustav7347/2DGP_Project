"""Hero art consistency: per animation, the displayed hat size (rotation-invariant: longest span of the
largest straw-coloured blob) and the mean colour of the main materials, against idle.
usage: python tools/hero_consistency.py"""
import json,math,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent))
import motion_audit as M

ROOT=Path(__file__).resolve().parents[1]/'assets'/'player'

def animations():
    a=json.loads((ROOT/'v14'/'animations.json').read_text('utf-8'))['animations']
    b=json.loads((ROOT/'v14'/'air-cuts.json').read_text('utf-8'));a.update(b.get('animations',b));return a

def hat_span(im):
    px=im.load();w,h=im.size;tan={(x,y) for y in range(h) for x in range(w) if M.hat_tan(px[x,y])}
    best=[]
    seen=set()
    for p in tan:
        if p in seen:continue
        comp=[p];seen.add(p);k=0
        while k<len(comp):
            x,y=comp[k];k+=1
            for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1),(x+1,y+1),(x-1,y-1),(x+1,y-1),(x-1,y+1)):
                if q in tan and q not in seen:seen.add(q);comp.append(q)
        if len(comp)>len(best):best=comp
    if len(best)<30:return 0.,0
    xs={};[xs.setdefault(y,[]).append(x) for x,y in best]
    edge=[(min(v),y) for y,v in xs.items()]+[(max(v),y) for y,v in xs.items()]
    return max(math.dist(a,b) for a in edge for b in edge),len(best)

MATS={'navy':M.navy,'red':M.red,'tan':M.hat_tan,
      'cloak':lambda p:p[3]>128 and 70<p[0]<170 and abs(p[0]-p[2])<25 and p[1]<p[0]-5 and p[1]<p[2]-5}

def colours(im):
    px=im.load();out={}
    for k,f in MATS.items():
        ps=[px[x,y][:3] for y in range(im.height) for x in range(im.width) if f(px[x,y])]
        out[k]=tuple(round(sum(c[i] for c in ps)/len(ps)) for i in range(3)) if ps else None
    return out

def report():
    rows={}
    for name,a in animations().items():
        sc=148/a['referenceBodyHeight'];spans=[];cols=[]
        for im,f in M.frames_of(a):
            s,n=hat_span(im)
            if s:spans.append(s*sc)
            cols.append(colours(im))
        spans.sort();med=spans[len(spans)//2] if spans else 0
        mean={k:tuple(round(sum(c[k][i] for c in cols if c[k])/max(1,sum(1 for c in cols if c[k]))) for i in range(3)) for k in MATS}
        rows[name]=dict(hat=round(med,1),spans=[round(s,1) for s in spans],colours=mean)
    return rows

if __name__=='__main__':
    r=report();base=r['idle']['hat']
    for n,v in r.items():
        print(f"{n:16s} hat {v['hat']:5.1f} ({v['hat']/base*100:5.1f}%)  "+'  '.join(f"{k}{v['colours'][k]}" for k in MATS))
