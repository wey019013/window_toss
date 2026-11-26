"""Non-activating, input-transparent drop targets, visible only during a caption drag."""
from PyQt5.QtCore import Qt,QRect,QPoint,QTimer
from PyQt5.QtGui import QPainter,QColor,QPen,QFont,QCursor,QGuiApplication
from PyQt5.QtWidgets import QWidget
from .theme import monitor_colors

class DragOverlay(QWidget):
    def __init__(self,monitors):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus|Qt.WindowTransparentForInput)
        self.monitors=monitors; self.was_maximized=False; self.ref=None; self.source=None; self.cards=[]; self.hover=None; self.dark=True
        self.setAttribute(Qt.WA_ShowWithoutActivating); self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.timer=QTimer(self); self.timer.setInterval(25); self.timer.timeout.connect(self.refresh_hover)
    def logical_point(self,physical):
        for monitor in self.monitors.monitors:
            r=monitor.rect
            if r.left<=physical[0]<r.right and r.top<=physical[1]<r.bottom:
                screens=QGuiApplication.screens()
                screen=next((s for s in screens if s.name()==monitor.id or s.name().split('\\')[-1]==monitor.id.split('\\')[-1]),None)
                if screen:
                    geometry=screen.geometry();ratio=screen.devicePixelRatio()
                    return QPoint(round(geometry.left()+(physical[0]-r.left)/ratio),round(geometry.top()+(physical[1]-r.top)/ratio))
        return QCursor.pos()
    def begin(self,ref,source,physical,dark=True):
        self.ref=ref;self.source=source;self.dark=dark;self.hover=None
        self.cards=[];count=len(self.monitors.monitors);columns=min(3,max(count,1));rows=(count+columns-1)//columns
        self.resize(16+columns*96+(columns-1)*8,16+rows*60+(rows-1)*8)
        for index,monitor in enumerate(self.monitors.monitors):
            self.cards.append((QRect(8+(index%columns)*104,8+(index//columns)*68,96,60),monitor))
        point=self.logical_point(physical);screen=QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen();area=screen.availableGeometry()
        x=point.x()+32;y=point.y()+26
        if x+self.width()>area.right():x=point.x()-self.width()-32
        if y+self.height()>area.bottom():y=point.y()-self.height()-26
        self.move(max(area.left(),min(x,area.right()-self.width()+1)),max(area.top(),min(y,area.bottom()-self.height()+1)))
        self.show();self.raise_();self.timer.start();self.update()
    def target_at(self,global_point):
        local=self.mapFromGlobal(global_point)
        return next((m.id for r,m in self.cards if r.contains(local) and m.id!=self.source),None)
    def finish(self,physical):
        target=self.target_at(self.logical_point(physical)) if self.isVisible() else None
        self.hide();return target
    def refresh_hover(self):
        target=self.target_at(QCursor.pos())
        if target!=self.hover:self.hover=target;self.update()
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        bg='#0c1b2b' if self.dark else '#f1f8ff';ink='#eff8ff' if self.dark else '#123249'
        p.setBrush(QColor(bg));p.setPen(QPen(QColor('#347b9c'),1));p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1),12,12)
        for rect,monitor in self.cards:
            active=monitor.id==self.hover;current=monitor.id==self.source
            accent,fill,selected=monitor_colors(monitor.number,self.dark)
            p.setBrush(QColor(selected if active else fill))
            p.setPen(QPen(QColor(accent),2 if active else 1));p.drawRoundedRect(rect,6,6)
            p.setPen(QColor('#ffffff' if active else ink));p.setFont(QFont('Microsoft JhengHei',12,QFont.DemiBold))
            p.drawText(rect.adjusted(4,0,-4,-12 if current else 0),Qt.AlignCenter,f'螢幕 {monitor.number}')
            p.setFont(QFont('Microsoft JhengHei',9));p.setPen(QColor('#8faec5' if self.dark else '#425d72'))
            if current: p.drawText(rect.adjusted(4,35,-4,-5),Qt.AlignCenter,'目前')
