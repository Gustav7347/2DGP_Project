"""Register run `plantX` (x of the planted sole, frame-local) for a redrawn run sheet.

Contact and weight frames plant the leading boot ('front'); passing frames stand on the boot under the
body, the swing boot being lifted ('lowest'). Frames whose legacy entry had no plantX get none.
Usage: py -3 tools/register_plant.py assets/player/v14/animations.json run front,front,lowest,-,front,front,lowest,-
"""
import json,sys
from pathlib import Path
from PIL import Image

ALPHA_MIN=128
BAND=8   # boots whose lowest pixel is within this many rows of the figure's lowest row are on the ground
GAP=6    # columns apart that separate two boots


def _boots(img):
    """[(left, right, bottom)] per boot touching the ground band (the BAND rows above the lowest pixel)."""
    data=img.load();w,h=img.size;bottom={}
    for x in range(w):
        for y in range(h-1,-1,-1):
            if data[x,y][3]>=ALPHA_MIN:bottom[x]=y;break
    low=max(bottom.values());boots=[];run=[]
    for x in sorted(x for x in bottom if bottom[x]>=low-BAND):
        if run and x-run[-1]>GAP:boots.append(run);run=[]
        run.append(x)
    if run:boots.append(run)
    return [(r[0],r[-1],max(bottom[x] for x in r)) for r in boots]


def plant_x(img,mode):
    boots=_boots(img)
    pick=max(boots,key=lambda b:b[1]) if mode=='front' else max(boots,key=lambda b:b[2])
    return (pick[0]+pick[1])/2


def register(json_path,name,modes):
    path=Path(json_path);data=json.loads(path.read_text('utf-8'))
    anim=data['animations'][name];sheet=Image.open(path.parent.parent/anim['file']).convert('RGBA')
    for f,mode in zip(anim['frames'],modes):
        f.pop('plantX',None)
        if mode=='-':continue
        x,y,w,h=f['rect'];f['plantX']=plant_x(sheet.crop((x,y,x+w,y+h)),mode)
    print(name,[(f.get('plantX'),f['anchor'][0]) for f in anim['frames']])
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf-8')


if __name__=='__main__':register(sys.argv[1],sys.argv[2],sys.argv[3].split(','))
