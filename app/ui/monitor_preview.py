from PyQt5.QtCore import Qt,pyqtSignal as Signal,QRectF
from PyQt5.QtGui import QPainter,QColor,QPen,QFont,QFontMetricsF
from PyQt5.QtWidgets import QWidget
from .theme import monitor_colors

class MonitorPreview(QWidget):
    chosen=Signal(str)
    def __init__(self,monitors,parent=None):
        super().__init__(parent); self.monitors=monitors; self.boxes=[]; self.current=None
        self.setMinimumSize(340,170)
        self.setToolTip('自訂編號，非 Windows 顯示設定編號；裝置名稱列於各螢幕內。')
    def paintEvent(self,event):
        painter=QPainter(self); painter.setRenderHint(QPainter.Antialiasing)
        monitors=self.monitors.monitors; self.boxes=[]
        if not monitors: return
        dark=getattr(self.window(),'config',{}).get('theme','dark')=='dark'
        painter.setPen(QPen(QColor('#162d41' if dark else '#d3e2ef'),1))
        for x in range(12,self.width(),24):
            for y in range(12,self.height(),24): painter.drawPoint(x,y)
        left=min(m.rect.left for m in monitors); top=min(m.rect.top for m in monitors)
        width=max(m.rect.right for m in monitors)-left; height=max(m.rect.bottom for m in monitors)-top
        scale=min((self.width()-24)/max(width,1),(self.height()-24)/max(height,1))
        ox=(self.width()-width*scale)/2; oy=(self.height()-height*scale)/2
        for m in monitors:
            box=QRectF(ox+(m.rect.left-left)*scale,oy+(m.rect.top-top)*scale,m.rect.width*scale,m.rect.height*scale).adjusted(3,3,-3,-3)
            self.boxes.append((box,m.id))
            accent,fill,selected=monitor_colors(m.number,dark)
            painter.setBrush(QColor(selected if m.id==self.current else fill))
            painter.setPen(QPen(QColor(accent),2 if m.id==self.current else 1.5))
            painter.drawRoundedRect(box,8,8); painter.setPen(QColor('#f3f7fc' if dark or m.id==self.current else '#183047'))
            painter.setFont(QFont('Microsoft JhengHei',10))
            label=f'螢幕 {m.number}'+(' · 主螢幕' if m.primary else '')+f'\n{m.id}\n{m.rect.width}×{m.rect.height} · {round(m.dpi/96*100)}%'
            font=QFont('Microsoft JhengHei',10)
            while font.pointSizeF()>6 and max(QFontMetricsF(font).horizontalAdvance(line) for line in label.split('\n'))>box.width()-12:
                font.setPointSizeF(font.pointSizeF()-.5)
            painter.setFont(font)
            painter.drawText(box.adjusted(5,5,-5,-5),Qt.AlignCenter,label)
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.LeftButton:
            for box,id in self.boxes:
                if box.contains(event.localPos()): self.chosen.emit(id); break
