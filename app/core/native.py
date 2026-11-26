"""Pointer-width-safe ctypes declarations. Hooks use a dedicated message thread."""
import ctypes as C
from ctypes import wintypes as W
import os
if os.name!='nt': raise RuntimeError('Window Toss requires Windows')
u=C.WinDLL('user32',use_last_error=True)
k=C.WinDLL('kernel32',use_last_error=True)
LRESULT=C.c_ssize_t
HOOKPROC=C.WINFUNCTYPE(LRESULT,C.c_int,W.WPARAM,W.LPARAM)
WINEVENTPROC=C.WINFUNCTYPE(None,W.HANDLE,W.DWORD,W.HWND,W.LONG,W.LONG,W.DWORD,W.DWORD)
class MSLLHOOKSTRUCT(C.Structure):
    _fields_=[('pt',W.POINT),('mouseData',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('dwExtraInfo',C.c_size_t)]

def signature(dll,name,restype,args):
    fn=getattr(dll,name); fn.restype=restype; fn.argtypes=args; return fn
signature(u,'SetWindowsHookExW',W.HANDLE,[C.c_int,HOOKPROC,W.HINSTANCE,W.DWORD])
signature(u,'CallNextHookEx',LRESULT,[W.HANDLE,C.c_int,W.WPARAM,W.LPARAM])
signature(u,'UnhookWindowsHookEx',W.BOOL,[W.HANDLE])
signature(u,'SetWinEventHook',W.HANDLE,[W.DWORD,W.DWORD,W.HMODULE,WINEVENTPROC,W.DWORD,W.DWORD,W.DWORD])
signature(u,'UnhookWinEvent',W.BOOL,[W.HANDLE])
signature(u,'GetAncestor',W.HWND,[W.HWND,W.UINT])
signature(u,'SendMessageTimeoutW',LRESULT,[W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.POINTER(C.c_size_t)])
signature(u,'RegisterHotKey',W.BOOL,[W.HWND,C.c_int,W.UINT,W.UINT])
signature(u,'UnregisterHotKey',W.BOOL,[W.HWND,C.c_int])
signature(u,'PostThreadMessageW',W.BOOL,[W.DWORD,W.UINT,W.WPARAM,W.LPARAM])
signature(u,'GetMessageW',W.BOOL,[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT])
signature(u,'PeekMessageW',W.BOOL,[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT,W.UINT])
signature(u,'GetAsyncKeyState',W.SHORT,[C.c_int])
signature(u,'IsZoomed',W.BOOL,[W.HWND])
signature(k,'GetModuleHandleW',W.HMODULE,[W.LPCWSTR])
signature(k,'GetCurrentThreadId',W.DWORD,[])
signature(k,'CreateMutexW',W.HANDLE,[C.c_void_p,W.BOOL,W.LPCWSTR])
signature(k,'CloseHandle',W.BOOL,[W.HANDLE])
