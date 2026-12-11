import importlib.util,sys,unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # dev-only tool: tools/requirements-dev.txt
    Image=None

ROOT=Path(__file__).resolve().parents[1]


def tool():
    spec=importlib.util.spec_from_file_location('normalize_sprites',ROOT/'tools/normalize_sprites.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def figure(head,body=60,width=40,canvas=(120,160),color=(40,50,90)):
    """A stick figure: a wide 'hat' of `head` rows over a narrower body, feet on the bottom row."""
    img=Image.new('RGBA',canvas,(0,0,0,0))
    top=canvas[1]-head-body
    cx=canvas[0]//2
    for y in range(top,top+head):
        for x in range(cx-width//2,cx+width//2):img.putpixel((x,y),(*color,255))
    for y in range(top+head,canvas[1]):
        for x in range(cx-6,cx+6):img.putpixel((x,y),(*color,255))
    return img


@unittest.skipUnless(Image,'Pillow not installed')
class NormalizeSpritesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tool()

    def test_head_height_measures_the_wide_top(self):
        self.assertEqual(self.t.head_height(figure(20)),20)

    def test_head_height_handles_a_conical_hat(self):
        img=Image.new('RGBA',(80,120),(0,0,0,0))
        for y in range(12):  # cone: 2px tip widening to a 48px brim
            half=1+y*2
            for x in range(40-half,40+half):img.putpixel((x,y),(150,110,70,255))
        for y in range(12,120):
            for x in range(34,46):img.putpixel((x,y),(40,50,90,255))
        self.assertEqual(self.t.head_height(img),12)

    def test_quantize_uses_only_palette_colors(self):
        img=figure(20,color=(44,52,88))
        palette=[(40,50,90),(200,30,30)]
        out=self.t.quantize(img,palette)
        colors={px[:3] for px in out.getdata() if px[3]}
        self.assertEqual(colors,{(40,50,90)})
        self.assertEqual(out.getpixel((0,0))[3],0)

    def test_outline_adds_one_pixel_ring(self):
        img=Image.new('RGBA',(9,9),(0,0,0,0));img.putpixel((4,4),(255,255,255,255))
        out=self.t.outline(img,(1,2,3))
        self.assertEqual(out.getpixel((4,4)),(255,255,255,255))
        self.assertEqual(out.getpixel((3,4)),(1,2,3,255))
        self.assertEqual(out.getpixel((2,4))[3],0)

    def test_foot_anchor_bottom_center(self):
        img=figure(20)
        self.assertEqual(self.t.foot_anchor(img),(59.5,159))

    def test_anchor_mirrors(self):
        img=Image.new('RGBA',(50,40),(0,0,0,0))
        for x in range(10,16):img.putpixel((x,39),(9,9,9,255))
        x,y=self.t.foot_anchor(img)
        mx,my=self.t.foot_anchor(img.transpose(Image.FLIP_LEFT_RIGHT))
        self.assertEqual((mx,my),(img.width-1-x,y))

    def lunge(self,front_low):
        """Sash at x 40..59 (rows 60..69); back foot x 0..9, front foot x 100..109; one foot one row lower."""
        img=Image.new('RGBA',(120,160),(0,0,0,0))
        for x in range(40,60):
            for y in range(60,70):img.putpixel((x,y),(132,76,72,255))
        for x in range(0,10):img.putpixel((x,158 if front_low else 159),(30,30,30,255))
        for x in range(100,110):img.putpixel((x,159 if front_low else 158),(30,30,30,255))
        return img

    def test_hip_anchor_follows_the_sash_not_the_lowest_foot(self):
        # The lowest foot changes between frames of one move; the body root must not jump with it.
        self.assertEqual(self.t.hip_anchor(self.lunge(True)),(49.5,159))
        self.assertEqual(self.t.hip_anchor(self.lunge(False)),(49.5,159))

    def test_hip_anchor_ignores_sash_tails_flying_back(self):
        img=self.lunge(True)
        for x in range(0,40):img.putpixel((x,64),(132,76,72,255))  # one-row tail, 40 px long
        self.assertEqual(self.t.hip_anchor(img)[0],49.5)

    def test_hip_anchor_uses_the_hat_when_the_sash_is_hidden(self):
        img=Image.new('RGBA',(120,160),(0,0,0,0))
        for x in range(30,70):
            for y in range(0,12):img.putpixel((x,y),(196,156,108,255))
        for x in range(100,110):img.putpixel((x,159),(30,30,30,255))
        self.assertEqual(self.t.hip_anchor(img),(49.5,159))

    def test_colour_marker_finds_an_enemy_sash(self):
        # Enemies have no red sash: an ochre one is matched with colour_marker.
        img=Image.new('RGBA',(120,160),(0,0,0,0))
        for x in range(60,80):
            for y in range(60,70):img.putpixel((x,y),(184,142,62,255))
        for x in range(0,10):img.putpixel((x,159),(30,30,30,255))
        marker=self.t.colour_marker((180,140,60))
        self.assertEqual(self.t.hip_anchor(img,marker=marker),(69.5,159))
        self.assertFalse(marker(132,76,72))

    def test_hip_anchor_falls_back_to_the_feet_without_a_sash(self):
        img=figure(20)
        self.assertEqual(self.t.hip_anchor(img),self.t.foot_anchor(img))

    def test_check_flags_duplicate_frames(self):
        a=figure(20)
        warnings=self.t.check_frames([a,a.copy()])
        self.assertTrue(any('duplicate' in w for w in warnings))

    def test_check_flags_background_alpha(self):
        img=Image.new('RGBA',(40,40),(250,250,250,200))
        self.assertTrue(any('background' in w for w in self.t.check_cells([img])))

    def test_normalize_sheet_registers_frames(self):
        import tempfile
        sheet=Image.new('RGBA',(240,160),(0,0,0,0))
        sheet.paste(figure(20),(0,0));sheet.paste(figure(30,body=90),(120,0))
        path=Path(tempfile.mkdtemp())/'raw.png';sheet.save(path)
        out,data=self.t.normalize_sheet(path,2,1,.5,[(40,50,90)],[50,60],'walk','v14/walk-v14.png')
        anim=data['walk']
        self.assertEqual(anim['file'],'v14/walk-v14.png')
        self.assertEqual([f['durationMs'] for f in anim['frames']],[50,60])
        heights=[]
        for f in anim['frames']:
            x,y,w,h=f['rect']
            self.assertTrue(0<=x and x+w<=out.width and 0<=y and y+h<=out.height)
            self.assertEqual(f['anchor'][1],h-1-self.t.CELL_PAD+1)  # feet on the cell's lowest figure row (outline below)
            heights.append(h-2*self.t.CELL_PAD)
        self.assertEqual(heights,[40,60])  # 80px and 120px figures at one scale of .5

    def test_normalize_sheet_keeps_colours_without_palette(self):
        import tempfile
        sheet=Image.new('RGBA',(120,160),(0,0,0,0));sheet.paste(figure(20,color=(201,205,214)),(0,0))
        path=Path(tempfile.mkdtemp())/'raw.png';sheet.save(path)
        out,data=self.t.normalize_sheet(path,1,1,1.,None,[50],'idle','v14/idle-v14.png')
        colours={px[:3] for px in out.get_flattened_data() if px[3]}
        self.assertIn((201,205,214),colours)

    def test_merge_keeps_timing_fields_and_flags_geometry(self):
        old={'file':'a.png','referenceBodyHeight':300,'durationMs':1470,'loop':True,'impactFrame':3,
             'impactTimeMs':650,'footContacts':[0,4],
             'frames':[{'rect':[0,0,1,1],'anchor':[0,0],'durationMs':50,'grip':[1,1],'tip':[2,2],'plantX':5}]}
        new={'file':'v14/a-v14.png','size':[9,9],'referenceBodyHeight':278,'loop':False,
             'frames':[{'rect':[1,1,2,2],'anchor':[1,1],'durationMs':50}]}
        merged,missing=self.t.merge_animation(old,new,keep_loop=True)
        for key in ('durationMs','impactFrame','impactTimeMs','footContacts'):self.assertEqual(merged[key],old[key])
        self.assertTrue(merged['loop'])
        self.assertTrue(merged['redrawn'])
        self.assertEqual(merged['file'],'v14/a-v14.png');self.assertEqual(merged['referenceBodyHeight'],278)
        self.assertEqual(merged['frames'][0]['rect'],[1,1,2,2])
        self.assertNotIn('grip',merged['frames'][0])  # old-image coordinates are never copied
        self.assertEqual(missing,['grip','plantX','tip'])

    def test_merge_refuses_changed_frame_timing(self):
        # impactFrame/impactTimeMs stay from the old entry, so new frame durations would move the hit frame.
        old={'file':'a.png','impactFrame':0,'impactTimeMs':0,'frames':[{'rect':[0,0,1,1],'anchor':[0,0],'durationMs':50}]}
        new={'file':'v14/a-v14.png','size':[9,9],'referenceBodyHeight':9,
             'frames':[{'rect':[0,0,1,1],'anchor':[0,0],'durationMs':300}]}
        with self.assertRaises(ValueError):self.t.merge_animation(old,new)

    def test_unregistered_name_writes_no_image(self):
        import json,tempfile
        root=Path(tempfile.mkdtemp());out=root/'player'/'v14';out.mkdir(parents=True)
        (out/'air-cuts.json').write_text(json.dumps({'air-cut-1':{'frames':[]}}),'utf-8')
        raw=root/'raw.png';figure(20).save(raw)
        argv=sys.argv
        sys.argv=['normalize_sprites.py',str(raw),'--grid','1x1','--name','air-cut-1','--scale','1',
                  '--durations','50','--out',str(out),'--json','animations.json']
        try:
            with self.assertRaises(SystemExit):self.t.main()
        finally:sys.argv=argv
        self.assertFalse((out/'air-cut-1-v14.png').exists())

    def test_check_cells_flags_opaque_raw_cell(self):
        white=Image.new('RGBA',(40,40),(255,255,255,255))
        self.assertTrue(any('background' in w for w in self.t.check_cells([white])))
        self.assertEqual(self.t.check_cells([figure(20)]),[])

    def test_clean_frames_have_no_warnings(self):
        a=figure(20);b=figure(20,width=44)
        self.assertEqual(self.t.check_frames([a,b]),[])


if __name__=='__main__':
    unittest.main()
