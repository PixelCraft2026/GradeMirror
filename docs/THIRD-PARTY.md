# 许可、第三方源码与通知

简体中文 · [English](THIRD-PARTY.en.md)

GradeMirror自有代码及本仓库新增说明采用 [AGPL-3.0-only](../LICENSE)。第三方组件各按其许可，品牌素材的范围另见冻结工程的 [SOURCE-LICENSE-SCOPE.json](../engineering/SOURCE-LICENSE-SCOPE.json)。该清单绑定原工程文件，不是整个二进制便携包的统一许可声明。

## 随便携版提供

相应组件的原许可、版权通知和接收者约定位于程序目录原有的许可文件及新增的 `release-info/`。三版均提供Microsoft约定，GPU版另提供NVIDIA约定；这些约定不额外限制自有AGPL代码的权利。

- [Microsoft组件约定](MSVC-RECIPIENT-TERMS.md)
- [NVIDIA组件约定](NVIDIA-RECIPIENT-TERMS.md)

## 同版完整材料

在 `GradeMirror-0.1.2-Source-and-ThirdParty.zip` 中提供以下材料。

- 两份工程 ZIP 位于 `engineering/`，CPU 与兼容版共用 550 项，标准版 553 项。
- Qt、ExifTool及其它已随版提供的对应源码、许可和通知；精确成员见 `third-party/ATTACHMENTS.json`。
- Qt库修改与独立构建指引，见 `third-party/USER-QT-BUILD.md`。
- Microsoft、Intel及NVIDIA的原许可和随版分发说明。
- GMNet 网络和真实照片权重的 MIT 许可，见 `third-party/GMNet-LICENSE.txt`。
- 本版构建清单、便携 ZIP 成员映射与材料校验和。

完整第三方源码归档位于同版材料包内。GitHub 自动生成的仓库快照不包含全部第三方材料。

官方软件下载免费；AGPL允许收费及商业使用，并要求遵守其源码交付等条件。任何另行商定的商业授权仅能覆盖项目拥有相应权利的部分，不替代第三方条款。保留通知，不以厂商或项目名称暗示未经提供的背书。

[构建入口](BUILD.md) · [返回中文首页](../README.zh-CN.md)

## GPU 运行库

兼容版使用 PyTorch 2.5.1 与 CUDA 12.4，标准版使用 2.14.1 与 CUDA 13.0。各自适用的 NVIDIA、Intel 条款和组件清单见材料包。

Windows 程序包已精简。标准版移除 `nvperf_host.dll`、`nvrtc64_130_0.alt.dll`、`cusolverMg64_12.dll`，兼容版移除 `cusolverMg64_11.dll`。构建仍锁定完整的上游输入并校验实际随附文件。请解压到新目录，以免旧 DLL 残留。

下载前，请阅读并同意所有版型适用的 [Microsoft 运行组件约定](MSVC-RECIPIENT-TERMS.md)。下载任一 GPU 版的两个分包，还须阅读并同意 [NVIDIA 组件约定](NVIDIA-RECIPIENT-TERMS.md)。上述约定仅适用于相应组件，请随程序保留原始通知。

源码与第三方材料包的 `third-party/` 下有 NVIDIA 文件表、分版的 `msvc` 和 `intel` 清单、原始通知及 Qt 源码。再次分发程序包时，分发者须自行满足各项许可条件。
