import subprocess
import sys
from pathlib import Path
import winreg

KEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='WindowToss'

def startup_command():
    executable=Path(sys.executable)
    pythonw=executable.with_name('pythonw.exe')
    if pythonw.exists(): executable=pythonw
    return subprocess.list2cmdline([str(executable),str(Path(__file__).resolve().parents[2]/'main.py'),'--tray'])

def set_startup(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,KEY) as key:
        if enabled: winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,startup_command())
        else:
            try: winreg.DeleteValue(key,NAME)
            except FileNotFoundError: pass
