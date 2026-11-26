"""30-second idle measurement with panel/settings hidden (no third-party dependencies)."""
import copy,ctypes as C,json,logging,os,sys,tempfile,time
from ctypes import wintypes as W
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.dpi_manager import enable_dpi_awareness
enable_dpi_awareness()
from PyQt5.QtCore import Qt,QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication
from app.core.monitor_manager import MonitorManager
from app.core.window_manager import WindowManager
from app.services.config_service import ConfigService,DEFAULTS
from app.services.logging_service import configure_logging
from app.ui.main_window import Controller
class Memory(C.Structure):
 _fields_=[('cb',W.DWORD),('PageFaultCount',W.DWORD),('PeakWorkingSetSize',C.c_size_t),('WorkingSetSize',C.c_size_t),('QuotaPeakPagedPoolUsage',C.c_size_t),('QuotaPagedPoolUsage',C.c_size_t),('QuotaPeakNonPagedPoolUsage',C.c_size_t),('QuotaNonPagedPoolUsage',C.c_size_t),('PagefileUsage',C.c_size_t),('PeakPagefileUsage',C.c_size_t)]
k=C.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=W.HANDLE
k.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)]
k.GetProcessHandleCount.argtypes=[W.HANDLE,C.POINTER(W.DWORD)]
p=C.WinDLL('psapi');p.GetProcessMemoryInfo.argtypes=[W.HANDLE,C.POINTER(Memory),W.DWORD]
handle=k.GetCurrentProcess()
def snapshot():
 memory=Memory();memory.cb=C.sizeof(memory);assert p.GetProcessMemoryInfo(handle,C.byref(memory),memory.cb)
 values=[W.FILETIME() for _ in range(4)];assert k.GetProcessTimes(handle,*[C.byref(v) for v in values])
 cpu=sum(((v.dwHighDateTime<<32)|v.dwLowDateTime)/1e7 for v in values[2:])
 handles=W.DWORD();assert k.GetProcessHandleCount(handle,C.byref(handles))
 return {'t':time.monotonic(),'cpu':cpu,'working_set_mib':memory.WorkingSetSize/1048576,'private_commit_mib':memory.PagefileUsage/1048576,'handles':handles.value}
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True);QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps,True)
app=QApplication([]);app.setStyle('Fusion');app.setFont(QFont('Microsoft JhengHei UI',10));app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory(prefix='WindowToss-resource-') as directory:
 configure_logging(Path(directory))
 m=MonitorManager();config=copy.deepcopy(DEFAULTS);controller=Controller(app,ConfigService(directory),config,WindowManager(m),m)
 samples=[];timer=QTimer();timer.setInterval(1000);timer.timeout.connect(lambda:samples.append(snapshot()))
 def begin():
  samples.append(snapshot());timer.start();QTimer.singleShot(30000,app.quit)
 QTimer.singleShot(2000,begin)
 app.exec();samples.append(snapshot());timer.stop();controller.cleanup();logging.shutdown()
 start,end=samples[0],samples[-1];elapsed=end['t']-start['t'];cpu=(end['cpu']-start['cpu'])/elapsed*100
 print(json.dumps({'python':sys.version,'elapsed_seconds':elapsed,'cpu_percent_one_core':cpu,'cpu_percent_machine_normalized':cpu/(os.cpu_count() or 1),'logical_cpus':os.cpu_count(),'working_set_mib_end':end['working_set_mib'],'working_set_mib_max':max(s['working_set_mib'] for s in samples),'private_commit_mib_end':end['private_commit_mib'],'handles_start':start['handles'],'handles_end':end['handles'],'panel_hidden':not controller.panel.isVisible(),'samples':samples},indent=2))
