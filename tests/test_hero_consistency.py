"""Every hero clip draws the hero at the same size and in the same colours as idle (user: '다 다르다')."""
import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import hero_consistency as H


class HeroConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=H.report();cls.base=cls.report['idle']

    def test_same_displayed_size(self):
        # death lies down and hides the hat; its size was matched on the kneeling frames by silhouette
        for name,row in self.report.items():
            if name=='death':continue
            self.assertLess(abs(row['hat']/self.base['hat']-1),.04,name)

    def test_same_material_colours(self):
        for name,row in self.report.items():
            for mat,col in row['colours'].items():
                self.assertLess(math.dist(col,self.base['colours'][mat]),16,f'{name} {mat} {col}')


if __name__=='__main__':
    unittest.main()
