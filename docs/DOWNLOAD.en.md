# Choose your Windows x64 edition

[简体中文](DOWNLOAD.md) · [Release notes](RELEASE-v0.1.2.en.md) · [Known issues](KNOWN-ISSUES.en.md)

Before downloading, read and accept the [Microsoft runtime terms](MSVC-RECIPIENT-TERMS.en.md) for all editions. Both parts of either GPU edition also require acceptance of the [NVIDIA terms](NVIDIA-RECIPIENT-TERMS.en.md). These terms apply to the respective components. Keep the notices with the application. [Component notices](THIRD-PARTY.en.md)

| Edition | When to use it | Download / extracted (GiB) |
| --- | --- | ---: |
| Standard | RTX 50 or compatible RTX 20/30/40 and GTX 16 with driver 580.00 or newer | 2.18 / 3.72 |
| Compatibility | GTX 10, older supported drivers from 551.61, or older CUDA 12.4 projects on compatible hardware | 2.67 / 4.64 |
| CPU | CPU-only operation, including machines without a compatible NVIDIA driver | 0.35 / 0.98 |

RTX 50 and GTX 10 still need physical testing. Check Help for device detection and the actual route on your computer. GPU and Hybrid need sufficient free VRAM, RAM and Windows commit headroom. Free up resources or explicitly choose CPU for a new match. Keep existing projects with their original application when needed.

[Release page](https://github.com/PixelCraft2026/GradeMirror/releases/tag/v0.1.2) · [SHA256SUMS.txt](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt) · [Source and third-party materials](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Source-and-ThirdParty.zip)

- **Standard**　[GradeMirror-0.1.2-Windows-Standard-1.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-1.zip) + [GradeMirror-0.1.2-Windows-Standard-2.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-2.zip)
- **Compatibility**　[GradeMirror-0.1.2-Windows-Compatibility-1.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-1.zip) + [GradeMirror-0.1.2-Windows-Compatibility-2.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-2.zip)
- **CPU**　[GradeMirror-0.1.2-Windows-CPU.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-CPU.zip)

## Extract and start

1. Obtain one set, verify SHA-256, and use a new short directory. Keep earlier installations intact. Never overlay editions.
2. CPU uses one ZIP. For a GPU build extract both ordinary ZIPs separately into the **same parent folder**. Each part contributes different files. Make sure both archives have the same edition and version. Correct the default folder suggested by Windows.
3. Run `GradeMirror.exe` inside `GradeMirror-Standard`, `GradeMirror-Compatibility` or `GradeMirror-CPU`. Matching can run offline. Python and the CUDA Toolkit are bundled or unnecessary. Run `.\GradeMirror-CLI.exe doctor --json` from PowerShell in the extracted folder to check version and channel. A successful check alone does not establish GPU execution.
4. Work files use `%LOCALAPPDATA%\GradeMirror\012` with separate CPU, cu124 and cu130 folders. Duplicate old projects before opening. Preserve originals and reference files. Reopen CUDA 12.4 projects on compatible hardware with Compatibility or the original application. If a recipe is rejected, a separate new fit creates a new result.

## Before exporting

Keep at least 4 GiB free after allowing for the image and metadata passes. For large TIFFs, start with at least 6 GiB free. Read `开始使用.md` in the extracted directory first. To report GPU compatibility, run the included `Check-GPU.ps1` locally and inspect `receipt.json` before sharing it. Keep photos and working folders private.
