"""End-to-end native caption drag with left mouse only; moves only a dedicated test window."""
import copy,json,logging,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.core.native import u
from app.services.config_service import ConfigService,DEFAULTS
from app.ui.main_window import Controller
import win32api,win32gui as g,ctypes as C
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
controller=None;child=None;hwnd=None;original=win32api.GetCursorPos();events=[]
with tempfile.TemporaryDirectory(prefix='WindowToss-drag-') as directory:
 try:
  m=MonitorManager();w=WindowManager(m);config=copy.deepcopy(DEFAULTS);config['mouse']['enabled']=False
  controller=Controller(app,ConfigService(directory),config,w,m)
  emit=controller.input.emit
  def capture(*event):
   events.append(event[0]);emit(*event)
  controller.input.emit=capture
  child=subprocess.Popen([sys.executable,str(Path(__file__).with_name('native_target.py'))],stdout=subprocess.PIPE,text=True)
  hwnd=int(child.stdout.readline());QTest.qWait(150);QTest.qWait(150)
  r=g.GetWindowRect(hwnd);start=(r[0]+150,r[1]+25)
  result=C.c_size_t();packed=((start[1]&0xffff)<<16)|(start[0]&0xffff)
  assert u.SendMessageTimeoutW(hwnd,0x84,0,packed,2,100,C.byref(result)) and result.value==2,('not caption',start,result.value)
  win32api.SetCursorPos(start);win32api.mouse_event(2,0,0,0,0);QTest.qWait(60)
  for offset in (10,25,45,65):
   win32api.SetCursorPos((start[0]+offset,start[1]));QTest.qWait(80)
  assert controller.drag_overlay.isVisible(),('overlay missing',events)
  source=m.for_window(hwnd).id
  target=next((mon for mon in m.monitors if mon.id!=controller.drag_overlay.source),None)
  assert target,'Need two monitors'
  box=next(box for box,mon in controller.drag_overlay.cards if mon.id==target.id)
  logical=controller.drag_overlay.mapToGlobal(box.center())
  screen=app.screenAt(logical);geometry=screen.geometry();physical_monitor=next(mon for mon in m.monitors if mon.id==screen.name())
  point=(round(physical_monitor.rect.left+(logical.x()-geometry.left())*screen.devicePixelRatio()),round(physical_monitor.rect.top+(logical.y()-geometry.top())*screen.devicePixelRatio()))
  win32api.SetCursorPos(point);QTest.qWait(150)
  assert controller.drag_overlay.hover==target.id,('not highlighted',events)
  win32api.mouse_event(4,0,0,0,0);QTest.qWait(400)
  assert not controller.drag_overlay.isVisible()
  assert m.for_window(hwnd).id==target.id,('not tossed',events)
  print(json.dumps({'left_button_only':True,'modifiers_not_used':True,'gesture_disabled':True,'caption_drag_shows_overlay':True,'card_highlights':True,'release_tosses':True,'events':events},indent=2))
 finally:
  win32api.mouse_event(4,0,0,0,0);win32api.SetCursorPos(original)
  if child and child.poll() is None:g.PostMessage(hwnd,0x10,0,0);child.wait(timeout=5)
  if controller:controller.cleanup()
  logging.shutdown()
