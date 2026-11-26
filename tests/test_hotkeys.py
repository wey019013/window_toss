import unittest
from app.core.hotkey_manager import parse_hotkey,validate_hotkeys
from app.services.config_service import DEFAULTS
class HotkeyTests(unittest.TestCase):
    def test_defaults(self): self.assertEqual(len(validate_hotkeys(DEFAULTS['hotkeys'])),11)
    def test_alias_duplicate(self):
        with self.assertRaises(ValueError): validate_hotkeys({'a':'Ctrl+Alt+1','b':'alt+ctrl+1'})
    def test_invalid(self):
        for text in ['A','Ctrl+Ctrl+A','Ctrl+','Ctrl+F25','banana+A','Ctrl+中文']:
            with self.subTest(text=text),self.assertRaises(ValueError): parse_hotkey(text)
    def test_functions(self): self.assertEqual(parse_hotkey('Shift+F24'),(4,0x87))
