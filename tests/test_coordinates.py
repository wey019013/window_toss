import unittest
from app.core.models import Rect,Monitor
from app.core.toss_engine import destination,directional_monitor

class CoordinateTests(unittest.TestCase):
    def test_relative_position_and_size(self):
        self.assertEqual(destination(Rect(100,100,500,400),Rect(0,0,1000,800),Rect(1000,0,3000,1600)),Rect(1400,350,1800,650))
    def test_negative_and_clamp(self):
        target=Rect(-1280,-1024,0,0)
        self.assertEqual(destination(Rect(0,0,1920,1080),Rect(0,0,1920,1080),target),target)
    def test_center_work_area(self):
        self.assertEqual(destination(Rect(0,0,400,300),Rect(0,0,1920,1080),Rect(1920,0,3840,1040),'center'),Rect(2680,370,3080,670))
    def test_property_bounds_across_resolutions(self):
        for x,y in [(0,0),(-2560,0),(0,-1440),(1920,1080)]:
            for w,h in [(1920,1040),(2560,1400),(800,560)]:
                target=Rect(x,y,x+w,y+h)
                for rect in [Rect(-500,-300,100,200),Rect(0,0,4000,3000),Rect(1500,700,1900,1000)]:
                    out=destination(rect,Rect(0,0,1920,1040),target)
                    self.assertTrue(target.left<=out.left<out.right<=target.right)
                    self.assertTrue(target.top<=out.top<out.bottom<=target.bottom)
                    self.assertLessEqual(out.width,rect.width)
    def test_invalid_geometry(self):
        with self.assertRaises(ValueError): destination(Rect(0,0,0,0),Rect(0,0,100,100),Rect(0,0,100,100))
    def test_all_directions(self):
        monitors=[Monitor(str(n),n,Rect(x,y,x+100,y+100),Rect(x,y,x+100,y+100)) for n,(x,y) in enumerate([(0,0),(-100,0),(100,0),(0,-100),(0,100)])]
        for direction,id in [('left','1'),('right','2'),('up','3'),('down','4')]: self.assertEqual(directional_monitor(monitors,'0',direction).id,id)
        self.assertIsNone(directional_monitor(monitors,'1','left'))
    def test_angle_before_distance(self):
        monitors=[Monitor(str(n),n,Rect(x,y,x+100,y+100),Rect(x,y,x+100,y+100)) for n,(x,y) in enumerate([(0,0),(100,80),(300,0)])]
        self.assertEqual(directional_monitor(monitors,'0','right').id,'2')
