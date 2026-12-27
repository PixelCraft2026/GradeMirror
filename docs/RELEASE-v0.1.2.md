# GradeMirror v0.1.2 · Windows x64

本版提供两套 NVIDIA GPU 运行库和一套离线 CPU 版。快速模式可并行启动计算和预览进程，并优化了训练、TIFF 导出和长路径保存。仿色和导出均在本机完成。

下载前，请阅读并同意所有版型适用的 [Microsoft 运行组件约定](MSVC-RECIPIENT-TERMS.md)。下载任一 GPU 版的两个分包，还须阅读并同意 [NVIDIA 组件约定](NVIDIA-RECIPIENT-TERMS.md)。上述约定仅适用于相应组件，请随程序保留原始通知。

[解压与升级指南](DOWNLOAD.md) · [已知限制](KNOWN-ISSUES.md) · [校验表](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt)

## 应该下载哪个版本

| 版本 | 适用场景 | 最低 NVIDIA 驱动 | 下载 / 解压后（GiB） |
| --- | --- | --- | ---: |
| GPU 标准版 Standard · cu130 | RTX 50 系列优先，也适用于符合条件的 GTX 16、RTX 20、30、40 系列 | **580.00** | 2.18 / 3.72 |
| GPU 兼容版 Compatibility · cu124 | GTX 10 系列、支持范围内的旧驱动或需要回放旧 CUDA 12.4 配方的用户 | **551.61** | 2.67 / 4.64 |
| CPU | 仅使用 CPU、没有合适的 NVIDIA 显卡或无法更新驱动 | **无需** | 0.35 / 0.98 |

表中数值是程序对 Windows 驱动的最低准入要求。显卡架构、系统组件、可用显存、内存和系统提交余量也会影响实际执行。建议使用适用于显卡和系统的较新 NVIDIA 驱动。RTX 50 系列请选标准版，不支持兼容版。GTX 10 系列请选兼容版。

标准版使用 PyTorch 2.14.1 和 CUDA 13.0，包含 `sm_120` 内核。兼容版沿用 v0.1.1 的 PyTorch 2.5.1 和 CUDA 12.4。符合条件的 RTX 20、30、40 或 GTX 16 设备若驱动达到 551.61 但低于 580.00，可先试兼容版。可在帮助菜单查看设备状态，在任务中核对实际后端。支持自动选路或手动选择，混合模式用于精细仿色。

## 安装与升级

1. CPU 版下载一个程序 ZIP。GPU 版下载同一版型的 `-1.zip` 和 `-2.zip`，两包都必需。用 PowerShell 的 `Get-FileHash -Algorithm SHA256` 核对文件与 `SHA256SUMS.txt`。
2. 将同一版型的 ZIP 分别解压到同一个新的空上级目录，让内容合并到一个 `GradeMirror-Standard` 或 `GradeMirror-Compatibility` 目录。建议使用较短的本地路径。不同版型和版本请分开存放，不要覆盖旧程序。
3. 打开 `GradeMirror.exe`。无需另装 Python 或 CUDA Toolkit。可运行 `.\GradeMirror-CLI.exe doctor --json` 自检。
4. 保留原片、参考图、原工程和旧程序，先用工程副本试开。v0.1.0 和 v0.1.1 的 GPU 配方优先在兼容硬件上用兼容版回放。旧配方若提示运行库或身份不匹配，请用创建它的版本和运行环境恢复。另建工程重新拟合会产生新结果。不同运行库的局部色彩可能略有差别。

## GPU 实测用时

同一张 4160 × 6240 的 16 位 RGB TIFF，参考图为 PNG，仿色强度 72%。Windows 10、RTX 3070 Ti 8 GB、驱动 621.47。每次从启动计算会话计到原尺寸 16 位 TIFF 导出完成，含拟合、渲染和写入，不含排队、建工程与单独的设备规划。

| 版型 | 模式 | 优化后开发版 · 3 轮中位数 | 发布包 · 单次实测 |
|---|---|---:|---:|
| 标准版 | 快速 | 33.19 秒 | 34.16 秒 |
| 兼容版 | 快速 | 33.41 秒 | 38.11 秒 |
| 标准版 | 精细 | 79.74 秒 | 91.61 秒 |
| 兼容版 | 精细 | 68.85 秒 | 87.14 秒 |

两种模式均从头拟合，分别计时。相同运行库和模式下，这组图的四项发布包输出均与此前开发版逐像素一致。磁盘速度、缓存和其他任务会影响用时。

## 其他变化与限制

- **快速模式**　在资源允许时并行启动 GPU 工作进程和预览会话，减少重复读取和导入开销，优化训练循环和 TIFF 写入。保留 1000 步训练、模块来源验证和成片读回。启动和处理耗时受磁盘、缓存及后台负载影响。
- **兼容性**　更新新版驱动组件的离线签名和路径检查。遇到启动交接文件短暂被占用时，程序会进行有限重试。保留 GPU 隔离和显存准入检查。
- **长路径导出（Bug #002）**　缩短临时文件名和内部记录路径，保留用户指定的成片名称和防覆盖检查。Windows 和外部编码器仍可能限制路径长度。
- **空间与恢复**　TIFF 编码及元数据重写需额外空间，完成后还需保留至少 4 GiB。大图建议预留 6 GiB 以上。任务中断后请等待资源释放，再用工程副本重试。
- **验证范围**　两套 GPU 运行库在 RTX 3070 Ti、驱动 621.47 上做了实机验证。RTX 50、GTX 10、最低驱动边界、独立 Windows 11 GPU 环境、Nahimic 和反馈机的搜狗输入法环境仍待实测。

## 程序包变化

清理旧版测试数据和仅供开发使用的导入入口。保留已保存工程和混合配方的身份校验。

Windows 程序包已精简。标准版移除 `nvperf_host.dll`、`nvrtc64_130_0.alt.dll`、`cusolverMg64_12.dll`，兼容版移除 `cusolverMg64_11.dll`。构建仍锁定完整的上游输入并校验实际随附文件。请解压到新目录，以免旧 DLL 残留。

## 附件

| 文件 | 字节 |
| --- | ---: |
| [`GradeMirror-0.1.2-Source-and-ThirdParty.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Source-and-ThirdParty.zip) | 176,383,128 |
| [`GradeMirror-0.1.2-Windows-CPU.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-CPU.zip) | 378,722,653 |
| [`GradeMirror-0.1.2-Windows-Compatibility-1.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-1.zip) | 1,400,252,198 |
| [`GradeMirror-0.1.2-Windows-Compatibility-2.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Compatibility-2.zip) | 1,463,688,114 |
| [`GradeMirror-0.1.2-Windows-Standard-1.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-1.zip) | 1,295,118,136 |
| [`GradeMirror-0.1.2-Windows-Standard-2.zip`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/GradeMirror-0.1.2-Windows-Standard-2.zip) | 1,042,847,762 |
| [`SHA256SUMS.txt`](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.2/SHA256SUMS.txt) | 648 |

运行程序只需相应版型的程序 ZIP。源码与第三方材料包包含两套源码、依赖锁、程序清单、许可文件和 Qt 替换说明。请阅读程序目录中的 `开始使用.md` 和 `release-info/NOTICES.md`。
