import json,tempfile,unittest
from pathlib import Path
from bladegame.artset import overlay


class ArtSetTests(unittest.TestCase):
    def tree(self,v14):
        root=Path(tempfile.mkdtemp())
        (root/'player/v14').mkdir(parents=True)
        if v14 is not None:(root/'player/v14/animations.json').write_text(json.dumps(v14),'utf-8')
        return root

    def legacy(self):
        return {'animations':{'idle':{'file':'a.png'},'run':{'file':'b.png'}}}

    def test_legacy_set_loads_current_files(self):
        root=self.tree({'animations':{'idle':{'file':'v14/x.png'}}})
        self.assertEqual(overlay(self.legacy(),'player','animations.json','legacy',root),self.legacy())

    def test_v14_overrides_only_present_animations(self):
        root=self.tree({'animations':{'idle':{'file':'v14/x.png'}}})
        data=overlay(self.legacy(),'player','animations.json','v14',root)
        self.assertEqual(data['animations']['idle']['file'],'v14/x.png')
        self.assertEqual(data['animations']['run']['file'],'b.png')

    def test_flat_enemy_json_is_merged_at_top_level(self):
        root=self.tree(None);(root/'enemies/v14').mkdir(parents=True)
        (root/'enemies/v14/rebuilt-animations.json').write_text(json.dumps({'sword-walk':{'file':'v14/w.png'}}),'utf-8')
        data=overlay({'sword-walk':{'file':'w.png'},'spear-walk':{'file':'s.png'}},'enemies','rebuilt-animations.json','v14',root)
        self.assertEqual(data,{'sword-walk':{'file':'v14/w.png'},'spear-walk':{'file':'s.png'}})

    def test_missing_v14_file_keeps_legacy(self):
        root=self.tree(None)
        self.assertEqual(overlay(self.legacy(),'player','animations.json','v14',root),self.legacy())
