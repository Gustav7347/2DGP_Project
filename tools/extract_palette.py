"""Build the shared v14 character palette from every character's standing frame (median cut).

    py -3 tools/extract_palette.py --out assets/palette-v14.json
"""
import argparse,json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
# (json, animation key, image folder): the standing pose of each character family.
SOURCES=[
    ('assets/player/animations.json','idle','assets/player'),
    ('assets/enemies/rebuilt-animations.json','rebuilt-sword-idle','assets/enemies'),
    ('assets/enemies/rebuilt-animations.json','rebuilt-spear-idle','assets/enemies'),
    ('assets/enemies/rebuilt-animations.json','rebuilt-sentinel-idle','assets/enemies'),
    ('assets/enemies/rebuilt-animations.json','rebuilt-floodguard-idle','assets/enemies'),
    ('assets/enemies/rebuilt-animations.json','rebuilt-boss-chop','assets/enemies'),
]


def standing_frames():
    for path,key,folder in SOURCES:
        data=json.loads((ROOT/path).read_text('utf-8'))
        anim=data.get('animations',data)[key]
        x,y,w,h=anim['frames'][0]['rect']
        yield Image.open(ROOT/folder/anim['file']).convert('RGBA').crop((x,y,x+w,y+h))


def median_cut(frame,colors):
    pixels=[px[:3] for px in frame.get_flattened_data() if px[3]>=128]
    strip=Image.new('RGB',(len(pixels),1));strip.putdata(pixels)
    pal=strip.quantize(colors=colors,method=Image.Quantize.MEDIANCUT).getpalette()[:colors*3]
    return {tuple(pal[i:i+3]) for i in range(0,len(pal),3)}


def palette(frames,quotas):
    """Per-character quotas, so a small figure keeps its identity colours instead of losing them to the
    pixel-count majority of a shared median cut (the hero's navy and steel vanished that way)."""
    colours=set().union(*(median_cut(f,q) for f,q in zip(frames,quotas)))
    return sorted(colours,key=lambda c:sum(c))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--hero-colors',type=int,default=20)
    ap.add_argument('--other-colors',type=int,default=4);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    frames=list(standing_frames())
    colors=palette(frames,[a.hero_colors]+[a.other_colors]*(len(frames)-1))
    a.out.write_text(json.dumps({'colors':[list(c) for c in colors]},indent=1),'utf-8')
    print(len(colors),'colours ->',a.out)


if __name__=='__main__':
    main()
