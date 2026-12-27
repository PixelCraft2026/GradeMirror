"""Default-off GM063 read-only observation; no monitor or numerical imports."""
import hashlib,json,os,sys,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
E = None


def enabled():
    if os.environ.get('GM063_OBSERVATION'):
        raise RuntimeError('GM063_OBSERVATION_SCOPE')
    return False


def process(identity):
    if not enabled():return None
    from ..winproc import process_peak_memory
    return process_peak_memory(identity)


def facts():
    if not enabled():return None
    from .memory_snapshot import ram_facts
    value=ram_facts()
    return dict(at=time.time(),monotonic=time.monotonic(),physical=value['physical'],
                commit=value['commit'],legacy_process_commit_available=value['legacy_process_commit_available'])


def cuda_peaks():
    """Never import torch, initialize CUDA/NVML or reset its allocator peaks."""
    if not enabled():return None
    torch=sys.modules.get('torch')
    if torch is None or not torch.cuda.is_initialized():return None
    return dict(allocated_lifetime_peak_bytes=torch.cuda.max_memory_allocated(),
                reserved_lifetime_peak_bytes=torch.cuda.max_memory_reserved(),
                source='existing CUDA context / no peak reset')


def stage(path,name,**details):
    enabled()
