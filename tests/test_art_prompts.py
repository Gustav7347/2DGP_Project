import json,re,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROMPTS=ROOT/'prompts/art-v14'


class ArtPromptTests(unittest.TestCase):
    def contact_cell(self,kind,name):
        if kind=='player' and name.startswith('air-cut'):
            cuts=json.loads((ROOT/'assets/player/air-cuts.json').read_text('utf-8'))
            return cuts.get('animations',cuts)[name]['impactFrame']+1
        if kind=='player':return 5  # motion.attack_pose_time: contact = end of the first four frames
        anim=json.loads((ROOT/'assets/enemies/rebuilt-animations.json').read_text('utf-8'))[name]
        return anim['impactFrame']+1 if 'impactFrame' in anim else None

    def test_impact_is_requested_on_the_contact_frame(self):
        checked=0
        for path in sorted(PROMPTS.glob('*.md')):
            text=path.read_text('utf-8')
            m=re.search(r'--name (\S+).*--out assets/(player|enemies)/',text)
            if not m:continue
            name,kind=m.groups()
            if kind=='player' and not name.startswith(('attack','air-cut')):continue
            cell=self.contact_cell(kind,name)
            if cell is None:continue
            first=next(int(n) for n,line in re.findall(r'^(\d+)\. (.*)$',text,re.M) if re.search(r'\bimpact\b',line,re.I))
            self.assertEqual(first,cell,path.name);checked+=1
        self.assertGreaterEqual(checked,9)


if __name__=='__main__':
    unittest.main()
