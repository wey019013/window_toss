"""Own test window only: no user application is modified."""
import json,sys,time
import win32gui as g
import win32api
import win32con
wc=g.WNDCLASS();wc.hInstance=win32api.GetModuleHandle(None);wc.lpszClassName='WindowTossNativeTest'
def window_proc(h,m,w,l):
 if m==win32con.WM_DESTROY: g.PostQuitMessage(0); return 0
 return g.DefWindowProc(h,m,w,l)
wc.lpfnWndProc=window_proc
atom=g.RegisterClass(wc)
hwnd=g.CreateWindow(atom,'Window Toss 原生測試視窗',win32con.WS_OVERLAPPEDWINDOW,200,200,640,420,0,0,wc.hInstance,None)
g.ShowWindow(hwnd,win32con.SW_SHOWNOACTIVATE)
print(hwnd,flush=True)
while True:
 if g.PumpWaitingMessages(): break
 time.sleep(.01)
