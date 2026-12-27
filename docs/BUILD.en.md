# Build from the frozen engineering source kit

English · [简体中文](BUILD.md)

For an overview, see [edition selection](DOWNLOAD.en.md). This guide is for developers building or modifying the source.

## Engineering source

The [`engineering/` directory](../engineering/) contains the 550 files of this release's engineering source kit. The internal version is `0.1.2`, with this build identity.

```text
d363c8d30902146d0e2d44f7a4528c9c2c890c9b79493b7a882299212a70ed94
```

The release uses the `v0.1.2` tag. See [BUILD.txt](../engineering/BUILD.txt) and the lockfiles alongside it for the build procedure.

## Prepare and run the build

1. Copy the entire `engineering/` directory to a new writable build directory. Give the build fresh temporary directories.
2. Use the bundled `source-fetch.py` separately with `dependency-lock.json`, `exiftool-lock.json`, and `python-toolchain-lock.json` to obtain the pinned inputs. Use a dedicated download cache. Use `--verify-only` to check an existing cache. Read the applicable third-party terms before obtaining these inputs.
3. Extract the pinned Astral Windows x64 CPython 3.12.14 toolchain. Follow BUILD.txt to set up dedicated temporary directories, PATH, and the build environment, and clear PYTHONPATH and PYTHONHOME.
4. From the new engineering directory, run the pinned toolchain's `python.exe`.

   ```text
   python.exe -I -S -B build-portable.py <offline-cache> <Windows-dir>
   ```

Use the CPU and GPU outputs for CPU and Compatibility respectively. For Standard, first run `python.exe -I -B standard/prepare.py <new-folder>` from the repository root. This checks the 553 source files against standard/inputs.json. Use that directory's own locks, repeat the steps above and take only its GPU output. Keep its cache separate. Its source build SHA-256 is `c837aa0370a72d7d457543cf2b2153f647d36aa43dbdc67d48ed008466c06b3a`. Both kits and their checksums are in the materials bundle.

## Third-party source and Qt modifications

The matching materials bundle includes `third-party/USER-QT-BUILD.md`, `Prepare-User-Qt-Build.py`, the pinned Qt source, and notices.

The helper's first argument is the complete engineering ZIP in the material bundle's `engineering/` directory. Follow the bundled guide to build and substitute your modified libraries in a separate directory.

Keep the applicable licenses, notices, and source delivery materials with the build outputs. Test the functions affected by your changes. The official build's test results apply to that build. [Third-party source and notices](THIRD-PARTY.en.md)

## Offline verification

Append `--verify-inputs` to the build command in a fresh copy to check the source, dependency archives and runtime data without expanding all wheels. Use a separate fresh copy for the full build. CPU and Compatibility have 369 runtime source inputs. Standard has 370. The builder uses new files in an empty directory and checks the pinned inputs before assembly. The source build identity covers the runtime source inputs.

The Windows packages omit unused components. Standard excludes `nvperf_host.dll`, `nvrtc64_130_0.alt.dll` and `cusolverMg64_12.dll`. Compatibility excludes `cusolverMg64_11.dll`. The build keeps the original upstream archives pinned and checks the selected files. Use a fresh folder to prevent obsolete DLLs carrying over.
