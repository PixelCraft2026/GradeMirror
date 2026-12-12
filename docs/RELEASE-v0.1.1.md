# GradeMirror 0.1.1 · Windows x64

导出默认定位到当前原图文件夹。可保留原图格式，或选择 JPEG 并设置 1–100 的质量。检测到受支持的 HDR 原图时，桌面默认导出 Ultra HDR JPEG，也可切换到 SDR。HDR 导出在仿色底图上使用 GMNet，并从原始 HDR 亮度恢复高光纹理。支持带 Adobe 增益图的 sRGB JPEG 和已验证的三通道 ISO 增益图 sRGB TIFF。普通 16 位 TIFF 按 SDR 处理。转换格式或从 HDR 生成新文件时保留已有 sRGB ICC，舍弃原容器中的 EXIF 及旧增益图。

在启用了 Windows HDR 的兼容显示器上，可直接预览 HDR 高光。切回 SDR 时，适合窗口、100% 和对比视图沿用普通 SDR 预览路径。也修复了高缩放比例下仿色强度和 JPEG 质量数字显示不全的问题。

当参考图由同一构图缩小导出时，短边相差一个像素也可能让两图落到不同训练网格。0.1.1 按较小图的尺度判断比例，将两张完整画面缩放到原图的训练网格。原始尺寸会保留供后续处理。

- 便携桌面在启动和提交 CPU 任务时使用同一套界面扩展检查。后台读图和计算继续校验各自进程内的模块。
- 识别系统目录中的 OneCoreCommonProxyStub.dll，并验证 Microsoft 离线签名。
- 保存仿色结果时使用较短的内部临时文件名，修复最终文件路径可用、临时路径却超过 Windows 传统长度限制的情况。

部分电脑上的 Nahimic 会将 AudioDevProps2.dll 载入 GPU 工作进程。0.1.1 为 GPU 工作进程禁用 Windows 旧式扩展点，并在系统允许时使用独立的 Windows 桌面对象。无论隔离是否可用，工作进程都会检查已加载模块的来源。保持 Nahimic 运行并完成原工程仿色的现场复测仍待进行。其他超长路径和此版本在反馈机上的搜狗输入法组合也待复测。

**旧工程**　兼容的已保存配方可以重新渲染。部分早期混合模式配方仍可能因执行环境身份不匹配而无法恢复，请保留旧版和原工程副本。

**安装**　CPU 版解压一个 ZIP。NVIDIA GPU 版将 GPU-1 和 GPU-2 分别解压到同一目录。从生成的 GradeMirror-CPU 或 GradeMirror-GPU 目录运行 GradeMirror.exe。将新版本解压到独立位置可以保留原安装。

<details>
<summary>下载前阅读 Microsoft 和 NVIDIA 接收者约定</summary>

### 随附 Microsoft 对象代码的接收者约定

本文仅针对GradeMirror随附的Microsoft运行组件（源码与第三方材料包内 `third-party/msvc/MSVC-FILE-MAP.json`）。分发和使用这些组件时，请同意并遵守本文及随附原许可中适用于这些组件的权利、限制与保护；该约定不提供Visual Studio开发工具本身的使用许可。

- 可随GradeMirror使用所附Microsoft运行组件，保留其版权和其它权利通知。Microsoft及其许可方保留未明确授予的权利。
- 作为GradeMirror分发者转交这些对象代码时，应作为同一应用的一部分、保持组件未修改、附带本说明和适用许可，并要求后续分发者和最终用户接受不低于原许可保护程度的约定。不以此取得单独销售、出租、提供或任意重新组合Microsoft软件的权利。
- 不移除、遮蔽或修改权利通知；不绕过组件技术限制，不进行逆向工程、反编译或反汇编，但适用法律或适用的第三方许可明确允许的范围除外。不以Microsoft商标暗示应用由Microsoft发布或背书。
- 不将Microsoft对象代码冒称AGPL授权代码，不以修改或分发其源代码的方式使其受原许可所排除的源代码披露或修改权要求约束。不得分发不获许可的预发布或调试运行组件。
- 遵守适用法律和出口限制。Microsoft组件按原许可的现状、无保证及责任限制条件提供；原许可及适用的强制性法律规定优先。

GradeMirror自有代码继续依AGPL-3.0-only授权，用户对该自有代码的使用、取得源码、研究、修改及再分发权利不因本文改变。其它第三方组件各按其原许可。

阅读分发说明（源码与第三方材料包内 `third-party/msvc/MSVC-DISTRIBUTION.md`）和Microsoft原许可（源码与第三方材料包内 `third-party/msvc/notices/Visual-Studio-2022-Community-License-EN.txt`）。适用原文及组件范围也随本版程序和完整材料包提供。

### 随附 NVIDIA 对象代码的接收者约定

适用本版 GradeMirror GPU 便携版中列于 NVIDIA 交付说明（源码与第三方材料包内 `third-party/NVIDIA-DISTRIBUTION.md`） 的 NVIDIA CUDA、NVTX 和 cuDNN 二进制。阅读并同意其中所附适用协议及以下约定后，在协议允许的范围内随 GradeMirror 使用这些组件。

- 只通过 GradeMirror 的 GPU 工作角色使用所附组件，并在适用的 NVIDIA GPU 系统上使用。保留厂商版权、许可和知识产权通知。遵守原协议对复制、修改、逆向工程、单独提供组件及出口的限制，包括适用法律明确保留的权利。
- 转交含这些组件的完整 GPU 版时，须有适用的再分发授予，随应用保留同版通知和接收者约定，并使下游分发和使用与适用原协议一致。
- NVIDIA 及其许可方保留未明确授予的权利。原协议及适用法律规定使用、支持、责任和救济。另有明确许可的组件依其适用许可。
- GradeMirror 自有源码适用 AGPL-3.0-only（源码与第三方材料包内 `LICENSE`），其权利继续按该许可行使。其它第三方组件各按原有许可。

</details>

## English

Desktop exports start in the linked original photo’s folder. Choose the original format or JPEG with quality 1–100. Supported HDR sources default to Ultra HDR JPEG, with an SDR export option. GMNet predicts gain from the graded base and the original HDR luminance contributes highlight detail. Supported inputs include sRGB Adobe gain-map JPEG and the qualified three-channel ISO gain-map sRGB TIFF layout. Cross-format and HDR derivatives retain an existing sRGB ICC profile and omit source EXIF and the old gain map.

Preview highlights directly on a compatible display with Windows HDR enabled. Switching to SDR uses the standard SDR preview for fit, 100% and comparison views. The strength and JPEG quality fields now show their values at high display scaling.

GradeMirror 0.1.1 accepts a source and reference whose aspect ratios differ by one pixel of export rounding at the smaller image scale. Both full frames use the source training grid. Native dimensions are preserved.

The portable desktop now uses the same UI-extension checks at startup and CPU submission. Reader and compute workers continue to check module origins. The Windows OneCore proxy requires its expected system location and offline Microsoft signature. A shorter temporary filename fixes project result saves that exceeded the traditional Windows path limit during staging.

GPU workers start with legacy Windows extension points disabled and use a separate Windows desktop object when available. Module origin checks remain active in either case. Successful grading on the original affected PC with Nahimic running is still unconfirmed. The feedback-machine Sogou workflow and other long-path cases also await field verification.

**Older projects**　Keep the previous version and a copy of your projects. Some early Hybrid recipes still require the execution environment that created them.

**Installation**　Extract the CPU ZIP, or extract both GPU ZIPs into the same directory for an NVIDIA system. Open GradeMirror.exe in the resulting edition folder. The source and third-party ZIP includes the matching engineering sources, locked build inputs list, library modification instructions and notices.

<details>
<summary>Microsoft and NVIDIA recipient terms</summary>

#### Microsoft object code

These terms apply to the Microsoft runtime components listed in `third-party/msvc/MSVC-FILE-MAP.json` in the source and third-party package. To distribute or use those components, accept and observe these terms and the applicable rights, restrictions and protections in the original license. This grant does not license the Visual Studio development tools.

- You may use the bundled runtime components with GradeMirror. Keep all copyright and other rights notices. Microsoft and its licensors reserve all rights they have not expressly granted.
- If you redistribute this object code, distribute it unchanged as part of the same application, include these terms and the applicable license, and require downstream distributors and end users to accept terms at least as protective as the original license. This grant gives no independent right to sell, rent, supply or recombine Microsoft software.
- Keep rights notices intact and visible. Do not circumvent technical restrictions, reverse engineer, decompile or disassemble the components, except to the extent expressly permitted by applicable law or an applicable third-party license. Do not use Microsoft trademarks to suggest that Microsoft publishes or endorses GradeMirror.
- Do not represent Microsoft object code as AGPL-licensed or modify or distribute its source in a way that subjects it to source disclosure or modification requirements excluded by the original license. Do not redistribute unauthorized prerelease or debug runtimes.
- Observe applicable law and export restrictions. Microsoft components are supplied as is, subject to the original license’s warranty disclaimers and liability limits. The original license and mandatory provisions of applicable law take precedence.

GradeMirror’s own code is licensed under AGPL-3.0-only. Your rights to use, obtain, study, modify and redistribute that code continue under that license. Other third-party components retain their respective licenses. The source and third-party package includes the distribution notes in `third-party/msvc/MSVC-DISTRIBUTION.md` and the original license in `third-party/msvc/notices/Visual-Studio-2022-Community-License-EN.txt`. The applicable original text and the list of covered components accompany this release.

#### NVIDIA object code

These terms apply to the CUDA, NVTX and cuDNN binaries listed in `third-party/NVIDIA-DISTRIBUTION.md` in the source and third-party package. Read and accept the applicable bundled agreements and the terms below before using these components with GradeMirror within the scope of those agreements.

- Use the bundled components only through GradeMirror’s GPU workers on a supported NVIDIA GPU system. Retain the vendor’s copyright, license and intellectual property notices. Observe the original agreements’ restrictions on copying, modification, reverse engineering, standalone distribution and export, subject to rights expressly preserved by applicable law.
- Redistribution of the complete GPU edition requires an applicable redistribution grant. Include the matching notices and recipient terms with the application, and ensure that downstream distribution and use comply with the applicable original agreements.
- NVIDIA and its licensors reserve all rights they have not expressly granted. The original agreements and applicable law govern use, support, liability and remedies. Separately licensed components follow their respective licenses.
- GradeMirror’s own source remains available under AGPL-3.0-only. See `LICENSE` in the source and third-party package. Other third-party components retain their respective licenses.

</details>

## 附件 / Downloads

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| [GradeMirror-0.1.1-Source-and-ThirdParty.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.1/GradeMirror-0.1.1-Source-and-ThirdParty.zip) | 163714236 | `eb48357398454bd7f0a1479ef938d0074e05294edb50999117e780c8413f6133` |
| [GradeMirror-0.1.1-Windows-CPU.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.1/GradeMirror-0.1.1-Windows-CPU.zip) | 378477644 | `585cf6c1501559500ecd0e0ffff65fa681a9bc501ed616c5d929716f190aaf97` |
| [GradeMirror-0.1.1-Windows-GPU-1.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.1/GradeMirror-0.1.1-Windows-GPU-1.zip) | 1457209711 | `2593b4fe013df583b2327004dcc763ddf680dc3db4a6a6e4021b8ddb6128a2e5` |
| [GradeMirror-0.1.1-Windows-GPU-2.zip](https://github.com/PixelCraft2026/GradeMirror/releases/download/v0.1.1/GradeMirror-0.1.1-Windows-GPU-2.zip) | 1448934927 | `97262f0f04cbdd28a9b28c9ff023b0c203dae72c59b8d9c79b4e6763cc5a25ea` |
