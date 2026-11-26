import copy
import ctypes as C
import unittest
from unittest.mock import patch
from app.core.input_service import InputService
from app.core.native import W
from app.services.config_service import DEFAULTS

class InputTests(unittest.TestCase):
    def test_modifier_release_without_mouse_move(self):
        service=InputService(None,None,copy.deepcopy(DEFAULTS)); service.tracking=True
        key=W.DWORD(0xA4)
        with patch('app.core.input_service.u.CallNextHookEx',return_value=0):
            service.on_keyboard(0,0x105,C.addressof(key))
        self.assertTrue(service.modifiers_lost)
    def test_other_key_not_recorded_or_cancelled(self):
        service=InputService(None,None,copy.deepcopy(DEFAULTS)); service.tracking=True
        key=W.DWORD(0x41)
        with patch('app.core.input_service.u.CallNextHookEx',return_value=0):
            service.on_keyboard(0,0x101,C.addressof(key))
        self.assertFalse(service.modifiers_lost)
        self.assertEqual(len(service.samples),0)
    def test_queue_bounded(self):
        service=InputService(None,None,copy.deepcopy(DEFAULTS))
        with patch('app.core.input_service.u.PostThreadMessageW',return_value=1):
            for _ in range(1100): service.post(('move_start',1))
        self.assertEqual(len(service.packets),1024)
        self.assertTrue(service.modifiers_lost)

    def test_event_wakes_ui_without_polling(self):
        calls=[]
        service=InputService(None,None,copy.deepcopy(DEFAULTS),wake=lambda:calls.append(True))
        service.emit('test',123)
        self.assertEqual(service.events.get_nowait(),('test',123))
        self.assertEqual(calls,[True])
