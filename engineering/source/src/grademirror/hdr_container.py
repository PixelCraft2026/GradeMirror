"""ISO gain-map TIFF intake and Adobe gain-map JPEG intake/publication."""
import io
import math
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

XMP = b"http://ns.adobe.com/xap/1.0/\0"
GM = "http://ns.adobe.com/hdr-gain-map/1.0/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
ITEM = "http://ns.google.com/photos/1.0/container/item/"
CONTAINER = "http://ns.google.com/photos/1.0/container/"


def require(value, message):
    if not value:
        raise ValueError(message)


def iso_parameters(blob, *, with_capacity=False):
    require(len(blob) == 145 and struct.unpack(">IHHB", blob[:9]) == (0, 0, 0, 192),
            "HDR_TIFF_GAIN_METADATA_UNSUPPORTED")
    values = []
    for i in range(17):
        signed = i >= 2 and (i - 2) % 5 != 2
        n, d = struct.unpack_from(">iI" if signed else ">II", blob, 9 + 8*i)
        require(d, "HDR_GAIN_DENOMINATOR")
        values.append(n / d)
    require(values[0] == 0 and 0 < values[1] <= 32, "HDR_BASE_RENDITION_UNSUPPORTED")
    params = valid_params([values[n:n+5] for n in (2, 7, 12)])
    return (params, tuple(values[:2])) if with_capacity else params


def valid_params(channels):
    for low, high, gamma, base_offset, hdr_offset in channels:
        require(-32 <= low <= high <= 32 and 0 < gamma <= 128
                and max(abs(base_offset), abs(hdr_offset)) <= 16, "HDR_GAIN_RANGE")
    return channels


def tiff_gain(graph):
    refs = [row for row in graph.rows if row["tag"] == 330]
    if not refs:
        return False
    require(len(refs) == 1 and refs[0]["ifd"] == "IFD0" and refs[0]["count"] == 1,
            "SOURCE_EXIF_TIFF_UNDECLARED_SUBIFDS")
    rows = {r["tag"]: r for r in graph.rows if r["ifd"] == "IFD0/SubIFD0"}
    def ints(tag):
        return graph.ints(rows[tag]) if tag in rows else []
    require(ints(254) == [32] and ints(262) == [52553] and ints(277) == [3]
            and 52557 in rows and rows[52557]["type"] == 7, "SOURCE_EXIF_TIFF_UNDECLARED_SUBIFDS")
    from .image_limits import check_geometry
    require(all(len(ints(t)) == 1 for t in (256,257)), "HDR_TIFF_GAIN_GEOMETRY")
    check_geometry(*[ints(t)[0] for t in (256,257)])
    require(ints(258) in ([8]*3,[16]*3) and ints(284) in ([],[1]) and ints(274) in ([],[1])
            and ints(339) in ([],[1],[1,1,1]) and not ints(338), "HDR_TIFF_GAIN_SCHEMA")
    iso_parameters(rows[52557]["_raw"])
    return True


def segments(handle, start=0):
    handle.seek(start)
    require(handle.read(2) == b"\xff\xd8", "HDR_JPEG_SIGNATURE")
    for _ in range(1024):
        require(handle.read(1) == b"\xff", "HDR_JPEG_MARKER")
        kind = handle.read(1)
        while kind == b"\xff":
            kind = handle.read(1)
        if kind in (b"\xda", b"\xd9"):
            return
        require(len(kind) == 1, "HDR_JPEG_TRUNCATED")
        size = struct.unpack(">H", handle.read(2))[0]
        require(size >= 2 and handle.tell()-start <= 16*1024**2, "HDR_JPEG_HEADER_SIZE")
        pos = handle.tell()
        data = handle.read(size-2)
        require(len(data) == size-2, "HDR_JPEG_TRUNCATED")
        yield kind, data, pos
    raise ValueError("HDR_JPEG_MARKER_COUNT")


def secondary_entry(mpf, origin):
    require(len(mpf) >= 12 and mpf[:2] in (b"II", b"MM"), "HDR_JPEG_MPF")
    end = "<" if mpf[:2] == b"II" else ">"
    magic, off = struct.unpack_from(end+"HI", mpf, 2)
    require(magic == 42, "HDR_JPEG_MPF")
    n, = struct.unpack_from(end+"H", mpf, off)
    for i in range(n):
        tag, typ, count, ptr = struct.unpack_from(end+"HHII", mpf, off+2+12*i)
        if tag == 0xb002:
            require(typ == 7 and count == 32, "HDR_JPEG_MPF_IMAGE_COUNT")
            _, size, offset = struct.unpack_from(end+"III", mpf, ptr+16)
            return origin + offset, size
    raise ValueError("HDR_JPEG_MPF_ENTRY")


def jpeg_gain(handle, *, with_capacity=False):
    packet = None
    index = None
    for kind, data, pos in segments(handle):
        if kind == b"\xe1" and data.startswith(XMP) and GM.encode() in data:
            packet = ET.fromstring(data[len(XMP):])
        if kind == b"\xe2" and data.startswith(b"MPF\0"):
            index = (data[4:], pos+4)
    if packet is None:
        return None
    require(index is not None, "HDR_JPEG_GAIN_IMAGE_MISSING")
    offset, size = secondary_entry(*index)
    handle.seek(0, 2)
    require(0 < offset <= handle.tell()-size and 4 <= size <= 256*1024**2, "HDR_JPEG_GAIN_BOUNDS")
    for kind, data, _ in segments(handle, offset):
        if kind != b"\xe1" or not data.startswith(XMP) or GM.encode() not in data:
            continue
        root = ET.fromstring(data[len(XMP):])
        desc = root.find(".//{%s}Description" % RDF)
        require(desc is not None, "HDR_JPEG_GAIN_METADATA")
        def field(name, default):
            key = "{%s}%s" % (GM, name)
            value = desc.get(key)
            child = desc.find(key)
            if value is None and child is not None:
                seq = child.findall(".//{%s}li" % RDF)
                value = " ".join(n.text or "" for n in seq) if seq else child.text
            return default if value is None else value
        require(field("Version", "") == "1.0" and field("BaseRenditionIsHDR", "False").lower() == "false",
                "HDR_JPEG_BASE_RENDITION_UNSUPPORTED")
        params = []
        for name, default in (("GainMapMin","0"),("GainMapMax","1"),("Gamma","1"),
                              ("OffsetSDR","0.015625"),("OffsetHDR","0.015625")):
            numbers = list(map(float, field(name,default).split()))
            require(len(numbers) in (1,3) and all(map(math.isfinite,numbers)), "HDR_GAIN_CHANNELS")
            params.append(numbers*3 if len(numbers)==1 else numbers)
        channels = valid_params(list(zip(*params)))
        if with_capacity:
            low = float(field("HDRCapacityMin", "0"))
            high = float(field("HDRCapacityMax", "1"))
            require(0 <= low < high <= 32, "HDR_GAIN_CAPACITY")
            return offset, size, channels, (low, high)
        return offset, size, channels
    raise ValueError("HDR_JPEG_GAIN_METADATA_MISSING")


def app(kind, payload):
    return b"\xff"+bytes([kind])+struct.pack(">H",len(payload)+2)+payload


def xmp(body):
    return app(225, XMP + (f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="{RDF}">'
        + body + '</rdf:RDF></x:xmpmeta>').encode("utf-8"))


def encode_gain(gain, stops):
    from PIL import Image
    # Both encodes use the actual requested base dimensions. Gain endpoints
    # are recorded in log2 units and include the signed detail correction.
    lo, hi = stops
    secondary = io.BytesIO()
    Image.fromarray(gain).save(secondary, "JPEG", quality=95)
    attr = (f'<rdf:Description rdf:about="" xmlns:hdrgm="{GM}" hdrgm:Version="1.0" '
            f'hdrgm:GainMapMin="{lo}" hdrgm:GainMapMax="{hi}" hdrgm:Gamma="1" '
            f'hdrgm:OffsetSDR="0" hdrgm:OffsetHDR="0" hdrgm:HDRCapacityMin="0" '
            f'hdrgm:HDRCapacityMax="{hi}" hdrgm:BaseRenditionIsHDR="False"/>')
    return secondary.getvalue()[:2]+xmp(attr)+secondary.getvalue()[2:]


def write_gain_jpeg(path, base, gain, icc, quality, stops):
    write_with_gain(path, base, icc, quality, encode_gain(gain, stops))


def write_with_gain(path, base, icc, quality, tail):
    from PIL import Image
    primary = io.BytesIO()
    Image.fromarray(base).save(primary, "JPEG", quality=quality, subsampling=0, icc_profile=icc)
    main = primary.getbuffer()
    directory = xmp(f'<rdf:Description rdf:about="" xmlns:hdrgm="{GM}" hdrgm:Version="1.0" '
        f'xmlns:Container="{CONTAINER}" xmlns:Item="{ITEM}"><Container:Directory><rdf:Seq>'
        '<rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="Primary" Item:Mime="image/jpeg"/></rdf:li>'
        f'<rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="GainMap" Item:Mime="image/jpeg" '
        f'Item:Length="{len(tail)}"/></rdf:li></rdf:Seq></Container:Directory></rdf:Description>')
    def index(primary_size, relative):
        tiff = (b"MM\0*\0\0\0\x08"+struct.pack(">H",3)+struct.pack(">HHI4s",0xb000,7,4,b"0100")
                +struct.pack(">HHII",0xb001,4,1,2)+struct.pack(">HHII",0xb002,7,32,50)+bytes(4)
                +struct.pack(">IIIHH",0x030000,primary_size,0,0,0)+struct.pack(">IIIHH",0,len(tail),relative,0,0))
        return app(226,b"MPF\0"+tiff)
    size = len(main)+len(directory)+len(index(0,0))
    with open(path,"xb") as out:
        out.write(main[:2]); out.write(directory); out.write(index(size,size-(2+len(directory)+8)))
        out.write(main[2:]); out.write(tail)


def verify_gain(path, size):
    from PIL import Image
    with open(path,"rb") as f:
        offset, length, _ = jpeg_gain(f)
        f.seek(offset)
        with Image.open(io.BytesIO(f.read(length))) as aux:
            require(aux.mode == "L" and aux.size == size, "HDR_GAIN_READBACK")
            aux.load()
    with Image.open(path) as image:
        require(image.size == size, "HDR_BASE_READBACK")
        image.load()
