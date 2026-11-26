from dataclasses import dataclass

@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int
    bottom: int
    @property
    def width(self): return self.right-self.left
    @property
    def height(self): return self.bottom-self.top
    @property
    def center(self): return ((self.left+self.right)/2,(self.top+self.bottom)/2)
    def tuple(self): return (self.left,self.top,self.right,self.bottom)

@dataclass(frozen=True)
class Monitor:
    id: str
    number: int
    rect: Rect
    work: Rect
    primary: bool = False
    dpi: int = 96

@dataclass(frozen=True)
class WindowRef:
    hwnd: int
    pid: int
    tid: int
    cls: str

@dataclass
class TossResult:
    success: bool
    error_code: str | None
    source_monitor_id: str | None
    target_monitor_id: str
    final_rect: tuple | None = None
