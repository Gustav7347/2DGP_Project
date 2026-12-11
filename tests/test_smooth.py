"""Shrunk character sheets must draw the same source region as the original sheet."""
import unittest
from bladegame.smooth import SmoothSheet,factor,sheet_scales


class FakeImage:
    def __init__(self,w,h):self.w,self.h,self.texture,self.calls=w,h,None,[]
    def clip_composite_draw(self,*a):self.calls.append(a)


class SmoothSheetTests(unittest.TestCase):
    def test_source_rect_maps_to_same_region(self):
        img=FakeImage(500,200);s=SmoothSheet(img,1000,400)
        self.assertEqual((s.w,s.h),(1000,400))
        # original rect: left 100, top 40, 300x200 -> bottom = 400-40-200 = 160
        s.clip_composite_draw(100,160,300,200,0,'',10,20,150,100)
        left,bottom,w,h,*rest=img.calls[0]
        self.assertEqual((left,w,h),(50,150,100))
        self.assertEqual(img.h-bottom-h,20)          # top 40 at half size
        self.assertEqual(rest,[0,'',10,20,150,100])   # destination untouched

    def test_default_destination_is_original_size(self):
        img=FakeImage(500,200);s=SmoothSheet(img,1000,400)
        s.clip_composite_draw(0,0,100,40,0,'',0,0)   # pico2d default: whole sheet size
        self.assertEqual(img.calls[0][-2:],(1000,400))

    def test_factor_targets_twice_screen_size(self):
        self.assertAlmostEqual(factor(.3),.6);self.assertEqual(factor(.7),1.)
        sc=sheet_scales([('enemies',{'a':{'file':'x.png','referenceBodyHeight':300,'displayBodyHeight':150},
                                     'b':{'file':'x.png','referenceBodyHeight':200,'displayBodyHeight':150}})])
        self.assertAlmostEqual(sc[('enemies','x.png')],.75)


if __name__=='__main__':unittest.main()
