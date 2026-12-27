"""Standard-library, frozen instance authority for first fit and generated replay."""
import os
import contextvars
from contextlib import contextmanager
from pathlib import Path
from ..common import strict_load, writable_path
from ..cpu_replay.contract import ROOT, BACKEND, FLAGS, need, digest, binding, verify, executor_closure

E = None
W = None
FIELDS = {'schema', 'id', 'phase', 'mode', 'TEST_ONLY', 'metadata_only', 'executor_build',
          'runtime', 'interpreters', 'source', 'reference', 'source_identity', 'reference_identity',
          'settings', 'profile', 'color_policy', 'output_root', 'evidence_root', 'pool_root',
          'bundle', 'science', 'flags', 'lease_seconds', 'request_seconds', 'prepared_clock_shift',
          'fault_point', 'fault_action', 'pause_at', 'force_grace_seconds', 'cancel_after_updates'}
TEST_FAULTS = {'', 'before_startup', 'after_claim', 'after_mkdir', 'after_spec', 'before_owner',
               'owner_created', 'prepared', 'before_commit', 'after_commit', 'before_success',
               'release_pending', 'proof_written', 'pool_freed', 'bundle_before_complete',
               'bundle_after_complete', 'cleanup_once'}
_active = contextvars.ContextVar('cpu_first_fit_instance', default=None)


@contextmanager
def active(manifest, *, cleanup=False):
    value = load(manifest,cleanup=cleanup)
    token = _active.set(value)
    try:
        if value.get('schema')=='cpu-application-execution-v4':
            from ..adaptive_execution.first_residency import scope
            with scope(value):yield value
        else:yield value
    finally:
        _active.reset(token)


def load(path, *, cleanup=False):
    path = Path(path).resolve()
    if path.parent.name=='contexts' and path.parent.parent.name=='.adaptive':
        from ..adaptive_execution.context import load as application_load
        return application_load(path,cleanup=cleanup)
    need(False, 'FIRST_FIT_MANIFEST_POINTER')


def selected(*, cleanup=False):
    current = _active.get()
    if current is not None:
        return current
    value = os.environ.get('GM055_CONTEXT') or os.environ.get('GM054_CONTEXT') or os.environ.get('GM053_CONTEXT')
    return load(value, cleanup=cleanup) if value else None


def context(spec, *, cleanup=False):
    sem = spec.get('semantics', spec)
    if 'preview_version' in sem:
        from ..preview.contract import context as preview_context
        return preview_context(spec, cleanup=cleanup)
    if sem.get('adaptive_application') is True:
        from ..adaptive_execution.context import context as application_context
        return application_context(spec,cleanup=cleanup)
    if sem.get('cpu_refine') is True:
        from ..cpu_refine.contract import context as refine_context
        return refine_context(spec,cleanup=cleanup)
    item = sem['instance_context']
    verify(item)
    c = load(item['path'], cleanup=cleanup)
    need(sem['executor_build'] == c['executor_build']['sha256'] and sem['mode'] == 'fast' and
         sem['output_root'] == c['output_root'] and sem['source_sha256'] == c['source']['sha256'] and
         sem.get('TEST_ONLY', False) == c['TEST_ONLY'], 'FIRST_FIT_SESSION_CONTEXT')
    return c


def validate_source(source, c):
    need(Path(source).is_absolute(), 'SOURCE_ABSOLUTE', exit_code=2)
    got = binding(source)
    need((got['bytes'], got['sha256']) == (c['source']['bytes'], c['source']['sha256']), 'FIRST_FIT_SOURCE_CHANGED')
    return got


def destination(value, c):
    p = writable_path(Path(value))
    need(p.is_absolute() and p.resolve().is_relative_to(Path(c['output_root'])), 'FIRST_FIT_OUTPUT_SCOPE')
    return p


def check_session(session):
    s = strict_load(Path(session) / 'session-spec.json')
    operation = strict_load(Path(session).parent / 'spec.json')
    need(s['backend_id'] == BACKEND and s['operation_path'] == str(Path(session).parent) and
         all(s[k] == operation[k] for k in ('job_id', 'attempt_id', 'semantics')), 'FIRST_FIT_WORKER_OPERATION')
    c = context(s)
    need(s['execution'] == c, 'FIRST_FIT_WORKER_TICKET')
    validate_source(s['semantics']['source_path'], c)
    return s
