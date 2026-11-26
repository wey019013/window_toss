MODIFIERS={'alt':1,'ctrl':2,'shift':4,'win':8}
KEYS={'left':0x25,'up':0x26,'right':0x27,'down':0x28,'space':0x20,'tab':9,'escape':27,'enter':13}

def parse_hotkey(text):
    parts=[p.strip().lower() for p in text.split('+')]
    if len(parts)<2 or not parts[-1]: raise ValueError('快捷鍵需包含修飾鍵與按鍵')
    mods=0
    for p in parts[:-1]:
        if p not in MODIFIERS or mods&MODIFIERS[p]: raise ValueError('修飾鍵無效或重複')
        mods|=MODIFIERS[p]
    key=parts[-1]
    if key in KEYS: vk=KEYS[key]
    elif len(key)==1 and key.isascii() and key.isalnum(): vk=ord(key.upper())
    elif key.startswith('f') and key[1:].isdigit() and 1<=int(key[1:])<=24: vk=0x70+int(key[1:])-1
    else: raise ValueError('不支援的按鍵')
    return mods,vk

def validate_hotkeys(mapping):
    seen=set()
    for action,text in mapping.items():
        parsed=parse_hotkey(text)
        if parsed in seen: raise ValueError('快捷鍵重複：'+text)
        seen.add(parsed)
    return mapping

class HotkeyManager:
    def __init__(self): self.registered={}
    def clear(self):
        from .native import u
        for id in self.registered: u.UnregisterHotKey(None,id)
        self.registered.clear()
    def register(self,mapping):
        from .native import u
        validate_hotkeys(mapping); self.clear(); failures=[]
        for id,(action,text) in enumerate(mapping.items(),1):
            mods,vk=parse_hotkey(text)
            if u.RegisterHotKey(None,id,mods|0x4000,vk): self.registered[id]=action
            else: failures.append(text)
        return failures
