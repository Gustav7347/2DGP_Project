import importlib.util,unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image=None

ROOT=Path(__file__).resolve().parents[1]


def tool():
    spec=importlib.util.spec_from_file_location('register_plant',ROOT/'tools/register_plant.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def feet(back,front,back_lift=0,front_lift=0):
    """Two 10 px boots on a 120x100 canvas: back starts at x=back, front at x=front; lift raises a boot."""
    img=Image.new('RGBA',(120,100),(0,0,0,0))
    for x0,lift in ((back,back_lift),(front,front_lift)):
        for x in range(x0,x0+10):
            for y in range(92-lift,100-lift):img.putpixel((x,y),(60,50,50,255))
    return img


@unittest.skipUnless(Image,'Pillow not installed')
class RegisterPlantTests(unittest.TestCase):
    def setUp(self):self.t=tool()

    def test_front_takes_the_leading_grounded_boot(self):
        self.assertEqual(self.t.plant_x(feet(10,80),'front'),84.5)

    def test_front_ignores_a_lifted_leading_boot(self):
        self.assertEqual(self.t.plant_x(feet(10,80,front_lift=20),'front'),14.5)

    def test_lowest_takes_the_support_boot_under_the_body(self):
        self.assertEqual(self.t.plant_x(feet(40,90,front_lift=12),'lowest'),44.5)
