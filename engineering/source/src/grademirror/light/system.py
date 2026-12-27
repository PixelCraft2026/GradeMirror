"""Loaded modules must be packaged, explicitly bound, or signed Windows components."""
from contextlib import contextmanager
import functools
import msvcrt
import os
from pathlib import Path

from ..common import GMError, reject_reparse, sha_file, strict_load
from ..cpu_replay.contract import need
from .runtime import ROOT


@functools.lru_cache(maxsize=1)
def manifest():
    path = ROOT / "light-manifest.json"
    reject_reparse(path)
    return strict_load(path)


def packaged(path):
    from .portable import source_record, state
    logical = source_record(path)
    p=Path(path).resolve()
    if logical is not None:
        need(not p.exists(), "PORTABLE_SHADOW_SOURCE", p.name)
        packaged(state().root / "runtime/grademirror-code.zip")
        return p
    reject_reparse(Path(path))
    need(p.is_relative_to(ROOT),"LIGHT_PACKAGE_PATH")
    name=p.relative_to(ROOT).as_posix()
    row=manifest()["files"].get(name)
    need(row is not None and p.is_file() and p.stat().st_size==row["bytes"] and
         sha_file(p)==row["sha256"],"LIGHT_PACKAGE_MEMBER_CHANGED",name)
    return p


def windows_root():
    import ctypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    text=ctypes.create_unicode_buffer(32768)
    length=kernel.GetSystemWindowsDirectoryW(text,len(text))
    need(0<length<len(text),"LIGHT_WINDOWS_DIRECTORY_UNKNOWN")
    return Path(text.value).resolve()


def system_scope(path, windows):
    # Exact relative names, plus versioned catalog/driver roots with exact basenames.
    name=path.name.casefold()
    # A scope match is a request for signature verification, never approval.
    if path.parent == windows / "System32" and name in (
            "vcruntime140_threads.dll", "msvcp140_atomic_wait.dll"):
        return "msvc_runtime"
    if name in ("nvapi64_impl.dll", "nvdiagclt64.dll", "nvobjectloader64.dll",
                "nvcudart_hybrid64.dll"):
        import re
        store = windows / "System32/DriverStore/FileRepository"
        if (path.parent.parent == store and
                re.fullmatch(r"nv[a-z0-9_]+\.inf_amd64_[0-9a-f]{16}", path.parent.name.casefold())):
            return "nvidia_display"
        return None
    if path.parent==windows/"System32":
        if name in manifest()["windows_components"] or name in ("wbemcomn.dll", "textshaping.dll", "thumbcache.dll"):
            return "microsoft"
        if name in ("nvcuda.dll","nvml.dll","nvidia-smi.exe","nvapi64.dll"):
            return "nvidia"
    if path.parent==windows/"System32/wbem" and name in ("fastprox.dll","wbemprox.dll","wbemsvc.dll"):
        return "microsoft"
    if path.is_relative_to(windows/"WinSxS") and name=="comctl32.dll":
        return "microsoft"
    store=windows/"System32/DriverStore/FileRepository"
    if path.is_relative_to(store) and name in ("nvcuda.dll","nvcuda64.dll","nvml.dll","nvidia-smi.exe","nvapi64.dll","nvldumdx.dll","nvwgf2umx.dll","nvd3dumx.dll","nvdxgdmal64.dll"):
        if path.relative_to(store).parts[0].casefold().startswith("nv"):
            return "nvidia"
    defender=Path(windows.anchor)/"ProgramData/Microsoft/Windows Defender/Platform"
    if path.is_relative_to(defender) and name=="mpoav.dll":
        return "microsoft"
    return None


def signed(path, publisher):
    from .windows_trust import signatures
    path=Path(path)
    reject_reparse(path)
    with path.open("rb") as stream:
        row=signatures(path,msvcrt.get_osfhandle(stream.fileno()))
    if publisher in ("msvc_runtime", "nvidia_display"):
        # New components have signed PE files. Verify the embedded signature
        # against the offline Windows trust store and the exact publisher.
        allowed = ({"microsoft windows software compatibility publisher", "microsoft corporation"}
                   if publisher == "msvc_runtime" else {"nvidia corporation"})
        subject = (row["embedded_signer"].get("subject") or "").casefold()
        return row["embedded"]["status"] == "OFFLINE_TRUST_PASS" and subject in allowed
    checks=[(row["embedded"],row["embedded_signer"])] + [
        (c["trust"],c["signer"]) for c in row["catalog"]]
    prefixes=("microsoft windows","microsoft corporation","microsoft windows hardware") if publisher=="microsoft" else (
        "nvidia corporation","microsoft windows hardware compatibility")
    return any(trust["status"]=="OFFLINE_TRUST_PASS" and
               (signer.get("subject") or "").casefold().startswith(prefixes)
               for trust,signer in checks)


@contextmanager
def import_rechecks(row, enabled):
    """Overlap a second, independent DLL hash with numeric imports on Windows.

    Only consider regular packaged files with a read-only, deny-write and
    deny-delete handle held continuously until check_loaded has joined. No
    cross-process cache. If a file cannot be pinned use the normal verifier.
    """
    if not enabled or os.name != "nt":
        yield None
        return
    import ctypes
    import hashlib
    import stat
    from ctypes import wintypes
    from contextlib import ExitStack
    from concurrent.futures import ThreadPoolExecutor
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    files = manifest()["files"]

    def same(st, ident):
        return (stat.S_ISREG(st.st_mode) and not (st.st_file_attributes & 0x400)
                and st.st_ino and st.st_dev and
                (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns) == ident)

    def read(stream):
        return hashlib.file_digest(stream, "sha256").hexdigest()

    with ExitStack() as held:
        pending = {}
        pool = ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1))
        with pool:
            for item in sorted(row["files"], key=lambda r: -r["bytes"]):
                if item["bytes"] < 32 * 1024**2:
                    break
                path = Path(item["path"])
                if path.suffix.lower() != ".dll" or not path.is_relative_to(ROOT):
                    continue
                record = files.get(path.relative_to(ROOT).as_posix())
                if not record or record["sha256"] != item["sha256"] or record["bytes"] != item["bytes"]:
                    continue
                reject_reparse(path)
                # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, OPEN_REPARSE_POINT.
                handle = create(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
                if handle == ctypes.c_void_p(-1).value:
                    continue
                try:
                    fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
                except OSError:
                    kernel.CloseHandle(handle)
                    continue
                stream = held.enter_context(os.fdopen(fd, "rb", buffering=0))
                st = os.fstat(fd)
                ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
                if same(st, ident) and same(path.lstat(), ident) and st.st_size == record["bytes"]:
                    pending[path] = (stream, ident, pool.submit(read, stream), record["sha256"])

            def verify(path):
                item = pending.get(path)
                if item is None:
                    return packaged(path)
                stream, ident, task, expected = item
                reject_reparse(path)
                need(path.resolve(strict=True) == path and same(path.lstat(), ident)
                     and same(os.fstat(stream.fileno()), ident)
                     and task.result() == expected, "LIGHT_PACKAGE_MEMBER_CHANGED", path.name)
                reject_reparse(path)
                need(same(path.lstat(), ident), "LIGHT_PACKAGE_MEMBER_CHANGED", path.name)
                return path

            yield verify


def check_loaded(*, allowed_external=None, allow_desktop_extensions=False, import_recheck=None):
    from concurrent.futures import ThreadPoolExecutor
    from ..cpu_replay.runtime import loaded_binary_paths
    win=windows_root()
    snapshot=loaded_binary_paths()
    need(snapshot["complete"],"LIGHT_DLL_ENUMERATION")
    result=[]
    unknown=[]
    rejected=[]
    observations=[]
    paths = [(name, Path(name).resolve()) for name in snapshot["paths"]]
    bundled = [p for _, p in paths if p.is_relative_to(ROOT)]
    verify_package = import_recheck or packaged
    # Hash the package from this snapshot while checking Windows signatures
    # concurrently. Nothing is trusted across calls, including paths seen earlier.
    if len(bundled) >= 16:
        files = manifest()["files"]

        def size(path):
            return files.get(path.relative_to(ROOT).as_posix(), {}).get("bytes", 0)

        ordered = sorted(range(len(bundled)), key=lambda i: -size(bundled[i]))
        limit = min(6, os.cpu_count() or 1) if size(bundled[ordered[0]]) >= 384 * 1024**2 else 3
        with ThreadPoolExecutor(max_workers=limit) as pool:
            checks = {i: pool.submit(verify_package, bundled[i]) for i in ordered}
            _verify_origins(paths, win, allowed_external, result, unknown, rejected, observations)
            for i in range(len(bundled)):
                checks[i].result()
    else:
        _verify_origins(paths, win, allowed_external, result, unknown, rejected, observations)
        for path in bundled:
            packaged(path)
    if unknown:
        # The portable GUI may host input methods and other desktop extensions.
        # Workers and the CLI retain the default strict check.
        if allow_desktop_extensions and len(rejected) <= 64 and all(
            row["reason"] == "OUTSIDE_COMPONENT_SCOPE" and row["file_name"] for row in rejected
        ):
            names = sorted({row["file_name"] for row in rejected}, key=str.casefold)
            result.extend(dict(name=name, source="DESKTOP_EXTENSION") for name in names)
            for module in result:
                if (observations and module["source"]=="DESKTOP_EXTENSION"
                        and module["name"].casefold()=="audiodevprops2.dll"):
                    module["observation"]=observations[0]
            return result
        error = GMError("LIGHT_DLL_TRUST_UNKNOWN", "Loaded module verification failed", 7)
        error.diagnostics = dict(rejected_modules=rejected[:64], rejected_count=len(rejected))
        if observations:
            error.diagnostics["module_observations"]=observations
        raise error
    return result


def _verify_origins(paths, win, allowed_external, result, unknown, rejected, observations):
    from concurrent.futures import ThreadPoolExecutor
    # Independent file handles, one offline trust context per invocation.
    # Consume outcomes in snapshot order, including unknown-module evidence.
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        checks = {}
        for i, (_, p) in enumerate(paths):
            if not p.is_relative_to(ROOT) and str(p) not in (allowed_external or {}):
                authority = system_scope(p, win)
                if authority:
                    checks[i] = pool.submit(signed, p, authority)
        _collect_origins(paths, win, allowed_external, result, unknown, rejected, observations, checks)


def _collect_origins(paths, win, allowed_external, result, unknown, rejected, observations, checks):
    for i, (name, p) in enumerate(paths):
        if p.is_relative_to(ROOT):
            status="PACKAGE_SHA256"
        elif str(p) in (allowed_external or {}):
            row=allowed_external[str(p)]
            need(sha_file(p)==row["sha256"],"LIGHT_EXTERNAL_DLL_CHANGED",p.name)
            status="REGISTERED_SHA256"
        else:
            authority=system_scope(p,win)
            if not authority or not checks[i].result():
                unknown.append(str(p))
                if (not authority and p.name.casefold()=="audiodevprops2.dll"
                        and not observations):
                    from .windows_trust import audio_observation
                    evidence=audio_observation(Path(name),win)
                    if evidence:
                        observations.append(evidence)
                rejected.append(dict(file_name=p.name, scope='system32' if p.parent==win/'System32' else 'other',
                                     reason='OFFLINE_SIGNATURE_REJECTED' if authority else 'OUTSIDE_COMPONENT_SCOPE'))
                continue
            status="WINDOWS_OFFLINE_SIGNATURE"
        result.append(dict(name=p.name,source=status))
