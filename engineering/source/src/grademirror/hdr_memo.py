"""One optional, Windows-user protected auxiliary JPEG for reopening an HDR result."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import tempfile

from .common import GMError, reject_reparse


class _Blob(C.Structure):
    _fields_ = [("size", C.c_uint32), ("data", C.c_void_p)]


def _protect(data, *, decrypt=False):
    # Never use the machine-wide scope. Failure is just a cache miss.
    from .light.system import windows_root
    lib = C.WinDLL(str(windows_root()/"System32/crypt32.dll"), use_last_error=True)
    fn = lib.CryptUnprotectData if decrypt else lib.CryptProtectData
    fn.argtypes = [C.POINTER(_Blob), C.c_void_p, C.c_void_p, C.c_void_p,
                   C.c_void_p, C.c_uint32, C.POINTER(_Blob)]
    fn.restype = C.c_int
    free = C.WinDLL("kernel32").LocalFree
    free.argtypes = [C.c_void_p]
    free.restype = C.c_void_p
    src = _Blob(len(data), C.cast(C.c_char_p(data), C.c_void_p))
    dest = _Blob()
    if not fn(C.byref(src), None, None, None, None, 1, C.byref(dest)):  # UI_FORBIDDEN
        raise C.WinError(C.get_last_error())
    try:
        return C.string_at(dest.data, dest.size)
    finally:
        free(dest.data)


def _identity(key):
    from .light.system import manifest
    from .common import canonical_json
    package = manifest()
    source, shape, dtype, rgb, icc = key
    payload = [package["build"]["sha256"], package["files"]["models/gmnet/G_realworld.pth"]["sha256"],
               source, shape, dtype, rgb.hex(), icc.hex() if icc is not None else None]
    return hashlib.sha256(canonical_json(payload)).digest()


def load(path, key, limit):
    try:
        reject_reparse(path)
        if not path.is_file() or not 0 < path.stat().st_size <= limit + 4096:
            return None
        identity = _identity(key)
        with path.open("rb") as stream:
            if stream.read(32) != identity:
                return None
            data = stream.read(limit + 4097)
        if len(data) > limit + 4096:
            return None
        raw = _protect(data, decrypt=True)
        if (raw[:32] == identity and len(raw) <= limit + 64 and
                raw[64:66] == b"\xff\xd8" and raw.endswith(b"\xff\xd9") and
                raw[32:64] == hashlib.sha256(memoryview(raw)[64:]).digest()):
            return raw[64:]
    except (GMError, OSError, MemoryError, ValueError, AttributeError):
        pass
    return None


def save(path, key, tail):
    try:
        reject_reparse(path)
        identity = _identity(key)
        protected = _protect(identity + hashlib.sha256(tail).digest() + tail)
        fd, name = tempfile.mkstemp(prefix=".gain-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(identity)
                stream.write(protected)
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
    except (GMError, OSError, MemoryError, ValueError, AttributeError):
        pass
