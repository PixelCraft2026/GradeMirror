"""Tile GMNet's local branch with one global condition per photo."""
from pathlib import Path
import hashlib


def _tiles(length, *, narrow):
    # Very thin panoramas can select different small convolution kernels.
    # Retain the historical patch shapes on both axes in that case.
    if narrow:
        for start in range(0, length, 512):
            end = min(start + 512, length)
            yield start, end, max(0, start - 128), min(length, end + 128)
        return

    # In half-size pixels, down_x reaches 5, the three residual groups
    # add 3*20, the dynamic kernel and mask add 6, and upconv plus the
    # two post-shuffle convolutions add at most 5 (including odd phase).
    # Keep 80 for stride alignment. No artificial padding at photo edges.
    start = 0
    while start < length:
        left = max(0, start - 80)
        right = min(length, left + 768)
        end = length if right == length else right - 80
        yield start, end, left, right
        start = end


def predict(base, weights, *, progress=None):
    import cv2
    import numpy as np
    import torch
    import torch.nn.functional as F
    from .model import GMNet
    with Path(weights).open("rb") as handle:
        if hashlib.file_digest(handle,"sha256").hexdigest() != "83bf27bcdbf6eacfdef37f0e24ed6d79152b7386620c012ae509a59a895c875f":
            raise ValueError("GMNET_WEIGHT_IDENTITY")
        handle.seek(0)
        net = GMNet(3,1)
        net.load_state_dict(torch.load(handle, map_location="cpu", weights_only=True), strict=True)
    net.eval()
    torch.set_num_threads(4)
    cv2.setNumThreads(4)
    h,w = base.shape[:2]
    # Resample integer channels as floats to retain the cubic input precision.
    def scale(size):
        channels = [cv2.resize(base[:,:,i].astype(np.float32),size,
                              interpolation=cv2.INTER_CUBIC) for i in range(3)]
        return np.clip(np.stack(channels)/255,0,1)
    hh,hw = max(1,h//2),max(1,w//2)
    image = scale((hw,hh))
    image = np.pad(image,((0,0),(0,hh%2),(0,hw%2)),mode="edge")
    H,W = image.shape[1:]
    output = np.empty((H,W),np.float32)
    with torch.inference_mode():
        y = net.res_y(net.down2(net.down1(torch.from_numpy(scale((256,256)))[None])))
        kernel = net.sq_ker(y).reshape(64,1,3,3)
        channel = net.att_est(net.sq_chn(y))
        peak = net.sq_qmax(y)
        narrow = min(H, W) < 160
        rows = list(_tiles(H, narrow=narrow))
        cols = list(_tiles(W, narrow=narrow))
        total = len(rows)*len(cols)
        done = 0
        if progress:
            progress("gain", done, total)
        for j,end_y,y0,y1 in rows:
            for i,end_x,x0,x1 in cols:
                tile = image[:,y0:y1,x0:x1]
                x = net.res1(net.down_x(torch.from_numpy(tile.copy())[None]))
                x = x * net.mask_est(F.conv2d(x,kernel,padding=1,groups=64))
                x = net.res3(net.res2(x)*channel)
                local = peak * net.conv_last(net.act(net.HRconv(net.act(net.upsampler(net.upconv(x))))))
                output[j:end_y,i:end_x] = local[0,0,j-y0:end_y-y0,i-x0:end_x-x0].numpy()
                if progress:
                    done += 1
                    progress("gain", done, total)
    result = cv2.resize(np.maximum(output[:hh,:hw],0),(w,h),interpolation=cv2.INTER_LINEAR)
    if not np.isfinite(result).all():
        raise ValueError("HDR_GAIN_NONFINITE")
    return np.clip(result,0,1)


def detail(base, original_hdr):
    import cv2
    import numpy as np
    from ..hdr_export import linear_luminance
    def gauss(x,s):
        return cv2.GaussianBlur(x,(8*s+1,8*s+1),s,borderType=cv2.BORDER_REFLECT_101)
    def band(y):
        log = np.log2(np.maximum(y,2**-12))
        t = gauss(log,1)-gauss(log,8)
        return t, np.sqrt(np.maximum(gauss(t*t,4),0))
    def smooth(x):
        x=np.clip(x,0,1)
        return x*x*(3-2*x)
    y = linear_luminance(base)
    _, e_base = band(y)
    t, e_hdr = band(original_hdr)
    valid = cv2.erode((original_hdr>2**-12).astype(np.uint8),np.ones((161,161),np.uint8),
                      borderType=cv2.BORDER_REFLECT_101)
    a = smooth((y-.5)/.4)*(1-smooth((e_base-.01)/.02))*smooth((e_hdr-.01)/.02)*valid
    v = a*(np.tanh(16*t)/16)
    return v*gauss(a,8)-a*gauss(v,8)


def run(directory, weights, *, progress=None):
    import numpy as np
    base = np.load(directory/"base.npy", mmap_mode="r", allow_pickle=False)
    luminance = np.load(directory/"original.npy", mmap_mode="r", allow_pickle=False)
    from ..image_limits import check_geometry
    check_geometry(base.shape[1],base.shape[0])
    if base.shape != (*luminance.shape,3) or base.dtype != np.uint8 or luminance.dtype != np.float32:
        raise ValueError("HDR_WORKER_INPUT_SCHEMA")
    stops = 2*predict(base,weights,progress=progress)
    if progress:
        progress("detail")
    stops = stops + detail(base,luminance)
    if not np.isfinite(stops).all():
        raise ValueError("HDR_GAIN_NONFINITE")
    lo,hi = min(0,float(stops.min())),max(2,float(stops.max()))
    gain = np.rint(np.clip((stops-lo)/(hi-lo),0,1)*255).astype(np.uint8)
    if progress:
        progress("verify")
    np.save(directory/"gain.npy",gain,allow_pickle=False)
    return [lo,hi]
