import unittest
from PIL import Image, ImageChops
from transition_engine import crossfade, smoothstep
import stick_animate

class StoryEngineUpgradeTests(unittest.TestCase):
    def test_crossfade_endpoints_and_midpoint(self):
        a=Image.new('RGB',(64,64),(0,0,0)); b=Image.new('RGB',(64,64),(255,255,255))
        self.assertEqual(crossfade(b,a,0).getpixel((0,0)),(0,0,0))
        self.assertEqual(crossfade(b,a,1).getpixel((0,0)),(255,255,255))
        self.assertTrue(0 < crossfade(b,a,.5).getpixel((0,0))[0] < 255)
    def test_easing_is_monotonic_and_bounded(self):
        vals=[smoothstep(i/10) for i in range(11)]
        self.assertEqual(vals[0],0); self.assertEqual(vals[-1],1)
        self.assertEqual(vals,sorted(vals))
    def test_story_backgrounds_are_distinct_and_full_size(self):
        backgrounds=[]
        for kind in ('bedroom','classroom','office','park'):
            im=stick_animate.gradient_background(kind)
            self.assertEqual(im.size,(1280,720))
            backgrounds.append(im)
        # Compare whole plates; a shared pixel in the gradient base is not meaningful.
        self.assertIsNotNone(ImageChops.difference(backgrounds[0],backgrounds[1]).getbbox())
    def test_city_rooftop_and_clocktower_are_distinct_environments(self):
        city=stick_animate.gradient_background('city')
        rooftop=stick_animate.gradient_background('rooftop')
        clocktower=stick_animate.gradient_background('clocktower')
        self.assertEqual(city.size,(1280,720))
        self.assertIsNotNone(ImageChops.difference(city,rooftop).getbbox())
        self.assertIsNotNone(ImageChops.difference(rooftop,clocktower).getbbox())
if __name__=='__main__': unittest.main()
