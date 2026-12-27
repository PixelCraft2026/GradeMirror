"""Frozen TEST_ONLY guard/diagnostic controls, never a public submit operation."""
from pathlib import Path
from ..common import strict_load,atomic_json
from .intent import need

def run(c,args):
    raise PermissionError('Private test fixtures are unavailable in this distribution')
