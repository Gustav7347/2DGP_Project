"""Shorten an over-long hero blade along its own axis, in the hero's -tone sheets (our own outputs).
Pixels in a band around the grip->tip ray, past the guard, that look like blade (steel or its dark
outline) are re-sampled toward the guard by factor k; the freed end of the band is cleared or filled from
its perpendicular neighbours. Updates the frame's `tip`.
usage: python tools/blade_trim.py CLIP FRAME(1-based) TARGET_DISPLAY_LENGTH [...more CLIP FRAME TARGET]"""
import json,math,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_blade_length import visible_blade, steel

ROOT=Path(__file__).resolve().parents[1]/'assets'/'player'
JSONS=[ROOT/'v14'/'animations.json',ROOT/'v14'/'air-cuts.json']
HALF=8      # band half-width (blade + outline)
GUARD=14    # px from grip to the guard: untouched

sys.path.insert(0,str(Path(__file__).parent))
import hero_consistency as H
def body(p):return any(f(p) for f in H.MATS.values()) or (p[0]>170 and p[0]-p[2]>45)   # cloth, straw, skin
def bladeish(p):return p[3]>0 and not body(p)   # blade, its outline and soft edge pixels

def trim(sheet,frame,k):
    x0,y0,w,h=frame['rect'];px=sheet.load();src=sheet.copy().load()
    gx,gy=frame['grip'];tx,ty=frame['tip'];L=math.dist((gx,gy),(tx,ty))
    ux,uy=(tx-gx)/L,(ty-gy)/L;nx,ny=-uy,ux
    def at(t,o):
        X=round(gx+t*ux+o*nx);Y=round(gy+t*uy+o*ny)
        return (x0+X,y0+Y) if 0<=X<w and 0<=Y<h else None
    end=L+12
    for t10 in range(GUARD*10,int(end*10)+1,5):
        t=t10/10
        for o in range(-HALF,HALF+1):
            d=at(t,o)
            if not d:continue
            ts=GUARD+(t-GUARD)/k
            s=at(ts,o) if ts<=end else None
            sp=src[s] if s else (0,0,0,0)
            if s and bladeish(sp):px[d]=sp
            elif bladeish(src[d]) if True else False:
                a=at(t,HALF+2);b=at(t,-HALF-2)
                fill=[src[q] for q in (a,b) if q and src[q][3]>128 and not bladeish(src[q])]
                px[d]=fill[0] if fill else (0,0,0,0)
    # sweep what the old tip left beyond the new one: small loose fragments near the old blade end
    nt=GUARD+(L-GUARD)*k;seen=set()
    for t10 in range(int(nt*10)+15,int((end+14)*10),5):
        for o in range(-HALF-6,HALF+7):
            q=at(t10/10,o)
            if q and bladeish(px[q]):px[q]=(0,0,0,0)
    for t in range(int(nt)+2,int(end)+14):
        for o in range(-HALF-6,HALF+7):
            q=at(t,o)
            if not q or q in seen or px[q][3]==0:continue
            comp=[q];seen.add(q);i=0
            while i<len(comp):
                cx,cy=comp[i];i+=1
                for r in ((cx+1,cy),(cx-1,cy),(cx,cy+1),(cx,cy-1),(cx+1,cy+1),(cx-1,cy-1),(cx+1,cy-1),(cx-1,cy+1)):
                    if x0<=r[0]<x0+w and y0<=r[1]<y0+h and r not in seen and px[r][3]>0:seen.add(r);comp.append(r)
                if len(comp)>60:break
            if len(comp)<=60:
                for r in comp:px[r]=(0,0,0,0)
    frame['tip']=[round(gx+(GUARD+(L-GUARD)*k)*ux,1),round(gy+(GUARD+(L-GUARD)*k)*uy,1)]

def main(args):
    docs=[(p,json.loads(p.read_text('utf-8'))) for p in JSONS]
    for clip,fi,target in zip(args[::3],args[1::3],args[2::3]):
        for p,d in docs:
            A=d.get('animations',d)
            if clip not in A:continue
            a=A[clip];assert a['file'].endswith('-tone.png'),'only our own sheets are edited'
            f=a['frames'][int(fi)-1];sheet=Image.open(ROOT/a['file']).convert('RGBA')
            scale=278/a['referenceBodyHeight'];now=visible_blade(sheet,f)*scale
            k=1-(now-float(target))/now*1.0
            trim(sheet,f,k);sheet.save(ROOT/a['file'])
            print(clip,fi,round(now),'->',round(visible_blade(sheet,f)*scale))
    for p,d in docs:p.write_text(json.dumps(d,ensure_ascii=False,indent=1),'utf-8')

if __name__=='__main__':main(sys.argv[1:])
