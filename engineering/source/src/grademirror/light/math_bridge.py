"""Recipe identity bridge for the one resource-only CPU core change."""
import hashlib
from pathlib import Path

MEMBER = "grademirror/engine/cpu_postprocess/core.py"
OLD = b"    if workspace_bound(s)['total_bytes']>512*1024**2:raise MemoryError('CPU_WORKSPACE_CAP')"
NEW = (b"    from ...light.resources import workspace_limit\n"
       b"    if workspace_bound(s)['total_bytes']>workspace_limit(*s.shapes[0]):raise MemoryError('CPU_WORKSPACE_CAP')")


def restore_core_guard(files, *, expected):
    source = Path(__file__).resolve().parents[2] / MEMBER
    from .portable import source_record
    record = source_record(source)
    if record is not None:
        if record.get("restored_resource_guard_sha256") != expected:
            raise ValueError("CPU_MATH_BYTES_CHANGED")
        current = record["source_sha256"]
        if sum(row["path"] == MEMBER and row["sha256"] == current for row in files) != 1:
            raise ValueError("CPU_MATH_BRIDGE_MEMBER")
        return [dict(row, sha256=expected) if row["path"] == MEMBER else row for row in files]
    payload = source.read_bytes()
    if payload.count(NEW) != 1:
        raise ValueError("CPU_RESOURCE_GUARD_BRIDGE")
    reconstructed = payload.replace(NEW, OLD, 1)
    if hashlib.sha256(reconstructed).hexdigest() != expected:
        raise ValueError("CPU_MATH_BYTES_CHANGED")
    current = hashlib.sha256(payload).hexdigest()
    if sum(row["path"] == MEMBER and row["sha256"] == current for row in files) != 1:
        raise ValueError("CPU_MATH_BRIDGE_MEMBER")
    return [dict(row, sha256=expected) if row["path"] == MEMBER else row for row in files]


# Resizing a newly fitted reference does not change replay of saved parameters.
# Bind the exact release and updated input/validation code before projecting a
# saved replay contract back to preview.50.
_PAIR_GRID_REPLAY_TRANSITION = {
    "src/grademirror/engine/independent_r0/adapter.py": (
        "80ffce1aa37eb934e218acc8abaada3f11d729723adb885b6f9cfd69764ed475",
        "fa9b64abb2b84e463a17bb10836f4077cff8b17582730b49a26a4a1fbdd12760",
    ),
    "src/grademirror/hybrid_fit/contract.py": (
        "91fd50d876a3668b17461de23f37e9a4537e5e35518069bf2c80bf295522ef12",
        "ee24464819dc734986165088fd67314235137cc5bbd698b8938892948865b32d",
    ),
    "src/grademirror/hybrid_fit/worker.py": (
        "03741c21877ea82f78ac24992dc7c9f7eacc86476dd931e0f79db6af5c09b544",
        "0dd17b2abb9653fabf419fe483f1ed6ee5938faaa21719cb28501cb52adac8c7",
    ),
    "src/grademirror/hybrid_replay/contract.py": (
        "7c4a97cb43a0df6685d5438c8324d360562c37286acccda4231105edf6b7c4e0",
        "32540daa79557c2f4f89f9459d0e19a96e664d54b6c6bc217c364efa8fe9d9aa",
    ),
    "src/grademirror/image_limits.py": (
        None,
        "7db01c55cfa234a8350f5c595818e87d04b122b8ba918c93620c04c06166dfb5",
    ),
    "tools/gm003_compute_worker.py": (
        "1d58db76f86f91625b604a76d97dc64c04ab4ae351565ae9aea27657acd6a7a5",
        "f7da070ec6d116e99b1ad39dd961fa543ae4d83d7cb1840d1fdd845819af314f",
    ),
}
# Pinned control images from preview.50, RuntimeFix1 and RuntimeFix2.
_RELEASE_CONTROLS = (
    (2190653, "28fc5b7106cc6ebd3b7cbeca6f33325f2d58c2259310629d93982deca15a0b21"),
    (2190658, "0f7d1d78e303e938c648aeec4f78770ebd308c5b60a64bfff593e221deb5d12c"),
    (2190657, "ba6b1eae38a175c20641333b9000a5f2db7cdf0e7a1c3544e60da4bde637329a"),
)
_PAIR_TRIAL_CONTROL = (2190658, "fe318616197276023176995f7c6108e6e81fe2aa572b7f1512412a0ce2f927f6")


def _preview50_execution(current):
    implementation = dict(current["implementation"])
    if any(implementation.get(path) != after
           for path, (_, after) in _PAIR_GRID_REPLAY_TRANSITION.items()):
        return None
    for path, (before, _) in _PAIR_GRID_REPLAY_TRANSITION.items():
        if before is None:
            del implementation[path]
        else:
            implementation[path] = before
    return dict(current, implementation=implementation)


def compatible_hybrid_execution(saved_digest):
    from ..common import strict_load
    from ..hybrid_replay.contract import digest, execution_contract
    from .runtime import ROOT, application
    from .system import packaged

    current, current_digest = execution_contract()
    if saved_digest == current_digest:
        return True
    # These local HDR and export workbenches used the same math closure.
    primary = current["primary_runtime"]
    if application() and primary.get("amendment") == "GM090-PORTABLE-EXE":
        reviewed = (
            (2190716, "d34a5a3ef2f3b474d70fca96fdfd8e184ab8fda5a7b7f2d2db8a4747dc2c5e69"),
            (2190720, "ca5b4d4f49038831ec7e89c1d680fb828a1b7ab03f87005cde77430b11aa8912"),
            (2190716, "6ee9b815f1fef90a7f777972697ba7a4c526ef3bfe1f37069e251d250c793107"),
            (2190719, "793d5383e98f9364b4f5b1dfbbb3bc0316334caa6b48173b8dd81fe808fe2508"),
            (2190719, "3f3d372da5be09a253914e5bfcafc5cc9c69771cc65d759b7a4d042a1f20f5c5"),
            (2190718, "728598615bda3bb00e46a7a32c477d2cf296f7ab72a62afa0ca73687c4f765c1"),
            (2190718, "09e3238438b6f12846dcc94377ceb4f7099090006270903d32dbf1eec3466fc3"),
            (2190718, "370dd88e4887841556b4fd36f6ec715e3a8da3100e9c8bf04a2b6bf92d600558"),
            (2190719, "f9c39829934f1b8dd07d67472e61a4eb33f870f77bbfb66563915d8655b9e646"),
            (2190719, "9c6d40f934699a457d3254f5c50a390d2f93acbb388aa1c36e2d88a27774fd9d"),
            (2190719, "af844980c4a78b0a9bb163b12fc62c0b48fbd411c56739cbc33e89638f0cb23d"),
        )
        if any(saved_digest == digest(dict(current, primary_runtime=dict(primary, bytes=size, sha256=sha)))
               for size, sha in reviewed):
            from . import portable
            from ..common import sha_file
            launcher = packaged(portable.executable("control"))
            return (primary["bytes"], primary["sha256"]) == (launcher.stat().st_size, sha_file(launcher))
    previous = dict(current["implementation"])
    transitions = {'src/grademirror/gm004a_api.py': ('5ac84fb68ded66fe1a248f6db1b03ef1825fb15a9bdf12d3384f94946c88bd12', 'd625555610df4cc6dd1f4d764da5ccb456a3f7005af27f0314ae3155be611f9d'), 'src/grademirror/desktop/backend.py': ('8dcaeb80852ba9214aaf6752c59d1c42307f666ab7ac9b2373aff411ac4be7d1', 'd8aea4b2a5de9357b35aafe1142a504292cf66b33c2bc2670de00213e5713e9f'), 'tools/gm003_session_host.py': ('12b4b0b55c7515631c5027c4351fe80ac5886c1e2e3f8310b63db12231eb978d', '2f1b149d638c8fb3e3151d80fee284c64cdf222979e6413a43a3ef89e30d9b0e')}
    if any(previous.get(n) != after for n, (_, after) in transitions.items()):
        return False
    previous.update({n: before for n, (before, _) in transitions.items()})
    current = dict(current, implementation=previous)
    if current["primary_runtime"].get("amendment") == "GM090-PORTABLE-EXE":
        prior = dict(current["primary_runtime"], bytes=2190658, sha256="60b6f837793f71c270cf5285acdfa0c8c7e62ceba69a3668a3e5537dc662ba43")
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            from . import portable
            from ..common import sha_file
            launcher = packaged(portable.executable("control"))
            observed = (launcher.stat().st_size, sha_file(launcher))
            return observed == (current["primary_runtime"]["bytes"], current["primary_runtime"]["sha256"])
    preview50 = _preview50_execution(current)
    if preview50 is None:
        return False
    if not application():
        return saved_digest == digest(preview50)
    primary = current["primary_runtime"]
    if primary.get("amendment") == "GM090-PORTABLE-EXE":
        from . import portable
        launcher = packaged(portable.executable("control"))
        from ..common import sha_file
        if (primary["bytes"], primary["sha256"]) != (launcher.stat().st_size, sha_file(launcher)):
            return False
        for size, fingerprint in _RELEASE_CONTROLS:
            historical = dict(primary, bytes=size, sha256=fingerprint)
            if saved_digest == digest(dict(preview50, primary_runtime=historical)):
                return True
        size, fingerprint = _PAIR_TRIAL_CONTROL
        historical = dict(primary, bytes=size, sha256=fingerprint)
        if saved_digest == digest(dict(current, primary_runtime=historical)):
            return True
    elif saved_digest == digest(preview50):
        return True
    current = preview50
    implementation = dict(current["implementation"])
    for path in ("tools/gm078/preview32-portable-admission-hybrid-bridge.json",
                 "tools/gm078/preview28-hybrid-bridge.json",
                 "tools/gm077/preview27-hybrid-bridge.json",
                 "tools/gm076/preview26-hybrid-bridge.json",
                 "tools/gm076/preview25-hybrid-bridge.json",
                 "tools/gm076/preview23-hybrid-bridge.json",
                 "tools/gm076/preview22-hybrid-bridge.json",
                 "tools/gm075/preview21-hybrid-bridge.json"):
        record = strict_load(packaged(ROOT/path))
        transitions = record.get("transitions")
        if transitions is None:
            transitions = [record.get("resources_only", record.get("orchestration_only", {}))]
        for changes in transitions:
            for name, fingerprints in changes.items():
                if name in implementation:
                    if implementation[name] != fingerprints["after"]:
                        return False
                    implementation[name] = fingerprints["before"]
            if saved_digest == digest(dict(current, implementation=implementation)):
                return True
    return False




_D1_BRIDGE = "tools/gm092/portable-d1-bridge.json"
_D1_BRIDGE_SHA256 = "f2e5e4d422632d357ce95fcab2e6900bbfe097446f06c8bf4cf05268d75e4f8c"
_NATIVE_RUNTIME = ("runtime/cpu/", "runtime/solver/", "runtime/cu124/", "runtime/io/", "runtime/cpython/")


def compatible_portable_d1(saved, path):
    """Authorize the exact D1 saved semantics against a pinned portable contract."""
    from ..common import sha_file, strict_load
    from ..hybrid_replay.contract import digest, execution_contract, require
    from . import portable, runtime
    from .system import manifest, packaged

    package = manifest() if portable.enabled() and runtime.application() else None
    if not package or package.get("edition") != "gpu":
        return False
    file = packaged(runtime.ROOT / _D1_BRIDGE)
    require(sha_file(file) == _D1_BRIDGE_SHA256, "HYBRID_PORTABLE_BRIDGE_CHANGED")
    bridge = strict_load(file)
    if saved.get("execution_contract_sha256") != bridge["saved_contract_sha256"]:
        return False
    require(saved.get("manifest_sha256") == bridge["saved_manifest_sha256"] and
            sha_file(path) == bridge["saved_file_sha256"] and
            saved.get("core_rows") == bridge["saved_tier"], "HYBRID_PORTABLE_SAVED_IDENTITY")
    current, _ = execution_contract()
    current = _preview50_execution(current) or current
    require(digest({key: value for key, value in current.items() if key != "primary_runtime"})
            == bridge["current_contract_without_launcher_sha256"], "HYBRID_PORTABLE_IMPLEMENTATION")
    primary = current["primary_runtime"]
    launcher = packaged(portable.executable("control"))
    expected = packaged(runtime.ROOT / "GradeMirror-CLI.exe")
    require(primary["amendment"] == "GM090-PORTABLE-EXE" and primary["python"] == "3.12.14" and
            primary["original_binding_retained"] is True and
            primary["original_sha256"] == bridge["expected_primary_original_sha256"] and
            primary["bytes"] == launcher.stat().st_size and primary["sha256"] == sha_file(expected),
            "HYBRID_PORTABLE_LAUNCHER")
    members = {name: row for name, row in package["files"].items() if name.startswith(_NATIVE_RUNTIME)}
    require(digest(members) == bridge["numerical_runtime_inventory_sha256"], "HYBRID_PORTABLE_RUNTIME")
    for name in sorted(members):
        packaged(runtime.ROOT / name)
    for role in ("io", "cpu", "cu124", "solver"):
        require(sha_file(packaged(portable.executable(role))) == primary["sha256"], "HYBRID_PORTABLE_ROLE")
    return True
