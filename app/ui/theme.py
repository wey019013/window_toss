"""Shared instrument-panel palette for every application surface."""
from pathlib import Path

# Shared monitor identity colours keep the map and drag targets consistent.
MONITOR_COLORS=[
    ('#58d7f5','#153448','#daf4ff','#126681'),
    ('#b89aff','#302745','#eee7ff','#674697'),
    ('#ffc477','#40311f','#fff0d9','#80571f'),
    ('#6ce1b5','#173c36','#dcf8ed','#216a56'),
    ('#ff92b2','#422736','#ffe7ef','#954563'),
    ('#8caeff','#24334c','#e5edff','#405f9d'),
]

def monitor_colors(number,dark=True):
    accent,night,day,active=MONITOR_COLORS[(number-1)%len(MONITOR_COLORS)]
    return accent,night if dark else day,active

def stylesheet(dark=True):
    check=(Path(__file__).resolve().parents[1]/"resources/icons/check.svg").as_posix()
    bg,surface,raised,ink,muted,line,accent=('#091320','#101f31','#193047','#edf6ff','#8ba5bd','#28465f','#63d8f4') if dark else ('#eaf1f8','#f9fcff','#deebf6','#102c43','#4d6c85','#aac3d7','#006e94')
    root_start,root_end=('#0a1729','#241a37') if dark else ('#e8f5ff','#f4ebff')
    title_end='#302340' if dark else '#efe4ff'
    violet='#b89aff' if dark else '#6940a0'
    orange='#ffca83' if dark else '#986011'
    green='#6ce1b5' if dark else '#187454'
    extra=''
    for section,color in enumerate((accent,violet,orange,green)):
        extra+=f'QTabWidget[section="{section}"] QTabBar::tab:selected {{color:{color};border-bottom:3px solid {color};}}'
        extra+=f'QTabWidget[section="{section}"]::pane {{border-top:1px solid {color};}}'
        extra+=f'QTabWidget[section="{section}"] QLineEdit:focus,QTabWidget[section="{section}"] QSpinBox:focus,QTabWidget[section="{section}"] QComboBox:focus {{border-color:{color};}}'
    return f"""
    QWidget {{background:{bg};color:{ink};font-family:'Microsoft JhengHei UI','Microsoft JhengHei','Segoe UI';font-size:13px;}}
    QWidget#panelSurface,QWidget#settingsSurface {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {root_start},stop:1 {root_end});}}
    QLabel {{background:transparent;}} QLabel#heading {{font-size:26px;font-weight:600;color:{ink};}}
    QLabel#muted {{color:{muted};}} QLabel#targetTitle {{font-size:16px;font-weight:600;padding:14px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {surface},stop:1 {title_end});border-left:3px solid {accent};}}
    QPushButton {{background:{raised};border:1px solid {line};border-radius:6px;padding:10px 16px;color:{ink};}}
    QPushButton:hover {{border-color:{accent};background:{surface};}} QPushButton:focus {{border:1px solid {accent};}}
    QPushButton#primary {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #087f9c,stop:1 #4e54a5);color:#ffffff;border:1px solid {accent};}}
    QPushButton#settingsButton {{background:{title_end};border-color:{violet};color:{violet};}}
    QPushButton#resetButton {{background:{surface};border-color:{orange};color:{orange};}}
    QLabel#sourceInfo {{color:{green};}} QLabel#statusInfo {{color:{orange};}}
    QLineEdit,QSpinBox,QComboBox {{background:{surface};border:1px solid {line};border-radius:5px;min-height:24px;padding:7px;color:{ink};selection-background-color:#126582;}}
    QLineEdit:focus,QSpinBox:focus,QComboBox:focus {{border-color:{accent};}}
    QComboBox QAbstractItemView {{background:{surface};color:{ink};selection-background-color:#126582;}}
    QTabWidget::pane {{background:{surface};border:1px solid {line};border-radius:6px;}}
    QTabBar::tab {{background:{bg};color:{muted};padding:12px 18px;border-bottom:2px solid {line};}}
    QTabBar::tab:selected {{background:{surface};color:{accent};border-bottom:2px solid {accent};}}
    QScrollArea {{border:0;background:{surface};}} QScrollArea>QWidget>QWidget {{background:{surface};}}
    QCheckBox {{spacing:10px;background:transparent;}} QCheckBox::indicator {{width:18px;height:18px;border:1px solid {line};border-radius:4px;background:{surface};}}
    QCheckBox::indicator:checked {{background:#087eae;border:1px solid {accent};image:url("{check}");}}
    QCheckBox::indicator:unchecked {{border:2px solid {muted};background:{surface};image:none;}}
    QCheckBox::indicator:hover {{border:2px solid {accent};}}
    QCheckBox:focus {{color:{accent};}}
    QCheckBox:disabled {{color:{muted};}}
    QMenu {{background:{surface};border:1px solid {line};padding:5px;}} QMenu::item {{padding:8px 24px;}} QMenu::item:selected {{background:{raised};color:{accent};}}
    QToolTip {{background:{surface};color:{ink};border:1px solid {accent};padding:6px;}}
    QScrollBar:vertical {{background:{bg};width:9px;}} QScrollBar::handle:vertical {{background:{line};min-height:24px;border-radius:4px;}}
    """+extra
