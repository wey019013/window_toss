import unittest
from app.core.monitor_manager import MonitorManager
class MonitorTests(unittest.TestCase):
    def test_real_enumeration(self):
        manager=MonitorManager(); self.assertGreaterEqual(len(manager.monitors),1)
        self.assertEqual(len({m.id for m in manager.monitors}),len(manager.monitors))
        for m in manager.monitors:
            self.assertGreater(m.rect.width,0); self.assertGreater(m.work.height,0); self.assertGreaterEqual(m.dpi,96)
