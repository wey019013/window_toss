import win32gui as g
from PyQt5.QtCore import Qt,QTimer,pyqtSignal as Signal
from PyQt5.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox
from .monitor_preview import MonitorPreview

class FloatingPanel(QWidget):
    choose_requested=Signal()
    toss_requested=Signal(str,str)
    settings_requested=Signal()
    position_changed=Signal(int,int)
    def __init__(self,windows,monitors):
        super().__init__(None,Qt.Tool|Qt.WindowStaysOnTopHint)
        self.windows=windows; self.monitors=monitors; self.target=None; self.config={}
        self.setObjectName('panelSurface')
        self.setWindowTitle('Window Toss · 視窗拋接'); self.resize(480,480)
        layout=QVBoxLayout(self); layout.setContentsMargins(20,16,20,16); layout.setSpacing(12)
        heading=QLabel('視窗拋接'); heading.setObjectName('heading'); layout.addWidget(heading)
        subtitle=QLabel('拖曳標題列，即刻選擇目的螢幕'); subtitle.setObjectName('muted'); layout.addWidget(subtitle)
        self.title=QLabel('尚未選取視窗'); self.title.setObjectName('targetTitle'); self.title.setWordWrap(True); layout.addWidget(self.title)
        self.source=QLabel('選取視窗後，點選目標螢幕'); self.source.setObjectName('sourceInfo'); layout.addWidget(self.source)
        self.preview=MonitorPreview(monitors); self.preview.chosen.connect(self.on_monitor); layout.addWidget(self.preview)
        layout.addWidget(QLabel('螢幕使用自訂編號（非 Windows 辨識編號）'))
        self.mode=QComboBox()
        for label,value in [('保持原本大小與狀態','preserve'),('視窗置中','center'),('最大化','maximize')]: self.mode.addItem(label,value)
        layout.addWidget(self.mode)
        row=QHBoxLayout(); choose=QPushButton('選取視窗'); choose.setObjectName('primary'); choose.clicked.connect(self.choose_requested)
        settings=QPushButton('設定'); settings.setObjectName('settingsButton'); settings.clicked.connect(self.settings_requested)
        hide=QPushButton('隱藏'); hide.clicked.connect(self.hide)
        for button in (choose,settings,hide): row.addWidget(button)
        layout.addLayout(row)
        self.status=QLabel('Ctrl + Alt + M 開啟面板'); self.status.setObjectName('statusInfo'); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.timer=QTimer(self); self.timer.timeout.connect(self.refresh_target); self.timer.setInterval(300)
    def set_target(self,ref): self.target=ref if self.windows.valid(ref) else None; self.refresh_target()
    def refresh_target(self):
        if not self.windows.valid(self.target): self.target=None
        if self.target:
            try:
                self.title.setText(g.GetWindowText(self.target.hwnd) or '（無標題視窗）')
                monitor=self.monitors.for_window(self.target.hwnd)
                self.source.setText(f'目前螢幕：{monitor.number} · {monitor.id}' if monitor else '來源螢幕不可用')
                self.preview.current=monitor.id if monitor else None
            except Exception: self.target=None
        if not self.target:
            self.title.setText('尚未選取視窗'); self.source.setText('請選取目標應用程式視窗'); self.preview.current=None
        self.preview.update()
    def on_monitor(self,id): self.toss_requested.emit(id,self.mode.currentData())
    def apply_config(self,config):
        self.config=config; self.setWindowOpacity(config['opacity']/100)
        visible=self.isVisible(); self.setWindowFlag(Qt.WindowStaysOnTopHint,config['on_top'])
        self.mode.setCurrentIndex(max(0,self.mode.findData(config['placement_mode'])))
        if visible: self.show()
    def moveEvent(self,event):
        super().moveEvent(event)
        if self.isVisible(): self.position_changed.emit(self.x(),self.y())
    def showEvent(self,event):
        super().showEvent(event); self.refresh_target(); self.timer.start()
    def hideEvent(self,event):
        self.timer.stop(); super().hideEvent(event)
    def closeEvent(self,event): event.ignore(); self.hide()
