"""GM063 fixed24MP measurement capability; no expansion of old tickets."""
from pathlib import Path
from ..common import strict_load as _strict_load,reject_reparse

def strict_load(path):
    return _strict_load(Path(path))
from ..cpu_replay.contract import ROOT,FLAGS,RESOURCE_ENVELOPE,binding,verify,need

E = None
W = None
I = None
TASK_SHA='3f8e2b7a70eeeb30ddc69f2dcf88ca33ac01bfc555614ffab6a86a13556c7860'


def pointer(path):
    return False


def measurement(c):
    return bool(c and isinstance(c,dict) and pointer(c.get('qualification',{}).get('path')))


def authorize(path,request,*,cleanup=False):
    need(False, 'GM063_QUALIFICATION_POINTER')


def expected_tiles(c,legacy=140):
    from .portable_contract import enabled as portable_enabled
    if portable_enabled(c):
        from .portable_contract import expected_tiles as portable_tiles
        return portable_tiles(c)
    if not measurement(c):return legacy
    need(c['source_identity']['shape']==[6000,4000,3],'GM063_TILE_INPUT')
    return 96


def validate_parent(pkg,q,m):
    need(Path(pkg['directory']).resolve().is_relative_to(W) and
         (m['bundle_id'],m['math_id'],m['version'])==tuple(pkg[k]for k in('bundle_id','math_id','version')),
         'GM063_PARENT_IDENTITY')
    need(m['provenance']['TEST_ONLY'] is False and
         m['mathematical']['inputs']==dict(source_identity=q['source_identity'],reference_identity=q['reference_identity']) and
         m['mathematical']['settings']==q['settings'],'GM063_PARENT_INPUT_AND_MATH')
    for item in pkg['files']:verify(item)
    proof=pkg['producer']
    for item in proof.values():verify(item)
    wait=strict_load(proof['root_wait']['path'])
    need(all(wait[k] is True for k in('actual_root_wait','actual_all_wait','tree_empty','exact')) and wait['root_exit']==0,
         'GM063_PARENT_ACTUAL_EXIT')
    result=strict_load(proof['compute']['path'])
    need(result['status']=='COMPLETE' and result['source_pixel_sha256']==q['source_identity']['pixel_sha256'],'GM063_PARENT_REAL_COMPUTE')
    reclaim=strict_load(proof['reclaim']['path'])
    need(reclaim['actual_wait'] is True and reclaim['tree_empty'] is True and reclaim['identities'] and
         all(x['exited'] is True for x in reclaim['identities']),'GM063_PARENT_RECLAIM')
    return True


def recipe_scope(c,spec,directory,m):
    q=authorize(c['qualification']['path'],c['request'],cleanup=True)
    need(Path(directory).resolve()==Path(c['bundle']).resolve()==Path(spec['semantics']['bundle_directory']).resolve(),
         'GM063_RESULT_DIRECTORY')
    need(m['mathematical']['inputs']==dict(source_identity=c['source_identity'],reference_identity=c['reference_identity']) and
         m['mathematical']['settings']==c['settings'] and m['provenance']['TEST_ONLY'] is False,'GM063_RESULT_INPUTS')
    if c['request']['operation']=='replay':return validate_parent(q['parent_package'],q,m)
    need(m['producer_build']==c['executor_build'] and all(m['provenance'][k]==spec[k]for k in('job_id','attempt_id')) and
         m['version']==(2 if c['phase']=='fit' else 3),'GM063_RESULT_PRODUCER')
    return True
