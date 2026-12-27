# Known limitations in 0.1.2

English · [简体中文](KNOWN-ISSUES.md)

The internal build is `0.1.2`. On Windows 11 build 26200, both v0.1.0 preview.50 editions passed a small-image Fast test on CPU, and cleanup of stale sessions from preview.37 was verified. Native GPU processing on Windows 11 and operation on other clean offline machines remain unverified.

- **Mixed mode** once stopped with `HYBRID_WORKER_EXIT` when stage monitoring was incomplete in an earlier Standard test build. Wait for resource release and retry on a copy of the project. An interrupted job has no confirmed saved result.
- **Disk space** for large exports must cover encoding, metadata staging and a 4 GiB reserve. Insufficient space can surface as `EXPORT_WRITER_FAILED`. Free space, reopen a copy of the saved project and export with a fresh name.
- **Process monitoring** once returned `RAM_POOL_OBSERVATION_UNKNOWN` during GPU worker handoff in an earlier Standard test build in Fine mode. Wait for the worker to exit and try again. If the error recurs, keep the diagnostic record.
- **GPU coverage.** RTX 50, GTX 10 and a clean Windows 11 GPU installation are pending physical checks. Keep the original application and GPU environment for old recipes.
- **Nahimic.** GPU workers disable legacy extension points and use a separate Windows desktop object when possible. Module origin checks remain active. Tests on the affected PC with Nahimic running and with the reported Sogou configuration are pending.
- **New fits.** The two GPU runtimes can produce different local colors when fitting the same pair. Preserve old projects and exports. Inspect saturated edges and fine detail.
- **Older projects.** Some early Hybrid recipes may report `HYBRID_PORTABLE_IMPLEMENTATION`. Keep a copy of the original project and the version that created it.
- **HDR.** See [Formats and devices](../README.md#formats-and-devices). HEIC, AVIF, Display P3 and direct PQ or HLG encoding remain unverified. Use a compatible display with Windows HDR enabled.
- **Long paths.** Saving projects and exporting images now use shorter temporary paths. System limits can still affect the destination, user profile directory or external encoders. Try a shorter local folder and an unused filename.
- **Files left after a write failure.** A `.gm004a-…partial` file or a shorter name starting with `.g` may remain beside the destination. Short names can lack an extension. After GradeMirror and its export process exit, confirm what created the file using the destination, request key, and `intent.json`. Keep files of uncertain origin and avoid bulk deletion.
- **Trusted inputs.** Certain TIFF/EXIF inputs can exhaust memory in the bundled Pillow version. Process images from trusted sources. [Pillow security advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-wqgw-9xfh-qf2g)
- **Cancellation.** GUI cancellation during active processing remains unverified.
- **PDF.** This release omits the Qt PDF image plugin.

Validation applies to the tested hardware, drivers, file variants, and failure scenarios. When reporting a problem, include the edition, internal version, Windows build, and steps to reproduce it. Prefer a small sample that you can share.

[Back to the download guide](DOWNLOAD.en.md) · [Report an issue](https://github.com/PixelCraft2026/GradeMirror/issues)

- **Cancellation** can return `LIGHT_PLAN_CLIENT_LOST` when a separate status query follows the original CLI process exit. Keep the original operation receipt and wait until the task has stopped before retrying.
