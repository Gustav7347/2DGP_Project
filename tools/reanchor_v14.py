"""Recompute the anchors of redrawn v14 entries with normalize_sprites.hip_anchor (grip/tip/plantX are
frame-local and unaffected). Usage: py -3 tools/reanchor_v14.py assets/player/v14/animations.json attack attack2"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import normalize_sprites as ns
from PIL import Image


def reanchor(json_path,names):
    path=Path(json_path);data=json.loads(path.read_text('utf-8'));root=path.parent.parent
    for name in names:
        anim=data['animations'][name];sheet=Image.open(root/anim['file']).convert('RGBA')
        for f in anim['frames']:
            x,y,w,h=f['rect'];ax,ay=ns.hip_anchor(sheet.crop((x,y,x+w,y+h)));f['anchor']=[round(ax,1),ay]
        print(name,[f['anchor'][0] for f in anim['frames']])
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf-8')


if __name__=='__main__':reanchor(sys.argv[1],sys.argv[2:])
