# 0.1.1 已知限制

简体中文 · [English](KNOWN-ISSUES.en.md)

本版内部构建编号为 `0.1.1`。上一版 preview.50 在 Windows 11 build 26200 已验证两版的 CPU 快速小图流程及 preview.37 驻留回收。Win11 的原生 GPU 计算和其他干净离线主机仍待验证。

- **Nahimic**：已知部分系统会将音效模块载入 GPU 工作进程。0.1.1 禁用 GPU 工作进程的旧式扩展点，并在系统允许时使用独立桌面对象。模块来源校验始终开启。保持 Nahimic 运行的原机 GPU 工作流和反馈机的搜狗输入法配置仍待复测。
- **历史工程**　部分早期混合模式配方可能提示 `HYBRID_PORTABLE_IMPLEMENTATION`。请保留创建工程的版本和原工程副本。
- **HDR**　支持范围见[格式与设备](../README.zh-CN.md#格式与设备)。HEIC、AVIF、Display P3 和直接编码的 PQ 或 HLG 图像不在本次验证范围。HDR 预览需要兼容显示设备及相应 Windows 设置。
- **长路径**　本版缩短工程保存时的临时文件名。最终目标路径本身超限时仍可能失败。
- **写入失败残留**：可能在目标旁留下 `.gm004a-…partial`。退出GradeMirror和导出进程后，可按目的地、请求键及 `intent.json` 核实归属；归属不明时保留，不要直接批量删除。
- **可信输入**：当前Pillow版本有TIFF/EXIF可能耗尽内存的已知风险，请处理可信图片。[已有安全公告](https://github.com/python-pillow/Pillow/security/advisories/GHSA-wqgw-9xfh-qf2g)
- **取消操作**：活跃处理中的GUI取消尚未验证。
- **PDF**：本版不包含Qt PDF图像插件。

反馈时请提供版型、内部版本、Windows build与复现步骤，优先使用可分享的小型样例。

[返回下载说明](DOWNLOAD.md) · [反馈问题](https://github.com/PixelCraft2026/GradeMirror/issues)
