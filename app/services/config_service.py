import copy
import json
import os
from pathlib import Path
import tempfile
import time
from app.core.hotkey_manager import validate_hotkeys

DEFAULTS={
 'schema_version':1,'drag_targets':True,'paused':False,'hotkeys_enabled':True,
 'mouse':{'enabled':True,'modifiers':'alt+shift','distance':100,'speed':800,'interval_ms':150,'angle':35},
 'hotkeys':{**{f'monitor_{n}':f'Ctrl+Alt+{n}' for n in range(1,7)},**{d:f'Ctrl+Alt+{d.title()}' for d in ('left','right','up','down')},'panel':'Ctrl+Alt+M'},
 'placement_mode':'preserve','theme':'dark','opacity':95,'on_top':True,'auto_hide':True,
 'remember_position':True,'panel_position':None,'startup':False,'start_in_tray':True,'logging':True}

def data_directory(): return Path(os.environ.get('APPDATA',str(Path.home()))) / 'WindowToss'

def validate(config):
    for key in ('drag_targets','paused','hotkeys_enabled','on_top','auto_hide','remember_position','startup','start_in_tray','logging'):
        if type(config[key]) is not bool: raise ValueError(key)
    m=config['mouse']
    if type(m['enabled']) is not bool: raise ValueError('mouse enabled')
    parts=m['modifiers'].split('+')
    if not parts or len(parts)!=len(set(parts)) or any(p not in ('alt','shift','ctrl','win') for p in parts): raise ValueError('滑鼠修飾鍵無效')
    for key,lo,hi in [('distance',1,5000),('speed',1,20000),('interval_ms',20,1000),('angle',1,45)]:
        if type(m[key]) is not int or not lo<=m[key]<=hi: raise ValueError(key)
    if config['placement_mode'] not in ('preserve','center','maximize'): raise ValueError('placement_mode')
    if config['theme'] not in ('dark','light'): raise ValueError('theme')
    if type(config['opacity']) is not int or not 30<=config['opacity']<=100: raise ValueError('opacity')
    pos=config['panel_position']
    if pos is not None and (not isinstance(pos,list) or len(pos)!=2 or any(type(v) is not int for v in pos)): raise ValueError('panel_position')
    if set(config['hotkeys'])!=set(DEFAULTS['hotkeys']): raise ValueError('hotkeys schema')
    validate_hotkeys(config['hotkeys'])
    return config

def merge(defaults,loaded):
    result=copy.deepcopy(defaults)
    for key,value in defaults.items():
        if key in loaded: result[key]=merge(value,loaded[key]) if isinstance(value,dict) and isinstance(loaded[key],dict) else loaded[key]
    return result

class ConfigService:
    def __init__(self,directory=None):
        self.directory=Path(directory) if directory else data_directory(); self.path=self.directory/'config.json'
        self.warning=None
    def load(self):
        if not self.path.exists(): return copy.deepcopy(DEFAULTS)
        try:
            loaded=json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(loaded,dict): raise ValueError('root')
            if loaded.get('schema_version',1)!=1: raise ValueError('設定版本不支援')
            return validate(merge(DEFAULTS,loaded))
        except (ValueError,TypeError,KeyError,AttributeError,OSError):
            self.warning='設定檔無效，已載入預設值。原檔備份於設定資料夾。'
            try: self.path.rename(self.path.with_name(f'config.invalid-{time.time_ns()}.json'))
            except OSError: pass
            return copy.deepcopy(DEFAULTS)
    def save(self,config):
        validate(config); self.directory.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix='config-',suffix='.tmp',dir=self.directory)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:
                json.dump(config,stream,ensure_ascii=False,indent=2); stream.flush(); os.fsync(stream.fileno())
            os.replace(name,self.path)
        finally:
            if os.path.exists(name): os.unlink(name)
