"""Real OS hotkey conflict -> queued UI notification -> recovery."""
import copy,json,logging,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
from app.core.hotkey_manager import HotkeyManager
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.services.config_service import ConfigService,DEFAULTS
from app.ui.main_window import Controller
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
blocker=HotkeyManager();controller=None
with tempfile.TemporaryDirectory(prefix='WindowToss-conflict-') as directory:
 try:
  config=copy.deepcopy(DEFAULTS)
  assert not blocker.register({'block':config['hotkeys']['monitor_1']})
  m=MonitorManager();controller=Controller(app,ConfigService(directory),config,WindowManager(m),m)
  QTest.qWait(250)
  text=controller.panel.status.text()
  assert '快捷鍵註冊失敗' in text and 'Ctrl+Alt+1' in text,text
  assert len(controller.input.hotkeys.registered)==10
  blocker.clear();controller.input.update(config);QTest.qWait(200)
  assert len(controller.input.hotkeys.registered)==11
  print(json.dumps({'native_conflict_ui_notice':True,'other_hotkeys_work':True,'recovery_after_release':True},indent=2))
 finally:
  blocker.clear()
  if controller:controller.cleanup()
  logging.shutdown()
