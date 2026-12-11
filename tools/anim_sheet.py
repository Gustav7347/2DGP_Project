"""Lay animation frames side by side on one ground line, one scale per row, for review.

    py -3 tools/anim_sheet.py --out review.png --set v14 player:attack,attack2 enemies:rebuilt-sword-chop
Each positional argument is one row group: <kind>:<anim>[,<anim>...]; with --set v14 the v14 overlay is used.
"""
import argparse,json,sys
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
BACK=(40,44,52,255)
JSONS={'player':['animations.json','air-cuts.json'],
       'enemies':['animations.json','sentinel-registration.json','floodguard-registration.json','rebuilt-animations.json']}


def load(kind,art_set):
    sys.path.insert(0,str(ROOT))
    from bladegame.artset import overlay
    table={}
    for name in JSONS[kind]:
        data=overlay(json.loads((ASSETS/kind/name).read_text('utf-8')),kind,name,art_set,ASSETS)
        table.update(data.get('animations',data) if 'animations' in data else data)
    return table


def render_rows(rows,scale,row_height,width):
    """rows: [[(label, animation dict, image folder), ...], ...]; feet of every frame sit on the row's base line."""
    lines=[(label,anim,folder) for row in rows for label,anim,folder in row]
    out=Image.new('RGBA',(width,row_height*len(lines)),BACK);draw=ImageDraw.Draw(out)
    for r,(label,anim,folder) in enumerate(lines):
        sheet=Image.open(Path(folder)/anim['file']).convert('RGBA')
        base=(r+1)*row_height-8
        draw.line([(0,base),(width,base)],fill=(110,110,110,255))
        draw.text((4,r*row_height+2),label,fill=(220,220,220,255))
        step=width/max(1,len(anim['frames']))
        for i,f in enumerate(anim['frames']):
            x,y,w,h=f['rect'];ax,ay=f['anchor']
            cell=sheet.crop((x,y,x+w,y+h)).resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.NEAREST)
            cx=step*i+step/2
            out.alpha_composite(cell,(round(cx-ax*scale),round(base-ay*scale)))
            draw.text((cx-10,base+1),f"{f.get('durationMs','')}",fill=(255,120,120,255))
    return out


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--set',default='legacy');ap.add_argument('--body',type=int,default=150)
    ap.add_argument('--width',type=int,default=1600);ap.add_argument('groups',nargs='+')
    a=ap.parse_args()
    rows=[]
    for group in a.groups:
        kind,names=group.split(':');table=load(kind,a.set)
        rows.append([(f'{kind}:{n}',table[n],ASSETS/kind) for n in names.split(',')])
    # one scale per row: display body height / referenceBodyHeight, like the game
    images=[]
    for row in rows:
        for label,anim,folder in row:
            k=a.body/anim.get('referenceBodyHeight',a.body)
            images.append(render_rows([[(label,anim,folder)]],k,round(a.body*1.6),a.width))
    out=Image.new('RGBA',(a.width,sum(i.height for i in images)),BACK);y=0
    for i in images:out.alpha_composite(i,(0,y));y+=i.height
    out.save(a.out);print('wrote',a.out)


if __name__=='__main__':
    main()
