"""Real Qt/Win32 integration probe; NOT a substitute for human gesture acceptance."""
import copy,json,subprocess,sys,tempfile,time,logging
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from PyQt5.QtCore import Qt,QPoint
from PyQt5.QtTest import QTest
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.services.config_service import ConfigService,DEFAULTS
from app.ui.main_window import Controller
import win32gui as g
import win32api

QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps,True)
app=QApplication([]);app.setStyle('Fusion');app.setFont(QFont('Microsoft JhengHei UI',10));app.setQuitOnLastWindowClosed(False)
monitor=MonitorManager();windows=WindowManager(monitor);controller=None;child=None
with tempfile.TemporaryDirectory(prefix='WindowToss-probe-') as directory:
 try:
  config=copy.deepcopy(DEFAULTS);config['auto_hide']=False
  controller=Controller(app,ConfigService(directory),config,windows,monitor)
  assert controller.input.mouse_hook and controller.input.keyboard_hook and controller.input.event_hook
  child=subprocess.Popen([sys.executable,str(Path(__file__).with_name('native_target.py'))],stdout=subprocess.PIPE,text=True)
  hwnd=int(child.stdout.readline());ref=windows.reference(hwnd);assert ref
  controller.open_panel(ref);QTest.qWait(250)
  assert controller.panel.target==ref
  assert windows.reference(int(controller.panel.winId()))
  controller.drag_overlay.winId()
  assert not windows.reference(int(controller.drag_overlay.winId()))
  # Click the actual Qt monitor preview, then confirm the child Win32 window moved.
  target=monitor.monitors[-1]
  box=next(box for box,id in controller.panel.preview.boxes if id==target.id)
  QTest.mouseClick(controller.panel.preview,Qt.LeftButton,pos=box.center().toPoint());QTest.qWait(200)
  assert monitor.for_window(hwnd).id==target.id
  # Actual global key combination, directed only at our dedicated child window.
  controller.panel.hide();g.SetForegroundWindow(hwnd);QTest.qWait(100)
  assert g.GetForegroundWindow()==hwnd,'Cannot obtain test-window foreground'
  try:
   win32api.keybd_event(0x11,0,0,0);win32api.keybd_event(0x12,0,0,0)
   win32api.keybd_event(0x31,0,0,0);win32api.keybd_event(0x31,0,2,0)
  finally:
   win32api.keybd_event(0x12,0,2,0);win32api.keybd_event(0x11,0,2,0)
  QTest.qWait(250)
  assert monitor.for_window(hwnd).id==monitor.monitors[0].id
  controller.open_panel(ref);QTest.qWait(100)
  output=Path(__file__).resolve().parents[1]/'work';output.mkdir(exist_ok=True)
  controller.panel.grab().save(str(output/'panel-dark.png'))
  controller.open_settings();QTest.qWait(100)
  settings=controller.settings
  settings.fields['opacity'][0].setValue(80);QTest.qWait(800)
  assert controller.config['opacity']==80
  assert ConfigService(directory).load()['opacity']==80
  settings.grab().save(str(output/'settings-dark.png'))
  config=copy.deepcopy(controller.config);config['theme']='light';controller.apply_settings(config)
  controller.panel.grab().save(str(output/'panel-light.png'))
  controller.tray.actions['paused'].trigger()
  assert controller.config['paused']
  source=monitor.for_window(hwnd).id
  controller.toss(ref,monitor.monitors[0].id)
  assert monitor.for_window(hwnd).id==source
  controller.tray.actions['paused'].trigger()
  assert not controller.config['paused']
  g.PostMessage(hwnd,0x10,0,0);child.wait(timeout=5);QTest.qWait(400)
  assert controller.panel.target is None
  controller.cleanup();assert not controller.input.thread.is_alive()
  assert not controller.input.hotkeys.registered
  print(json.dumps({'qt_panel_click':True,'real_global_hotkey':True,'own_panel_supported_overlay_excluded':True,'settings_roundtrip':True,'pause_blocks_move':True,'target_close_clears_selection':True,'hooks_registered':True,'cleanup':True,'screenshots':str(output)},ensure_ascii=False,indent=2))
 finally:
  if child and child.poll() is None:
   g.PostMessage(hwnd,0x10,0,0);child.wait(timeout=5)
  if controller:controller.cleanup()
  logging.shutdown()
