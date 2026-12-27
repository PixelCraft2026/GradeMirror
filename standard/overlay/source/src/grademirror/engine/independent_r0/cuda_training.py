"""Single-pair CUDA schedule for the frozen R0 fast fit.

The Field, gather, colour operations and M05 penalty all come from the
recipe's pinned modules. No graph, parameters or buffers survive a fit.
"""
from __future__ import annotations

import hashlib
import math
import time

import numpy as np
import torch
from torch.overrides import TorchFunctionMode

from . import core, color_lab, mapping_penalty


def _activation(device):
    """Local FP32 activation. Keep eager CUDA if this runtime cannot provide it."""
    import os
    if (torch.__version__ != "2.14.1+cu130" or torch.cuda.get_device_capability(device)[0] < 8
            or os.environ.get("USE_PYTORCH_KERNEL_CACHE") != "0"):
        return None, "runtime"
    try:
        from torch.cuda.jiterator import _create_jit_fn
        forward_fn = _create_jit_fn(
            "template <typename T> T gmScaledSin(T x) { return sinf(30.0f * x); }")
        gradient_fn = _create_jit_fn(
            "template <typename T> T gmScaledGrad(T x,T g) { return (g * cosf(30.0f * x)) * 30.0f; }")
        # Compile before capture, on deterministic data outside the fit RNG.
        # Check signed zeros and the two gradient multiplies as FP32 bit patterns.
        x = torch.arange(-32768, 32768, device=device, dtype=torch.float32) / 2048
        dy = x / 7
        expected = torch.sin(30 * x)
        gradient = (dy * torch.cos(30 * x)) * 30
        if not (torch.equal(forward_fn(x).view(torch.int32), expected.view(torch.int32))
                and torch.equal(gradient_fn(x, dy).view(torch.int32), gradient.view(torch.int32))):
            return None, "activation_mismatch"
    except (AttributeError, ImportError, NotImplementedError):
        return None, "compiler_unavailable"
    except RuntimeError as exc:
        if isinstance(exc, torch.cuda.OutOfMemoryError) or not any(
                text in str(exc).lower() for text in ("nvrtc", "jiterator", "unsupported toolchain")):
            raise
        return None, "compiler_unavailable"

    class ScaledSin(torch.autograd.Function):
        @staticmethod
        def forward(ctx, value):
            ctx.save_for_backward(value)
            return forward_fn(value)

        @staticmethod
        def backward(ctx, grad):
            return gradient_fn(ctx.saved_tensors[0], grad)

    return ScaledSin.apply, None


class _FastField(core.Field):
    # Keep the original layer, mask and bias order. Only the activation
    # and its derivative use a single elementwise kernel apiece.
    def forward(self, rgb, xy, valid=None, intensity=1.):
        act = self.scaled_sin
        color = act(self.color_features(rgb))
        position = act(self.position_features(xy))
        for layer in self.rgb_extra:
            color = act(layer(color))
        for layer in self.xy_extra:
            position = act(layer(position))
        hidden = act(self.mix_features(torch.cat((color, position), 1)))
        if valid is not None:
            hidden = hidden * valid
            if not self.cfg['halo']:
                mask = torch.ones_like(valid)
                mask[:, :, 0, :] = 0
                mask[:, :, -1, :] = 0
                mask[:, :, :, 0] = 0
                mask[:, :, :, -1] = 0
                hidden = hidden * mask
        context = act(self.neighborhood(hidden))
        decoded = act(self.decode_features(context))
        return rgb + intensity * self.edit_head(decoded)


class _RegularTiles(torch.nn.Module):
    """Share a single convolution geometry across 512px tiles and their halos."""
    def __init__(self, field):
        super().__init__()
        self.net = color_lab.display_model(field)

    def forward(self, rgb, xy):
        height, width = rgb.shape[-2:]
        extent = 514
        if (height, width) == (extent, extent):
            return self.net(rgb, xy)
        # Coordinates and real halo samples were produced by the original tiler.
        top, left = int(height < extent), int(width < extent)
        index = (slice(None), slice(None), slice(top, top+height), slice(left, left+width))

        def pad(x):
            full = x.new_zeros((1, extent, extent, x.shape[1])).permute(0, 3, 1, 2)
            full[index] = x
            return full

        # Padding the RGB input alone leaks pointwise biases through the 3x3
        # layer. Zero only the synthetic hidden features immediately before it.
        valid = rgb.new_zeros((1, 1, extent, extent))
        valid[index] = 1

        def mask(_module, args):
            return (args[0] * valid,)

        handle = self.net.inner.neighborhood.register_forward_pre_hook(mask)
        try:
            return self.net(pad(rgb), pad(xy))[index]
        finally:
            handle.remove()


def render_tiles(model, source, tile_side):
    return core.frozen.render_tiles(_RegularTiles(model), source, tile_side)


def rates(cfg):
    # The existing post-update cosine schedule runs exactly one cycle.
    end = cfg["scheduler_T_max"]
    lr = cfg["learning_rate"]
    floor = cfg["final_learning_rate"]
    values = []
    for i in range(end):
        values.append(lr)
        lr = (1 + math.cos(math.pi * (i + 1) / end)) / (1 + math.cos(math.pi * i / end)) * (lr - floor) + floor
    return values


def supported(plan, device, settings):
    if not (plan and plan.get("operation") == "fit" and plan.get("quality") == "fast"
            and plan.get("selection", {}).get("backend") == "gpu" and device == "cuda:0"
            and settings["updates"] == settings["scheduler_T_max"] == 1000
            and torch.__version__ in ("2.5.1+cu124", "2.14.1+cu130")
            and hasattr(torch.cuda, "CUDAGraph") and not torch.cuda.is_current_stream_capturing()):
        return False
    # Keep pre-Ampere hardware on the existing GPU execution path.
    if torch.cuda.get_device_capability(device)[0] < 8:
        return False
    return core.ahash(np.asarray(rates(settings), dtype=np.float64)) == (
        "76aba178192d4a86d9e33e2d22d37b22985d00ba2550bd454f449f8abddc25e4")


class _Windows(core.Picker):
    """Buffer the original four integer vectors. Hash in step order on CPU."""
    def __init__(self, before, after, cfg, seed):
        super().__init__(before, after, cfg, seed)
        self.log = torch.empty((64, 4, 484), dtype=torch.int64, device=before.device)

    def flush(self):
        pending = self.steps - len(self.hashes)
        if pending:
            for vectors in self.log[:pending].cpu().numpy():
                self.base_hash.update(vectors[:2].tobytes())
                self.hashes.append(core.ahash(vectors[2:]))

    def indices(self):
        h, w = self.cfg["baseline_training_hw"]
        device = self.before.device
        row = self.log[self.steps % len(self.log)]
        tops = torch.randint(h - 12, (484,), device=device, generator=self.generator)
        lefts = torch.randint(w - 12, (484,), device=device, generator=self.generator)
        row[0].copy_(tops)
        row[1].copy_(lefts)
        tops = torch.where(torch.randint(h - 11, (484,), device=device, generator=self.aux) == 0, h - 12, tops)
        lefts = torch.where(torch.randint(w - 11, (484,), device=device, generator=self.aux) == 0, w - 12, lefts)
        row[2].copy_(tops)
        row[3].copy_(lefts)
        self.steps += 1
        if self.steps % len(self.log) == 0:
            self.flush()
        return tops, lefts


class _Adam:
    """Use the same installed functional Adam as torch.optim.Adam.step."""
    def __init__(self, model):
        self.cfg = model.cfg
        groups, self.description = model.groups()
        self.state = []
        for group in groups:
            params = group["params"]
            self.state.append((group["weight_decay"], params,
                               [torch.zeros_like(p) for p in params],
                               [torch.zeros_like(p) for p in params],
                               [torch.zeros((), device="cpu", dtype=torch.float32) for p in params]))

    @torch.no_grad()
    def update(self, lr):
        from torch.optim.adam import adam
        cfg = self.cfg
        for decay, params, first, second, steps in self.state:
            adam(params, [p.grad for p in params], first, second, [], steps,
                 amsgrad=False, beta1=cfg["beta1"], beta2=cfg["beta2"],
                 lr=lr, weight_decay=decay, eps=cfg["epsilon"], maximize=False)


class _CaptureInputs(TorchFunctionMode):
    """Supply the pinned functions' constants and one fresh jitter buffer.

    During capture only, avoid copying constants from the CPU, and keep the
    private generator outside the graph. The context is local to this thread.
    """
    def __init__(self, generator, device):
        self.generator = generator
        count = core.REGULARIZATION["windows"]
        self.noise = torch.empty((count, 1, 1, 1), device=device, dtype=torch.float32)
        self.constants = {v: self.noise.new_tensor(v) for v in (color_lab.WHITE, mapping_penalty.LUMA)}
        self.seen = []

    def __torch_function__(self, func, types, args=(), kwargs=None):
        if func is torch.Tensor.new_tensor:
            source, key = args
            if kwargs or source.device != self.noise.device or source.dtype != self.noise.dtype:
                raise ValueError("R0_CONSTANT_BINDING")
            self.seen.append(key)
            return self.constants[key]
        if func is torch.rand:
            if (args != (self.noise.shape,) or kwargs != {"generator": self.generator, "device": self.noise.device}):
                raise ValueError("R0_JITTER_BINDING")
            self.seen.append("noise")
            return self.noise
        return func(*args, **(kwargs or {}))


def _forward(model, picker, indices, generator):
    patch, xy, valid, target = picker.extract(*indices)
    pred = model(patch, xy, valid)[:, :, 1:-1, 1:-1]
    l1 = torch.nn.functional.l1_loss(pred, target)
    penalty, curve, gain, fraction = core.sampled_penalty_lab(model, patch, xy, valid, generator)
    loss = l1 + model.cfg["mapping_coefficient"] * penalty
    return loss, l1, penalty, curve, gain, fraction


class _Step:
    """Separate graphs keep the finite-loss check before every backward."""
    def __init__(self, model, picker, indices, generator, stream):
        self.indices = indices
        inputs = _CaptureInputs(generator, indices[0].device)
        self.constants = inputs.constants
        self.noise = inputs.noise
        self.forward = torch.cuda.CUDAGraph()
        self.backward = torch.cuda.CUDAGraph()
        model.zero_grad(set_to_none=True)
        with torch.cuda.graph(self.forward, stream=stream), inputs:
            self.values = _forward(model, picker, self.indices, generator)
        if inputs.seen != [color_lab.WHITE, "noise", color_lab.WHITE, color_lab.WHITE, mapping_penalty.LUMA]:
            raise ValueError("R0_GRAPH_INPUTS")
        # The two graphs always replay sequentially in capture order.
        with torch.cuda.graph(self.backward, stream=stream, pool=self.forward.pool()):
            self.values[0].backward()
        # Backward was captured with grad=None, so it writes the entire gradient.
        # Keep those exact tensors attached until the last Adam update.
        if any(p.grad is None for p in model.parameters()):
            raise ValueError("R0_GRAPH_GRADIENTS")

    def run(self, indices, generator):
        if indices is not self.indices:
            for dest, src in zip(self.indices, indices):
                dest.copy_(src)
        self.noise.copy_(torch.rand(self.noise.shape, device=self.noise.device, generator=generator))
        self.forward.replay()
        return self.values


def _train(model, picker, generator, optimizer, lrs, progress, stream):
    capture = None
    trace = []
    reason = None
    for step, lr in enumerate(lrs, 1):
        if progress:
            progress(dict(stage="update_check", update=step))
        indices = picker.indices()
        if step == 5:
            # Four real updates on this stream warm up all required kernels.
            # No extra forwards or random draws are used for graph setup.
            try:
                capture = _Step(model, picker, indices, generator, stream)
            except RuntimeError as error:
                if "stream capture" not in str(error).lower() and "capturing stream" not in str(error).lower():
                    raise
                # A driver can reject capture. No step was replayed yet.
                if torch.cuda.is_current_stream_capturing():
                    raise
                stream.synchronize()
                reason = "capture_unavailable"
        if capture is None:
            model.zero_grad(set_to_none=True)
            values = _forward(model, picker, indices, generator)
        else:
            values = capture.run(indices, generator)
        loss = values[0]
        if not torch.isfinite(loss):
            raise FloatingPointError("NUMERICAL_FAILURE_LOSS")
        if capture is None:
            loss.backward()
        else:
            capture.backward.replay()
        optimizer.update(lr)
        if step == 1 or step % 100 == 0 or step == len(lrs):
            stream.synchronize()
            objective, l1, reg, curve, gain, fraction = (float(v.detach()) for v in values)
            entry = dict(update=step, sampled_l1=l1, objective=objective, regularizer=reg,
                         curvature_penalty=curve, gain_penalty=gain, valid_regularizer_fraction=fraction,
                         lr_used=lr)
            trace.append(entry)
            if progress:
                progress(entry)
    picker.flush()
    stream.synchronize()
    model.zero_grad(set_to_none=True)
    return trace, dict(schedule="cuda_fast_v1", graph_steps=len(lrs)-4 if capture else 0,
                       eager_steps=4 if capture else len(lrs), reason=reason)


def fit_pair(before, after, settings, device, progress=None):
    seed = settings["seed"]
    cfg = {k: v for k, v in settings.items() if k not in ("seed", "long_side", "tile_side")}
    core.configure_torch(seed)
    started = time.perf_counter()

    @torch.inference_mode()
    def convert(array):
        tensor = torch.from_numpy(array).permute(2, 0, 1)[None].to(device).contiguous(memory_format=torch.channels_last)
        return core.rgb_to_lab(tensor)[0].permute(1, 2, 0).cpu().numpy().copy()

    before, after = convert(before), convert(after)
    hashes = dict(before=core.ahash(before), after=core.ahash(after))
    core.frozen.synchronize(device)
    prepared = time.perf_counter()
    stream = torch.cuda.Stream(device=device)
    with torch.cuda.stream(stream):
        act, status = _activation(device) if cfg["omega"] == 30 else (None, "frequency")
        cls = _FastField if act is not None else core.Field
        model = cls(cfg, seed).to(device=device, memory_format=torch.channels_last)
        if act is not None:
            model.scaled_sin = act
        picker = _Windows(core.frozen.to_tensor(before, device), core.frozen.to_tensor(after, device), cfg, seed)
        generator = torch.Generator(device=device).manual_seed(core.REGULARIZATION["generator_seed"])
        optimizer = _Adam(model)
        lrs = rates(cfg)
        model.train()
        stream.synchronize()
        initialized = time.perf_counter()
        trace, schedule = _train(model, picker, generator, optimizer, lrs, progress, stream)
        ended = time.perf_counter()
        schedule.update(activation="scaled_sine_fp32" if act is not None else "separate",
                        activation_fallback=status)
        if not all(torch.isfinite(p).all() for p in model.parameters()):
            raise FloatingPointError("NUMERICAL_FAILURE_WEIGHTS")
        model.eval()
        with torch.inference_mode():
            fitted = model(core.frozen.to_tensor(before, device), core.frozen.coordinates(*before.shape[:2], device))
            mae = float(torch.nn.functional.l1_loss(fitted, core.frozen.to_tensor(after, device)))
        stream.synchronize()
    calls = len(lrs)
    return model, dict(
        parameters=sum(p.numel() for p in model.parameters()), trace=trace,
        training_seconds=ended-initialized, lab_prepare_seconds=prepared-started,
        initialization_seconds=initialized-prepared, training_service_seconds=time.perf_counter()-started,
        final_training_mae=mae, terminal_grid_hash=core.ahash(fitted),
        final_parameter_hashes={k: core.ahash(v) for k, v in model.state_dict().items()},
        initial_parameter_hashes=model.initial_hashes, base_initial_parameter_hashes=model.base_initial_hashes,
        training_array_hashes=hashes, lr_vector_sha256=core.ahash(np.asarray(lrs, dtype=np.float64)),
        window_base_sha256=picker.base_hash.hexdigest(),
        window_stream_sha256=hashlib.sha256(b"".join(bytes.fromhex(h) for h in picker.hashes)).hexdigest(),
        window_steps=len(picker.hashes), optimizer_groups=optimizer.description,
        mapping_regularization=dict(forward_batches=calls, probe_window_samples=calls*192,
                                    generator_state_sha256=core.ahash(generator.get_state())),
        model_forward_batches=calls*2+1, cuda_schedule=schedule)
