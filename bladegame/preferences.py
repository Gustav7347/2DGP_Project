"""Small local settings file. Invalid data or a read-only disk never stops play."""
from pathlib import Path
import json, math, os

DEFAULTS={'volume':.15,'muted':False,'shake_enabled':True,'hints_enabled':True}
DEFAULT_BINDINGS={'left':ord('a'),'right':ord('d'),'jump':32,'attack':ord('z'),'parry':ord('x'),'heal':ord('q'),'skill':ord('e')}
BINDABLE_KEYS=frozenset(range(ord('a'),ord('z')+1))|{32,1073741903,1073741904}
BINDABLE_KEYS-=set(map(ord,'mrt'))

def accepted_bindings(mapping):
    # Settings saved before an action existed keep their keys; the new action takes its default if free.
    if isinstance(mapping,dict):
        for key,default in DEFAULT_BINDINGS.items():
            if key not in mapping and default not in mapping.values():mapping={**mapping,key:default}
    if not isinstance(mapping,dict) or any(type(mapping.get(k)) is not int or mapping[k] not in BINDABLE_KEYS for k in DEFAULT_BINDINGS):
        return DEFAULT_BINDINGS.copy()
    values={k:mapping[k] for k in DEFAULT_BINDINGS}
    return values if len(set(values.values()))==len(values) else DEFAULT_BINDINGS.copy()



class Preferences:
    def __init__(self,path=None):
        base=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.config'))
        self.path=Path(path) if path is not None else base/'BladeBelowCliff'/'settings.json'

    def load(self):
        values={**DEFAULTS,'bindings':DEFAULT_BINDINGS.copy()}
        try:
            data=json.loads(self.path.read_text('utf-8'))
            if not isinstance(data,dict):return values
            values['bindings']=accepted_bindings(data.get('bindings'))
            volume=data.get('volume')
            if type(volume) in (int,float) and math.isfinite(volume):values['volume']=max(0.,min(.5,volume))
            for key in ('muted','shake_enabled','hints_enabled'):
                if type(data.get(key)) is bool:values[key]=data[key]
        except (OSError,ValueError,UnicodeError):pass
        return values

    @staticmethod
    def snapshot(renderer):return {**{key:getattr(renderer,key) for key in DEFAULTS},'bindings':getattr(renderer,'bindings',DEFAULT_BINDINGS).copy()}

    def save(self,renderer):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            temporary=self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.snapshot(renderer),ensure_ascii=False,indent=2),'utf-8')
            temporary.replace(self.path)
            return True
        except OSError:return False


class RunCheckpoint:
    def __init__(self,path):
        self.path=Path(path)

    def load(self):
        try:
            data=json.loads(self.path.read_text('utf8'))
            return data if isinstance(data,dict) else None
        except (OSError,ValueError,UnicodeError):
            return None

    def save(self,data):
        try:
            if data is None:
                self.path.unlink(missing_ok=True)
            else:
                self.path.parent.mkdir(parents=True,exist_ok=True)
                temporary=self.path.with_suffix('.tmp')
                temporary.write_text(json.dumps(data),'utf8')
                temporary.replace(self.path)
            return True
        except OSError:
            return False
