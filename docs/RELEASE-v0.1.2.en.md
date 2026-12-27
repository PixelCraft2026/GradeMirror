# GradeMirror v0.1.2 · Windows x64

This version offers two NVIDIA GPU editions and an offline CPU edition. Fast mode can start the compute and preview processes in parallel. The update also improves training, TIFF export and saving to deeply nested folders. Processing stays on your computer.

Before downloading, read and accept the [Microsoft runtime terms](MSVC-RECIPIENT-TERMS.en.md) for all editions. Both parts of either GPU edition also require acceptance of the [NVIDIA terms](NVIDIA-RECIPIENT-TERMS.en.md). These terms apply to the respective components. Keep the notices with the application.

[Installation and upgrades](DOWNLOAD.en.md) · [Known issues](KNOWN-ISSUES.en.md) · [Checksums](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt)

## Choose your edition

| Edition | Recommended for | Minimum NVIDIA driver | Download / extracted (GiB) |
| --- | --- | --- | ---: |
| GPU Standard · cu130 | RTX 50 and eligible GTX 16 or RTX 20, 30 and 40 cards | **580.00** | 2.18 / 3.72 |
| GPU Compatibility · cu124 | GTX 10, eligible older drivers and CUDA 12.4 recipes | **551.61** | 2.67 / 4.64 |
| CPU | CPU-only use, unsupported GPUs or machines where the driver cannot be updated | **None** | 0.35 / 0.98 |

These are the Windows driver thresholds enforced by GradeMirror. GPU architecture, system components, free VRAM, RAM and Windows commit headroom also affect eligibility. Use a recent NVIDIA driver supported by your card and operating system. RTX 50 requires Standard. Use Compatibility for GTX 10.

Standard ships with PyTorch 2.14.1 and CUDA 13.0, including `sm_120` kernels. Compatibility retains the PyTorch 2.5.1 and CUDA 12.4 runtime used in v0.1.1. Eligible GTX 16 or RTX 20, 30 and 40 systems with drivers from 551.61 up to but excluding 580.00 can try Compatibility. Check device status under Help and confirm the backend actually used by the task. You can select a backend manually or use automatic selection. Hybrid mode is available for Fine matching.

## Install or upgrade

1. Download the single CPU ZIP or both `-1.zip` and `-2.zip` files for one GPU edition. Check each file against `SHA256SUMS.txt` with `Get-FileHash -Algorithm SHA256` in PowerShell.
2. Extract each ZIP of the chosen edition to the same new, empty parent folder. Both GPU ZIPs populate a single `GradeMirror-Standard` or `GradeMirror-Compatibility` directory. Choose a short local path. Keep different versions and editions in separate folders.
3. Open `GradeMirror.exe`. No separate Python or CUDA Toolkit installation is required. For a diagnostic check, run `.\GradeMirror-CLI.exe doctor --json`.
4. Keep your original photos, references, projects and previous application. Open a project copy first. Try Compatibility on supported hardware for v0.1.0 and v0.1.1 GPU recipes. If a runtime or identity check rejects an older recipe, use the application and environment that created it. Refitting in a separate project produces a new result. Local color differences are possible across runtimes.

## GPU timings

We used a 4160 × 6240 16-bit RGB TIFF and a PNG reference at 72% strength on Windows 10 with an RTX 3070 Ti (8 GB) and driver 621.47. Each run includes session startup, fitting, rendering and full-size 16-bit TIFF export. Queue time, project creation and separate device planning are excluded.

| Edition | Mode | Optimized development build · median of 3 | Release build · 1 run |
|---|---|---:|---:|
| Standard | Fast | 33.19 s | 34.16 s |
| Compatibility | Fast | 33.41 s | 38.11 s |
| Standard | Fine | 79.74 s | 91.61 s |
| Compatibility | Fine | 68.85 s | 87.14 s |

Both modes started from a fresh fit. On this pair, the four release outputs matched the development outputs pixel for pixel within each runtime and mode. Storage, caching and other workloads affect timings.

## Changes and limitations

- **Fast mode** can start the GPU worker and preview session in parallel when resources allow. This update reduces repeated reads and imports and improves the training loop and TIFF writes. Training still uses 1,000 steps. Module verification and output readback remain enabled. Disk performance, caches and background activity affect elapsed time.
- **Compatibility** improvements include offline signature and path verification for additional driver components and bounded retries when the session identity file is briefly inaccessible during startup. GPU isolation and VRAM checks remain in place.
- **Long export paths (Bug #002)** now use shorter temporary names and internal paths. The requested filename and overwrite protection are preserved. Windows and external encoders may still impose path limits.
- **Disk space and recovery** matter when encoding TIFFs and rewriting metadata. Keep at least 4 GiB free after accounting for these operations. Allow at least 6 GiB for large images. If a task stops, wait for resources to be released and retry on a copy.
- **Validation** used an RTX 3070 Ti with driver 621.47 for both GPU runtimes. RTX 50, GTX 10, minimum driver boundaries, a separate Windows 11 GPU host, Nahimic and the reported Sogou input method setup still need hardware testing.

## Package contents

This release removes obsolete test data and disables a development-only import path. Saved projects and Hybrid recipes still require identity checks.

The Windows packages omit unused components. Standard excludes `nvperf_host.dll`, `nvrtc64_130_0.alt.dll` and `cusolverMg64_12.dll`. Compatibility excludes `cusolverMg64_11.dll`. The build keeps the original upstream archives pinned and checks the selected files. Use a fresh folder to prevent obsolete DLLs carrying over.

## Assets

| File | Bytes |
| --- | ---: |
| [`GradeMirror-0.1.2-Source-and-ThirdParty.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Source-and-ThirdParty.zip) | 176,383,128 |
| [`GradeMirror-0.1.2-Windows-CPU.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-CPU.zip) | 378,722,653 |
| [`GradeMirror-0.1.2-Windows-Compatibility-1.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-1.zip) | 1,400,252,198 |
| [`GradeMirror-0.1.2-Windows-Compatibility-2.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-2.zip) | 1,463,688,114 |
| [`GradeMirror-0.1.2-Windows-Standard-1.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-1.zip) | 1,295,118,136 |
| [`GradeMirror-0.1.2-Windows-Standard-2.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-2.zip) | 1,042,847,762 |
| [`SHA256SUMS.txt`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt) | 648 |

Only the program ZIPs for your edition are required to run GradeMirror. The source and third-party bundle contains two source kits, dependency locks, program inventories, licenses and Qt replacement instructions. Read `开始使用.md` and `release-info/NOTICES.md` in the application folder.
