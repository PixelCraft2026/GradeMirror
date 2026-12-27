"""Build-specific GPU facts. No runtime override by environment or device name."""
ROLE = "cu130"
CHANNEL = "Standard"
TORCH = "2.14.1+cu130"
CUDA = "13.0"
MIN_DRIVER = (580, 0)
ARCHES = ('sm_75', 'sm_80', 'sm_86', 'sm_90', 'sm_100', 'sm_120')


def supports(capability, compiled=ARCHES):
    major, minor = capability
    return any(tag.startswith("sm_") and tag[3:].isdigit() and
               int(tag[3:]) // 10 == major and int(tag[3:]) % 10 <= minor
               for tag in compiled)


def verify_worker(torch, device, active):
    from ..cpu_replay.contract import need
    need(torch.__version__ == TORCH and torch.version.cuda == CUDA, "LIGHT_CUDA_BUILD")
    if active:
        need(torch.cuda.is_available() and torch.cuda.device_count() == 1, "LIGHT_GPU_VISIBILITY")
        capability = tuple(torch.cuda.get_device_capability(0))
        compiled = tuple(torch.cuda.get_arch_list())
        need(set(compiled) == set(ARCHES) and supports(capability, compiled)
             and capability == tuple(device["compute_capability"]), "LIGHT_GPU_ARCH_CHANGED")
        actual = getattr(torch.cuda.get_device_properties(0), "uuid", None)
        if actual is not None:
            from uuid import UUID
            need(UUID(bytes=bytes(actual.bytes)) == UUID(device["uuid"].removeprefix("GPU-")),
                 "LIGHT_DEVICE_CHANGED")
