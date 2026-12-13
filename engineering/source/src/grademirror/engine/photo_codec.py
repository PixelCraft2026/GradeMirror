"""Desktop HDR intake and JPEG encoding over the frozen SDR pixel codec."""
import hashlib
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from . import group15_codec as original
from .group15_codec import (_check_unchanged, _color, _decoder_id, _icc, _identity,
                            _require, _rgb_array, check_geometry, pixel_sha256, quantize8)


def __getattr__(name):
    return getattr(original,name)


def _development_header(path, handle):
    suffix = Path(path).suffix.lower()
    expected = {".tif": "TIFF", ".tiff": "TIFF", ".png": "PNG",
                ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP", ".bmp": "BMP"}
    _require(suffix in expected, "IMAGE_FORMAT_UNSUPPORTED")
    fmt = expected[suffix]
    if fmt == "TIFF":
        from ..exif_structure import Graph
        from ..hdr_container import tiff_gain
        handle.seek(0, 2)
        gain = tiff_gain(Graph(handle, handle.tell()))
        handle.seek(0)
        result = original._development_header(path, handle)
        if gain:
            result["hdr_gain_map"] = "iso-tiff"
        return result
    from ..hdr_container import jpeg_gain
    gain = fmt == "JPEG" and jpeg_gain(handle)
    handle.seek(0)
    if not gain:
        return original._development_header(path, handle)
    with Image.open(handle, formats=[fmt]) as image:
        _require((image.format == fmt and getattr(image, "n_frames", 1) == 1) or (gain and image.format in ("JPEG","MPO")),
                 "IMAGE_FORMAT_MISMATCH_OR_ANIMATED")
        _require(image.mode == "RGB", "IMAGE_RGB_SCHEMA")
        w, h = image.size
        check_geometry(w, h)
        orientation = image.getexif().get(274, 1)
        _require(type(orientation) is int and 1 <= orientation <= 8,
                 "IMAGE_ORIENTATION_UNSUPPORTED")
        if orientation in (5, 6, 7, 8):
            w, h = h, w
        icc = image.info.get("icc_profile")
        _require(fmt != "BMP" or icc is None, "BMP_ICC_UNSUPPORTED")
        return {"format": fmt, "width": w, "height": h, "channels": 3,
                "bits": 8, "orientation": 1, "original_orientation": orientation,
                "color": _color(icc), "icc_bytes": icc, **({"hdr_gain_map":"adobe-jpeg"} if gain else {})}


def inspect_source(path, *, strict_group15=True, development_pair=False):
    if not development_pair:
        return original.inspect_source(path,strict_group15=strict_group15)
    _require(not strict_group15, "SOURCE_MODE_CONFLICT")
    identity = _identity(path)
    with open(path, "rb") as stream:
        header = _development_header(path,stream)
    _check_unchanged(path,identity)
    return dict(identity,**header,decoder_id=_decoder_id(header))


def inspect_reference(path, *, strict_group15=True, development_pair=False):
    if development_pair:
        return inspect_source(path,strict_group15=strict_group15,development_pair=True)
    return original.inspect_reference(path,strict_group15=strict_group15)


def _read_development(path, info):
    if info.get("hdr_gain_map") and info["format"] == "JPEG":
        with Image.open(path,formats=["JPEG"]) as image:
            _require(image.format in ("JPEG","MPO") and image.mode == "RGB","IMAGE_DECODE_SCHEMA")
            with ImageOps.exif_transpose(image) as oriented:
                pixels = np.array(oriented,dtype=np.uint8,copy=True)
        _require(pixels.shape==(info["height"],info["width"],3),"IMAGE_DECODE_SCHEMA")
        return pixels
    return original._read_development(path,info)


def read_source(path, *, strict_group15=True, development_pair=False):
    if not development_pair:
        return original.read_source(path,strict_group15=strict_group15)
    info = inspect_source(path,strict_group15=strict_group15,development_pair=True)
    pixels = _read_development(path,info)
    _check_unchanged(path,{k: info[k] for k in ("path","bytes","sha256")})
    info["pixel_sha256"] = pixel_sha256(pixels)
    pixels.flags.writeable = False
    return pixels,info


def read_reference(path, *, strict_group15=True, development_pair=False):
    if development_pair:
        return read_source(path,strict_group15=strict_group15,development_pair=True)
    return original.read_reference(path,strict_group15=strict_group15)


def write_jpg(path, rgb_float_or_q8, icc_bytes, *, quality=100):
    _require(type(quality) is int and 1 <= quality <= 100, "JPEG_QUALITY_RANGE")
    if icc_bytes is not None:
        _icc(icc_bytes)
    a = _rgb_array(rgb_float_or_q8)
    q8 = a if a.dtype == np.uint8 else quantize8(a)
    with open(path, "xb") as handle:
        Image.fromarray(q8).save(handle, format="JPEG", quality=quality, subsampling=0,
                                 icc_profile=icc_bytes, optimize=False, progressive=False)
        handle.flush()
        os.fsync(handle.fileno())
    with open(path, "rb") as handle, Image.open(handle, formats=["JPEG"]) as image:
        _require(image.mode == "RGB" and image.size == (q8.shape[1], q8.shape[0])
                 and image.info.get("icc_profile") == icc_bytes, "JPEG_HEADER_MISMATCH")
        _require(all(layer[1:3] == (1, 1) for layer in image.layer), "JPEG_SUBSAMPLING_MISMATCH")
        import io
        sample = io.BytesIO()
        Image.new("RGB",(1,1)).save(sample, format="JPEG", quality=quality, subsampling=0)
        sample.seek(0)
        with Image.open(sample) as reference:
            tables = reference.quantization
        _require(image.quantization == tables,
                 "JPEG_QUALITY_MISMATCH")
    return {**_identity(path), "shape": list(q8.shape), "quality": quality, "subsampling": "4:4:4",
            "q8_sha256": pixel_sha256(q8), "icc_sha256": hashlib.sha256(icc_bytes).hexdigest()
            if icc_bytes is not None else None}


