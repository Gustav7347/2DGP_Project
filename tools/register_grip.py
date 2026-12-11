import json,math,sys
from PIL import Image,ImageDraw
def steel(r,g,b):return max(r,g,b)-min(r,g,b)<=18 and b>=r and 105<=min(r,g,b)<246
def register(json_path,img_root,name,debug,only=None):
    """only: frame indexes to register (enemies: just the impact frame); leaves integratedWeapon alone."""
    data=json.load(open(json_path,encoding='utf-8'))
    anim=data.get('animations',data)[name];sheet=Image.open(img_root+'/'+anim['file']).convert('RGBA');px=sheet.load()
    dbg=Image.new('RGBA',sheet.size,(40,44,52,255));dbg.alpha_composite(sheet);d=ImageDraw.Draw(dbg)
    for i,f in enumerate(anim['frames']):
        if only is not None and i not in only:continue
        x0,y0,w,h=f['rect'];ax,ay=f['anchor']
        pts=[(x-x0,y-y0) for y in range(y0,y0+h) for x in range(x0,x0+w) if px[x,y][3]==255 and steel(*px[x,y][:3])]
        mx=sum(p[0] for p in pts)/len(pts);my=sum(p[1] for p in pts)/len(pts)
        sxx=sum((p[0]-mx)**2 for p in pts);syy=sum((p[1]-my)**2 for p in pts);sxy=sum((p[0]-mx)*(p[1]-my) for p in pts)
        a=0.5*math.atan2(2*sxy,sxx-syy);ux,uy=math.cos(a),math.sin(a)
        proj=sorted((p[0]-mx)*ux+(p[1]-my)*uy for p in pts)
        lo,hi=proj[len(proj)//50],proj[-1-len(proj)//50]   # trim 2% stray pixels at each end
        e1=(mx+ux*lo,my+uy*lo);e2=(mx+ux*hi,my+uy*hi)
        wraps=[(x-x0,y-y0) for y in range(y0,y0+h) for x in range(x0,x0+w)
               if px[x,y][3]==255 and px[x,y][0]>185 and 10<px[x,y][0]-px[x,y][2]<50]
        near=lambda e:sum(math.dist(e,q)<28 for q in wraps)
        tip,grip=(e1,e2) if near(e2)>=near(e1) else (e2,e1)
        if str(len(f.get('override',''))) and f.get('override'):grip,tip=map(tuple,f.pop('override'))
        f['grip']=[round(grip[0],1),round(grip[1],1)];f['tip']=[round(tip[0],1),round(tip[1],1)]
        f['swordAngleDeg']=round(math.degrees(math.atan2(tip[1]-grip[1],tip[0]-grip[0])),2)
        for p,c in ((grip,(0,255,0,255)),(tip,(255,0,0,255))):
            d.ellipse([x0+p[0]-5,y0+p[1]-5,x0+p[0]+5,y0+p[1]+5],outline=c,width=3)
        print(len(pts),f['grip'],f['tip'],f['swordAngleDeg'])
    if only is None:anim['integratedWeapon']=True
    json.dump(data,open(json_path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    dbg.resize((dbg.width//2,dbg.height//2)).save(debug)
if __name__=='__main__':register(*sys.argv[1:5],only={int(i) for i in sys.argv[5].split(',')} if len(sys.argv)>5 else None)
