"""Resource admission for new stages. Private qualification is disabled."""
import os, time
from pathlib import Path
from ..common import GMError
from ..hybrid_replay.audit import append


SCIENCE_CAPS=dict(R0_fits=1,optimizer_updates=1000,backward_updates=1000,training_forwards=2001,
    model_forward_batches=2281,R0_renders=2,trained_R0_loads=1,source_decodes=2,reference_decodes=1,
    H64_builds=1,T64_normalizations=1,P3_solvers=1,scalar_CG=3,CPU_range_discoveries=1,CPU_global_scans=2,
    scalar_LLF_footprints=168,remap_pyramids=18088,D_calls=127792,U_calls=254408,scalar_compositions=84,
    P3_scalar_evaluations=676972800,base_remap_pixels=82322022912,qualification_quantization_passes=12,
    extra_internal_quantization=2,preview_generations=16,preview_JPG=6,export_requests=4,host_export_commands=2,native_JPG_encodes=2,
    native_export_full_readbacks=2,header_probe_calls=12)

def qualification(kind, label, counts):
    raise GMError("QUALIFICATION_ROOT_INVALID", "Test mode unavailable", 7)


def record_launch(label, argv, cwd):
    if os.environ.get("GM021_QUALIFICATION_ROOT"):
        qualification("starts", label, {})


def bridge(path, stage):
    if os.environ.get("GM021_QUALIFICATION_ROOT"):
        qualification("bridge", stage, {})


def admit(path,plan,stage,*,qualification=False,cancelled=lambda:False):
    from ..resource_execution.admission import recheck
    recheck(path,stage)
    from ..hybrid_replay.resources import memory
    required=plan['capacities'][stage];physical=required['additional_bytes']+plan['capacities']['physical_margin']
    commit=required['minimum_commit_headroom']
    from ..light.resources import mixed_stage
    physical,commit=mixed_stage(plan,stage,physical,commit)
    if qualification:physical=max(physical,6*1024**3);commit=max(commit,16*1024**3)
    for attempt in range(3):
        if cancelled():raise GMError('CANCELLED','Before new-stage allocation',8)
        try:
            now=memory();valid=all(type(now.get(k))is int and now[k]>=0 for k in ('available','commit_headroom'))
            row=dict(stage=stage,attempt=attempt,complete=valid,wall=time.time(),required_physical=physical,required_commit=commit,**now)
        except (OSError,ValueError,GMError)as exc:valid=False;row=dict(stage=stage,attempt=attempt,complete=False,wall=time.time(),error=str(exc))
        append(Path(path)/'resource-admission.jsonl',row)
        if valid:break
        if attempt<2:time.sleep(.02)
    if not valid:raise GMError('CRITICAL_UNKNOWN','New stage RAM/commit unknown after bounded raw attempts',5)
    if now['available']<physical or now['commit_headroom']<commit:raise GMError('HYBRID_FIT_STAGE_RESOURCE_INSUFFICIENT',stage,5)
    return now
