import json,unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image=None

ASSETS=Path(__file__).resolve().parents[1]/'assets'
SETS=[('player','animations.json'),('player','air-cuts.json'),('enemies','animations.json'),
      ('enemies','sentinel-registration.json'),('enemies','floodguard-registration.json'),
      ('enemies','rebuilt-animations.json')]
# run-slash: the drawn bridge from the v14 trailing-sword run into the first cut
V14_ONLY={'carry','attack2-recover','run-slash'}
# The spear re-grip after a throw exists only in the v14 set (the legacy throw never had one).
V14_ENEMY_ONLY={'rebuilt-spear-regrip'}


def anims(data):
    return data.get('animations',data) if 'animations' in data else data


class V14ArtTests(unittest.TestCase):
    def test_every_legacy_set_has_a_v14_overlay(self):
        for kind,name in SETS:
            self.assertTrue((ASSETS/kind/'v14'/name).exists(),f'{kind}/v14/{name}')

    def test_v14_keeps_legacy_geometry_unless_redrawn(self):
        for kind,name in SETS:
            legacy=anims(json.loads((ASSETS/kind/name).read_text('utf-8')))
            new=anims(json.loads((ASSETS/kind/'v14'/name).read_text('utf-8')))
            for key,anim in new.items():
                self.assertTrue((ASSETS/kind/anim['file']).exists(),anim['file'])
                # carry exists only for the v14 run, which trails the sword (the legacy run holds it in front)
                if kind=='player' and key in V14_ONLY:continue
                if kind=='enemies' and key in V14_ENEMY_ONLY:continue
                old=legacy[key]
                # timing is gameplay: same frame count and durations, redrawn or not.
                # The run loop is the exception: movement speed is fixed in code, so its frame times only
                # pace the drawing (and footstep sounds) and must follow the redrawn stride to keep feet planted.
                paced=key=='run' and kind=='player'
                if paced:
                    # the run may add in-between drawings: a whole multiple of the legacy cycle
                    self.assertEqual(len(anim['frames'])%len(old['frames']),0,key)
                else:
                    self.assertEqual(len(anim['frames']),len(old['frames']),key)
                if not paced:
                    self.assertEqual([f.get('durationMs') for f in anim['frames']],[f.get('durationMs') for f in old['frames']],key)
                for field in ('loop','impactFrame','impactTimeMs','activeEndsMs')+(() if paced else ('durationMs',)):
                    self.assertEqual(anim.get(field),old.get(field),f'{key}: {field}')
                if anim.get('redrawn'):
                    for field in set(old)-{'frames'}:self.assertIn(field,anim,f'{key}: lost {field}')
                    step=len(anim['frames'])//len(old['frames'])
                    for i,(f,was) in enumerate(zip(anim['frames'][::step],old['frames'])):
                        # frame by frame: the run registers plantX only on its planted frames
                        self.assertLessEqual(set(was)-{'phase'},set(f),f'{key} frame {i}: needs registration')
                    continue
                self.assertEqual([f['rect'] for f in anim['frames']],[f['rect'] for f in old['frames']],key)
                self.assertEqual([f['anchor'] for f in anim['frames']],[f['anchor'] for f in old['frames']],key)
                self.assertEqual(anim.get('referenceBodyHeight'),old.get('referenceBodyHeight'),key)

    def test_redrawn_hero_anchor_is_the_body_root(self):
        # A foot-based anchor flips between the back and the front foot and the body jumps sideways in game.
        new=anims(json.loads((ASSETS/'player'/'v14'/'animations.json').read_text('utf-8')))
        for key,anim in new.items():
            if not anim.get('redrawn'):continue
            for i,f in enumerate(anim['frames']):
                self.assertTrue(.25*f['rect'][2]<f['anchor'][0]<.75*f['rect'][2],f'{key} frame {i}: {f["anchor"]}')

    @unittest.skipUnless(Image,'Pillow not installed')
    def test_legacy_v14_is_outlined_with_hard_edges(self):
        checked=0
        for kind,name in SETS:
            # sample the first overlay that is still the outlined legacy drawing (redrawn art has new colours)
            found=next(((k,a) for k,a in anims(json.loads((ASSETS/kind/'v14'/name).read_text('utf-8'))).items()
                        if not a.get('redrawn')),None)
            if found is None:continue  # every clip in this file is redrawn: nothing legacy left to compare
            checked+=1
            key,anim=found
            x,y,w,h=anim['frames'][0]['rect']
            crop=Image.open(ASSETS/kind/anim['file']).convert('RGBA').crop((x,y,x+w,y+h))
            alphas={px[3] for px in crop.get_flattened_data()}
            self.assertLessEqual(alphas,{0,255},f'{kind}/{name}')
            self.assertIn((18,16,22,255),set(crop.get_flattened_data()),f'{kind}/{name}')
            legacy=anims(json.loads((ASSETS/kind/name).read_text('utf-8')))
            src=Image.open(ASSETS/kind/legacy[key]['file']).convert('RGBA').crop((x,y,x+w,y+h))
            kept=[(a[:3],b[:3]) for a,b in zip(src.get_flattened_data(),crop.get_flattened_data()) if a[3]>=128]
            self.assertTrue(all(a==b for a,b in kept),f'{kind}/{name}: body colours changed')
        self.assertGreater(checked,0)

if __name__=='__main__':
    unittest.main()
