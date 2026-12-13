"""Reconstruct original HDR luminance in I/O and isolate neural inference."""
import hashlib
import io
from pathlib import Path
import tempfile
import time
from .hdr_container import encode_gain, iso_parameters, jpeg_gain, require, write_with_gain


# A resident export host belongs to just one session. Keep one immutable
# encoded auxiliary JPEG, never the source, the result RGB or the proof file.
# Changing primary JPEG quality or destination does not affect the gain.
_GAIN_CACHE_LIMIT = 16 * 1024**2
_last_gain = None


def linear_response(dtype, profile):
    import numpy as np
    maximum = np.iinfo(dtype).max
    levels = np.arange(maximum+1,dtype=np.float64)/maximum
    linear = np.where(levels<=.04045,levels/12.92,((levels+.055)/1.055)**2.4)
    coeff = (.212671,.715160,.072169)
    # Use the embedded tabulated sRGB curve for the qualified camera profile.
    if profile:
        import hashlib, struct
        if hashlib.sha256(profile).hexdigest()=="2b3aa1645779a9e634744faf9b01e9102b0c9b88fd6deced7934df86b949af7e":
            n, = struct.unpack_from(">I",profile,128)
            tags = dict((name,(offset,length)) for name,offset,length in
                        (struct.unpack_from(">4sII",profile,132+i*12) for i in range(n)))
            off,_ = tags[b"rTRC"]
            table = np.frombuffer(profile,">u2",1024,off+12)
            linear = np.interp(levels,np.linspace(0,1,1024),table)/65535
            coeff = tuple(v/65536 for v in (14581,46981,3972))
    return linear.astype(np.float32), coeff


def linear_luminance(pixels, gain=None, parameters=None, profile=None):
    import numpy as np
    linear, coeff = linear_response(pixels.dtype, profile)
    result = np.empty(pixels.shape[:2],np.float32)
    if gain is not None:
        # Camera gain codes are integers. Evaluate the same float32 transfer
        # once per code, instead of raising every pixel to the same power.
        maximum = np.iinfo(gain.dtype).max
        levels = np.arange(maximum + 1, dtype=np.float32) / maximum
        tables = [np.exp2(low + (high - low) * levels**(1/gamma))
                  for low,high,gamma,_,_ in parameters]
    for y in range(0,len(pixels),128):
        sl = slice(y,y+128)
        acc = np.zeros_like(result[sl])
        for c in range(3):
            value = linear[pixels[sl,:,c]]
            if gain is not None:
                off_base,off_hdr = parameters[c][3:]
                scale = tables[c][gain[sl,:,0 if gain.shape[2]==1 else c]]
                value = (value+off_base)*scale-off_hdr
            acc += coeff[c]*value
        result[sl] = acc
    return result


def source_layers(source, *, with_capacity=False):
    import numpy as np
    from PIL import Image, ImageOps
    from .engine import photo_codec as codec
    with open(source,"rb") as handle:
        info = codec._development_header(source,handle)
        rgb = codec._read_development(source,info)
        if info.get("hdr_gain_map") == "iso-tiff":
            import tifffile
            with tifffile.TiffFile(source) as tf:
                page = tf.pages[0].pages[0]
                params = iso_parameters(page.tags[52557].value, with_capacity=with_capacity)
                gain = page.asarray(maxworkers=4)
                require(gain.ndim==3 and gain.shape[2]==3 and gain.dtype in (np.uint16,np.uint8),
                        "HDR_TIFF_GAIN_SCHEMA")
        elif info.get("hdr_gain_map") == "adobe-jpeg":
            off,length,*details = jpeg_gain(handle, with_capacity=with_capacity)
            params = tuple(details) if with_capacity else details[0]
            handle.seek(off)
            with Image.open(io.BytesIO(handle.read(length))) as image:
                from .image_limits import check_geometry
                check_geometry(*image.size)
                require(image.mode in ("L","RGB"),"HDR_JPEG_GAIN_SCHEMA")
                # The auxiliary image uses the base's unrotated coordinate system.
                orientation = info.get("original_orientation",1)
                rotations = [None,None,Image.Transpose.FLIP_LEFT_RIGHT,Image.Transpose.ROTATE_180,
                             Image.Transpose.FLIP_TOP_BOTTOM,Image.Transpose.TRANSPOSE,Image.Transpose.ROTATE_270,
                             Image.Transpose.TRANSVERSE,Image.Transpose.ROTATE_90]
                oriented = image if orientation == 1 else image.transpose(rotations[orientation])
                gain = np.array(oriented)
        else:
            raise ValueError("HDR_SOURCE_GAIN_MISSING")
    if gain.ndim == 2:
        gain = gain[:,:,None]
    if gain.shape[:2] != rgb.shape[:2]:
        require(abs(gain.shape[0]*rgb.shape[1]-gain.shape[1]*rgb.shape[0]) <= max(rgb.shape[:2]),
                "HDR_GAIN_ASPECT")
        gain = np.stack([np.asarray(Image.fromarray(gain[:,:,i]).resize(
            (rgb.shape[1],rgb.shape[0]),Image.Resampling.BILINEAR)) for i in range(gain.shape[2])],axis=2)
    return rgb, gain, params, info["icc_bytes"]


def original_luminance(source):
    return linear_luminance(*source_layers(source))


def worker_budget(pixels):
    from .image_limits import GIB, MIB
    # Torch, convolution tiles and full-resolution float detail planes.
    # Retain the previous 6 GiB floor for qualified native exports.
    step = 64 * MIB
    estimate = 2 * GIB + 64 * pixels
    return max(6 * GIB, ((estimate + step - 1) // step) * step)


def write(path, base, icc, quality, source, check):
    from .gm004a_export import ExportError
    try:
        _write(path, base, icc, quality, source, check)
    except InterruptedError:
        raise
    except MemoryError as error:
        raise ExportError("EXPORT_HDR_MEMORY", "HDR 图像写入时可用内存不足。") from error
    except (ValueError, RuntimeError, OSError) as error:
        raise ExportError("EXPORT_HDR_FAILED", f"HDR 导出失败：{error}") from error


def _write(path, base, icc, quality, source, check):
    global _last_gain
    from .common import sha_file
    from .light import runtime as rt
    from .light.system import packaged
    from . import hdr_memo
    from .light.eta import emit

    # Only the desktop's temporary proof is allowed to use the reopen
    # cache or progress sidecar. Never put either in the user's export folder.
    folder = Path(path).parent
    proof = folder.name.startswith("gmh-") and folder.parent == rt.data_root()/"hdr-jobs"
    memo = folder.parent/"last-gain.dat" if proof else None
    def report(stage, done=None, total=None):
        if proof:
            emit(folder/"progress.json", stage, done, total)

    check()
    report("source")
    source = Path(source)
    source_sha = sha_file(source)
    key = (source_sha, base.shape, base.dtype.str, hashlib.sha256(base).digest(),
           hashlib.sha256(icc).digest() if icc is not None else None)
    saved = _last_gain
    tail = saved[1] if saved is not None and saved[0] == key else None
    if tail is None and memo:
        tail = hdr_memo.load(memo, key, _GAIN_CACHE_LIMIT)
    check()
    generated = tail is None
    if not generated:
        report("reuse")
        # Authenticate the same dependencies even when no child has to run.
        rt.verify_role(rt.snapshot()["cpu"], "cpu", full=True)
        packaged(rt.ROOT/"models/gmnet/G_realworld.pth")
    else:
        _last_gain = saved = None
        report("luminance")
        tail = _generate_gain(base, source, check, report if proof else None)
        check()
        require(sha_file(source) == source_sha, "HDR_SOURCE_CHANGED")
    check()
    report("encode")
    write_with_gain(path, base, icc, quality, tail)
    check()
    if len(tail) <= _GAIN_CACHE_LIMIT:
        _last_gain = (key, tail)
        if memo and generated:
            hdr_memo.save(memo, key, tail)


def _generate_gain(base, source, check, progress=None):
    import numpy as np
    from .common import strict_load
    from .light import runtime as rt, portable
    from .winproc import OwnedJob
    root = rt.data_root()/"hdr-jobs"
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="g",dir=root) as tmp:
        work = Path(tmp)
        check()
        np.save(work/"original.npy",original_luminance(source),allow_pickle=False)
        np.save(work/"base.npy",base,allow_pickle=False)
        if progress:
            progress("model")
        exe = rt.verify_role(rt.snapshot()["cpu"],"cpu")
        job = OwnedJob(worker_budget(base.shape[0] * base.shape[1]))
        try:
            job.spawn(portable.argv(exe,rt.ENTRY,"hdr-gain",work,external=True),str(rt.ROOT),rt.launch_env(exe,work))
            deadline = time.monotonic()+900
            last = None
            while job.poll() is None:
                check()
                if progress:
                    from .live_json import read_live_json
                    from .common import GMError
                    try:
                        row = read_live_json(work/"progress.json", timeout=0)
                    except (GMError, OSError, ValueError):
                        row = {}
                    if row and row != last:
                        progress(row.get("stage"), row.get("done"), row.get("total"))
                        last = row
                if time.monotonic()>deadline:
                    raise TimeoutError("HDR_WORKER_TIMEOUT")
                time.sleep(.15)
            if not (work/"result.json").is_file():
                raise RuntimeError("HDR_WORKER_EXIT_"+str(job.poll()))
            result = strict_load(work/"result.json")
            if result.get("error") == "HDR_WORKER_MEMORY":
                raise MemoryError("HDR_WORKER_MEMORY")
            require(job.poll()==0 and result.get("ok"),result.get("error","HDR_WORKER_FAILED"))
        finally:
            if job.child and job.poll() is None:
                job.terminate()
                job.wait()
            job.close()
        check()
        gain = np.load(work/"gain.npy",allow_pickle=False)
        require(gain.shape==base.shape[:2] and gain.dtype==np.uint8,"HDR_GAIN_SHAPE")
        return encode_gain(gain, result["stops"])


def worker(directory):
    import sys
    from .common import atomic_json, reject_reparse
    from .light import runtime as rt, portable
    from .light.system import check_loaded, packaged
    directory = Path(directory)
    require(directory.is_absolute() and directory.parent == rt.data_root()/"hdr-jobs"
            and directory.is_dir() and portable.state().role=="cpu", "HDR_WORKER_SCOPE")
    reject_reparse(directory)
    for name in ("base.npy","original.npy"):
        reject_reparse(directory/name)
    try:
        row = rt.snapshot()["cpu"]
        exe = rt.verify_role(row,"cpu",full=True)
        require(exe==Path(sys.executable).resolve(),"HDR_WORKER_IDENTITY")
        rt.attach_external(exe)
        import numpy, torch, cv2
        origins = {r["path"]:r for r in row["files"]}
        require(all(str(Path(m.__file__).resolve()) in origins for m in (numpy,torch,cv2)), "HDR_WORKER_ORIGIN")
        check_loaded(allowed_external=origins)
        from .hdr_model.inference import run
        from .light.eta import emit
        def progress(stage, done=None, total=None):
            emit(directory/"progress.json", stage, done, total)
        stops = run(directory,packaged(rt.ROOT/"models/gmnet/G_realworld.pth"), progress=progress)
        check_loaded(allowed_external=origins)
        atomic_json(directory/"result.json",dict(ok=True,stops=stops))
        return 0
    except Exception as error:
        reason = "HDR_WORKER_MEMORY" if isinstance(error, MemoryError) else str(error) or type(error).__name__
        atomic_json(directory/"result.json",dict(ok=False,error=reason))
        return 1
