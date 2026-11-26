"""Window Toss V1.0 — python main.py (Windows 10/11 x64)."""
import argparse
import json
import os
import sys

def main():
    parser=argparse.ArgumentParser(description='Window Toss · Windows 多螢幕視窗拋接')
    parser.add_argument('--tray',action='store_true',help='啟動至系統匣')
    parser.add_argument('--diagnose',action='store_true',help='僅列印版本及螢幕資訊，不啟動監聽')
    parser.add_argument('--smoke-test',action='store_true',help='啟動介面與監聽後於 2 秒內正常結束')
    parser.add_argument('--data-dir',help='獨立測試設定資料夾')
    args=parser.parse_args()
    if os.name!='nt': parser.exit(1,'此程式僅支援 Windows 10/11。\n')
    from app.core.dpi_manager import enable_dpi_awareness
    enable_dpi_awareness()
    from app.core.monitor_manager import MonitorManager
    monitors=MonitorManager()
    if args.diagnose:
        from dataclasses import asdict
        print(json.dumps({'python':sys.version,'monitors':[asdict(m) for m in monitors.monitors]},ensure_ascii=False,indent=2)); return 0
    try:
        from PyQt5.QtCore import QTimer,Qt
        from PyQt5.QtGui import QFont
        from PyQt5.QtWidgets import QApplication,QMessageBox
    except ImportError:
        parser.exit(1,'缺少 PyQt5，請先執行 python -m pip install -r requirements.txt\n')
    from app.services.single_instance import SingleInstance
    from app.services.config_service import ConfigService
    from app.services.logging_service import configure_logging
    from app.core.window_manager import WindowManager
    from app.ui.main_window import Controller
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True) # type: ignore
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps,True) # type: ignore
    app=QApplication(sys.argv[:1]); app.setStyle('Fusion'); app.setFont(QFont('Microsoft JhengHei UI',10)); app.setApplicationName('Window Toss'); app.setQuitOnLastWindowClosed(False)
    instance=SingleInstance()
    if instance.already_running:
        instance.close()
        if not args.smoke_test: QMessageBox.information(None,'Window Toss','程式已在執行，請從系統匣開啟。')
        return 0
    service=ConfigService(args.data_dir); config=service.load()
    configure_logging(service.directory,config['logging'])
    if args.tray: config['start_in_tray']=True
    controller=None
    try:
        controller=Controller(app,service,config,WindowManager(monitors),monitors)
        app.aboutToQuit.connect(controller.cleanup)
        if args.smoke_test:
            controller.open_panel(); QTimer.singleShot(2000,app.quit)
        return app.exec()
    finally:
        if controller: controller.cleanup()
        instance.close()

if __name__=='__main__':
    sys.exit(main())