"""Identity and scope validation for the two frozen three-update CPU pairs."""
from pathlib import Path
from ..cpu_r0_render.contract import canonical,digest,file_hash,loads,bounded,fields,need,RenderError,PYTHON,PYTHON_LAUNCHER_SHA256,PYTHON_BASE_SHA256
from ..independent_r0.profile import PROFILE_ID,PROFILE_CONTRACT_SHA256,CORE_SHA256,MATH_SHA256,RUNTIME
from ..profiles import settings_for,normalization

BACKEND_ID='r0-cpu-fit-v1';REQUEST='cpu-r0-fit-request-v1';RECEIPT='cpu-r0-fit-receipt-v1'
SCOPE='gm048-fixed-small-first-fit-20261029-v1'
ROOT=Path(__file__).resolve().parents[4]
CASES={'F1':[13,17,3],'F2':[33,47,3]}

def binding(path):
    p=Path(path).resolve();return dict(path=p.as_posix(),bytes=p.stat().st_size,sha256=file_hash(p))
def bound_file(b,cap=1024**2):
    fields(b,('path','bytes','sha256'));need(type(b['path'])is str and Path(b['path']).is_absolute(),'CPU_FIT_FILE_PATH')
    need(type(b['bytes'])is int and 0<b['bytes']<=cap,'CPU_FIT_FILE_QUOTA')
    need(type(b['sha256'])is str and len(b['sha256'])==64 and all(x in '0123456789abcdef'for x in b['sha256']),'CPU_FIT_HASH')
    from grademirror.common import reject_reparse
    p=Path(b['path']);reject_reparse(p);need(binding(p)==b,'CPU_FIT_FILE_IDENTITY');return p
def implementation():
    raise PermissionError('Private test fixtures are unavailable in this distribution')
def validate_request(request):
    raise PermissionError('Private test fixtures are unavailable in this distribution')
