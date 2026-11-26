from PyQt5.QtGui import QIcon,QPixmap,QPainter,QColor
from PyQt5.QtWidgets import QSystemTrayIcon,QMenu,QAction

class TrayIcon(QSystemTrayIcon):
    def __init__(self,controller):
        pixmap=QPixmap(32,32); pixmap.fill(QColor('#20374c'))
        painter=QPainter(pixmap); painter.setPen(QColor('#73e4d2')); painter.drawText(pixmap.rect(),0x84,'↗'); painter.end()
        super().__init__(QIcon(pixmap),controller)
        self.setToolTip('Window Toss · 視窗拋接'); self.menu=QMenu(); self.actions={}
        self.add('開啟控制面板',controller.open_panel)
        for key,label in [('drag_targets','拖曳時顯示螢幕浮窗'),('mouse','啟用修飾鍵甩動手勢'),('hotkeys_enabled','啟用快捷鍵'),('paused','暫停所有拋接')]:
            action=QAction(label,self.menu); action.setCheckable(True)
            action.triggered.connect(lambda checked,k=key:controller.toggle(k,checked)); self.menu.addAction(action); self.actions[key]=action
        self.menu.addSeparator()
        self.add('重新偵測螢幕',controller.refresh_monitors); self.add('開啟設定',controller.open_settings)
        self.add('開啟日誌資料夾',controller.open_logs); self.add('結束程式',controller.quit)
        self.setContextMenu(self.menu); self.activated.connect(lambda reason:controller.open_panel() if reason==QSystemTrayIcon.DoubleClick else None)
    def add(self,label,callback):
        action=self.menu.addAction(label); action.triggered.connect(lambda checked=False:callback())
    def refresh(self,config):
        for key,action in self.actions.items(): action.setChecked(config['mouse']['enabled'] if key=='mouse' else config[key])
        self.setToolTip('Window Toss · '+('已暫停' if config['paused'] else '運行中'))
