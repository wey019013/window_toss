import win32gui as g

def window_at(point,manager):
    try:
        hwnd=g.GetAncestor(g.WindowFromPoint(point),2)
        return manager.reference(hwnd)
    except Exception: return None
