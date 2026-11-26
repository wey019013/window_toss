"""Native desktop regression: Explorer and this process's own Qt windows."""
import copy,json,logging,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from PyQt5.QtCore import Qt,QTimer
from PyQt5.QtWidgets import QApplication
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.services.config_service import ConfigService,DEFAULTS
from app.ui.main_window import Controller
import pythoncom,win32api,win32gui as g,win32com.client
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
def move_pointer(point):
 left,top=win32api.GetSystemMetrics(76),win32api.GetSystemMetrics(77)
 width,height=win32api.GetSystemMetrics(78),win32api.GetSystemMetrics(79)
 win32api.mouse_event(0xC001,round((point[0]-left)*65535/(width-1)),round((point[1]-top)*65535/(height-1)),0,0)

results=[];original=win32api.GetCursorPos();controller=None;explorer=None
with tempfile.TemporaryDirectory(prefix='WindowToss-compat-') as directory:
 try:
  m=MonitorManager();w=WindowManager(m);config=copy.deepcopy(DEFAULTS);config['mouse']['enabled']=False
  controller=Controller(app,ConfigService(directory),config,w,m)
  # A dedicated folder window only; don't alter an existing user's Explorer.
  folder=Path(directory)/'Explorer-drag-test';folder.mkdir()
  shell=win32com.client.Dispatch('Shell.Application');before={int(x.HWND) for x in shell.Windows()}
  shell.Explore(str(folder))
  deadline=time.monotonic()+8
  while time.monotonic()<deadline:
   app.processEvents();pythoncom.PumpWaitingMessages()
   explorer=next((x for x in shell.Windows() if int(x.HWND) not in before and str(x.LocationURL).lower().endswith('/explorer-drag-test')),None)
   if explorer:break
   time.sleep(.05)
  assert explorer,'Could not open dedicated Explorer window'
  targets=[('explorer',int(explorer.HWND)),('explorer_maximized',int(explorer.HWND)),('own_panel',None),('own_settings',None)]
  for name,handle in targets:
   if name=='explorer_maximized':
    controller.panel.hide();g.ShowWindow(handle,3);app.processEvents()
   if name=='own_panel':controller.open_panel();app.processEvents();handle=int(controller.panel.winId())
   if name=='own_settings':controller.open_settings();app.processEvents();handle=int(controller.settings.winId())
   assert w.reference(handle),(name,'window rejected')
   # Keep own on-top panel from covering the Explorer test.
   if name=='explorer':
    controller.panel.hide();g.ShowWindow(handle,9);g.SetWindowPos(handle,0,150,150,1800,1050,0x14);app.processEvents()
   g.SetWindowPos(handle,-1,0,0,0,0,0x13)
   source=m.for_window(handle).id;destination=next(mon for mon in m.monitors if mon.id!=source)
   app.primaryScreen().grabWindow(handle).save(str(Path('work')/(name+'-before.png')))
   state={'point':None,'done':False,'error':None,'overlay':False}
   def check_overlay():
    overlay=controller.drag_overlay
    if overlay.isVisible():
     state['overlay']=True
     box=next((r for r,mon in overlay.cards if mon.id==destination.id),None)
     if box:
      point=overlay.mapToGlobal(box.center());screen=app.screenAt(point);geom=screen.geometry()
      mon=next(mon for mon in m.monitors if mon.id==screen.name());ratio=screen.devicePixelRatio()
      state['point']=(round(mon.rect.left+(point.x()-geom.left())*ratio),round(mon.rect.top+(point.y()-geom.top())*ratio))
    if state['done']:app.quit()
   poll=QTimer();poll.timeout.connect(check_overlay);poll.start(20)
   def drive():
    try:
     time.sleep(.2);r=g.GetWindowRect(handle)
     # Explorer's blank titlebar right of tabs; avoid close/maximize buttons.
     x=r[0]+round((r[2]-r[0])*.62) if name.startswith('explorer') else r[0]+150
     y=r[1]+45 if name.startswith('explorer') else r[1]+25
     under=g.GetAncestor(g.WindowFromPoint((x,y)),2)
     state['under_expected']=under==handle
     state['before_rect']=r
     assert under==handle,('test target obscured',g.GetClassName(under))
     move_pointer((x,y));win32api.mouse_event(2,0,0,0,0);win32api.mouse_event(4,0,0,0,0);time.sleep(.65)
     state['foreground_expected']=g.GetForegroundWindow()==handle
     win32api.mouse_event(2,0,0,0,0);time.sleep(.1)
     for offset in (10,25,45,65):move_pointer((x+offset,y));time.sleep(.08)
     deadline=time.monotonic()+3
     while time.monotonic()<deadline and state['point'] is None:time.sleep(.02)
     state['after_rect']=g.GetWindowRect(handle)
     state['candidate']=bool(controller.input.drag_ref)
     state['caption']=controller.input.drag_caption
     state['native_move_seen']=controller.input.drag_move_seen
     assert state['point'] is not None,(name,'overlay did not appear')
     move_pointer(state['point']);time.sleep(.15);win32api.mouse_event(4,0,0,0,0);time.sleep(.5)
     assert m.for_window(handle).id==destination.id,(name,'did not reach target')
    except Exception as exc:state['error']=repr(exc)
    finally:win32api.mouse_event(4,0,0,0,0);state['done']=True
   thread=threading.Thread(target=drive);thread.start();watchdog=QTimer();watchdog.setSingleShot(True);watchdog.timeout.connect(app.quit);watchdog.start(7000);app.exec();thread.join(2);poll.stop();watchdog.stop()
   if name=='explorer_maximized':
    from app.core.native import u
    state['maximized_after']=bool(u.IsZoomed(handle))
    if not state['maximized_after']:state['error']='maximized state not preserved'
   results.append({'window':name,'left_button_only':True,'state':dict(state),'tossed':not bool(state['error'])})
  print(json.dumps(results,indent=2))
  assert all(result['tossed'] for result in results),results
 finally:
  win32api.mouse_event(4,0,0,0,0);win32api.SetCursorPos(original)
  if explorer:
   try:explorer.Quit()
   except Exception:pass
  if controller:controller.cleanup()
  logging.shutdown()
