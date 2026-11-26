"""Application controller; every entry point invokes WindowManager.toss_window."""
import copy
import logging
import os
from PyQt5.QtCore import QObject,QTimer,QUrl,QAbstractNativeEventFilter,pyqtSignal as Signal,Qt
from PyQt5.QtGui import QDesktopServices,QGuiApplication
from PyQt5.QtWidgets import QApplication,QSystemTrayIcon
from app.core.native import W
import ctypes as C
from app.core.toss_engine import directional_monitor
from app.core.input_service import InputService
from app.services.startup_service import set_startup
from app.services.logging_service import configure_logging
from .floating_panel import FloatingPanel
from .settings_window import SettingsWindow
from .tray_icon import TrayIcon
from .theme import stylesheet
from .drag_overlay import DragOverlay

ERRORS={'invalid_window':'目標視窗已失效或不支援。','minimized':'V1.0 不支援最小化視窗。','monitor_missing':'目標螢幕已斷線。','source_missing':'來源螢幕已失效。','access_denied':'權限不足，無法移動此視窗。','move_failed':'視窗未接受移動，已嘗試恢復原位置。'}
ERRORS['unresponsive']='目標視窗目前沒有回應，已取消操作。'

class SystemEvents(QAbstractNativeEventFilter):
    def __init__(self,controller): super().__init__(); self.controller=controller
    def nativeEventFilter(self,eventType,message):
        msg=C.cast(int(message),C.POINTER(W.MSG)).contents
        if msg.message in (0x7E,0x218,0x219): self.controller.refresh_timer.start(350)
        return False,0

class InputBridge(QObject):
    ready=Signal()

class Controller(QObject):
    def __init__(self,app,service,config,windows,monitors):
        super().__init__(); self.app=app; self.service=service; self.config=config; self.windows=windows; self.monitors=monitors
        self.settings=None; self.closing=False
        self.drag_overlay=DragOverlay(monitors)
        self.panel=FloatingPanel(windows,monitors); self.panel.choose_requested.connect(self.select_window)
        self.panel.settings_requested.connect(self.open_settings); self.panel.toss_requested.connect(self.panel_toss)
        self.panel.position_changed.connect(self.position_changed)
        self.position_timer=QTimer(self); self.position_timer.setSingleShot(True); self.position_timer.timeout.connect(self.save_position)
        self.pending_position=None
        self.tray=TrayIcon(self); self.tray.show()
        self.bridge=InputBridge(self)
        self.bridge.ready.connect(self.drain,Qt.QueuedConnection)
        self.input=InputService(windows,monitors,config,wake=self.bridge.ready.emit)
        self.refresh_timer=QTimer(self); self.refresh_timer.setSingleShot(True); self.refresh_timer.timeout.connect(self.refresh_monitors)
        self.native_filter=SystemEvents(self); app.installNativeEventFilter(self.native_filter)
        app.screenAdded.connect(lambda *_:self.refresh_timer.start(350)); app.screenRemoved.connect(lambda *_:self.refresh_timer.start(350))
        self.monitor_timer=QTimer(self); self.monitor_timer.timeout.connect(self.refresh_monitors); self.monitor_timer.start(5000)
        self.apply_visuals(); self.restore_position(); self.input.start()
        if service.warning: QTimer.singleShot(1000,lambda:self.notify(service.warning))
        if not config['start_in_tray']: self.open_panel()
    def notify(self,text):
        self.panel.status.setText(text)
        self.tray.showMessage('Window Toss',text,QSystemTrayIcon.Warning,5000)
    def apply_visuals(self):
        dark=self.config['theme']=='dark'
        self.app.setStyleSheet(stylesheet(dark))
        self.panel.apply_config(self.config); self.tray.refresh(self.config); self.refresh_own_windows()
    def refresh_own_windows(self):
        handles=[int(self.panel.winId())]
        if self.settings is not None: handles.append(int(self.settings.winId()))
        self.windows.set_own_windows(handles)
    def restore_position(self):
        pos=self.config['panel_position'] if self.config['remember_position'] else None
        if pos:
            # Persisted Qt logical coordinates never enter the Win32 physical geometry core.
            if any(screen.availableGeometry().contains(pos[0]+30,pos[1]+30) for screen in QGuiApplication.screens()): self.panel.move(*pos)
    def position_changed(self,x,y):
        if self.config['remember_position']:
            self.pending_position=[x,y]; self.position_timer.start(500)
    def save_position(self):
        if self.pending_position is not None:
            self.config['panel_position']=self.pending_position; self.pending_position=None
            try: self.service.save(self.config)
            except OSError: self.notify('無法儲存面板位置。')
    def open_panel(self,ref=None):
        if ref is None: ref=self.windows.active()
        if ref: self.panel.set_target(ref)
        self.panel.show(); self.panel.raise_(); self.panel.activateWindow()
    def open_settings(self):
        if self.settings is None:
            self.settings=SettingsWindow(self.config); self.settings.changed.connect(self.apply_settings)
        self.settings.refresh(self.config); self.settings.show(); self.refresh_own_windows(); self.settings.raise_(); self.settings.activateWindow()
    def apply_settings(self,config):
        old=self.config
        config=copy.deepcopy(config); config['panel_position']=self.config['panel_position']
        try:
            if config['startup']!=old['startup']: set_startup(config['startup'])
            self.service.save(config)
        except (OSError,ValueError) as exc:
            if config['startup']!=old['startup']:
                try: set_startup(old['startup'])
                except OSError: logging.exception('Startup rollback failed')
            self.notify('設定未儲存：'+str(exc))
            if self.settings: self.settings.status.setText('設定未儲存，請查看提示。')
            return
        self.config=config; configure_logging(self.service.directory,config['logging'])
        self.drag_overlay.hide(); self.input.update(config); self.apply_visuals()
        if self.settings: self.settings.config=copy.deepcopy(config); self.settings.status.setText('設定已儲存。')
    def toggle(self,key,checked):
        config=copy.deepcopy(self.config)
        if key=='mouse': config['mouse']['enabled']=checked
        else: config[key]=checked
        self.apply_settings(config)
        if self.settings: self.settings.refresh(self.config)
    def refresh_monitors(self):
        try:
            self.monitors.refresh(); self.panel.refresh_target()
            if self.panel.isVisible():
                frame=self.panel.frameGeometry()
                if not any(frame.intersects(s.availableGeometry()) for s in QGuiApplication.screens()):
                    self.panel.move(QGuiApplication.primaryScreen().availableGeometry().topLeft())
        except Exception: logging.exception('Monitor refresh failed')
    def select_window(self):
        self.input.selecting=True; self.panel.hide(); self.notify('請點選要移動的應用程式視窗。')
    def panel_toss(self,id,mode): self.toss(self.panel.target,id,mode)
    def toss(self,ref,id,mode=None,source_id=None):
        if self.config['paused']: self.notify('所有拋接已暫停。'); return
        if not self.windows.valid(ref): self.panel.set_target(None); self.notify('請先選取有效的應用程式視窗。'); return
        result=self.windows.toss_window(ref.hwnd,id,mode or self.config['placement_mode'],expected=ref,source_id=source_id)
        if result.success:
            self.panel.refresh_target(); self.panel.status.setText('視窗已移動。')
            if self.config['auto_hide'] and ref.hwnd!=int(self.panel.winId()): self.panel.hide()
        else: self.notify(ERRORS.get(result.error_code,'無法完成拋接。'))
    def direction(self,ref,direction,source=None):
        if not self.windows.valid(ref): return
        self.monitors.refresh(); monitor=self.monitors.by_id(source) if source else self.monitors.for_window(ref.hwnd)
        target=directional_monitor(self.monitors.monitors,monitor.id,direction) if monitor else None
        if target: self.toss(ref,target.id,source_id=source)
        else: self.panel.status.setText('此方向沒有可用螢幕。')
    def drain(self):
        import queue
        for _ in range(128):
            try: event=self.input.events.get_nowait()
            except queue.Empty: break
            try:
                if event[0]=='drag_start':
                    if not self.config['paused'] and self.config.get('drag_targets',True) and self.windows.valid(event[1]):
                        self.drag_overlay.was_maximized=event[4] if len(event)>4 else bool(u.IsZoomed(event[1].hwnd))
                        self.drag_overlay.begin(event[1],event[2],event[3],self.config['theme']=='dark')
                elif event[0]=='drag_cancel': self.drag_overlay.hide()
                elif event[0]=='drag_end':
                    ref=self.drag_overlay.ref; source=self.drag_overlay.source
                    target=self.drag_overlay.finish(event[1])
                    if target:
                        mode='maximize' if self.drag_overlay.was_maximized and self.config['placement_mode']=='preserve' else None
                        QTimer.singleShot(60,lambda r=ref,t=target,s=source,m=mode:self.toss(r,t,mode=m,source_id=s))
                    elif event[2]: self.direction(event[2][0],event[2][2],event[2][1])
                elif event[0]=='error': self.notify(event[1])
                elif event[0]=='destroyed':
                    if self.drag_overlay.ref and self.drag_overlay.ref.hwnd==event[1]: self.drag_overlay.hide()
                    if self.panel.target and self.panel.target.hwnd==event[1]: self.panel.set_target(None)
                elif event[0]=='selected': self.panel.set_target(event[1]); self.open_panel(event[1])
                elif event[0]=='gesture': self.direction(event[1],event[3],event[2])
                elif event[0]=='hotkey':
                    _,action,ref=event
                    if action=='panel': self.open_panel(ref)
                    elif action.startswith('monitor_'):
                        self.monitors.refresh(); number=int(action.split('_')[1]); target=next((m for m in self.monitors.monitors if m.number==number),None)
                        if target: self.toss(ref,target.id)
                        else: self.notify('指定的自訂螢幕編號不存在。')
                    else: self.direction(ref,action)
            except Exception: logging.exception('Action failed'); self.notify('操作失敗，請查看日誌。')
    def open_logs(self): QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.service.directory)))
    def quit(self): self.app.quit()
    def cleanup(self):
        if self.closing: return
        self.closing=True; self.monitor_timer.stop(); self.refresh_timer.stop()
        self.input.stop(); self.position_timer.stop(); self.save_position()
        self.tray.hide(); self.panel.hide(); self.drag_overlay.hide()
        if self.settings: self.settings.hide()
        self.app.removeNativeEventFilter(self.native_filter)
