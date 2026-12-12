"""Desktop raster encoding choices, shared by both export hosts."""
from .common import GMError


def resolve(source_format, bits, options, *, hdr=False):
    if options is None:
        return source_format.lower(), bits, {}
    if not isinstance(options, dict) or set(options) != {"format", "range", "quality"}:
        raise GMError("EXPORT_OPTIONS_INVALID", "Invalid export settings", 2)
    fmt, mode, quality = (options[k] for k in ("format", "range", "quality"))
    if (fmt not in ("source", "jpeg") or mode not in ("hdr", "sdr")
            or type(quality) is not int or not 1 <= quality <= 100):
        raise GMError("EXPORT_OPTIONS_INVALID", "Invalid format, dynamic range or JPEG quality", 2)
    if mode == "hdr" and (not hdr or fmt != "jpeg"):
        raise GMError("HDR_EXPORT_UNAVAILABLE", "HDR export requires a qualified gain-map source and JPEG output", 2)
    out = "jpeg" if fmt == "jpeg" else source_format.lower()
    return out, (8 if out == "jpeg" else bits), dict(options)


def derived(source_format, out, hdr):
    return hdr or source_format.lower() != out
