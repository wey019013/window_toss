import unittest
from app.services.single_instance import SingleInstance
from app.core.hotkey_manager import HotkeyManager
class NativeIntegrationTests(unittest.TestCase):
    def test_single_instance_release(self):
        import os
        name='Local\\WindowToss.test.'+str(os.getpid())
        first=SingleInstance(name); second=SingleInstance(name)
        try: self.assertFalse(first.already_running); self.assertTrue(second.already_running)
        finally: second.close(); first.close()
        third=SingleInstance(name)
        try: self.assertFalse(third.already_running)
        finally: third.close()
    def test_register_conflict_cleanup(self):
        first=HotkeyManager(); second=HotkeyManager()
        try:
            failures=first.register({'test':'Ctrl+Alt+Shift+F23'})
            if failures: self.skipTest('測試快捷鍵已被外部軟體占用')
            self.assertEqual(len(second.register({'test':'Ctrl+Alt+Shift+F23'})),1)
            first.clear(); self.assertEqual(second.register({'test':'Ctrl+Alt+Shift+F23'}),[])
        finally: first.clear(); second.clear()
