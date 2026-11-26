import os
import logging
import ctypes as C
import win32gui as g
import win32process
from .models import Rect, WindowRef, TossResult
from .toss_engine import destination
from .native import u

class WindowManager:
    def __init__(self,monitors): self.monitors=monitors; self.own_windows=set(); self.log=logging.getLogger(__name__)
    def set_own_windows(self,handles):
        """Only explicitly registered app surfaces may be moved; overlays stay excluded."""
        self.own_windows=set(handles)
    def reference(self,hwnd):
        try:
            if not hwnd or not g.IsWindow(hwnd) or not g.IsWindowVisible(hwnd): return None
            if g.GetAncestor(hwnd,2)!=hwnd: return None
            tid,pid=win32process.GetWindowThreadProcessId(hwnd)
            cls=g.GetClassName(hwnd)
            if (pid==os.getpid() and hwnd not in self.own_windows) or cls in ('Progman','WorkerW','Shell_TrayWnd','Shell_SecondaryTrayWnd'): return None
            if g.GetWindowLong(hwnd,-16)&0x40000000: return None
            return WindowRef(hwnd,pid,tid,cls)
        except Exception: return None
    def valid(self,ref): return bool(ref and self.reference(ref.hwnd)==ref)
    def active(self,include_own=False):
        ref=self.reference(g.GetForegroundWindow())
        return ref if ref and (include_own or ref.pid!=os.getpid()) else None
    def toss_window(self,hwnd,target_monitor_id,placement_mode='preserve',expected=None,source_id=None):
        source=None; old=None; placement=None
        try:
            ref=self.reference(hwnd)
            if not ref or (expected and ref!=expected): return TossResult(False,'invalid_window',None,target_monitor_id)
            if g.IsIconic(hwnd): return TossResult(False,'minimized',None,target_monitor_id)
            self.monitors.refresh(); target=self.monitors.by_id(target_monitor_id)
            if not target: return TossResult(False,'monitor_missing',None,target_monitor_id)
            source=self.monitors.by_id(source_id) if source_id else self.monitors.for_window(hwnd)
            if not source: return TossResult(False,'source_missing',None,target_monitor_id)
            response=C.c_size_t()
            if not u.SendMessageTimeoutW(hwnd,0,0,0,2,80,C.byref(response)):
                code='access_denied' if C.get_last_error()==5 else 'unresponsive'
                self.log.warning('Window preflight failed (%s)',code)
                return TossResult(False,code,source.id,target_monitor_id)
            old=Rect(*g.GetWindowRect(hwnd)); placement=g.GetWindowPlacement(hwnd)
            maximized=bool(u.IsZoomed(hwnd))
            if maximized:
                g.ShowWindow(hwnd,9)
                old_normal=Rect(*g.GetWindowRect(hwnd))
            else: old_normal=old
            rect=destination(old_normal,source.work,target.work,placement_mode)
            if not self.valid(ref): raise RuntimeError('window_changed')
            g.SetWindowPos(hwnd,0,rect.left,rect.top,rect.width,rect.height,0x0014)
            if placement_mode=='maximize' or (maximized and placement_mode=='preserve'): g.ShowWindow(hwnd,3)
            # DPI-aware targets can resize themselves in WM_DPICHANGED. Correct once.
            actual=Rect(*g.GetWindowRect(hwnd))
            if not u.IsZoomed(hwnd):
                corrected=destination(actual,target.work,target.work,'preserve')
                if actual!=corrected:
                    g.SetWindowPos(hwnd,0,corrected.left,corrected.top,corrected.width,corrected.height,0x0014)
                    actual=Rect(*g.GetWindowRect(hwnd))
            located=self.monitors.for_window(hwnd)
            if not located or located.id!=target.id: raise RuntimeError('move_not_confirmed')
            if not u.IsZoomed(hwnd) and (actual.left<target.work.left-2 or actual.top<target.work.top-2 or actual.right>target.work.right+2 or actual.bottom>target.work.bottom+2):
                raise RuntimeError('bounds_not_confirmed')
            return TossResult(True,None,source.id,target.id,actual.tuple())
        except Exception as exc:
            code='access_denied' if getattr(exc,'winerror',None)==5 else 'move_failed'
            self.log.exception('Toss failed (%s)',code)
            try:
                if old and placement and self.valid(ref):
                    g.SetWindowPlacement(hwnd,placement)
                    if not maximized: g.SetWindowPos(hwnd,0,old.left,old.top,old.width,old.height,0x0014)
            except Exception: self.log.exception('Rollback failed')
            return TossResult(False,code,source.id if source else None,target_monitor_id)
