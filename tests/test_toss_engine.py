import unittest
from app.core.models import Rect
from app.core.toss_engine import destination

class EngineTests(unittest.TestCase):
    def test_unsupported_mode(self):
        with self.assertRaises(ValueError):
            destination(Rect(0,0,10,10),Rect(0,0,100,100),Rect(100,0,200,100),'invalid')
