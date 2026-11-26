"""Verify actual hook registration, worker message delivery, and orderly cleanup."""
import copy,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.core.input_service import InputService
from app.core.native import u
from app.services.config_service import DEFAULTS
m=MonitorManager(); service=InputService(WindowManager(m),m,copy.deepcopy(DEFAULTS))
try:
 service.start()
 assert service.mouse_hook and service.keyboard_hook and service.event_hook and service.destroy_hook
 assert service.thread.is_alive()
 registered=dict(service.hotkeys.registered)
 assert registered,'No hotkeys registered'
 id=next(iter(registered));u.PostThreadMessageW(service.tid,0x312,id,0)
 deadline=time.monotonic()+2;events=[]
 while time.monotonic()<deadline:
  try:
   event=service.events.get(timeout=.1);events.append(event[0])
   if event[0]=='hotkey':break
  except Exception:pass
 assert 'hotkey' in events,events
 print(json.dumps({'hooks_registered':True,'hotkeys_registered':len(registered),'native_message_delivered':True,'cleanup_pending':True},indent=2))
finally:
 service.stop()
 assert not service.thread.is_alive()
 assert not service.hotkeys.registered
 print('cleanup: passed')
