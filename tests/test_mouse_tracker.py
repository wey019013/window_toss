import unittest
from app.core.mouse_tracker import MouseTracker
from app.core.models import WindowRef
from app.core.toss_engine import gesture_direction
SETTINGS={'distance':100,'speed':800,'interval_ms':150,'angle':35}
class MouseTests(unittest.TestCase):
    def make(self,caption=True,mods=True,move=True):
        tracker=MouseTracker(); tracker.begin(WindowRef(1,2,3,'Test'),'source',(0,0),1.,caption,mods)
        if move: tracker.move_event(1)
        return tracker
    def test_fast_drag(self):
        t=self.make(); self.assertEqual(t.finish((150,0),1.1,True,SETTINGS)[2],'right')
    def test_slow_drag(self): self.assertIsNone(self.make().finish((150,0),2.,True,SETTINGS))
    def test_missing_modifier(self): self.assertIsNone(self.make(mods=False).finish((150,0),1.1,True,SETTINGS))
    def test_resize_is_not_caption(self): self.assertIsNone(self.make(caption=False).finish((150,0),1.1,True,SETTINGS))
    def test_requires_move_event(self): self.assertIsNone(self.make(move=False).finish((150,0),1.1,True,SETTINGS))
    def test_modifier_release_is_latched(self):
        t=self.make(); t.sample((70,0),1.04,False)
        self.assertIsNone(t.finish((150,0),1.1,True,SETTINGS))
    def test_once_only(self):
        t=self.make(); self.assertIsNotNone(t.finish((150,0),1.1,True,SETTINGS)); self.assertIsNone(t.finish((300,0),1.2,True,SETTINGS))
    def test_diagonal_rejected(self): self.assertIsNone(self.make().finish((150,150),1.1,True,SETTINGS))
    def test_pause_before_release(self):
        t=self.make(); t.sample((200,0),1.1); self.assertIsNone(t.finish((200,0),1.4,True,SETTINGS))
    def test_latest_velocity(self):
        t=self.make(); t.sample((10,0),1.95); self.assertIsNotNone(t.finish((150,0),2.,True,SETTINGS))
