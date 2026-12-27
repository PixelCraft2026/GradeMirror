"""Header qualification shared by desktop intake and the public new-pair API."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
from contextlib import contextmanager
from contextvars import ContextVar

from .common import GMError
from .gm003_supervisor import IO_PY, ROOT
from .image_limits import pair_aspect_matches, training_grid

_import_headers = ContextVar("desktop_import_headers", default=None)


@contextmanager
def import_headers():
    """Share the verified header with the caller doing this particular import."""
    headers = []
    token = _import_headers.set(headers)
    try:
        yield headers
    finally:
        _import_headers.reset(token)


def inspect_photos(*paths: Path) -> list[dict]:
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        resolved=tuple(Path(p).resolve(strict=True) for p in paths)
        argv=[str(IO_PY), "-B", str(ROOT / "tools/gm_photo_probe.py"), *map(str,resolved)]
        from .light.runtime import headers_scope, worker, data_root
        capability=headers_scope()
        if capability is not None:
            argv,env=worker("headers",resolved,data_root(),value=capability)
        from .light.runtime import portable_gpu_console_free
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if capability is not None and portable_gpu_console_free():
            from .winproc import DETACHED_PROCESS
            flags = DETACHED_PROCESS
        result = subprocess.run(argv, cwd=ROOT, env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=40, creationflags=flags)
        payload = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise GMError("IMAGE_INSPECTION_FAILED", str(exc), 3) from exc
    if result.returncode != 0 or payload.get("ok") is not True:
        raise GMError(payload.get("error", "IMAGE_INSPECTION_FAILED"),
                      payload.get("message", payload.get("error", "图片检查失败")), 3)
    photos = payload["photos"]
    for info in photos:
        w, h = info["width"], info["height"]
        from .preview.startup_fixture import allowed as startup_fixture
        if max(w, h) < 512 and not startup_fixture(info):
            raise GMError("IMAGE_TOO_SMALL", f"图片 {w} × {h}，最长边至少需要 512 像素", 3)
        info["training_grid"] = list(training_grid(w, h))
    observed = _import_headers.get()
    if observed is not None:
        observed.extend(photos)
    return photos


_pair_headers = ContextVar("current_gpu_pair_headers", default=None)


@contextmanager
def reuse_pair_headers(plan, original, target):
    """Only pass a fresh pair from this in-process desktop dispatch."""
    from copy import deepcopy
    token = _pair_headers.set((plan, deepcopy((original, target))))
    try:
        yield
    finally:
        _pair_headers.reset(token)


def _take_pair(source, reference):
    current = _pair_headers.get()
    if current is None:
        return None
    _pair_headers.set(None)
    from .light.runtime import operation
    from .common import reject_reparse, sha_file
    plan, pair = current
    if operation() is not plan or plan.get("selection", {}).get("backend") != "gpu":
        return None
    for name, raw, info in zip(("source", "reference"), (source, reference), pair):
        path = Path(raw).resolve(strict=True)
        if str(path) != info.get("path") or info != plan.get(name):
            return None
        reject_reparse(Path(raw))
        if path.stat().st_size != info["bytes"] or sha_file(path) != info["sha256"]:
            raise GMError("INPUT_IDENTITY_MISMATCH", name, 3)
    return pair


def inspect_pair(source: Path, reference: Path) -> tuple[dict, dict]:
    original, target = _take_pair(source, reference) or inspect_photos(source, reference)
    if not pair_aspect_matches((original["width"], original["height"]),
                               (target["width"], target["height"])):
        raise GMError("PAIR_ASPECT_RATIO_MISMATCH",
            f"原图 {original['width']} × {original['height']}，参考图 "
            f"{target['width']} × {target['height']}。请使用同一张照片、相同构图比例的参考图。", 3)
    return original, target
