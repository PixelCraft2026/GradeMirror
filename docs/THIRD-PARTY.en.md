# Licenses, third-party source, and notices

English · [简体中文](THIRD-PARTY.md)

GradeMirror's own code and the documentation added to this repository are licensed under [AGPL-3.0-only](../LICENSE). Third-party components retain their respective licenses. For the separate scope of brand assets, see [SOURCE-LICENSE-SCOPE.json](../engineering/SOURCE-LICENSE-SCOPE.json) in the frozen engineering kit. The manifest covers the original engineering files. The portable distribution contains components under separate terms.

## Included with the portable editions

The application directory includes the original licenses, copyright notices, and recipient terms for the applicable components in its license files and `release-info/`. All editions include Microsoft terms. The GPU editions also include NVIDIA terms. Your rights to the GradeMirror-owned AGPL code continue under the AGPL.

- [Microsoft component terms](MSVC-RECIPIENT-TERMS.en.md)
- [NVIDIA component terms](NVIDIA-RECIPIENT-TERMS.en.md)

## Complete materials for this release

The following materials are in `GradeMirror-0.1.2-Source-and-ThirdParty.zip`.

- Separate engineering kits in `engineering/` for CPU / Compatibility (550 files) and Standard (553 files).
- Corresponding source, licenses, and notices for Qt, ExifTool, and the other components shipped with this release. See `third-party/ATTACHMENTS.json` for the exact inventory.
- Instructions for modifying and independently building Qt libraries in `third-party/USER-QT-BUILD.md`.
- Original license texts and release-specific distribution notes for Microsoft, Intel, and NVIDIA components.
- The MIT license for GMNet and its real-world weights in `third-party/GMNet-LICENSE.txt`.
- The build manifest, file mappings for the portable ZIPs, and material checksums.

The full third-party source archives are in the separate materials bundle. GitHub's automatically generated **Source code (zip/tar.gz)** downloads are snapshots of the repository and contain only the materials present in that snapshot.

The official download is free of charge. The AGPL permits commercial use and charging, subject to its conditions, including corresponding source delivery where required. Separate commercial licensing can cover only rights the project owner can grant. Third-party terms continue to apply. Keep the notices and avoid implying endorsement by a vendor or the project without authorization.

[Build guide](BUILD.en.md) · [English README](../README.md)

## GPU runtimes

Compatibility uses PyTorch 2.5.1 with CUDA 12.4. Standard uses 2.14.1 with CUDA 13.0. Read the applicable NVIDIA and Intel notices and the component inventories in the materials bundle.

The Windows packages omit unused components. Standard excludes `nvperf_host.dll`, `nvrtc64_130_0.alt.dll` and `cusolverMg64_12.dll`. Compatibility excludes `cusolverMg64_11.dll`. The build keeps the original upstream archives pinned and checks the selected files. Use a fresh folder to prevent obsolete DLLs carrying over.

Before downloading, read and accept the [Microsoft runtime terms](MSVC-RECIPIENT-TERMS.en.md) for all editions. Both parts of either GPU edition also require acceptance of the [NVIDIA terms](NVIDIA-RECIPIENT-TERMS.en.md). These terms apply to the respective components. Keep the notices with the application.

See the source bundle under `third-party/` for the NVIDIA file lists, per-edition `msvc` and `intel` maps, original notices and Qt sources. Anyone redistributing the assembled binaries must independently meet the conditions for each component.
