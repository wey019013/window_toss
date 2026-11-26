import os,unittest
from unittest.mock import patch
from app.core.input_service import InputService
from app.core.window_manager import WindowManager

class ExplorerAndOwnWindowTests(unittest.TestCase):
    def test_explorer_title_client_area_with_200_percent_dpi(self):
        self.assertTrue(InputService.explorer_title_area('CabinetWClass',(1266,195),(150,150,1950,1200),192))
    def test_explorer_resize_border_not_title(self):
        self.assertFalse(InputService.explorer_title_area('CabinetWClass',(600,155),(150,150,1950,1200),192))
    def test_explorer_caption_buttons_not_title(self):
        self.assertFalse(InputService.explorer_title_area('CabinetWClass',(1900,195),(150,150,1950,1200),192))
    def test_explorer_file_pane_not_title(self):
        self.assertFalse(InputService.explorer_title_area('CabinetWClass',(800,500),(150,150,1950,1200),192))
    def test_other_apps_do_not_get_explorer_exception(self):
        self.assertFalse(InputService.explorer_title_area('Other',(800,195),(150,150,1950,1200),192))
    def test_geometry_fallback_rejects_resize(self):
        self.assertFalse(InputService.confirmed_translation((0,0,100,100),(10,0,100,100)))
        self.assertTrue(InputService.confirmed_translation((0,0,100,100),(10,0,110,100)))
    def test_only_registered_own_windows_are_allowed(self):
        manager=WindowManager(None);manager.set_own_windows([42])
        with patch('app.core.window_manager.g') as native,patch('app.core.window_manager.win32process.GetWindowThreadProcessId',return_value=(7,os.getpid())):
            native.IsWindow.return_value=True;native.IsWindowVisible.return_value=True
            native.GetAncestor.side_effect=lambda hwnd,flag:hwnd
            native.GetClassName.return_value='Qt5152QWindowIcon';native.GetWindowLong.return_value=0
            self.assertIsNotNone(manager.reference(42));self.assertIsNone(manager.reference(43))
            native.GetForegroundWindow.return_value=42
            self.assertIsNone(manager.active());self.assertIsNotNone(manager.active(include_own=True))
            native.GetClassName.return_value='Shell_TrayWnd'
            self.assertIsNone(manager.reference(42))
