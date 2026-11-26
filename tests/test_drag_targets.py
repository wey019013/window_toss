import copy,unittest
from app.core.input_service import InputService
from app.core.models import WindowRef
from app.services.config_service import DEFAULTS

class DragTargetTests(unittest.TestCase):
    def service(self):
        service=InputService(None,None,copy.deepcopy(DEFAULTS))
        service.drag_caption=True
        service.drag_ref=WindowRef(123,10,11,'Test');service.drag_source='source';service.drag_point=(100,100)
        return service
    def test_drag_without_modifiers_shows_targets(self):
        service=self.service();service.packets.append(('move_start',123));service.drain()
        self.assertEqual(service.events.get_nowait()[0],'drag_start')
    def test_release_only_once(self):
        service=self.service();service.packets.extend([('move_start',123),('up',(200,150),1.0,False,()),('up',(200,150),1.1,False,())]);service.drain()
        self.assertEqual([service.events.get_nowait()[0] for _ in range(service.events.qsize())],['drag_start','drag_end'])
    def test_resize_does_not_show_targets(self):
        service=self.service();service.drag_ref=None;service.packets.append(('move_start',123));service.drain();self.assertTrue(service.events.empty())
    def test_paused_does_not_show_targets(self):
        service=self.service();service.config['paused']=True;service.packets.append(('move_start',123));service.drain();self.assertTrue(service.events.empty())
    def test_disabled_does_not_show_targets(self):
        service=self.service();service.config['drag_targets']=False;service.packets.append(('move_start',123));service.drain();self.assertTrue(service.events.empty())
    def test_cancel_hides_and_clears(self):
        service=self.service();service.drag_active=True;service.packets.append(('cancel',));service.drain()
        self.assertIsNone(service.drag_ref);self.assertFalse(service.drag_active);self.assertEqual(service.events.get_nowait(),('drag_cancel',))

    def test_native_move_cancel_while_button_still_held(self):
        from unittest.mock import patch
        service=self.service();service.drag_active=True
        with patch('app.core.input_service.u.GetAsyncKeyState',return_value=0x8000):
            service.packets.append(('move_end',123));service.drain()
        self.assertFalse(service.drag_active);self.assertEqual(service.events.get_nowait(),('drag_cancel',))

    def test_standard_injected_left_button_is_accepted(self):
        import ctypes as C
        from unittest.mock import patch
        from app.core.native import MSLLHOOKSTRUCT
        service=self.service();packets=[]
        event=MSLLHOOKSTRUCT();event.flags=1;event.pt.x=100;event.pt.y=100
        with patch.object(service,'post',side_effect=packets.append),patch('app.core.input_service.u.CallNextHookEx',return_value=0):
            service.on_mouse(0,0x201,C.addressof(event))
        self.assertTrue(service.tracking);self.assertEqual(packets[0][0],'down')
    def test_lower_integrity_injection_is_ignored(self):
        import ctypes as C
        from unittest.mock import patch
        from app.core.native import MSLLHOOKSTRUCT
        service=self.service();event=MSLLHOOKSTRUCT();event.flags=3
        with patch('app.core.input_service.u.CallNextHookEx',return_value=0):
            service.on_mouse(0,0x201,C.addressof(event))
        self.assertFalse(service.tracking)

    def test_drag_start_carries_original_maximized_state(self):
        service=self.service();service.drag_was_maximized=True
        service.packets.append(('move_start',123));service.drain()
        event=service.events.get_nowait()
        self.assertEqual(event[0],'drag_start');self.assertTrue(event[4])
