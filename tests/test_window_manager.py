"""Deterministic failure/rollback unit tests with explicit mock Win32 adapter.
These do NOT count as hardware acceptance results.
"""
import unittest
from unittest.mock import patch
from app.core.models import Monitor,Rect,WindowRef
from app.core.window_manager import WindowManager
class Monitors:
    def __init__(self): self.monitors=[Monitor('a',1,Rect(0,0,1920,1080),Rect(0,0,1920,1040)),Monitor('b',2,Rect(-1280,0,0,1024),Rect(-1280,0,0,984))]
    def refresh(self): pass
    def by_id(self,id): return next((m for m in self.monitors if m.id==id),None)
    def for_window(self,hwnd): return self.monitors[0]
class WindowTests(unittest.TestCase):
    def test_invalid_ref(self):
        manager=WindowManager(Monitors())
        with patch.object(manager,'reference',return_value=None): self.assertEqual(manager.toss_window(42,'b').error_code,'invalid_window')
    def test_minimized(self):
        manager=WindowManager(Monitors())
        with patch.object(manager,'reference',return_value=WindowRef(42,2,3,'X')),patch('app.core.window_manager.g.IsIconic',return_value=True):
            self.assertEqual(manager.toss_window(42,'b').error_code,'minimized')
    def test_disconnected_target(self):
        manager=WindowManager(Monitors())
        with patch.object(manager,'reference',return_value=WindowRef(42,2,3,'X')),patch('app.core.window_manager.g.IsIconic',return_value=False):
            self.assertEqual(manager.toss_window(42,'missing').error_code,'monitor_missing')
    def test_recycled_handle_rejected(self):
        manager=WindowManager(Monitors())
        with patch.object(manager,'reference',return_value=WindowRef(42,8,9,'Other')):
            self.assertEqual(manager.toss_window(42,'b',expected=WindowRef(42,2,3,'X')).error_code,'invalid_window')
