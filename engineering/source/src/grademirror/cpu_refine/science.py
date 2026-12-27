"""New reservations are independent, prepaid, never refunded or made UNKNOWN=0."""
import json
import os
import time
from pathlib import Path
from ..common import atomic_json,canonical_json,strict_load
from ..store import locked
from ..cpu_replay.contract import need,verify,binding
from .contract import E,context,ROOT


def initial():
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def conditional(c,rows):
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def independent_cold(c,rows):
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def reserve(path,spec):
    raise PermissionError('Private test fixtures are unavailable in this distribution')


def host_count(host,delta):
    c=host.context;b=c['science'];frame=c['phase']=='frame'
    caps=dict(source_decode=b['source_decode'],reference_decode=b['reference_decode'],source_copy=1,
        R0_render=b['R0_render'],forward=b['Field_forward'],CPU256_service=1 if b['scalar_LLF_footprints'] else 0,
        qualification_quantization=b['full_quantization'],preview=b['native_preview'],preview_JPG=b['preview_JPG'],
        native_JPG_encode=b['JPG_encode'],native_JPG_full_readback=b['JPG_readback'])
    if frame:
        caps.update(qualification_quantization=6,preview=0,preview_JPG=0,native_JPG_encode=0,native_JPG_full_readback=0)
    for key,value in delta.items():
        need(type(value) is int and value>=0 and (key in host.counts or key in ('reference_decode',)),'REFINE_COUNT_FIELD')
        need(key not in caps or host.counts.get(key,0)+value<=caps[key],'REFINE_HOST_CAP:'+key)
        host.counts[key]=host.counts.get(key,0)+value
    atomic_json(host.session/'io-counts.json',host.counts)
