"""Pinned GM062 advisory authority. It cannot grant a numerical lease."""
import hashlib
import json
from pathlib import Path
from .intent import normalize, need, digest
from ..cpu_replay.contract import ROOT

E = None
W = None
SCHEMA = 'cpu-application-execution-v6'


def load():
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def applies(request):
    return False


def scope(request):
    r=normalize(request);q=load()
    if not applies(r):return 'ESTIMATE_ONLY_INPUT_OR_OPERATION_UNQUALIFIED'
    case=q['requests'][r['quality']]
    # Preferences/user caps may differ; mathematical input and recipe may not.
    keys=('schema','quality','operation','source','reference','recipe','output')
    if any(r[k]!=case[k] for k in keys):return 'INPUT_OR_RECIPE_MISMATCH'
    return 'FIXED_REPLAY_MODEL_UNCERTIFIED'


def context(plan,workspace):
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def check_context(c):
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def admit(c,stage='native_start',*,snapshot=None,now=None):
    """All v6 entry points terminate here before old floors or allocation.

    There is intentionally no dormant route to a v5 worker. A later certified
    candidate needs a new pinned authority and execution implementation.
    """
    from .resource_policy_v3 import evaluate
    from .memory_snapshot import collect
    p=check_context(c)
    facts=collect(c['workspace']) if snapshot is None else snapshot
    row=evaluate(p['request'],facts,stage,now=now,model=p['allocation_model'])
    need(row['resource_feasible'] is True,'RESOURCE_NOT_READY',str(row))
    need(scope(p['request'])=='FIXED_REPLAY_MODEL_UNCERTIFIED','RESOURCE_V3_SCOPE_UNQUALIFIED')
    need(row['model_certified'] and row['target_fits'],'RESOURCE_V3_MODEL_UNQUALIFIED',str(row))
    # No observed/calibrated numeric success was issued under this negative
    # candidate. This is not a switch that a user-authored JSON can enable.
    need(False,'RESOURCE_V3_EXECUTION_NOT_QUALIFIED')

