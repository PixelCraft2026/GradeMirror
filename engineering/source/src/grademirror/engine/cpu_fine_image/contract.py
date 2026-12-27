"""Strict fixed-domain binding; no implicit fit, migration or device selection."""
import hashlib,json,math
from pathlib import Path
from ...common import strict_load,sha_file,canonical_json,writable_path,reject_reparse
ROOT=Path(__file__).resolve().parents[4]
I = None
W = None
BACKEND='cpu-fine-image-v1';RECIPE='cpu-fine-image-recipe-v1'
def need(ok,code):
    if not ok:raise ValueError(code)
def digest(value):return hashlib.sha256(canonical_json(value)).hexdigest()
def binding(path):
    p=Path(path).resolve();return dict(path=p.as_posix(),bytes=p.stat().st_size,sha256=sha_file(p))
def verify(b):
    need(type(b)is dict and set(b)=={'path','bytes','sha256'},'BINDING_FIELDS')
    need(type(b['bytes'])is int and b['bytes']>=0 and type(b['path'])is str and Path(b['path']).is_absolute(),'BINDING_TYPES')
    need(binding(b['path'])==b,'BINDING_CHANGED:'+b['path']);return b
def implementation():
    files=[]
    for p in (ROOT/'src/grademirror').rglob('*.py'):
        # Bind all actual product dependencies, including the newly added thin layer.
        files.append(binding(p))
    files.append(binding(ROOT/'tools/gm008_solver_worker.py'));files.append(binding(ROOT/'tools/gm050_stage_worker.py'))
    files.sort(key=lambda b:b['path']);return dict(backend_id=BACKEND,sha256=digest(files),files=files)
def fixed():
    raise PermissionError('Private test fixtures are unavailable in this distribution')
def seed_binding():
    row=fixed()
    for b in row['fast_seed'].values():verify(b)
    return dict(files=row['fast_seed'],recipe_sha256=row['fast_recipe_sha256'],parameter_sha256=row['fast_parameter_sha256'],backend_sha256=row['fast_backend_sha256'])
def output(path):
    raise PermissionError('Private test fixtures are unavailable in this distribution')
def validate(request,operation):
    raise PermissionError('Private test fixtures are unavailable in this distribution')
def service_budget(shape,ranges,rows,*,cancel=False):
    from ..cpu_postprocess.geometry import plan
    h,w,_=shape;s=plan(h,w,rows);s=s[:1]if cancel else s;n=len(s);anchors=sum(x['count']for x in ranges)
    need(all(type(x['count'])is int and 2<=x['count']<=257 for x in ranges),'FINE_RANGE_CAP')
    return dict(scalar_LLF_footprints=6*n,remap_pyramids=2*n*anchors,D_calls=14*n*(anchors+3),U_calls=2*n*(14*anchors+21),P3_scalar_evaluations=3*h*w+3*sum((x.gaussian[0][1]-x.gaussian[0][0])*w for x in s))
