"""Write the v14 overlay for existing character art: same sheets, rects and anchors, with hard alpha
edges and the shared 1px outline. Colours are kept: mapping this detailed art to the shared palette
turned the hero's steel blade skin-tan and the spearman's teal purple. Originals are never touched.

    py -3 tools/build_v14_legacy.py
"""
import copy,importlib.util,json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
SETS=[('player','animations.json'),('player','air-cuts.json'),('enemies','animations.json'),
      ('enemies','sentinel-registration.json'),('enemies','floodguard-registration.json'),
      ('enemies','rebuilt-animations.json')]
spec=importlib.util.spec_from_file_location('normalize_sprites',ROOT/'tools/normalize_sprites.py')
ns=importlib.util.module_from_spec(spec);spec.loader.exec_module(ns)


def main():
    done=set()
    for kind,name in SETS:
        data=json.loads((ASSETS/kind/name).read_text('utf-8'))
        out=copy.deepcopy(data)
        table=out.get('animations',out) if 'animations' in out else out
        for key,anim in list(table.items()):
            if not isinstance(anim,dict) or 'file' not in anim:
                del table[key];continue
            src=anim['file'];dst=f'v14/{Path(src).name}'
            if (kind,src) not in done:
                img=Image.open(ASSETS/kind/src).convert('RGBA')
                (ASSETS/kind/'v14').mkdir(exist_ok=True)
                ns.outline(ns.harden(img)).save(ASSETS/kind/dst)
                done.add((kind,src))
            anim['file']=dst
        (ASSETS/kind/'v14'/name).write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
        print(kind,name,len(table),'animations')


if __name__=='__main__':
    main()
