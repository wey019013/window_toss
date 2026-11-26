import sys,subprocess,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.core.native import u
import win32gui as g
p=subprocess.Popen([sys.executable,str(Path(__file__).with_name('native_target.py'))],stdout=subprocess.PIPE,text=True)
try:
 hwnd=int(p.stdout.readline()); m=MonitorManager(); w=WindowManager(m); ref=w.reference(hwnd)
 assert ref, 'test window not recognized'
 results=[]
 for monitor in m.monitors:
  for mode in ('preserve','center','maximize','preserve','center'):
   result=w.toss_window(hwnd,monitor.id,mode,expected=ref)
   results.append({'target':monitor.id,'mode':mode,'result':result.__dict__,'maximized':bool(u.IsZoomed(hwnd))})
   assert result.success,results[-1]
   if mode=='maximize':assert u.IsZoomed(hwnd)
   time.sleep(.1)
 if len(m.monitors)>1:
  g.ShowWindow(hwnd,3)
  for monitor in reversed(m.monitors):
   result=w.toss_window(hwnd,monitor.id,'preserve',expected=ref)
   assert result.success and u.IsZoomed(hwnd),result
   results.append({'cross_monitor_maximized':True,'target':monitor.id,'result':result.__dict__})
 g.ShowWindow(hwnd,9)
 g.SetWindowPos(hwnd,0,100,100,5000,4000,0x0014)
 clipped=w.toss_window(hwnd,m.monitors[0].id,expected=ref)
 assert clipped.success,clipped
 results.append({'oversized_clamped':True,'result':clipped.__dict__})
 g.ShowWindow(hwnd,6)
 assert w.toss_window(hwnd,m.monitors[0].id).error_code=='minimized'
 print(json.dumps({'results':results,'minimized_rejected':True},ensure_ascii=False,indent=2))
finally:
 g.PostMessage(hwnd,0x10,0,0); p.wait(timeout=5)
 assert not w.valid(ref)
