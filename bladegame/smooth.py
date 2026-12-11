"""Smooth character sheets.

SDL draws scaled textures with nearest-neighbour sampling by default. Character sheets are drawn at
0.3-0.6x, so nearest sampling skips pixels: edges crawl and small detail breaks up. Here each sheet is
pre-shrunk (Lanczos) to about twice its on-screen size and drawn with linear filtering, so the final
GPU step is a ~0.5x bilinear reduction (a clean 2x2 average).

The original PNGs are never changed. Shrunk copies live in assets/.smooth/ (built by
tools/bake_smooth.py, or on first load). `SmoothSheet` keeps the ORIGINAL width/height and maps
source rectangles, so animation JSON, render code and UV math keep using original pixel coordinates.
"""
import json,os
from pathlib import Path

ASSETS=Path(__file__).resolve().parents[1]/'assets'
CACHE=ASSETS/'.smooth'
OVERSAMPLE=2.0


def sheet_scales(data_by_root):
    """{(root,file): largest on-screen scale} from animation dicts that carry referenceBodyHeight."""
    out={}
    for root,anims in data_by_root:
        for a in anims.values():
            if isinstance(a,dict) and 'file' in a and a.get('referenceBodyHeight'):
                s=a.get('displayBodyHeight',148)/a['referenceBodyHeight']
                key=(root,a['file']);out[key]=max(out.get(key,0),s)
    return out


def factor(scale):
    return min(1.,OVERSAMPLE*scale)


def cached_path(root,file,f):
    return CACHE/root/(f'{Path(file).stem}@{round(f*1000)}v{VERSION}.png')


def bake(root,file,f):
    """Write (if stale) and return the shrunk copy of assets/<root>/<file>."""
    src=ASSETS/root/file;dst=cached_path(root,file,f)
    if dst.exists() and dst.stat().st_mtime>=src.stat().st_mtime:return dst
    from PIL import Image
    im=Image.open(src).convert('RGBA');w,h=im.size
    # premultiply so transparent pixels' colour doesn't bleed into edges
    r,g,b,a=im.split();pm=Image.merge('RGBA',(*(Image.composite(c,Image.new('L',im.size,0),a) for c in (r,g,b)),a))
    small=pm.resize((max(1,round(w*f)),max(1,round(h*f))),Image.LANCZOS)
    px=small.load();sw,sh=small.size
    for y in range(sh):
        for x in range(sw):
            pr,pg,pb,pa=px[x,y]
            if 0<pa<255:px[x,y]=(min(255,pr*255//pa),min(255,pg*255//pa),min(255,pb*255//pa),pa)
    small=finish(small)
    dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_suffix('.tmp.png');small.save(tmp);os.replace(tmp,dst)
    return dst


SHARPEN=(1.0,55,2)          # UnsharpMask after the shrink: radius, percent, threshold
RIM=(196,206,228),.30,2      # moonlight rim on edges facing up: colour, strength, reach in pixels
VERSION=2                    # bump to rebuild cached copies when finish() changes


def finish(im):
    """Light sharpening + a thin top rim so dark figures read against dark backgrounds."""
    from PIL import ImageFilter
    a=im.getchannel('A');rgb=im.convert('RGB').filter(ImageFilter.UnsharpMask(*SHARPEN));out=rgb.copy();out.putalpha(a)
    (cr,cg,cb),k,reach=RIM;px=out.load();al=a.load();w,h=out.size
    for y in range(h):
        for x in range(w):
            if al[x,y]<200:continue
            lit=0
            for d in range(1,reach+1):
                if y-d<0 or al[x,y-d]<60:lit=(reach+1-d)/reach;break
            if lit:
                r,g,b,aa=px[x,y];t=k*lit
                px[x,y]=(round(r+(cr-r)*t),round(g+(cg-g)*t),round(b+(cb-b)*t),aa)
    return out


class SmoothSheet:
    """pico2d Image stand-in: original-size coordinates, shrunk texture, linear filtering."""
    def __init__(self,image,orig_w,orig_h):
        self.image=image;self.w,self.h=orig_w,orig_h
        self.fx=image.w/orig_w;self.fy=image.h/orig_h
        self.texture=image.texture

    def _src(self,left,bottom,width,height):
        top=self.h-bottom-height
        x0=round(left*self.fx);x1=round((left+width)*self.fx)
        y0=round(top*self.fy);y1=round((top+height)*self.fy)
        return x0,self.image.h-y1,max(1,x1-x0),max(1,y1-y0)

    def clip_composite_draw(self,left,bottom,width,height,rad,flip,x,y,w=None,h=None):
        if w is None and h is None:w,h=self.w,self.h   # same default as pico2d
        self.image.clip_composite_draw(*self._src(left,bottom,width,height),rad,flip,x,y,w,h)

    def clip_draw(self,left,bottom,width,height,x,y,w=None,h=None):
        if w is None and h is None:w,h=width,height
        self.image.clip_draw(*self._src(left,bottom,width,height),x,y,w,h)

    def clip_draw_to_origin(self,left,bottom,width,height,x,y,w=None,h=None):
        if w is None and h is None:w,h=width,height
        self.image.clip_draw_to_origin(*self._src(left,bottom,width,height),x,y,w,h)

    def draw(self,x,y,w=None,h=None):
        self.image.draw(x,y,self.w if w is None else w,self.h if h is None else h)

    def composite_draw(self,rad,flip,x,y,w=None,h=None):
        self.image.composite_draw(rad,flip,x,y,self.w if w is None else w,self.h if h is None else h)

    def opacify(self,o):self.image.opacify(o)


def load(p2,root,file,scale,enabled=True):
    """Load assets/<root>/<file>; smooth copy when it is drawn well below 1x."""
    path=ASSETS/root/file
    if not enabled or not scale:return p2.load_image(str(path))
    f=factor(scale)
    if f>=.95:
        image=p2.load_image(str(path));_linear(p2,image);return image
    try:from PIL import Image
    except ImportError:return p2.load_image(str(path))   # no Pillow: plain sheet, still playable
    with Image.open(path) as source:ow,oh=source.size
    image=p2.load_image(str(bake(root,file,f)));_linear(p2,image)
    return SmoothSheet(image,ow,oh)


def _linear(p2,image):
    import sdl2
    if hasattr(sdl2,'SDL_SetTextureScaleMode'):sdl2.SDL_SetTextureScaleMode(image.texture,1)   # SDL_ScaleModeLinear
