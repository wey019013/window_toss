import copy
from PyQt5.QtCore import QTimer,pyqtSignal as Signal
from PyQt5.QtWidgets import (QWidget,QVBoxLayout,QFormLayout,QTabWidget,QCheckBox,QSpinBox,QComboBox,QLineEdit,QLabel,QPushButton,QScrollArea)
from app.services.config_service import DEFAULTS,validate

class SettingsWindow(QWidget):
    changed=Signal(dict)
    def __init__(self,config):
        super().__init__(); self.setObjectName('settingsSurface'); self.setWindowTitle('Window Toss · 設定'); self.resize(570,670)
        self.config=copy.deepcopy(config); self.fields={}; self.loading=True
        layout=QVBoxLayout(self); layout.setContentsMargins(24,24,24,20); layout.setSpacing(18)
        heading=QLabel('操作設定'); heading.setObjectName('heading'); layout.addWidget(heading)
        hint=QLabel('調整拖曳、快捷鍵與背景行為'); hint.setObjectName('muted'); layout.addWidget(hint)
        tabs=QTabWidget(); tabs.setProperty('section','0')
        def section_changed(index):
            tabs.setProperty('section',str(index))
            tabs.style().unpolish(tabs); tabs.style().polish(tabs)
            tabs.tabBar().style().unpolish(tabs.tabBar());tabs.tabBar().style().polish(tabs.tabBar());tabs.update()
        tabs.currentChanged.connect(section_changed)
        layout.addWidget(tabs)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.apply)
        def page(name):
            scroll=QScrollArea(); scroll.setWidgetResizable(True); widget=QWidget(); form=QFormLayout(widget)
            form.setSpacing(13); scroll.setWidget(widget); tabs.addTab(scroll,name); return form
        def add(form,path,label,kind,options=None):
            value=self.get_value(config,path)
            if kind=='bool':
                control=QCheckBox(); control.setChecked(value); control.setText('開啟' if value else '關閉')
                control.toggled.connect(lambda checked,c=control:c.setText('開啟' if checked else '關閉'))
                control.toggled.connect(self.schedule)
            elif kind=='int':
                control=QSpinBox(); control.setRange(*options); control.setValue(value); control.valueChanged.connect(self.schedule)
            elif kind=='choice':
                control=QComboBox()
                for text,data in options: control.addItem(text,data)
                control.setCurrentIndex(control.findData(value)); control.currentIndexChanged.connect(self.schedule)
            else:
                control=QLineEdit(value); control.textEdited.connect(self.schedule)
            self.fields[path]=(control,kind); form.addRow(label,control)
        mouse=page('滑鼠')
        add(mouse,'drag_targets','拖動標題列時顯示螢幕浮窗','bool')
        mouse.addRow(QLabel('不需修飾鍵；拖到螢幕卡片上放開即可移動。'))
        add(mouse,'mouse.enabled','啟用修飾鍵甩動手勢','bool')
        add(mouse,'mouse.modifiers','修飾鍵（以 + 分隔）','text')
        for path,label,bounds in [('distance','最小距離（px）',(1,5000)),('speed','最小速度（px/s）',(1,20000)),('interval_ms','速度區間（ms）',(20,1000)),('angle','方向容許角度（度）',(1,45))]: add(mouse,'mouse.'+path,label,'int',bounds)
        keys=page('快捷鍵'); add(keys,'hotkeys_enabled','啟用快捷鍵','bool')
        labels={**{f'monitor_{n}':f'移到自訂螢幕 {n}' for n in range(1,7)},'left':'向左','right':'向右','up':'向上','down':'向下','panel':'開啟面板'}
        for action,label in labels.items(): add(keys,'hotkeys.'+action,label,'text')
        keys.addRow(QLabel('格式：Ctrl+Alt+1、Ctrl+Alt+Left、Shift+F8'))
        reset_keys=QPushButton('恢復預設快捷鍵'); reset_keys.setObjectName('resetButton'); reset_keys.clicked.connect(self.reset_hotkeys); keys.addRow(reset_keys)
        view=page('視窗與介面')
        add(view,'placement_mode','預設移動模式','choice',[('保持原本大小與狀態','preserve'),('視窗置中','center'),('最大化','maximize')])
        view.addRow(QLabel('視窗過大時縮小至工作區，移動後自動修正超出的位置。'))
        add(view,'theme','主題','choice',[('深色','dark'),('淺色','light')])
        add(view,'opacity','面板不透明度（%）','int',(30,100))
        for path,label in [('on_top','面板永遠置頂'),('auto_hide','拋接後隱藏面板'),('remember_position','記憶面板位置')]: add(view,path,label,'bool')
        system=page('系統')
        for path,label in [('startup','登入 Windows 後自動啟動'),('start_in_tray','啟動後隱藏至系統匣'),('paused','暫停所有拋接'),('logging','記錄錯誤日誌')]: add(system,path,label,'bool')
        reset=QPushButton('恢復所有預設設定'); reset.setObjectName('resetButton'); reset.clicked.connect(self.reset_all); system.addRow(reset)
        self.status=QLabel('有效的設定會自動儲存。'); self.status.setWordWrap(True); layout.addWidget(self.status)
        close=QPushButton('關閉'); close.clicked.connect(self.close); layout.addWidget(close)
        self.loading=False
    @staticmethod
    def get_value(config,path):
        value=config
        for key in path.split('.'): value=value[key]
        return value
    def schedule(self,*args):
        if not self.loading: self.timer.start(650)
    def apply(self):
        config=copy.deepcopy(self.config)
        for path,(control,kind) in self.fields.items():
            value=control.isChecked() if kind=='bool' else control.value() if kind=='int' else control.currentData() if kind=='choice' else control.text().strip()
            if path=='mouse.modifiers': value=value.lower().replace(' ','')
            container=config; parts=path.split('.')
            for part in parts[:-1]: container=container[part]
            container[parts[-1]]=value
        try: validate(config)
        except (ValueError,TypeError,KeyError) as exc: self.status.setText('尚未儲存：'+str(exc)); return
        self.changed.emit(config)
    def refresh(self,config):
        self.config=copy.deepcopy(config); self.loading=True
        for path,(control,kind) in self.fields.items():
            value=self.get_value(config,path)
            if kind=='bool': control.setChecked(value)
            elif kind=='int': control.setValue(value)
            elif kind=='choice': control.setCurrentIndex(control.findData(value))
            else: control.setText(value)
        self.loading=False
    def reset_hotkeys(self):
        config=copy.deepcopy(self.config); config['hotkeys']=copy.deepcopy(DEFAULTS['hotkeys'])
        self.refresh(config); self.schedule()
    def reset_all(self): self.refresh(copy.deepcopy(DEFAULTS)); self.schedule()
    def closeEvent(self,event):
        if self.timer.isActive(): self.timer.stop(); self.apply()
        super().closeEvent(event)
