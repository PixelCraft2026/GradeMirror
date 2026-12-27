"""Durable operation accounting for the portable application."""
import json, os, time
from pathlib import Path
from ..common import atomic_json, strict_load, GMError
from ..store import locked


def append(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a',encoding='utf-8') as f:
        f.write(json.dumps(value,separators=(',',':'),allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())


def qualification(kind,label,counts):
    if os.environ.get("GM021_QUALIFICATION_ROOT"):
        raise GMError("QUALIFICATION_ROOT_INVALID", "Test mode unavailable", 7)


def start(label,count=1):qualification('starts',label,dict(count=count))


def science(path,label,**counts):
    qualification('science',label,counts)
    append(Path(path)/'science-reservations.jsonl',dict(label=label,counts=counts,wall=time.time(),monotonic=time.monotonic()))


def progress(path,stage,**values):
    from .resource_journal import publish_progress
    from ..light.runtime import operation
    if operation() is not None:
        values["gm066_monotonic"]=time.monotonic()
    publish_progress(path,dict(detail_stage=stage,wall=time.time(),**values))
