import ctypes as C
import win32api
from .models import Monitor, Rect
from .native import W

class MonitorManager:
    def __init__(self): self.monitors=[]; self.refresh()
    def refresh(self):
        found=[]
        for handle,_,_ in win32api.EnumDisplayMonitors():
            info=win32api.GetMonitorInfo(handle); dpi=C.c_uint(96); y=C.c_uint(96)
            try:
                fn=C.windll.shcore.GetDpiForMonitor
                fn.argtypes=[W.HANDLE,C.c_int,C.POINTER(C.c_uint),C.POINTER(C.c_uint)]
                if fn(int(handle),0,C.byref(dpi),C.byref(y))!=0: dpi.value=96
            except (OSError,AttributeError): pass
            found.append((info,dpi.value))
        found.sort(key=lambda i:(not bool(i[0]['Flags']&1),i[0]['Device']))
        self.monitors=[Monitor(i['Device'],n,Rect(*i['Monitor']),Rect(*i['Work']),bool(i['Flags']&1),dpi) for n,(i,dpi) in enumerate(found,1)]
        return self.monitors
    def by_id(self,id): return next((m for m in self.monitors if m.id==id),None)
    def for_window(self,hwnd):
        info=win32api.GetMonitorInfo(win32api.MonitorFromWindow(hwnd,2))
        return self.by_id(info['Device'])
