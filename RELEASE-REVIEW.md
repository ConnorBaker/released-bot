# Release review: December 2026

Baseline: tool [`62fa6077`](https://github.com/ConnorBaker/released-bot/commit/62fa6077), data
[`e5e2b71b`](https://github.com/ConnorBaker/released-bot/blob/e5e2b71b/PROVENANCE.md#failing-the-run).
These are review decisions about those artifacts, not assertions about later releases. For live coverage and
blockers use `verify` or the report on `data`.

## Reconstructed or explained

- **DALI 2.5.0, CUDA 12 and 13.** The tagged [CMake instructions](https://github.com/NVIDIA/DALI/blob/8051e0a3704791f7c65bddeaef21ea89f23b1838/CMakeLists.txt#L254-L258)
  configure [version.h.in](https://github.com/NVIDIA/DALI/blob/8051e0a3704791f7c65bddeaef21ea89f23b1838/dali/core/version.h.in#L28-L36)
  with `2.5.0`, `2`, `5`, `0`, and an empty suffix. The resulting blob
  `230702ccc1f7c2d7c3768b39f14ab1584b986633` matches `nvidia/dali/include/dali/core/version.h` in all four wheel
  indexes. Check the content, including headers marked executable, rather than ignoring the path.
- **NeMo Relay 1.0.0 and 1.0.1.** Both source distributions match their recorded SHA-256 and full indexes.
  [Maturin](https://github.com/PyO3/maturin/blob/v1.12.6/src/source_distribution.rs#L387-L405) makes the inferred
  `README.md` explicit. In the six named crates, removing just this line from each manifest reproduced the
  tagged blob, and each sibling README matched. Check this exact edit for 1.x rather than trusting generated
  manifests. The [release recipes](https://github.com/NVIDIA/NeMo-Relay/blob/2e709eebed567dce512d61e4a0f1d4776bb7f48a/justfile#L2389-L2440)
  stamp the package version. The already configured patch-version rule applies to 1.0.1 only after other checks pass.
  The [binding](https://github.com/NVIDIA/NeMo-Relay/blob/2e709eebed567dce512d61e4a0f1d4776bb7f48a/pyproject.toml#L131-L136)
  packages the `crates/python` dependency graph, not the standalone Rust SDK. The 110 omissions in each sdist are
  14 SDK paths, three explicitly excluded documentation tests, 85 [plugin ABI test and fixture paths](https://github.com/NVIDIA/NeMo-Relay/blob/2e709eebed567dce512d61e4a0f1d4776bb7f48a/crates/plugin-abi/Cargo.toml#L13),
  six files in two nested plugin-host fixture packages, contributor guidance and one typing test. Keep checking
  neighboring tests and fixtures that are shipped.
- **Transformer Engine 2.22.0.** The sparse attention `README.md` documents the experimental API. Neither
  [wheel package data](https://github.com/NVIDIA/TransformerEngine/blob/25c42352271bbd5e5d9751ff0b7ff4a14cd109cc/setup.py#L392-L409)
  nor the [Torch manifest](https://github.com/NVIDIA/TransformerEngine/blob/25c42352271bbd5e5d9751ff0b7ff4a14cd109cc/transformer_engine/pytorch/MANIFEST.in)
  requires it. Excuse that exact source path for the group, not all Markdown or the whole directory.

## Exactly acknowledged, not general exceptions

Compare Git blob IDs in each wheel index with the library in the NVIDIA archive selected for the same build,
operating system, architecture and CUDA variant. This establishes agreement between distribution channels, **not**
a reproducible build from source.

- **libmathdx-cu13 0.5.0.7.** The [MathDx Tile 0.5.0 manifest](https://developer.download.nvidia.com/compute/mathdx-tile/redist/redistrib_0.5.0.json)
  identifies this build. Download each archive relative to that manifest, verify its SHA-256 and run
  `python3.14 -I python/released_bot/indexer.py ARCHIVE`. The `cublasdx`, `cufftdx`, `cusolverdx` and `nvcompdx`
  `.tilelib` files match on Linux SBSA and x86_64 (`lib/`) and Windows ARM64 and x86_64 (`bin/arm64` and `bin/x64`;
  wheel `bin/arm64` and `bin/x86_64`). All 16 match, including the four paths differing between Linux wheels.
- **NVSHMEM 3.9.1, CU12 and CU13.** Select `libnvshmem` in the [recorded manifest](https://github.com/ConnorBaker/released-bot/blob/e5e2b71b/redist/nvidia/nvshmem/3.9.1/manifest.json),
  then `linux-sbsa` or `linux-x86_64` and `cuda12` or `cuda13`. The matching archive indexes already exist on
  `data`. All 56 device library entries match (13 per CU12 wheel and 15 per CU13 wheel). For `libnvshmem_device.bc`,
  the archive symlink target is `libnvshmem_device_sm_90.bc`; the wheel stores the target file's bytes. See the
  [upstream build rules](https://github.com/NVIDIA/nvshmem/blob/899d67dca6d4f7603e39583c8d9c48be9b203301/src/CMakeLists.txt#L157-L330).

No extension is ignored globally. Future differences require review. The 59 overlapping exact acknowledgments
for CUDA Python (18), NeMo Relay (18), CUDA Tile (11), Earth2Studio (9) and Warp (3) were retired. Those versions
now rely on the corresponding known-behavior checks rather than a second, fixed evidence digest.

### Transformer Engine bytecode review

- **Transformer Engine Torch and JAX 2.22.0.** The two source archives reproduce their recorded indexes, including
  five `build_tools/__pycache__/*.cpython-310.pyc` files each. None is in the tag. Earlier acknowledgments do not
  extend to these distributions. All ten corresponding Python source files match the tagged Git blobs. Using
  CPython 3.10.20 with the build paths and the archived source timestamps, two `.pyc` files matched directly.
  The other eight matched byte for byte when retaining extra references to strings already in the compiled
  source, selected using CPython's reference flags in the distributed bytes. This is a **consistency check**,
  not a blind reproducible build or proof of who built the files. No `.pyc` was loaded or executed. The
  [offline comparison](review/transformer_engine_bytecode.py) checks the recorded archive hashes and includes
  changed-source, changed-filename and changed-bytecode controls. Run it on the two original `.tar.gz` files:

  ```console
  python3.10 -I -S review/transformer_engine_bytecode.py DATA_CHECKOUT ARCHIVE_DIRECTORY
  ```

  Both findings remain visible. The two exact 2.22.0 digests are acknowledged on this evidence. A change to
  either release requires review again; bytecode is not exempt for other releases.

## Still blocking

- **nvImageCodec 0.10.0.9 and 0.10.1.12, CU12, CU13 and Tegra CU12.** The source [license](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/LICENSE.txt)
  is Apache 2.0 in both tags, as declared in [setup.py.in](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/python/setup.py.in#L45).
  [CMake](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/python/CMakeLists.txt#L144) copies it. The wheels declare
  Apache 2.0 in metadata but ship the NVIDIA Software License Agreement in `dist-info/licenses/LICENSE.txt`.
  All 14 indexes share that content after LF normalization (blob `985cd1a213aaf258cf0fb22f8ae3d4e0c65add63`).
  NVIDIA's [binary downloads](https://developer.nvidia.com/nvimgcodec-0-10-0-download-archive) refer to the
  [SLA](https://docs.nvidia.com/cuda/nvimagecodec/license.html). That does not reconcile the wheel's own conflicting
  signals. [NVIDIA/nvImageCodec#69](https://github.com/NVIDIA/nvImageCodec/issues/69) asks upstream to clarify
  this discrepancy; the [reproduction](review/nvimagecodec-licensing.md) is also available here. All six
  project-version findings remain blocking pending review. No conclusion about legal precedence is implied.
