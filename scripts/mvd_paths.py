"""Portable, read-only configuration resolution. No machine-specific paths."""
import os,json,pathlib,shutil
SKILL=pathlib.Path(__file__).resolve().parents[1]
def config():
 p=pathlib.Path(os.environ.get('MVD_CONFIG',str(pathlib.Path.cwd()/'.mvd/config.json'))).expanduser()
 if not p.exists():return {},p.parent.parent
 d=json.loads(p.read_text(encoding='utf-8-sig'))
 if not isinstance(d,dict):raise ValueError('MVD config must be a JSON object')
 return d,p.parent.parent
def resolve(key,env,default=None):
 d,base=config();value=os.environ.get(env) or d.get(key) or default
 if value is None:return None
 p=pathlib.Path(os.path.expandvars(str(value))).expanduser()
 return p.resolve() if p.is_absolute() else (base/p).resolve()
def models_dir():return resolve('models_dir','MVD_MODELS',str(pathlib.Path.home()/'.cache/motion-video-director/models'))
def bundled_sfx_library():return SKILL/'sound-effects'
def sfx_library():
 """MVD_SFX_LIBRARY -> config sfx_library -> project assets/sfx (only if it has its own catalog.json) -> bundled library."""
 configured=resolve('sfx_library','MVD_SFX_LIBRARY')
 if configured:return configured
 project=pathlib.Path.cwd()/'assets/sfx'
 return project.resolve() if (project/'catalog.json').is_file() else bundled_sfx_library()
def executable(name):
 d,_=config();override=os.environ.get('MVD_'+name.upper()) or d.get(name)
 if override:
  candidate=resolve(name,'MVD_'+name.upper())
  if candidate.is_file():return str(candidate)
  return shutil.which(str(override))
 return shutil.which(name)
