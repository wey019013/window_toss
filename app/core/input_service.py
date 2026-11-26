import ctypes as C
import threading
import queue
import time
import logging
from collections import deque
import win32gui as g
from .native import u,k,W,HOOKPROC,WINEVENTPROC,MSLLHOOKSTRUCT
from .hotkey_manager import HotkeyManager
from .mouse_tracker import MouseTracker
from .window_selector import window_at

class InputService:
    """All hooks/hotkeys owned and unregistered by one Windows message thread.
    Hook callbacks collect bounded data only. Hit testing and movement happen outside callbacks.
    Outgoing events wake a queued Qt signal on the UI thread; no idle polling.
    """
    def __init__(self,windows,monitors,config,wake=None):
        self.windows=windows; self.monitors=monitors; self.config=config; self.wake=wake
        self.events=queue.Queue(maxsize=128); self.packets=deque(maxlen=1024)
        self.samples=deque(maxlen=512); self.tracker=MouseTracker()
        self.thread=None; self.tid=0; self.ready=threading.Event(); self.stopped=threading.Event()
        self.drag_ref=None; self.drag_source=None; self.drag_point=None; self.drag_active=False
        self.drag_was_maximized=False; self.drag_caption=False; self.drag_move_seen=False; self.drag_rect=None; self.last_drag_probe=0
        self.selecting=False; self.tracking=False; self.modifiers_lost=False
        self.hotkeys=HotkeyManager(); self.mouse_hook=None; self.event_hook=None; self.keyboard_hook=None; self.destroy_hook=None
    def emit(self,*event):
        try:
            self.events.put_nowait(event)
            if self.wake: self.wake()
        except queue.Full: logging.getLogger(__name__).warning('Input event queue full')
    def modifiers(self):
        codes={'alt':0x12,'shift':0x10,'ctrl':0x11,'win':0x5B}
        return all((u.GetAsyncKeyState(codes[p])&0x8000) or (p=='win' and u.GetAsyncKeyState(0x5C)&0x8000) for p in self.config['mouse']['modifiers'].split('+'))
    def mouse_enabled(self): return self.config['mouse']['enabled'] and not self.config['paused']
    def post(self,packet):
        if len(self.packets)==self.packets.maxlen:
            self.tracking=False; self.modifiers_lost=True
        self.packets.append(packet); u.PostThreadMessageW(self.tid,0x8001,0,0)
    def start(self):
        self.thread=threading.Thread(target=self.run,name='WindowToss input',daemon=False); self.thread.start()
        if not self.ready.wait(5): raise RuntimeError('Input thread startup timeout')
    def update(self,config):
        self.config=config
        if self.tid: u.PostThreadMessageW(self.tid,0x8002,0,0)
    def stop(self):
        if self.thread and self.thread.is_alive():
            u.PostThreadMessageW(self.tid,0x12,0,0); self.thread.join(5)
            if self.thread.is_alive(): raise RuntimeError('Input thread did not stop')
    def register_hotkeys(self):
        self.hotkeys.clear()
        if self.config['hotkeys_enabled']:
            failed=self.hotkeys.register(self.config['hotkeys'])
            if failed: self.emit('error','快捷鍵註冊失敗（可能已被其他程式占用）：'+', '.join(failed))
    def run(self):
        try:
            self.tid=k.GetCurrentThreadId(); msg=W.MSG()
            u.PeekMessageW(C.byref(msg),None,0,0,0)
            self.mouse_callback=HOOKPROC(self.on_mouse); self.event_callback=WINEVENTPROC(self.on_event)
            self.keyboard_callback=HOOKPROC(self.on_keyboard)
            self.mouse_hook=u.SetWindowsHookExW(14,self.mouse_callback,k.GetModuleHandleW(None),0)
            self.keyboard_hook=u.SetWindowsHookExW(13,self.keyboard_callback,k.GetModuleHandleW(None),0)
            self.event_hook=u.SetWinEventHook(0xA,0xB,None,self.event_callback,0,0,0)
            self.destroy_hook=u.SetWinEventHook(0x8001,0x8001,None,self.event_callback,0,0,0)
            if not self.mouse_hook or not self.event_hook or not self.keyboard_hook: self.emit('error','滑鼠監聽註冊失敗；請使用快捷鍵或面板。')
            self.register_hotkeys(); self.ready.set()
            while True:
                status=u.GetMessageW(C.byref(msg),None,0,0)
                if status==0: break
                if status==-1: raise C.WinError(C.get_last_error())
                if msg.message==0x312:
                    action=self.hotkeys.registered.get(int(msg.wParam))
                    if action and (not self.config['paused'] or action=='panel'):
                        self.emit('hotkey',action,self.windows.active(include_own=action!='panel'))
                elif msg.message==0x8001: self.drain()
                elif msg.message==0x8002:
                    self.cancel_drag(); self.tracker.cancel(); self.tracking=False; self.samples.clear(); self.register_hotkeys()
                else:
                    u.TranslateMessage(C.byref(msg)); u.DispatchMessageW(C.byref(msg))
        except Exception:
            logging.getLogger(__name__).exception('Input service failed'); self.emit('error','輸入服務發生錯誤，請查看日誌。')
        finally:
            self.hotkeys.clear()
            if self.mouse_hook: u.UnhookWindowsHookEx(self.mouse_hook)
            if self.keyboard_hook: u.UnhookWindowsHookEx(self.keyboard_hook)
            if self.event_hook: u.UnhookWinEvent(self.event_hook)
            if self.destroy_hook: u.UnhookWinEvent(self.destroy_hook)
            self.ready.set(); self.stopped.set()
    def cancel_drag(self):
        self.drag_ref=None; self.drag_active=False; self.drag_move_seen=False
        self.emit('drag_cancel')
    def show_drag_targets(self):
        if self.drag_ref and not self.drag_active and self.config.get('drag_targets',True) and not self.config['paused']:
            self.drag_active=True; self.emit('drag_start',self.drag_ref,self.drag_source,self.drag_point,self.drag_was_maximized)
    def check_custom_drag(self):
        if not self.drag_ref or not self.drag_move_seen or self.drag_active: return
        before=self.drag_rect; after=g.GetWindowRect(self.drag_ref.hwnd)
        if self.confirmed_translation(before,after): self.show_drag_targets()
    @staticmethod
    def explorer_title_area(cls,point,rect,dpi):
        # Explorer's tabbed title bar returns HTCLIENT. In outline-only dragging,
        # GetWindowRect does not change until release, so use MOVESIZESTART plus
        # a conservative title-area check; native resize edges remain excluded.
        if cls not in ('CabinetWClass','ExploreWClass'): return False
        scale=dpi/96; x,y=point[0]-rect[0],point[1]-rect[1]
        return 16*scale<=x<rect[2]-rect[0]-140*scale and 8*scale<=y<48*scale
    @staticmethod
    def confirmed_translation(before,after):
        return bool(before and (before[2]-before[0],before[3]-before[1])==(after[2]-after[0],after[3]-after[1]) and abs(after[0]-before[0])+abs(after[1]-before[1])>=3)
    def on_mouse(self,code,message,lparam):
        try:
            if code>=0:
                event=C.cast(lparam,C.POINTER(MSLLHOOKSTRUCT)).contents
                # Accept normal accessibility/driver-injected events; reject lower-integrity injection.
                if not event.flags&2:
                    point=(event.pt.x,event.pt.y); now=time.monotonic()
                    if message==0x201:
                        if self.selecting:
                            self.selecting=False; self.post(('select',point))
                        elif not self.config['paused'] and (self.config.get('drag_targets',True) or (self.mouse_enabled() and self.modifiers())):
                            self.tracking=True; self.modifiers_lost=False; self.samples.clear()
                            self.post(('down',point,now))
                    elif message==0x200 and self.tracking:
                        if not self.modifiers(): self.modifiers_lost=True
                        if self.drag_move_seen and not self.drag_active and now-self.last_drag_probe>=.025:
                            self.last_drag_probe=now; self.post(('drag_motion',))
                        sample=(now,*point)
                        if self.samples and now-self.samples[-1][0]<.004: self.samples[-1]=sample
                        else: self.samples.append(sample)
                    elif message==0x202 and self.tracking:
                        self.tracking=False
                        self.post(('up',point,now,self.modifiers() and not self.modifiers_lost,tuple(self.samples)))
        except Exception:
            self.tracking=False
        return u.CallNextHookEx(self.mouse_hook,code,message,lparam)
    def on_keyboard(self,code,message,lparam):
        # Only latch modifier release; never retain or log ordinary key input.
        if code>=0 and self.tracking and message in (0x100,0x104) and C.cast(lparam,C.POINTER(W.DWORD)).contents.value==27:
            self.post(('cancel',))
        if code>=0 and self.tracking and message in (0x101,0x105):
            vk=C.cast(lparam,C.POINTER(W.DWORD)).contents.value
            keys={'alt':(0x12,0xA4,0xA5),'shift':(0x10,0xA0,0xA1),'ctrl':(0x11,0xA2,0xA3),'win':(0x5B,0x5C)}
            if any(vk in keys[p] for p in self.config['mouse']['modifiers'].split('+')):
                self.modifiers_lost=True
        return u.CallNextHookEx(self.keyboard_hook,code,message,lparam)
    def on_event(self,hook,event,hwnd,obj,child,thread,timestamp):
        if obj==0 and event==0xA: self.post(('move_start',int(hwnd or 0)))
        elif obj==0 and event==0xB: self.post(('move_end',int(hwnd or 0)))
        elif obj==0 and event==0x8001 and hwnd: self.post(('destroyed',int(hwnd)))
    def drain(self):
        while self.packets:
            packet=self.packets.popleft(); kind=packet[0]
            try:
                if kind=='cancel':
                    self.cancel_drag(); self.tracker.cancel(); self.tracking=False
                elif kind=='destroyed':
                    if self.drag_ref and self.drag_ref.hwnd==packet[1]: self.cancel_drag()
                    if self.tracker.ref and self.tracker.ref.hwnd==packet[1]: self.tracker.cancel(); self.tracking=False
                    self.emit('destroyed',packet[1])
                elif kind=='select': self.emit('selected',window_at(packet[1],self.windows))
                elif kind=='down':
                    _,point,now=packet
                    self.drag_ref=None; self.drag_active=False; self.drag_move_seen=False
                    ref=window_at(point,self.windows)
                    if not ref: self.tracker.cancel(); continue
                    # WM_NCHITTEST with a bounded timeout; never inside a low-level hook callback.
                    result=C.c_size_t(); packed=((point[1]&0xffff)<<16)|(point[0]&0xffff)
                    ok=u.SendMessageTimeoutW(ref.hwnd,0x84,0,packed,2,30,C.byref(result))
                    source=self.monitors.for_window(ref.hwnd)
                    caption=bool(ok and result.value==2)
                    self.drag_rect=g.GetWindowRect(ref.hwnd)
                    self.drag_was_maximized=bool(u.IsZoomed(ref.hwnd))
                    self.drag_caption=caption or (bool(ok) and self.explorer_title_area(ref.cls,point,self.drag_rect,source.dpi if source else 96))
                    # Explorer/custom title bars can report HTCLIENT. Never accept known resize edges or caption buttons.
                    self.drag_ref=ref if ok and source and result.value not in (*range(10,18),8,9,20,21) else None
                    self.drag_source=source.id if source else None; self.drag_point=point
                    self.tracker.begin(ref,self.drag_source,point,now,caption,self.mouse_enabled() and self.modifiers())
                elif kind=='move_start':
                    self.tracker.move_event(packet[1])
                    if self.drag_ref and self.drag_ref.hwnd==packet[1]:
                        self.drag_move_seen=True
                        if self.drag_caption: self.show_drag_targets()
                        else: self.check_custom_drag()
                elif kind=='drag_motion': self.check_custom_drag()
                elif kind=='move_end':
                    if self.drag_ref and self.drag_ref.hwnd==packet[1] and u.GetAsyncKeyState(1)&0x8000:
                        self.cancel_drag(); self.tracker.cancel(); self.tracking=False
                elif kind=='up':
                    _,point,now,mods,samples=packet
                    self.tracker.samples.extend(samples)
                    gesture=self.tracker.finish(point,now,mods,self.config['mouse'])
                    if not (self.mouse_enabled() and self.event_hook and self.keyboard_hook): gesture=None
                    if self.drag_active: self.emit('drag_end',point,gesture)
                    elif gesture: self.emit('gesture',*gesture)
                    self.drag_ref=None; self.drag_active=False
            except Exception:
                self.cancel_drag(); self.tracking=False
                self.tracker.cancel(); logging.getLogger(__name__).exception('Input processing failed')
