"""Strict input identities; algorithm capability does not grant execution scope."""
import math
from pathlib import Path
from ..cpu_r0_render.contract import (
    bounded,canonical,digest,file_hash,fields,loads,need,RenderError,SETTINGS,
    PYTHON,PYTHON_LAUNCHER_SHA256,PYTHON_BASE_SHA256)
from ..independent_r0.profile import RUNTIME,MATH_SHA256,PROFILE_ID,PROFILE_CONTRACT_SHA256,CORE_SHA256

BACKEND_ID='r0-cpu-render-v2'
REQUEST='cpu-r0-render-request-v2';RECEIPT='cpu-r0-render-receipt-v2'
SCOPE='gm047-four-case-migration-20261029-v1'
ROOT=Path(__file__).resolve().parents[4]
CASES=('B','H1','H2','M1')
MAX_SOURCE=4*1024**2;MAX_FILE=8*1024**2

def binding(path):
    p=Path(path).resolve();return dict(path=p.as_posix(),bytes=p.stat().st_size,sha256=file_hash(p))

def bound_file(value,cap=MAX_FILE):
    fields(value,('path','bytes','sha256'))
    need(type(value['path'])is str and Path(value['path']).is_absolute(),'CPU_V2_FILE_PATH')
    need(type(value['bytes'])is int and 0<value['bytes']<=cap,'CPU_V2_FILE_QUOTA')
    h=value['sha256'];need(type(h)is str and len(h)==64 and all(c in '0123456789abcdef'for c in h),'CPU_V2_HASH')
    from grademirror.common import reject_reparse
    p=Path(value['path']);reject_reparse(p)
    need(binding(p)==value,'CPU_V2_FILE_IDENTITY');return p

def implementation():
    need(False, 'CPU_V2_D01_REQUIRED')

def identity(value):
    fields(value,('file_sha256','file_size_bytes','pixel_sha256','shape','dtype','bit_depth'))
    shape=value['shape'];dtype=value['dtype']
    need(type(shape)is list and len(shape)==3 and all(type(n)is int and n>0 for n in shape)and shape[2]==3,'CPU_V2_SOURCE_SHAPE')
    need(dtype in ('uint8','uint16','float32')and type(value['bit_depth'])is int and value['bit_depth']=={'uint8':8,'uint16':16,'float32':32}[dtype],'CPU_V2_SOURCE_DTYPE')
    need(type(value['file_size_bytes'])is int and 0<value['file_size_bytes']<=MAX_FILE,'CPU_V2_SOURCE_FILE_QUOTA')
    need(shape[0]<=513 and shape[1]<=517 and math.prod(shape)*value['bit_depth']//8<=MAX_SOURCE,'CPU_V2_SOURCE_QUOTA')
    for key in ('file_sha256','pixel_sha256'):
        h=value[key];need(type(h)is str and len(h)==64 and all(c in '0123456789abcdef'for c in h),'CPU_V2_HASH')

def adoption(value):
    need(False, 'CPU_V2_D01_REQUIRED')

def manifest(value):
    need(False, 'CPU_V2_D01_REQUIRED')

def validate_request(value):
    need(False, 'CPU_V2_D01_REQUIRED')
