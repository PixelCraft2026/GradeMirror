"""Exact E54 authority; independent from the historical fixed E53 domain."""
import os
from pathlib import Path
from ..common import strict_load, writable_path
from ..cpu_replay.contract import ROOT, BACKEND, FLAGS, need, binding, verify, executor_closure

E = None
W = None
FIELDS={'schema','id','phase','mode','TEST_ONLY','metadata_only','executor_build','runtime','interpreters',
        'source','reference','source_identity','reference_identity','settings','profile','color_policy',
        'output_root','evidence_root','pool_root','bundle','parent_bundle','science','flags','lease_seconds',
        'request_seconds','prepared_clock_shift','fault_point','fault_action','pause_at','force_grace_seconds'}
FAULTS={'','before_startup','after_claim','after_mkdir','after_spec','before_owner','owner_created',
        'prepared','before_commit','after_commit','before_success','release_pending','proof_written',
        'pool_freed','bundle_before_complete','bundle_after_complete','cleanup_once','before_LLF'}


def load(path,*,cleanup=False):
    need(False, 'REFINE_CONTEXT_POINTER')


def context(spec,*,cleanup=False):
    sem=spec.get('semantics',spec);verify(sem['instance_context']);c=load(sem['instance_context']['path'],cleanup=cleanup)
    need(sem.get('cpu_refine') is True and sem['mode']=='fine' and
         sem['executor_build']==c['executor_build']['sha256'] and sem['output_root']==c['output_root'] and
         sem['source_sha256']==c['source']['sha256'] and sem.get('TEST_ONLY',False)==c['TEST_ONLY'],
         'REFINE_SESSION_CONTEXT')
    return c


def destination(value,c):
    path=writable_path(Path(value));need(path.is_absolute() and path.resolve().is_relative_to(Path(c['output_root'])),
                                      'REFINE_OUTPUT_SCOPE');return path


def validate_source(source,c):
    need(Path(source).is_absolute(),'REFINE_SOURCE_ABSOLUTE',exit_code=2)
    actual=binding(source)
    need((actual['bytes'],actual['sha256'])==(c['source']['bytes'],c['source']['sha256']),'REFINE_SOURCE_CHANGED')
    return actual
