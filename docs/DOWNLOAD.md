# 选择 Windows x64 便携版

[English](DOWNLOAD.en.md) · [发布说明](RELEASE-v0.1.2.md) · [已知限制](KNOWN-ISSUES.md)

下载前，请阅读并同意所有版型适用的 [Microsoft 运行组件约定](MSVC-RECIPIENT-TERMS.md)。下载任一 GPU 版的两个分包，还须阅读并同意 [NVIDIA 组件约定](NVIDIA-RECIPIENT-TERMS.md)。上述约定仅适用于相应组件，请随程序保留原始通知。 [第三方说明](THIRD-PARTY.md)

| 版本 | 如何选择 | 下载 / 解压后（GiB） |
| --- | --- | ---: |
| Standard 标准版 | RTX 50 或兼容的 GTX 16、RTX 20/30/40，驱动至少 580.00 | 2.18 / 3.72 |
| Compatibility 兼容版 | GTX 10、符合条件的较旧驱动或需在支持的显卡上回放旧 CUDA 12.4 工程，驱动至少 551.61 | 2.67 / 4.64 |
| CPU 版 | 仅用 CPU 或没有合适的 NVIDIA 驱动 | 0.35 / 0.98 |

RTX 50、GTX 10 仍待真机验证。可在帮助菜单检查设备识别，并核对实际任务使用的路线。GPU 和混合模式还需要足够的可用显存、内存和 Windows 提交空间。资源不足时可等待空闲，或在新任务中明确选择 CPU。

[发布页](https://github.com/PixelCraft2026/GradeMirror/releases/tag/v0.1.2) · [SHA256SUMS.txt](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt) · [源码与第三方材料](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Source-and-ThirdParty.zip)

- **Standard**　[GradeMirror-0.1.2-Windows-Standard-1.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-1.zip) + [GradeMirror-0.1.2-Windows-Standard-2.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-2.zip)
- **Compatibility**　[GradeMirror-0.1.2-Windows-Compatibility-1.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-1.zip) + [GradeMirror-0.1.2-Windows-Compatibility-2.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-2.zip)
- **CPU**　[GradeMirror-0.1.2-Windows-CPU.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-CPU.zip)

## 解压与启动

1. 选定一个版本。下载上表对应的文件，逐个核对 SHA-256。保留旧目录，使用新的短路径。各版独立存放。
2. CPU 版只需一个 ZIP。每个 GPU 版有两个普通 ZIP，请核对版本和英文版名，两次分别点“全部解压”，手动选**同一个上级目录**。两包分别提供不同文件，不能混用其他版本的分包。
3. 在 `GradeMirror-Standard`、`GradeMirror-Compatibility` 或 `GradeMirror-CPU` 目录内双击 `GradeMirror.exe`。可离线仿色，无需另装 Python 或 CUDA Toolkit。在解压目录打开 PowerShell，运行 `.\GradeMirror-CLI.exe doctor --json` 可检查版本和通道。GPU 执行情况以实际任务为准。
4. 工作文件写入 `%LOCALAPPDATA%\GradeMirror\012` 下各自的 CPU、cu124、cu130 目录。请先复制旧工程并保留原片和参考。旧 CUDA 12.4 工程请在兼容硬件上用兼容版或原版本回放。如需重新拟合，请另建工程，作为新结果保存。

## 导出准备

确认目标盘在写入及元数据处理后仍有 4 GiB 可用空间。对于大型 TIFF 建议先留出至少 6 GiB。请先阅读新解压目录中的 `开始使用.md`。若需向开发者反馈 GPU 兼容性，请在本机运行包内的 `Check-GPU.ps1`，先检查 `receipt.json` 再决定是否分享。请勿发送原片或完整工作目录。
