"""Only the frozen engineering factory can authorize small-frame controls."""
from pathlib import Path
from ..common import strict_load
from ..cpu_replay.contract import ROOT,binding,verify
from .build import current_closure as executor_closure
from .intent import need,normalize
GM058_FIXTURE_FACTORY = None


def factory_for(manifest):
    need(False, "EXECUTION_NOT_QUALIFIED")


def used_assets(q,r):
    paths={Path(r['source']['file']['path']).resolve()}
    if r['reference'] is not None:paths.add(Path(r['reference']['file']['path']).resolve())
    if r['operation']=='fit':paths.add(Path(q['parameter_file']).resolve())
    if r['operation'] in ('fit','refine') and r['quality']=='fine':paths.add(Path(q['b_file']).resolve())
    table={Path(row['path']).resolve():row for row in q['assets']}
    need(len(table)==len(q['assets']) and paths<=set(table),'QUALIFICATION_ASSETS')
    return [table[p] for p in sorted(paths)]

def authorize(manifest,request,*,cleanup=False):
    from .portable_contract import pointer as portable_pointer
    if portable_pointer(manifest):
        from .portable_contract import authorize as portable_authorize
        return portable_authorize(manifest,request,cleanup=cleanup)
    from .calibration_contract import pointer as calibration_pointer,authorize as calibration_authorize
    if calibration_pointer(manifest):return calibration_authorize(manifest,request,cleanup=cleanup)
    from .independent_contract import pointer as independent_pointer,authorize as independent_authorize
    if independent_pointer(manifest):return independent_authorize(manifest,request,cleanup=cleanup)
    from .first_contract import pointer as first_pointer,authorize as first_authorize
    if first_pointer(manifest):return first_authorize(manifest,request,cleanup=cleanup)
    from .native_contract import pointer,authorize as native_authorize
    if manifest is not None and pointer(manifest):return native_authorize(manifest,request,cleanup=cleanup)
    need(False, 'EXECUTION_NOT_QUALIFIED')
