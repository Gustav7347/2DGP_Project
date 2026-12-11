"""Normalize generated character sheets to the v14 art rules: one sheet scale, hard edges, one outline
(optional shared palette).

Offline only (Pillow, tools/requirements-dev.txt). Raw generations stay untouched in assets/incoming/.

    py -3 tools/normalize_sprites.py assets/incoming/player-attack1-raw.png --grid 4x2 --name attack \
        --scale 0.5 --durations 55,72,38,45,31,55,86,44 --out assets/player/v14 --json animations.json
"""
import argparse,json
from pathlib import Path
from PIL import Image,ImageFilter

ALPHA_MIN=128
OUTLINE=(18,16,22)
CELL_PAD=6


def opaque(px):
    return px[3]>=ALPHA_MIN


def row_spans(img):
    """[(y, left, right)] for every row holding an opaque pixel."""
    w,h=img.size;data=img.load();spans=[]
    for y in range(h):
        xs=[x for x in range(w) if opaque(data[x,y])]
        if xs:spans.append((y,xs[0],xs[-1]))
    return spans


def opaque_bbox(img):
    box=img.split()[3].point(lambda a:255 if a>=ALPHA_MIN else 0).getbbox()
    return box


def head_height(img):
    """Rows from the top of the figure to where the hat/head ends: below the widest row of the figure's
    top 40% (the brim), the first row narrower than 45% of that width."""
    spans=row_spans(img)
    if not spans:return 0
    top,bottom=spans[0][0],spans[-1][0]
    limit=top+(bottom-top+1)*.4
    upper=[(y,l,r) for y,l,r in spans if y<=limit]
    widest=max(r-l+1 for y,l,r in upper)
    brim=next(y for y,l,r in upper if r-l+1==widest)
    for y,l,r in spans:
        if y>brim and r-l+1<widest*.45:return y-top
    return bottom-top+1


def scale_image(img,k):
    return img.resize((max(1,round(img.width*k)),max(1,round(img.height*k))),Image.NEAREST)


def quantize(img,palette):
    """Map every opaque pixel to its nearest palette colour (no dither); alpha becomes 0 or 255."""
    pal=Image.new('P',(1,1))
    flat=[v for c in palette for v in c]
    pal.putpalette(flat+flat[:3]*(256-len(palette)))
    rgb=img.convert('RGB').quantize(palette=pal,dither=Image.Dither.NONE).convert('RGB')
    alpha=img.getchannel('A').point(lambda a:255 if a>=ALPHA_MIN else 0)
    out=rgb.convert('RGBA');out.putalpha(alpha)
    clear=Image.new('RGBA',img.size,(0,0,0,0))
    return Image.composite(out,clear,alpha)


def harden(img):
    """Alpha to 0 or 255 (pixel-art edges); colours of kept pixels are unchanged."""
    alpha=img.getchannel('A').point(lambda a:255 if a>=ALPHA_MIN else 0)
    out=img.convert('RGBA');out.putalpha(alpha)
    return Image.composite(out,Image.new('RGBA',img.size,(0,0,0,0)),alpha)


def outline(img,color=OUTLINE):
    """A 1px ring (8-neighbour) in `color` around every opaque region; the figure itself is unchanged."""
    alpha=img.getchannel('A').point(lambda a:255 if a>=ALPHA_MIN else 0)
    ring=Image.composite(alpha.filter(ImageFilter.MaxFilter(3)),Image.new('L',img.size,0),
                         alpha.point(lambda a:255-a))
    out=img.copy()
    out.paste(Image.new('RGBA',img.size,(*color,255)),(0,0),ring)
    return out


def foot_anchor(img):
    """(x, y) of the lowest opaque row: midpoint of its leftmost and rightmost opaque pixel."""
    y,l,r=row_spans(img)[-1]
    return ((l+r)/2,y)


def hero_sash(r,g,b):
    """The hero's dull red sash (about 130,75,72); excludes the tan hat, skin, boots and steel."""
    return 95<r<175 and r-g>45 and r-b>35 and g<120


def hero_hat(r,g,b):
    """The hero's tan straw hat (about 196,156,108); skin has a smaller green-blue gap."""
    return 150<r<240 and r-b>55 and g-b>25 and 20<=r-g<=55


def colour_marker(rgb,tolerance=36):
    """A marker matching one sash colour (for figures without the hero's red sash, e.g. enemies)."""
    r0,g0,b0=rgb
    return lambda r,g,b:abs(r-r0)+abs(g-g0)+abs(b-b0)<=tolerance*2


SASH_MIN=40
HAT_MIN=40


def _columns(img,marker,rows):
    data=img.load();counts={}
    for y in rows:
        for x in range(img.width):
            p=data[x,y]
            if p[3]>=ALPHA_MIN and marker(*p[:3]):counts[x]=counts.get(x,0)+1
    return counts


def _belt_x(counts):
    """Centre of the densest run of columns: the knotted belt, not the thin tails flying behind it."""
    peak=max(counts,key=lambda x:(counts[x],-x));floor=counts[peak]/2
    lo=hi=peak
    while counts.get(lo-1,0)>=floor:lo-=1
    while counts.get(hi+1,0)>=floor:hi+=1
    cols=range(lo,hi+1);total=sum(counts[x] for x in cols)
    return sum(x*counts[x] for x in cols)/total


def hip_anchor(img,marker=hero_sash,hat=hero_hat):
    """(x, y): x = the body root, y = the lowest opaque row.
    The lowest foot alternates between frames of one move (back foot in the crouch, front foot in the lunge),
    so a foot-based x would make the body jump sideways in game. x is the belt centre; when the arms hide the
    sash it is the hat centre (top 35% of the figure); without either it falls back to foot_anchor."""
    fx,fy=foot_anchor(img)
    sash=_columns(img,marker,range(img.height))
    if sum(sash.values())>=SASH_MIN:return _belt_x(sash),fy
    top=_columns(img,hat,range(int(img.height*.35)))
    if sum(top.values())>=HAT_MIN:
        xs=sorted(x for x,n in top.items() for _ in range(n));n=len(xs)
        return (xs[(n-1)//2]+xs[n//2])/2,fy
    return fx,fy


def check_cells(cells):
    """Warnings for raw generated cells (before padding): a non-transparent cell border means a backdrop."""
    warnings=[]
    for i,f in enumerate(cells):
        w,h=f.size;data=f.load()
        border=[data[x,y] for x in range(w) for y in (0,h-1)]+[data[x,y] for y in range(h) for x in (0,w-1)]
        if sum(p[3]>16 for p in border)>len(border)*.05:warnings.append(f'cell {i}: background alpha on the cell border')
    return warnings


GEOMETRY_KEYS={'grip','tip','swordAngleDeg','plantX','supportLeg','sole','phase'}


def merge_animation(old,new,keep_loop=True):
    """Lay a redrawn animation over its registered one: timing/gameplay fields stay, geometry is new.
    Returns (merged, sorted frame keys the old frames had that must be re-registered on the new image).
    Frame durations must match the registered ones: impactFrame/impactTimeMs are kept, so new timing would move the hit."""
    if old.get('frames') and [f.get('durationMs') for f in old['frames']]!=[f.get('durationMs') for f in new['frames']]:
        raise ValueError(f"durations {[f.get('durationMs') for f in new['frames']]} differ from the registered "
                         f"{[f.get('durationMs') for f in old['frames']]}")
    merged={k:v for k,v in old.items() if k!='frames'}
    for k in ('file','size','referenceBodyHeight','frames'):merged[k]=new[k]
    merged['loop']=old.get('loop',new.get('loop',False)) if keep_loop else new.get('loop',False)
    merged['redrawn']=True
    old_keys=set().union(*(f.keys() for f in old.get('frames',[{}])))
    missing=sorted(k for k in old_keys-set().union(*(f.keys() for f in new['frames'])) if k in GEOMETRY_KEYS)
    return merged,missing


def check_frames(frames):
    """Warnings for normalized frames: neighbouring cells that are the same drawing."""
    warnings=[]
    for i,(a,b) in enumerate(zip(frames,frames[1:])):
        w,h=max(a.width,b.width),max(a.height,b.height)
        pa,pb=Image.new('RGBA',(w,h)),Image.new('RGBA',(w,h))
        pa.paste(a,(0,0));pb.paste(b,(0,0))
        da,db=pa.load(),pb.load()
        figure=sum(da[x,y][3]>=ALPHA_MIN or db[x,y][3]>=ALPHA_MIN for y in range(h) for x in range(w))
        changed=sum(da[x,y]!=db[x,y] for y in range(h) for x in range(w))
        if changed<max(1,figure)*.03:warnings.append(f'frames {i}/{i+1}: duplicate drawing (<3% pixels differ)')
    return warnings


def split_cells(img,cols,rows):
    cw,ch=img.width//cols,img.height//rows
    return [img.crop((c*cw,r*ch,(c+1)*cw,(r+1)*ch)) for r in range(rows) for c in range(cols)]


def normalize_cell(cell,scale,palette):
    box=opaque_bbox(cell)
    if not box:raise ValueError('empty cell')
    fig=scale_image(cell.crop(box),scale)
    fig=quantize(fig,palette) if palette else harden(fig)
    padded=Image.new('RGBA',(fig.width+2*CELL_PAD,fig.height+2*CELL_PAD),(0,0,0,0))
    padded.paste(fig,(CELL_PAD,CELL_PAD))
    return outline(padded)


def normalize_sheet(src,cols,rows,scale,palette,durations_ms,name,file,loop=False,body_height=None,marker=hero_sash):
    """Return (sheet image, {name: animation}) in the animations.json format, frames laid out left to right.
    One `scale` for the whole sheet: generated cells are drawn at one size, so per-frame rescaling would only
    add drift (shape-based head detection is unreliable on this art: the sword or cape is often the widest row)."""
    cells=[normalize_cell(c,scale,palette) for c in split_cells(Image.open(src).convert('RGBA'),cols,rows)
           if opaque_bbox(c)]
    if len(durations_ms)!=len(cells):raise ValueError(f'{len(cells)} frames but {len(durations_ms)} durations')
    sheet=Image.new('RGBA',(sum(c.width for c in cells),max(c.height for c in cells)),(0,0,0,0))
    frames=[];x=0
    for cell,ms in zip(cells,durations_ms):
        y=sheet.height-cell.height  # share the foot line
        sheet.paste(cell,(x,y))
        ax,ay=hip_anchor(cell,marker=marker);ax=round(ax,1)
        frames.append({'rect':[x,y,cell.width,cell.height],'anchor':[ax,ay],'durationMs':ms})
        x+=cell.width
    height=body_height or max(c.height-2*CELL_PAD for c in cells)
    return sheet,{name:{'file':file,'size':list(sheet.size),'referenceBodyHeight':height,'loop':loop,'frames':frames}}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('raw',type=Path);ap.add_argument('--grid',required=True)
    ap.add_argument('--name',required=True);ap.add_argument('--scale',type=float,required=True)
    ap.add_argument('--durations',required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--json',required=True,help='v14 JSON to merge into, e.g. animations.json')
    ap.add_argument('--palette',type=Path,help='map colours to this palette; off by default because the shared '
                    'palette has no bright steel (blades and smears went muddy on the first Codex sheet)')
    ap.add_argument('--body-height',type=int);ap.add_argument('--loop',action='store_true')
    ap.add_argument('--anchor-colour',help='R,G,B of the belt/sash used as the body root (default: the hero sash)')
    ap.add_argument('--anchor-tolerance',type=int,default=36,
                    help='colour distance for --anchor-colour: |dR|+|dG|+|dB| up to 2x this; lower it when the belt is close to the armour/robe')
    a=ap.parse_args()
    cols,rows=map(int,a.grid.lower().split('x'))
    palette=[tuple(c) for c in json.loads(a.palette.read_text('utf-8'))['colors']] if a.palette else None
    kind_dir=a.out.parent
    file=f'{a.out.name}/{a.name}-v14.png'
    sheet,data=normalize_sheet(a.raw,cols,rows,a.scale,palette,[int(d) for d in a.durations.split(',')],
                               a.name,file,a.loop,a.body_height,
                               colour_marker(tuple(map(int,a.anchor_colour.split(','))),a.anchor_tolerance) if a.anchor_colour else hero_sash)
    raw=Image.open(a.raw).convert('RGBA')
    frames=[sheet.crop((x,y,x+w,y+h)) for x,y,w,h in (f['rect'] for f in data[a.name]['frames'])]
    for w in check_cells([c for c in split_cells(raw,cols,rows) if opaque_bbox(c)])+check_frames(frames):print('WARNING',w)
    target=a.out/a.json
    existing=json.loads(target.read_text('utf-8')) if target.exists() else {}
    table=existing.setdefault('animations',{}) if 'animations' in existing or (kind_dir.name=='player' and not existing) else existing
    if a.name not in table:
        raise SystemExit(f'{a.name} is not registered in {target}; run tools/build_v14_legacy.py first')
    try:merged,missing=merge_animation(table[a.name],data[a.name],keep_loop=not a.loop)
    except ValueError as e:raise SystemExit(f'{a.name}: {e}')
    if a.loop:merged['loop']=True
    table[a.name]=merged
    # write the image only once the entry is known to update, so a failed run never leaves a sheet the JSON does not describe
    a.out.mkdir(parents=True,exist_ok=True)
    sheet.save(kind_dir/file)
    if missing:print('NEEDS REGISTRATION (old-image coordinates dropped):',', '.join(missing))
    target.write_text(json.dumps(existing,ensure_ascii=False,indent=1),'utf-8')
    print('wrote',kind_dir/file,'and',target)


if __name__=='__main__':
    main()
