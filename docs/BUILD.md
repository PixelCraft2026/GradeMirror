# 从冻结工程源码构建

简体中文 · [English](BUILD.en.md)

请参阅[版本选择指南](DOWNLOAD.md)。本页面向构建或修改源码的开发者。

## 工程位置

本仓库 [`engineering/`](../engineering/BUILD.txt) 包含本版工程源包的 550 项文件。内部版本为 `0.1.2`，构建身份如下。

```text
d363c8d30902146d0e2d44f7a4528c9c2c890c9b79493b7a882299212a70ed94
```

发布标签为 `v0.1.2`。构建流程见 [BUILD.txt](../engineering/BUILD.txt) 及同目录锁文件。

## 构建准备与入口

1. 将整个 `engineering/` 复制到新的可写构建目录。不要在旧构建结果上直接复用临时目录。
2. 使用工程内 `source-fetch.py`，分别按 `dependency-lock.json`、`exiftool-lock.json`、`python-toolchain-lock.json` 取得固定输入；为下载缓存使用独立目录。已有缓存可使用 `--verify-only` 只核对。取件前阅读相应第三方条款。
3. 解压锁定的 Astral Windows x64 CPython 3.12.14 工具链，按 BUILD.txt 设置独立的临时目录、PATH及构建环境，清除 PYTHONPATH/PYTHONHOME。
4. 从新的工程目录，用指定工具链中的 `python.exe` 执行：

   ```text
   python.exe -I -S -B build-portable.py <offline-cache> <Windows-dir>
   ```

上述工程的 CPU 和 GPU 输出分别用于 CPU 版和兼容版。标准版请先在仓库根目录运行 `python.exe -I -B standard/prepare.py <新目录>`，按 standard/inputs.json 校验并生成 553 个工程文件。使用生成目录内的锁和独立缓存重复上述步骤，取 GPU 输出。标准版构建身份为 `c837aa0370a72d7d457543cf2b2153f647d36aa43dbdc67d48ed008466c06b3a`。同版材料包提供两份完整工程和各自的摘要。

## 第三方源码和修改 Qt

同版材料包提供 `third-party/USER-QT-BUILD.md`、`Prepare-User-Qt-Build.py`、固定Qt源码及通知。

脚本的第一个参数是材料包 `engineering/` 内的完整工程 ZIP。按随包指引在独立目录构建和替换自己修改的库。

构建输出须保留相应许可、通知和源码交付材料。修改后的版本不自动继承官方构建的验证结果；请根据实际改动验证受影响功能。[第三方材料说明](THIRD-PARTY.md)

## 离线核对

在独立新目录内给构建命令加上 `--verify-inputs`，可以在不展开整套 wheel 的情况下核验源码、依赖归档和运行数据。完整构建请另用全新的工程目录。CPU 与兼容版有 369 项运行源码输入，标准版有 370 项。构建工具在新目录创建文件，按锁定清单验证输入。程序内的源码标识只覆盖运行源码输入。

Windows 程序包已精简。标准版移除 `nvperf_host.dll`、`nvrtc64_130_0.alt.dll`、`cusolverMg64_12.dll`，兼容版移除 `cusolverMg64_11.dll`。构建仍锁定完整的上游输入并校验实际随附文件。请解压到新目录，以免旧 DLL 残留。
