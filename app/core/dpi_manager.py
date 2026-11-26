import ctypes as C
import logging
from .native import u

def enable_dpi_awareness():
    u.SetProcessDpiAwarenessContext.argtypes=[C.c_void_p]
    u.SetProcessDpiAwarenessContext.restype=C.c_int
    if not u.SetProcessDpiAwarenessContext(C.c_void_p(-4)):
        # ACCESS_DENIED can mean an existing manifest/host already set awareness.
        logging.getLogger(__name__).warning('DPI awareness request failed: %s',C.get_last_error())
