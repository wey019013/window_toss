"""Bounded gesture state; only caption drag + MOVESIZESTART may arm a toss."""
from collections import deque
from .toss_engine import gesture_direction

class MouseTracker:
    def __init__(self): self.cancel()
    def cancel(self):
        self.ref=None; self.source=None; self.start=None; self.samples=deque(maxlen=512)
        self.move_seen=False; self.cancelled=False
    def begin(self,ref,source,point,timestamp,caption,modifiers):
        self.cancel()
        if not (ref and source and caption and modifiers): return
        self.ref=ref; self.source=source; self.start=point
        self.samples.append((timestamp,*point))
    def move_event(self,hwnd):
        if self.ref and self.ref.hwnd==hwnd: self.move_seen=True
    def sample(self,point,timestamp,modifiers=True):
        if not modifiers: self.cancelled=True
        if self.ref: self.samples.append((timestamp,*point))
    def finish(self,point,timestamp,modifiers,settings):
        self.sample(point,timestamp,modifiers)
        result=None
        if self.ref and self.move_seen and not self.cancelled:
            direction=gesture_direction(list(self.samples),self.start,settings['distance'],settings['speed'],settings['interval_ms'],settings['angle'])
            if direction: result=(self.ref,self.source,direction)
        self.cancel(); return result
