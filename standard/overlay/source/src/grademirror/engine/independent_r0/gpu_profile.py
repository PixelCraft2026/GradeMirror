"""Standard GPU contract derived from the original settings and pinned math."""
from .profile import (CORE_SHA256, PROFILE_ID, PRODUCTION_QUALIFIED, RECIPE_SCHEMA_VERSION,
                      FIT_CONTRACT, SETTINGS, PARAMETER_SHAPES, MATH_SHA256, DONOR_SHA256,
                      IO_CONTRACT, RUNTIME as ORIGIN)
from ...light.gpu_bundle import TORCH
import hashlib, json
RUNTIME = dict(ORIGIN, torch=TORCH)
PROFILE_CONTRACT_SHA256 = hashlib.sha256(json.dumps(dict(
    profile_id=PROFILE_ID, settings=SETTINGS, math=MATH_SHA256, donor=DONOR_SHA256,
    runtime=RUNTIME, io=IO_CONTRACT, internal_color="CIELAB_D65_normalized",
    output="gamma-encoded-sRGB-float32"), sort_keys=True, separators=(",",":"),
    ensure_ascii=False).encode()).hexdigest()
