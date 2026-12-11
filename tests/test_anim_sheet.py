import importlib.util,json,tempfile,unittest
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    Image=None
ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(Image,'Pillow not installed')
class AnimSheetTests(unittest.TestCase):
    def test_frames_share_one_ground_line(self):
        spec=importlib.util.spec_from_file_location('anim_sheet',ROOT/'tools/anim_sheet.py')
        t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
        d=Path(tempfile.mkdtemp())
        sheet=Image.new('RGBA',(40,30),(0,0,0,0))
        for x in range(0,10):sheet.putpixel((x,29),(255,0,0,255))      # frame A: feet at bottom row
        for x in range(20,30):sheet.putpixel((x,19),(0,255,0,255))     # frame B: feet 10px higher in its rect
        sheet.save(d/'s.png')
        anim={'file':'s.png','referenceBodyHeight':30,'frames':[
            {'rect':[0,0,20,30],'anchor':[5,29],'durationMs':50},
            {'rect':[20,0,20,20],'anchor':[5,19],'durationMs':50}]}
        out=t.render_rows([[('a',anim,d)]],scale=1.,row_height=40,width=200)
        reds=[y for y in range(out.height) for x in range(out.width) if out.getpixel((x,y))[:3]==(255,0,0)]
        greens=[y for y in range(out.height) for x in range(out.width) if out.getpixel((x,y))[:3]==(0,255,0)]
        self.assertTrue(reds and greens)
        self.assertEqual(max(reds),max(greens))
