"""Read one bounded, display-adapted linear scRGB frame in the I/O worker."""
import math
import struct

MAX_SIDE = 4096
FRAME = struct.Struct("<4sII")


def render(path, side, headroom, white_nits, roi=None, expected_sha=None):
    import numpy as np
    from PIL import Image
    from .engine import photo_codec as codec
    from .hdr_export import source_layers, linear_response
    from .hdr_container import require
    from .image_limits import require_memory, MIB

    require(1 <= side <= MAX_SIDE and math.isfinite(headroom) and 1 <= headroom <= 128
            and math.isfinite(white_nits) and 40 <= white_nits <= 1000, "HDR_DISPLAY_PARAMETERS")
    info = codec.inspect_source(path, strict_group15=False, development_pair=True)
    require(expected_sha is None or info["sha256"] == expected_sha, "HDR_PREVIEW_SOURCE_CHANGED")
    if headroom > 1:
        require(info.get("hdr_gain_map"), "HDR_PREVIEW_GAIN_MISSING")
    sw, sh = info["width"], info["height"]
    x0,y0,x1,y1 = roi or (0,0,sw,sh)
    require(0 <= x0 < x1 <= sw and 0 <= y0 < y1 <= sh, "HDR_PREVIEW_ROI")
    ratio = min(1., side / max(x1-x0,y1-y0))
    w, h = max(1,round((x1-x0)*ratio)), max(1,round((y1-y0)*ratio))
    require_memory(sw*sh*32 + w*h*16 + 192*MIB)
    if headroom == 1:
        rgb = codec._read_development(path,info)
        icc = info["icc_bytes"]
        gain, weight = None, 0.
    else:
        rgb, gain, (params, capacity), icc = source_layers(path, with_capacity=True)
        require(gain.shape[:2] == (sh,sw), "HDR_PREVIEW_GEOMETRY")
        gain = gain[y0:y1,x0:x1]
        max_gain = np.iinfo(gain.dtype).max
        weight = min(1., max(0., (math.log2(headroom)-capacity[0])/(capacity[1]-capacity[0])))
    require(rgb.shape[:2] == (sh,sw),"HDR_PREVIEW_GEOMETRY")
    rgb = rgb[y0:y1,x0:x1]
    lut, _ = linear_response(rgb.dtype, icc)
    frame = np.empty((h,w,4),dtype="<f2")
    for c in range(3):
        # Both inputs are integer images. Evaluate the transfer functions once
        # per code value, including the camera's 16-bit gain-map case.
        if weight:
            low,high,gamma,base_offset,hdr_offset = params[c]
            levels = np.arange(max_gain+1,dtype=np.float32)/max_gain
            gain_lut = np.exp2((low+(high-low)*np.power(levels,1/gamma))*weight)
            if rgb.dtype == np.uint8 and gain.dtype == np.uint8:
                combined = ((lut[:,None]+base_offset)*gain_lut-hdr_offset)*(white_nits/80.)
        plane = np.empty(rgb.shape[:2],np.float32)
        for y in range(0,len(plane),128):
            s = slice(y,y+128)
            codes = rgb[s,:,c]
            if weight:
                gains = gain[s,:,0 if gain.shape[2] == 1 else c]
                if rgb.dtype == np.uint8 and gain.dtype == np.uint8:
                    plane[s] = combined[codes,gains]
                    continue
                base = (lut[codes]+base_offset)*gain_lut[gains]-hdr_offset
            else:
                base = lut[codes]
            plane[s] = base * (white_nits/80.)
        if (w,h) != (plane.shape[1],plane.shape[0]):
            plane = np.asarray(Image.fromarray(plane).resize((w,h),Image.Resampling.BOX))
        require(np.isfinite(plane).all(), "HDR_PREVIEW_NONFINITE")
        frame[:,:,c] = np.clip(plane,-65504,65504)
    frame[:,:,3] = 1
    codec._check_unchanged(path,{k:info[k] for k in ("path","bytes","sha256")})
    return FRAME.pack(b"GMH1",w,h) + frame.tobytes()


def command(args):
    import sys
    if len(args) not in (5,9):
        raise ValueError("HDR_PREVIEW_ARGUMENTS")
    frame = render(args[0], int(args[1]), float(args[2]), float(args[3]),
                   tuple(map(int,args[5:])) or None, expected_sha=args[4])
    from .light import portable
    if portable.enabled():
        from .light.system import check_loaded
        check_loaded()
    sys.stdout.buffer.write(frame)
    return 0


def read_frame(path, side, headroom, white, roi, expected_sha):
    """Desktop adapter using the same verified I/O role as import inspection."""
    import os
    import subprocess
    from pathlib import Path
    from .image_probe import IO_PY, ROOT
    from .light import runtime as rt
    args = ["--hdr-frame",str(Path(path).resolve(strict=True)),str(side),str(headroom),str(white),
            expected_sha,*map(str,roi or ())]
    capability = rt.headers_scope()
    if capability is not None:
        argv, env = rt.worker("headers",args,rt.data_root(),value=capability)
    else:
        argv = [str(IO_PY),"-B",str(ROOT/"tools/gm_photo_probe.py"),*args]
        env = {k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
    reply = subprocess.run(argv,capture_output=True,env=env,cwd=ROOT,timeout=180,
                           creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if reply.returncode or len(reply.stdout)<FRAME.size:
        raise ValueError((reply.stdout[:300]+reply.stderr[-300:]).decode("utf8","replace"))
    magic,w,h = FRAME.unpack_from(reply.stdout)
    if magic!=b"GMH1" or not (0<w<=side and 0<h<=side) or len(reply.stdout)!=FRAME.size+w*h*8:
        raise ValueError("HDR_PREVIEW_FRAME_INVALID")
    return w,h,reply.stdout[FRAME.size:]

