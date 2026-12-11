"""Stick-figure pose guide for the hero run (8 frames), drawn from joint angles.

Key poses per half-cycle (AnimSchool / Muybridge running man): CONTACT, DOWN, PUSH, PEAK (airborne).
Whole body moves: pelvis bob, torso lean pulse, free arm swinging opposite to the legs, sword hand riding
the bob with the blade at one fixed angle and length, cloak wave travelling backwards.
Units: reference px, standing height H=278 (hat top to sole). Facing right, +x forward, +y up.
usage: py -3 tools/run_guide.py OUT_DIR
"""
import math,sys
from pathlib import Path
from PIL import Image,ImageDraw

H=278
THIGH,SHIN,FOOT=68,64,26
TORSO,NECK,HEAD=80,10,24          # pelvis->shoulder, shoulder->head centre offset, head radius
UPPER,FORE=50,45
BLADE,HILT=134,22
DUR=[75,114,137,95]*2             # ms, current v16 timing
SPEED=280/(148/H)                 # game speed in reference px per second
SC=148/H                          # display scale

# per-frame values for the NEAR leg (frame i of 8); the far leg uses frame (i+4)%8.
# hip: thigh angle from vertical, + forward. knee: bend, shin folds back from the thigh line.
HIP =[ 22,  32, -24, -38, -26,  10,  42,  38]
KNEE=[  2,  60,   0,  70, 105, 118,  85,  35]
# pelvis height above ground and torso lean (deg forward of vertical)
PELVIS=[None,None,None,None,None,None,None,None]   # None: solved so the stance foot touches the ground
LEAN=[19,21,18,17,19,21,18,17]   # strong forward lean, like the Blasphemous reference run
AIR={3,7}
# free (far, left) arm pumps in front: shoulder angle + forward, elbow bent ~90. Opposite to the near leg.
FREE_SH=[ 30,  10, -20, -35, -30, -10,  20,  35]
FREE_EL=[ 90]*8
# sword (near, right) arm trails behind the hip and barely moves: the sword is carried, not swung.
# It only rides the body bob, a frame late (drag). Blade points back and down at one angle and length.
SWORD_SH=[-38, -34, -30, -28, -30, -34, -38, -40]
SWORD_EL=[ 10,  12,  15,  15,  14,  12,  10,  10]
BLADE_ANGLE=200                   # deg from +x: pointing backwards, 20 degrees below horizontal
BLADE_DEG=[199,198,197,197,198,199,200,200]
CLOAK_AMP=10                      # px wave amplitude


def rot(deg,length,down=True):
    """vector of length from a joint, angle from straight down (+ forward)."""
    a=math.radians(deg)
    return (math.sin(a)*length,-math.cos(a)*length)


def leg(hip_pt,hip,knee):
    k=(hip_pt[0]+rot(hip,THIGH)[0],hip_pt[1]+rot(hip,THIGH)[1])
    s=rot(hip-knee,SHIN);a=(k[0]+s[0],k[1]+s[1])
    toe=(a[0]+FOOT*.75,a[1]);heel=(a[0]-FOOT*.25,a[1])
    return k,a,heel,toe


def pose(i):
    j=(i+4)%8
    near=leg((0,0),HIP[i],KNEE[i]);far=leg((0,0),HIP[j],KNEE[j])
    low=min(near[1][1],far[1][1])
    return near,far,low


def frames():
    out=[];lows=[pose(i)[2] for i in range(8)]
    ground_peak=max(-l for i,l in enumerate(lows) if i not in AIR)
    for i in range(8):
        near,far,low=pose(i)
        py=-low if i not in AIR else ground_peak+.03*H
        out.append(dict(i=i,py=py,near=near,far=far))
    return out


def stance_slip(fr):
    """planted foot slide per frame step in display px (+ = foot moves forward on screen)."""
    res=[]
    for a,b,side in ((0,1,'near'),(1,2,'near'),(4,5,'far'),(5,6,'far')):
        xa=fr[a][side][1][0];xb=fr[b][side][1][0]
        res.append(round(((xb-xa)+SPEED*DUR[a]/1000)*SC,1))
    return res


def draw(f,img,ox,gy,s=1.0):
    d=ImageDraw.Draw(img);i=f['i']
    P=lambda p:(ox+p[0]*s,gy-(p[1]+f['py'])*s)
    lean=LEAN[i];pel=(0,0)
    sh=(math.sin(math.radians(lean))*TORSO,math.cos(math.radians(lean))*TORSO)
    head=(sh[0]+math.sin(math.radians(lean))*(NECK+HEAD),sh[1]+math.cos(math.radians(lean))*(NECK+HEAD))
    dark,light,skin=(70,80,120),(150,165,220),(230,200,160)
    def limb(pts,col,w):d.line([P(p) for p in pts],fill=col,width=int(w*s),joint='curve')
    # cloak: from shoulder back, wave travels backwards over the cycle
    ph=i/8*2*math.pi;pts=[sh]
    for k in range(1,6):
        pts.append((sh[0]-k*22,sh[1]-k*9+math.sin(ph-k*.9)*CLOAK_AMP*(k/5)))
    limb(pts,(120,100,130),9)
    # far leg and far (free) arm behind the body
    k,a,heel,toe=f['far'];limb([pel,k,a],dark,11);limb([heel,toe],dark,8)
    e=(sh[0]+rot(FREE_SH[i],UPPER)[0],sh[1]+rot(FREE_SH[i],UPPER)[1])
    hnd=(e[0]+rot(FREE_SH[i]+FREE_EL[i],FORE)[0],e[1]+rot(FREE_SH[i]+FREE_EL[i],FORE)[1])
    limb([sh,e,hnd],dark,9);d.ellipse([P(hnd)[0]-5*s,P(hnd)[1]-5*s,P(hnd)[0]+5*s,P(hnd)[1]+5*s],fill=skin)
    # torso, sash, head, hat
    limb([pel,sh],(60,70,110),22)
    d.ellipse([P(pel)[0]-9*s,P(pel)[1]-6*s,P(pel)[0]+9*s,P(pel)[1]+6*s],fill=(200,50,50))
    hx,hy=P(head);r=HEAD*s
    d.ellipse([hx-r*.8,hy-r*.8,hx+r*.8,hy+r*.8],fill=(30,30,35))
    d.polygon([(hx-r*1.9,hy-r*.2),(hx+r*1.9,hy-r*.2),(hx,hy-r*1.6)],fill=(205,170,120))
    # near leg
    k,a,heel,toe=f['near'];limb([pel,k,a],light,11);limb([heel,toe],light,8)
    # sword arm (near) and blade at one world angle
    e=(sh[0]+rot(SWORD_SH[i],UPPER)[0],sh[1]+rot(SWORD_SH[i],UPPER)[1])
    hnd=(e[0]+rot(SWORD_SH[i]+SWORD_EL[i],FORE)[0],e[1]+rot(SWORD_SH[i]+SWORD_EL[i],FORE)[1])
    ba=math.radians(BLADE_DEG[i])
    pom=(hnd[0]-math.cos(ba)*HILT,hnd[1]-math.sin(ba)*HILT)
    tip=(hnd[0]+math.cos(ba)*BLADE,hnd[1]+math.sin(ba)*BLADE)
    limb([pom,hnd],(120,90,50),6);limb([hnd,tip],(225,230,240),5)
    limb([sh,e,hnd],light,9);d.ellipse([P(hnd)[0]-5*s,P(hnd)[1]-5*s,P(hnd)[0]+5*s,P(hnd)[1]+5*s],fill=skin)


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);fr=frames()
    names=['CONTACT','DOWN','PUSH','PEAK']*2
    strip=Image.new('RGB',(8*230,380),(42,44,56));d=ImageDraw.Draw(strip)
    for f in fr:
        ox=f['i']*230+105;d.line((f['i']*230,340,f['i']*230+230,340),fill=(120,70,70))
        draw(f,strip,ox,340,.9);d.text((f['i']*230+6,6),f"{f['i']+1} {names[f['i']]}{' (near)' if f['i']<4 else ' (far)'}",fill=(255,230,120))
    strip.save(out/'run-guide-frames.png')
    gif=[];total=sum(DUR);step=20
    for t in range(0,total*3,step):
        im=Image.new('RGB',(420,330),(42,44,56));d=ImageDraw.Draw(im);gy=300
        d.line((0,gy,420,gy),fill=(120,70,70))
        off=(t/1000*SPEED*.9)%60
        for k in range(-1,9):X=int(k*60-off);d.line((X,gy,X,gy+10),fill=(170,170,170))
        tt=t%total;i=0
        while tt>=DUR[i]:tt-=DUR[i];i+=1
        draw(fr[i],im,200,gy,.9);gif.append(im)
    gif[0].save(out/'run-guide.gif',save_all=True,append_images=gif[1:],duration=step,loop=0)
    big=out/'frames';big.mkdir(exist_ok=True);hs=290/H
    for f in fr:
        im=Image.new('RGBA',(400,400),(255,255,255,255));draw(f,im,200,380,hs)
        ImageDraw.Draw(im).line((0,380,400,380),fill=(200,80,80))
        im.save(big/f"guide{f['i']+1}.png")
    print('pelvis height',[round(f['py']) for f in fr])
    print('stance slip (display px)',stance_slip(fr))


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'verification/motion-phase3/guide')
