"""v14even keeps the v14 clips frame for frame and only evens out their brightness ("위화감이 없어야해")."""
import json, statistics, sys, unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import hero_tone_even as T


class HeroToneEvenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=T.clips()
        cls.even={p.stem:json.loads(p.read_text('utf-8')) for p in (ROOT/'assets'/'player'/'v14even').glob('*.json')}

    def test_same_clips_frames_and_timing(self):
        self.assertEqual(set(self.even),set(self.source))
        for name,clip in self.even.items():
            old=self.source[name]
            self.assertEqual(clip['referenceBodyHeight'],old['referenceBodyHeight'],name)
            for a,b in zip(clip['frames'],old['frames'],strict=True):
                self.assertEqual((a['rect'],a['anchor'],a['durationMs']),(b['rect'],b['anchor'],b['durationMs']),name)

    def test_robe_brightness_is_even_across_frames(self):
        levels={}
        for name,clip in self.even.items():
            with Image.open(ROOT/'assets'/'player'/clip['file']) as sheet:
                image=sheet.convert('RGBA')
            for i,f in enumerate(clip['frames']):
                x,y,w,h=f['rect'];level=T.robe_level(image.crop((x,y,x+w,y+h)))
                if level:levels[(name,i)]=level
        middle=statistics.median(levels.values())
        off={k:round(v/middle,2) for k,v in levels.items() if abs(v/middle-1)>.08}
        self.assertEqual(off,{})


if __name__=='__main__':unittest.main()
