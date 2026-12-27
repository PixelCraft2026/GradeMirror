"""Fixed real-pair qualification, independently versioned from all old GPU/CPU scopes."""
from pathlib import Path
from ..cpu_r0_render.contract import canonical,digest,file_hash,loads,bounded,fields,need,PYTHON,PYTHON_LAUNCHER_SHA256,PYTHON_BASE_SHA256
from ..independent_r0.profile import PROFILE_ID,PROFILE_CONTRACT_SHA256,CORE_SHA256,MATH_SHA256,RUNTIME
from ..profiles import settings_for,normalization

ROOT=Path(__file__).resolve().parents[4]
I = None
BACKEND='r0-cpu-image-v1';RECIPE='cpu-r0-image-recipe-v1';SCOPE='gm049-fixed-group15-cpu-fast-20261029-v1'
FLAGS=dict(CPU_QUALIFIED=False,AUTO_SELECTION=False,PRODUCTION_ACTIVATION=False,D01_extended=False)

def binding(p):
    p=Path(p).resolve();return dict(path=p.as_posix(),bytes=p.stat().st_size,sha256=file_hash(p))

def bound_file(b,cap=16*1024**2):
    fields(b,('path','bytes','sha256'));need(type(b['path'])is str and Path(b['path']).is_absolute(),'CPU_IMAGE_FILE_PATH')
    need(type(b['bytes'])is int and 0<b['bytes']<=cap and type(b['sha256'])is str and len(b['sha256'])==64 and all(x in '0123456789abcdef'for x in b['sha256']),'CPU_IMAGE_FILE_SCHEMA')
    from grademirror.common import reject_reparse
    p=Path(b['path']);reject_reparse(p);need(binding(p)==b,'CPU_IMAGE_FILE_CHANGED');return p

def fixed_cases():
    raise PermissionError('Private test fixtures are unavailable in this distribution')

def settings(case):
    v=settings_for(PROFILE_ID,fixed_cases()[case]['training_shape'][:2]);return {**v,'updates':3}if case=='small'else v

def implementation():
    raise PermissionError('Private test fixtures are unavailable in this distribution')

def manifest_check(b):
    raise PermissionError('Private test fixtures are unavailable in this distribution')

def validate_request(r,operation):
    raise PermissionError('Private test fixtures are unavailable in this distribution')
