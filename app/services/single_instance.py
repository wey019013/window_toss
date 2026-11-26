import ctypes as C
from app.core.native import k

class SingleInstance:
    def __init__(self,name=r'Local\WindowToss.V1'):
        C.set_last_error(0)
        self.handle=k.CreateMutexW(None,False,name)
        if not self.handle: raise C.WinError(C.get_last_error())
        self.already_running=C.get_last_error()==183
    def close(self):
        if self.handle: k.CloseHandle(self.handle); self.handle=None
