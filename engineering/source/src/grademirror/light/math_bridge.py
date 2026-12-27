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


# Bug 002 changed export bookkeeping only. Validate the four affected
# implementation records and the active launcher before checking older
# digests. Never change the execution identity written by a new operation.
_EXPORT_PATH_REPLAY = {
    "src/grademirror/gm004a_api.py": (
        "d625555610df4cc6dd1f4d764da5ccb456a3f7005af27f0314ae3155be611f9d",
        "05e126235bc017c14feed401ec7e996e0acee347fd90279ddee5d545777d51e9",
    ),
    "src/grademirror/gm004a_export.py": (
        "34b3ec1d0ac59cbd3e8c5a12e9ffb852020c81e5b55217144891143780c2570d",
        "6d991604b6a01f48f1574428659a6af5af32e75549ec17284ed399977a6d2720",
    ),
    "src/grademirror/hybrid_fit/validation_protocol.py": (
        "7979ab3ea7adae32dc5f67ed1a69a2cc7c147197a6585c5b33dd8464ceff2f28",
        "7311fa6d6e8f7c4c42992ef402e6bb49ea9b9ee12703c272c820f9efe249ed68",
    ),
    "tools/gm003_session_host.py": (
        "2f1b149d638c8fb3e3151d80fee284c64cdf222979e6413a43a3ef89e30d9b0e",
        "856055898ad606104490bb99cb7ae19365c0bea529627de3280237b73943e0f0",
    ),
}


def _before_startup_cleanup(current):
    # Reverse exactly this failure-cleanup change, only in memory for comparison.
    # All other members, runtime fields and the saved digest remain binding.
    if current["runtime"]["torch"] != "2.5.1+cu124":
        return None
    members = dict(current["implementation"])
    changes = {
        "src/grademirror/gm003_supervisor.py": (
            "a780cbf29a48e93717e79475e696c1c4d3fe4bce1a730b38deff970847752474",
            "e871e3f42447e8f9474db5e14d438e807f43be081bdf904bd07347565cbcf04a"),
        "tools/gm003_session_owner.py": (
            "fb31220c1ad51c835f3fb149176b8dbce7904ab17ec0293eebed44f3f8ea3d2d",
            "2a2830b4a5eb3db800e64919f26c0039a9a57e12327fe42fd10564005206d747"),
    }
    for name, (old, new) in changes.items():
        if members.get(name) != new:
            return None
        members[name] = old
    return dict(current, implementation=members)


def _before_parallel_io(current):
    # Reverse exactly this scheduling change, only in memory for comparison.
    # All other members, runtime fields and the saved digest remain binding.
    if current["runtime"]["torch"] != "2.5.1+cu124":
        return None
    members = dict(current["implementation"])
    changes = {
        "src/grademirror/gm004a_api.py": (
            "c5e230d09144750e96f3440154897f66172cb85bf977f4dd117fb4d05e532867",
            "a05205f67c99024a6c192efa22e7673df4aeb838b1c62dac15a0f49b19644d12"),
        "src/grademirror/gm004a_export.py": (
            "6d991604b6a01f48f1574428659a6af5af32e75549ec17284ed399977a6d2720",
            "38612e5ecdec4133daa592b47d9a37f1253ac0850965d9d3995b238c578c06a2"),
        "src/grademirror/export_metadata.py": (
            "f805f7e474a5b4e82c329b5c5204b36affd1319935b6f1c7eb82bb9cef5f9564",
            "4542f799f8426a5e571c1fd9c8952caa00f3342fb56e80347004363afa9009f3"),
        "tools/gm003_session_host.py": (
            "b7f78a8115d24d24c8a558ec5d0545c7c61b86f7befae868b4e09cf7758af5cc",
            "ff9c91c661a6af58e32d385e74937dec1325dfe643282e55ea52b959802d098c"),
    }
    for name, (old, new) in changes.items():
        if members.get(name) != new:
            return None
        members[name] = old
    return dict(current, implementation=members)


def _before_io_scheduling(current):
    # Both export paths still use the original arithmetic and codecs.
    # Accept only the exact transition, without changing saved contracts.
    members = dict(current["implementation"])
    changes = {
        "src/grademirror/export_pixels.py": (
            "16892dc34aa6af4ae46ce4744fb422e725216b5979b9e1fb24d5424f7c1a6a84",
            "16892dc34aa6af4ae46ce4744fb422e725216b5979b9e1fb24d5424f7c1a6a84",
        ),
        "src/grademirror/export_metadata.py": (
            "5cd78c682d60ff04706cf68215f94176277e4b93104e3fc34075ea48fb7140e6",
            "f805f7e474a5b4e82c329b5c5204b36affd1319935b6f1c7eb82bb9cef5f9564",
        ),
        "src/grademirror/gm004a_api.py": (
            "05e126235bc017c14feed401ec7e996e0acee347fd90279ddee5d545777d51e9",
            "c5e230d09144750e96f3440154897f66172cb85bf977f4dd117fb4d05e532867",
        ),
        "tools/gm003_session_host.py": (
            "856055898ad606104490bb99cb7ae19365c0bea529627de3280237b73943e0f0",
            "b7f78a8115d24d24c8a558ec5d0545c7c61b86f7befae868b4e09cf7758af5cc",
        ),
    }
    supervisor = {
        "2.5.1+cu124": (
            "8c81c6c5ec8eb960c34cb6234e1401992e27a046ef875bcdf7944af8455bc98c",
            "a780cbf29a48e93717e79475e696c1c4d3fe4bce1a730b38deff970847752474",
        ),
        "2.11.0+cu128": (
            "fb3370a2ea7fbabba1f0e3990efdc531146c75da38cc47ebe70e2efa7ba49fd9",
            "1d483f59be804d2a36e0b9677ec421b371d6a970ace37f55323a590dd89b7cb6",
        ),
    }.get(current["runtime"]["torch"])
    if supervisor is None:
        return None
    changes["src/grademirror/gm003_supervisor.py"] = supervisor
    for key, (previous, active) in changes.items():
        if members.get(key) != active:
            return None
        members[key] = previous
    return dict(current, implementation=members)


def _before_fast_training(current):
    # Only the GPU fast-fit dispatcher changed. A mixed replay never fits.
    # Bind both adapter revisions and the historical launcher per runtime.
    name = "src/grademirror/engine/independent_r0/adapter.py"
    change = {
        "2.5.1+cu124": (
            "fa9b64abb2b84e463a17bb10836f4077cff8b17582730b49a26a4a1fbdd12760",
            "1de40bb51e9221405ac73f6a3283b7a1dea3d776ca4ba0aa2f35c3c0e4af75b0",
        ),
        "2.11.0+cu128": (
            "6fee3faca49c513a0218f8c237ded135e2a3da7c2c05873bad28acfbfcf46243",
            "c60f78e00dbe389b778bd9bcab451ad3c16125247e8a188d3de89c5ba7eddc04",
        ),
    }.get(current["runtime"]["torch"])
    if change is None or current["implementation"].get(name) != change[1]:
        return None
    members = dict(current["implementation"])
    members[name] = change[0]
    return dict(current, implementation=members)


def _before_component_scheduling(current):
    # The sole changed hybrid member schedules independent component checks.
    # Accept only the reviewed transition. Newly saved contracts stay current.
    name = "src/grademirror/export_metadata.py"
    if current["implementation"].get(name) != "5cd78c682d60ff04706cf68215f94176277e4b93104e3fc34075ea48fb7140e6":
        return None
    members = dict(current["implementation"])
    members[name] = "b0075ed0aa372078d459ffcc8f43958b58bc17ba0ea696e1ef340624d6c1ed91"
    return dict(current, implementation=members)


def _before_export_path_fix(current):
    implementation = dict(current["implementation"])
    if any(implementation.get(name) != after
           for name, (_, after) in _EXPORT_PATH_REPLAY.items()):
        return None
    implementation.update({name: before for name, (before, _) in _EXPORT_PATH_REPLAY.items()})
    return dict(current, implementation=implementation)


def _before_concurrent_launch(current):
    # Only for comparing an existing mixed recipe. Pin both process-creation
    # changes, the selected runtime and the entire prior contract. The active
    # launcher identity is verified separately. Never alter new receipts.
    if current["runtime"]["torch"] != '2.5.1+cu124':
        return None
    changes = {'src/grademirror/gm003_supervisor.py': ('e871e3f42447e8f9474db5e14d438e807f43be081bdf904bd07347565cbcf04a', 'c456d2dabf2ac25ecbfcd809fabcfa474c613446755b56c3cf4524737e1a8a5f'), 'tools/gm003_session_owner.py': ('2a2830b4a5eb3db800e64919f26c0039a9a57e12327fe42fd10564005206d747', '9f34fe2403b90d125b6f11c0015fd3f4f2894384a8b515a457a0cc5821c5bafd')}
    impl = current["implementation"]
    if any(impl.get(path) != after for path, (_, after) in changes.items()):
        return None
    before = dict(impl)
    before.update({path: row[0] for path, row in changes.items()})
    return dict(current, implementation=before)


# Only these two non-numerical audit modules changed in the release.
# The comparison uses a copy. New execution records retain the real sources.
_AUDIT_TRANSITION = {
    "src/grademirror/hybrid_fit/audit.py": (
        "1d97577e9077e63f3cbc36ca4c1c054e42195e72ddd0902880b3286181e6cc13",
        "344a134cd19e29a675af600011867da961ec56ad1d0657eb22d550dece4f55fa",
    ),
    "src/grademirror/hybrid_replay/audit.py": (
        "c3031ed7173ae328ad17c3247f9c14374045c7a91d142df28ca3f13669d42117",
        "6943933d3339020c18dab83c4b2686c4a25a0d79266c980e7423e411284c993e",
    ),
}


def _before_audit_cleanup(current):
    files = dict(current["implementation"])
    for path, (prior, shipped) in _AUDIT_TRANSITION.items():
        if files.get(path) != shipped:
            return None
        files[path] = prior
    return dict(current, implementation=files)


def compatible_hybrid_execution(saved_digest):
    from ..common import strict_load
    from ..hybrid_replay.contract import digest, execution_contract
    from .runtime import ROOT, application
    from .system import packaged

    current, current_digest = execution_contract()
    if saved_digest == current_digest:
        return True
    current = _before_audit_cleanup(current)
    if current is None:
        return False
    primary = current["primary_runtime"]
    if application() and primary.get("amendment") == "GM090-PORTABLE-EXE":
        from . import portable
        from ..common import sha_file
        launcher = packaged(portable.executable("control"))
        if (primary["bytes"], primary["sha256"]) != (launcher.stat().st_size, sha_file(launcher)):
            return False
        # Previous release candidate, same edition and numerical runtime.
        if current["runtime"]["torch"] == "2.5.1+cu124":
            previous = dict(primary, bytes=2190718, sha256="25193ee633f41edf6fa5aa890e82fe99f63ea856cbba0ff210f71f626eef029f")
            if saved_digest == digest(dict(current, primary_runtime=previous)):
                from .system import manifest
                package = manifest()
                entries = {n: row for n, row in package["files"].items()
                           if n.startswith(("runtime/cpu/", "runtime/cu124/", "runtime/solver/",
                                            "runtime/io/", "runtime/cpython/"))}
                return (package.get("channel") == "Compatibility" and
                        digest(entries) == "d6b1c7eaddb83014f9a222ecb7785583cd73a977bfbb17bc54e6756f15557aad")
        # Review 2026-12-27. Only compare the same Torch build and the full
        # historical contract, using its verified launcher for comparison.
        # The current process always reports its own executable and inventory.
        if current["runtime"]["torch"] == "2.5.1+cu124":
            previous = dict(primary, bytes=2190718, sha256="00b70634ace9d87e28cb1fe5bda50b744e20b605636ede0a8f9d8e5b2fd4b4b1")
            if saved_digest == digest(dict(current, primary_runtime=previous)):
                from .system import manifest
                package = manifest()
                entries = {n: row for n, row in package["files"].items()
                           if n.startswith(("runtime/cpu/", "runtime/cu124/", "runtime/solver/",
                                            "runtime/io/", "runtime/cpython/"))}
                return (package.get("channel") == "Compatibility" and
                        digest(entries) == "d6b1c7eaddb83014f9a222ecb7785583cd73a977bfbb17bc54e6756f15557aad")
        # The final review also updates bundled documentation and driver hints.
        # Only compare the known earlier launcher against the entire saved digest.
        if current["runtime"]["torch"] == "2.5.1+cu124":
            previous = dict(primary, bytes=2190719, sha256="12cf606e28c7a58d1abb9dab6c4bf7e5e3122ecde128b3b9c01ffe747013af3f")
            if saved_digest == digest(dict(current, primary_runtime=previous)):
                return True
        # Previous parallel build, before the bounded Windows host read.
        # Compare a complete known digest; never issue it as a new identity.
        if current["runtime"]["torch"] == '2.5.1+cu124':
            previous_impl = dict(current["implementation"])
            key = "src/grademirror/gm003_supervisor.py"
            if previous_impl.get(key) == 'c456d2dabf2ac25ecbfcd809fabcfa474c613446755b56c3cf4524737e1a8a5f':
                previous_impl[key] = 'f7ad9723ecde5cad577e9267ad3536225edb7b91527cf71b635d5307a95d3355'
                previous_exe = dict(primary, bytes=2190718, sha256='96db536197677bbd29b8421b8adda25b07634257a168e3779d98ecae2df56c0b')
                if saved_digest == digest(dict(current, implementation=previous_impl, primary_runtime=previous_exe)):
                    return True
        current = _before_concurrent_launch(current)
        if current is None:
            return False
        prior = dict(primary, bytes=2190718, sha256='bd7cd7a43707b10ae51aa2fcd8dcab81357d54bdfdd0a41975e89405a6149344')
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        # Review 2026-12-26 launcher. Match the entire saved contract using only
        # the exact prior launcher for this same runtime and implementation.
        review = {'2.11.0+cu128': (2209782, '39956203edb88c4f2f6fefe5f0f8fa21c2f5eee9d806d911167acd68c57ebb8e'), '2.5.1+cu124': (2190718, 'c729ac2275c700a714b1c4ea7d889e20ab3cc5a63a156188a282083bdaf092a2')}.get(current["runtime"]["torch"])
        if review is not None:
            previous = dict(primary, bytes=review[0], sha256=review[1])
            if saved_digest == digest(dict(current, primary_runtime=previous)):
                return True
        # Both previous portable launchers used the same implementation closure.
        prior = dict(primary, bytes=2190720,
                     sha256="0f1183b63010a3d9d2aa6460a9a7d17e1c665c8aef076b6f5477b0fa08866a14")
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        prior = dict(primary, bytes=2190720,
                     sha256="1b7a48d66ed0eb5c763606f929bada5ddb9d5b9bb6a27e294625c2acd937d7f9")
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        current = _before_startup_cleanup(current)
        if current is None:
            return False
        prior = dict(primary, bytes=2190719,
                     sha256="c9a9a38e25d4ce83e43aebc7b266014090098da404f6d5856e3a2d27b8727414")
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        current = _before_parallel_io(current)
        if current is None:
            return False
        prior = dict(primary, bytes=2190718,
                     sha256="2c421736373657379b181adc79bb89f4ac8f1348a924237dbbc95cef2d0055d1")
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        current = _before_io_scheduling(current)
        if current is None:
            return False
        launcher_before = {
            "2.5.1+cu124": (2190718, "a72d4531ebc7c5ebd0f0e2c100ef77a00c99ab76fdef22b79917b303417b306f"),
            "2.11.0+cu128": (2209780, "87148ef4858a657fb658dc410a636f88b02aab194a3fca9c0eb83ab4da50f23f"),
        }.get(current["runtime"]["torch"])
        if launcher_before is None:
            return False
        prior = dict(primary, bytes=launcher_before[0], sha256=launcher_before[1])
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        current = _before_fast_training(current)
        if current is None:
            return False
        previous = {
            "2.5.1+cu124": (2190718, "d11636897b440f8c3b2c70e3459881ff56581fda44110f501e03182b408011dd"),
            "2.11.0+cu128": (2209782, "48995628d74a2338ba993570c5da0caa0a09eeac44a5acc15fb51234103162db"),
        }[current["runtime"]["torch"]]
        prior = dict(primary, bytes=previous[0], sha256=previous[1])
        if saved_digest == digest(dict(current, primary_runtime=prior)):
            return True
        current = _before_component_scheduling(current)
        if current is None:
            return False
        # Keep the 0.1.2 Bug 002 build and the first local speed trial
        # separate. Both include the same historical hybrid members.
        previous_launchers = {
            "2.5.1+cu124": (
                (2190718, "3fafdaf94b86b63513f20b4c76e96ffde2f9887cf242032c2a0db099cb7fc2b6"),
                (2190717, "fa2f61285c053989e4c64998c0b12bf1c3645b8598ab1838962f735a781ffe29"),
            ),
            "2.11.0+cu128": (
                (2209780, "71d33f11cbf5ac75a5fc42adcf6403658a76da80b92bdaf2da96310dae364944"),
                (2209781, "2f7d00678d9a536866defd92e6deb4b26069cac2fad6eefdf75fc85181dc2986"),
            ),
        }.get(current["runtime"]["torch"], ())
        for size, fingerprint in previous_launchers:
            prior = dict(primary, bytes=size, sha256=fingerprint)
            if saved_digest == digest(dict(current, primary_runtime=prior)):
                return True
        current = _before_export_path_fix(current)
        if current is None:
            return False
        # Prior 0.1.2 development launchers. Never cross CUDA runtimes.
        previous_launcher = {
            "2.5.1+cu124": (2190719, "b1a1611fcf5feca147297acd468a840ba3bb9657600ff1d6a7ded9ba1bc1fb61"),
            "2.11.0+cu128": (2209782, "0d99d60f7f33994eb298e395ba1ad82846eb7765cda8bfb08cab7e1cfee305c3"),
        }.get(current["runtime"]["torch"])
        if previous_launcher is not None:
            size, fingerprint = previous_launcher
            prior = dict(primary, bytes=size, sha256=fingerprint)
            if saved_digest == digest(dict(current, primary_runtime=prior)):
                return True
        # Legacy projections apply only to the exact 2.5.1 CUDA implementation.
        if current["runtime"]["torch"] != "2.5.1+cu124":
            return False
        reviewed = (
            (2190718, "22e8077c389f616ae199c39da10a39be3ed779975ca628500ee010b7d3267a52"),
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
_D1_BRIDGE_SHA256 = "ef5cd459394c0299ffe93f700c925864f6e10e15ff8fbcb67e1be04d82b56b3c"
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
    current = _before_audit_cleanup(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_concurrent_launch(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_startup_cleanup(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_parallel_io(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_io_scheduling(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_fast_training(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_component_scheduling(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    current = _before_export_path_fix(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    # This path is reachable only for the pinned GM085 D1 archive above.
    # Bridge the six verified changes between GM095 and preview.50, retaining
    # the existing final full digest check. Do not write this comparison to a lease.
    current = _preview50_execution(current)
    require(current is not None, "HYBRID_PORTABLE_IMPLEMENTATION")
    transition = {
        "src/grademirror/desktop/backend.py": (
            "102ce2f70afc3fbdc39d535e6055554d333b5412ece32231ee9c1de656ceac9e",
            "d8aea4b2a5de9357b35aafe1142a504292cf66b33c2bc2670de00213e5713e9f",
        ),
        "src/grademirror/gm003_supervisor.py": (
            "358d10d854f3faa83a607b53c8537b8efe5151c9ce261541399b208db27422a6",
            "8c81c6c5ec8eb960c34cb6234e1401992e27a046ef875bcdf7944af8455bc98c",
        ),
        "src/grademirror/gm004a_api.py": (
            "5ac84fb68ded66fe1a248f6db1b03ef1825fb15a9bdf12d3384f94946c88bd12",
            "d625555610df4cc6dd1f4d764da5ccb456a3f7005af27f0314ae3155be611f9d",
        ),
        "src/grademirror/gm004a_export.py": (
            "af9aa77794546963785911a91270f918a47773726920ce94cd53085fe9d1bc6b",
            "34b3ec1d0ac59cbd3e8c5a12e9ffb852020c81e5b55217144891143780c2570d",
        ),
        "tools/gm003_compute_worker.py": (
            "6f93eaee671abf5021d673e41b4e60893f2752f54ac96accea3a3f7889366d2a",
            "1d58db76f86f91625b604a76d97dc64c04ab4ae351565ae9aea27657acd6a7a5",
        ),
        "tools/gm003_session_host.py": (
            "12b4b0b55c7515631c5027c4351fe80ac5886c1e2e3f8310b63db12231eb978d",
            "2f1b149d638c8fb3e3151d80fee284c64cdf222979e6413a43a3ef89e30d9b0e",
        ),
    }
    implementation = dict(current["implementation"])
    require(all(implementation.get(path) == after for path, (_, after) in transition.items()),
            "HYBRID_PORTABLE_IMPLEMENTATION")
    implementation.update({path: before for path, (before, _) in transition.items()})
    current = dict(current, implementation=implementation)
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
