import json,unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]/'assets'/'fx'/'v3'


class FxArtTests(unittest.TestCase):
    def test_every_strip_matches_its_manifest(self):
        meta=json.loads((ROOT/'fx-v3.json').read_text('utf-8'))
        self.assertEqual(set(meta['effects']),{'slash-1','slash-2','slash-3','hit','parry','counter'})
        enemy=json.loads((ROOT/'fx-v3-enemy.json').read_text('utf-8'))
        self.assertEqual(set(enemy['effects']),{'enemy-slash','enemy-low','enemy-thrust'})  # render.ENEMY_FX_SCALE keys
        for name,c in {**meta['effects'],**enemy['effects']}.items():
            im=Image.open(ROOT/c['file'])
            w,h=c['cellSize']
            self.assertEqual(im.size,(w*c['frameCount'],h),name)
            self.assertEqual(len(c['frameMs']),c['frameCount'],name)
            self.assertTrue(1<=c['impactFrame']<=c['frameCount'],name)  # hit and parry touch on F1
            # transparent cell borders: no effect is clipped by its cell
            alpha=im.convert('RGBA').split()[3]
            for i in range(c['frameCount']):
                cell=alpha.crop((i*w,0,i*w+w,h))
                self.assertIsNotNone(cell.getbbox(),f'{name} F{i+1} empty')
                l,t,r,b=cell.getbbox();self.assertTrue(l>0 and t>0 and r<w and b<h,f'{name} F{i+1} touches edge')


if __name__=='__main__':
    unittest.main()
