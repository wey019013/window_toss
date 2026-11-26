import copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt5.QtCore import Qt,QPoint
from PyQt5.QtGui import QFont,QGuiApplication
from PyQt5.QtWidgets import QApplication,QTabWidget
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.ui.floating_panel import FloatingPanel
from app.ui.settings_window import SettingsWindow
from app.ui.drag_overlay import DragOverlay
from app.ui.theme import stylesheet
from app.services.config_service import DEFAULTS
import win32gui
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
app=QApplication([]);app.setStyle('Fusion');app.setFont(QFont('Microsoft JhengHei',10))
monitors=MonitorManager();windows=WindowManager(monitors);config=copy.deepcopy(DEFAULTS)
output=Path('work/design-preview');output.mkdir(parents=True,exist_ok=True)
panel=FloatingPanel(windows,monitors);settings=SettingsWindow(config);overlay=DragOverlay(monitors)
for theme in ['dark','light']:
 config['theme']=theme;app.setStyleSheet(stylesheet(theme=='dark'));panel.apply_config(config);panel.show();app.processEvents()
 panel.grab().save(str(output/f'panel-{theme}.png'))
 settings.show()
 for control,kind in settings.fields.values():
  if kind=='bool':
   initial=control.isChecked();control.setChecked(not initial)
   assert control.text()==('開啟' if not initial else '關閉')
   control.setChecked(initial)
 tabs=settings.findChild(QTabWidget)
 for n in range(tabs.count()):
  tabs.setCurrentIndex(n);app.processEvents();settings.grab().save(str(output/f'settings-{theme}-{n}.png'))
 panel.hide();settings.hide();app.processEvents();before=win32gui.GetForegroundWindow()
 monitor=monitors.monitors[0];point=(int(monitor.rect.center[0]),int(monitor.rect.center[1]))
 overlay.begin(None,monitor.id,point,theme=='dark');app.processEvents()
 assert win32gui.GetForegroundWindow()==before,'Overlay stole foreground'
 assert overlay.timer.isActive()
 for rect,m in overlay.cards:
  target=overlay.target_at(overlay.mapToGlobal(rect.center()))
  assert target==(None if m.id==monitor.id else m.id)
 overlay.hover=monitors.monitors[-1].id;overlay.update();app.processEvents();overlay.grab().save(str(output/f'drag-{theme}.png'))
 overlay.hide();assert not overlay.timer.isActive()
print('PASS: dark/light panel, 8 settings pages, drop hit testing, no focus theft, timer stops when hidden')
