import json,unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]/'assets'/'ui'/'v2'


class UiKitTests(unittest.TestCase):
    def test_every_piece_exists_and_slices_fit(self):
        meta=json.loads((ROOT/'ui-v2.json').read_text('utf-8'))['assets']
        names={a['file'][:-4] for a in meta}
        # every piece the presentation layer asks for
        self.assertLessEqual({'panel','card','card-selected','button-selected','bar-frame','keycap','seal'},names)
        for a in meta:
            im=Image.open(ROOT/a['file'])
            self.assertEqual(list(im.size),a['size'],a['file'])
            l,t,r,b=a['slice_insets']
            self.assertLess(l+r,im.width,a['file']);self.assertLess(t+b,im.height,a['file'])


if __name__=='__main__':
    unittest.main()
