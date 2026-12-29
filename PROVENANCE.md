# Provenance

428 version(s) of 55 PyPI project(s), 2913 indexed artifacts. `released-bot verify` compares eligible files with recorded source trees where available, not the provenance of compiled code (the rules are in the [README](../../blob/main/README.md#provenance-verify)). Findings fail the run unless they match a configured known behavior or [`acknowledged.json`](../../blob/main/acknowledged.json) accepts them.

| Verdict | Versions | Acknowledged | Known behavior | Blocking |
|---|--:|--:|--:|--:|
| pass | 219 | 0 | 0 | 0 |
| fail | 157 | 106 | 43 | 8 |
| unverified | 25 | 7 | 18 | 0 |
| no-repo | 24 | 0 | 0 | 0 |
| no-tag | 3 | 3 | 0 | 0 |

## Failing the run

- pypi/nvidia-cutlass-dsl 4.9.1: fail
- pypi/nvidia-cutlass-dsl-libs-base 4.9.1: fail
- pypi/nvidia-nvimgcodec-cu12 0.10.0.9: fail
- pypi/nvidia-nvimgcodec-cu12 0.10.1.12: fail
- pypi/nvidia-nvimgcodec-cu13 0.10.0.9: fail
- pypi/nvidia-nvimgcodec-cu13 0.10.1.12: fail
- pypi/nvidia-nvimgcodec-tegra-cu12 0.10.0.9: fail
- pypi/nvidia-nvimgcodec-tegra-cu12 0.10.1.12: fail

## Acknowledgments

What `acknowledged.json` accepts, by reason.

- every file of the version is yanked from PyPI
  - [cuda-core](#cuda-core) 1.3.0
- __init__.py's version is rewritten from the tag's pre-release version; msc_config.yaml left out
  - [earth2studio](#earth2studio) 0.11.0
- __init__.py's version is rewritten from the tag's pre-release version; models/px/stormcastconus.py differs from the tag's
  - [earth2studio](#earth2studio) 0.17.0
- __init__.py's version is rewritten from the tag's pre-release version; data/nnja.py differs from the tag's
  - [earth2studio](#earth2studio) 0.20.0
- no tag nccl4py-v0.3.1.post1 exists
  - [nccl4py](#nccl4py) 0.3.1.post1
- the sdist's pyproject.toml differs from the tag's; three files uploaded 7 and 11 days after the first
  - [nemo-relay](#nemo-relay) 0.6.0
- left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html
  - [numba-cuda](#numba-cuda) 0.20.0, 0.20.1, 0.21.1, 0.21.2, 0.21.3, 0.22.0, 0.22.1, 0.22.2, 0.23.0, 0.24.0, 0.26.0, 0.27.0, 0.28.0, 0.28.1, 0.28.2, 0.29.0, 0.30.0, 0.30.1, 0.30.2, 0.30.3, 0.30.4
- no tag v0.2.2 exists
  - [nvdlfw-inspect](#nvdlfw-inspect) 0.2.2
- no tag v1.29.1 exists
  - [nvidia-cudnn-frontend](#nvidia-cudnn-frontend) 1.29.1
- two CUDA kernels left out: python/cudnn/linear_attention/hopper/cuda_kernels/kda_bwd_sm90.cu, python/cudnn/linear_attention/hopper/cuda_kernels/kda_fused_sm90.cu
  - [nvidia-cudnn-frontend](#nvidia-cudnn-frontend) 1.30.0
- built from the release commit; the tag is on develop, and differs
  - [nvidia-cudnn-frontend](#nvidia-cudnn-frontend) 1.32.1, 1.32.2
- the wheel ships cutlass_library/source/tools/library/scripts/__pycache__/*.cpython-36.pyc: stale Python 3.6 bytecode no tag holds
  - [nvidia-cutlass](#nvidia-cutlass) 4.2.0.0
- hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds
  - [nvidia-cutlass-dsl](#nvidia-cutlass-dsl) 4.3.1, 4.3.2, 4.3.4, 4.3.5
- hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds; a file uploaded 7 days after the first
  - [nvidia-cutlass-dsl](#nvidia-cutlass-dsl) 4.3.3
- a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with
  - [nvidia-cutlass-dsl](#nvidia-cutlass-dsl) 4.4.0, 4.4.1, 4.4.2, 4.5.0, 4.5.1, 4.5.2, 4.5.3
- a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks
  - [nvidia-cutlass-dsl](#nvidia-cutlass-dsl) 4.6.0, 4.6.1, 4.6.2, 4.6.3, 4.7.0, 4.7.1, 4.8.0, 4.8.1, 4.9.0
- hand-written files differ from the tag's, and MLIR bindings and other files no tag holds
  - [nvidia-cutlass-dsl-libs-base](#nvidia-cutlass-dsl-libs-base) 4.4.0, 4.4.1, 4.4.2, 4.5.0, 4.5.1, 4.5.2, 4.5.3, 4.6.0, 4.6.1, 4.6.2, 4.6.3, 4.7.0, 4.7.1, 4.8.0, 4.8.1
- the tagged editable backend takes cutlass._mlir from the installed wheel and _mlir_helpers from the checkout; the released wheel contains MLIR bindings absent from the tag
  - [nvidia-cutlass-dsl-libs-base](#nvidia-cutlass-dsl-libs-base) 4.9.0
- matches none of the tags declaring it (v4.8.0, v4.8.1): cutlass/operators/heuristics/base.py, cutlass/operators/heuristics/nvmatmul/ranker.py differ
  - [nvidia-cutlass-operators](#nvidia-cutlass-operators) 0.3.0
- The four Linux .tilelib differences are platform-specific: all 16 wheel library entries match the corresponding NVIDIA mathdx-tile 0.5.0 (build 0.5.0.7) redistribution for Linux x86_64/SBSA and Windows x86_64/ARM64.
  - [nvidia-libmathdx-cu13](#nvidia-libmathdx-cu13) 0.5.0.7
- The differing device libraries match NVIDIA’s nvshmem 3.9.1 libnvshmem redistribution for each Linux target (SBSA or x86_64) and CUDA variant: 56/56 entries including libnvshmem_device.bc resolved to libnvshmem_device_sm_90.bc.
  - [nvidia-nvshmem-cu12](#nvidia-nvshmem-cu12) 3.9.1
  - [nvidia-nvshmem-cu13](#nvidia-nvshmem-cu13) 3.9.1
- the Windows wheels hold files no tag has (stale or extra)
  - [nvmath-python](#nvmath-python) 0.8.0, 0.9.0
- the release holds .vscode/settings.json, which no tag has
  - [sphinx-llm](#sphinx-llm) 0.1.4, 0.2.0, 0.2.1
- the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.16.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.16.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.aarch and Dockerfile.x86, and launch_x86.sh's Docker images renamed x86_wheel1 and x86_wheel2; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.14.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.14.0
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from both Dockerfiles, Dockerfile.aarch's CMD commented out, and launch_aarch.sh cut down to the CUDA 13 build with its image renamed aarch_wheel3; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.14.1
  - [transformer-engine-jax](#transformer-engine-jax) 2.14.1
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.x86; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.15.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.15.0
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: build_wheels.sh gained a sed rewriting the CUDA wheels' WHEEL tag from cp310-cp310 to py3-none; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.16.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.16.0
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh's CUDA 13 build removed; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.17.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.17.0
- released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh gained a CUDA 13 build; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from
  - [transformer-engine-torch](#transformer-engine-torch) 2.17.1
  - [transformer-engine-jax](#transformer-engine-jax) 2.17.1
- Each 2.22.0 sdist contains five unexpected CPython 3.10 cache files under build_tools/__pycache__. All ten matched recompilation of tag-verified source after accounting for the build paths, timestamps and CPython string references. See RELEASE-REVIEW.md.
  - [transformer-engine-torch](#transformer-engine-torch) 2.22.0
  - [transformer-engine-jax](#transformer-engine-jax) 2.22.0
- left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc
  - [warp-lang](#warp-lang) 1.10.1, 1.11.0, 1.11.1, 1.12.0, 1.12.1

## By project

Counts are per indexed artifact, summed by version. Direct and normalized (LF or delvewheel) include licenses. Reconstructed files match an exact transformation; stamps may also appear as known findings. Compiled files, packaging metadata and generated exclusions are not verified against source. No tree counts other files without a source comparison. Unshipped counts excused source omissions. Shared and differing count distinct comparable paths across artifacts, not file pairs. No shared paths means no cross-artifact evidence.

### cuda-bindings

[PyPI](https://pypi.org/project/cuda-bindings/) · [NVIDIA/cuda-python](https://github.com/NVIDIA/cuda-python)

- pass: 12.9.5, 12.9.6, 12.9.7, 12.9.8, 12.9.9, 12.9.10, 12.9.11, 13.0.0, 13.0.1, 13.0.2, 13.0.3, 13.1.0, 13.1.1, 13.2.0, 13.3.0, 13.3.1, 13.4.1, 13.4.2, 13.4.3, 13.4.4, 13.5.0, 13.5.1

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 12.9.5 | 1232 | 7 | 0 | 1169 | 602 | 91 | 0 | 504 | 56 / 0 |
| 12.9.6 | 1925 | 7 | 0 | 623 | 665 | 91 | 0 | 0 | 86 / 0 |
| 12.9.7 | 1946 | 7 | 0 | 518 | 665 | 91 | 0 | 0 | 80 / 0 |
| 12.9.8 | 1632 | 6 | 0 | 318 | 570 | 78 | 0 | 0 | 70 / 0 |
| 12.9.9 | 1596 | 6 | 0 | 318 | 570 | 78 | 0 | 0 | 68 / 0 |
| 12.9.10 | 2128 | 8 | 0 | 424 | 760 | 104 | 0 | 0 | 68 / 0 |
| 12.9.11 | 1001 | 7 | 0 | 21 | 665 | 91 | 0 | 840 | 49 / 0 |
| 13.0.0 | 595 | 5 | 0 | 821 | 350 | 65 | 0 | 435 | 45 / 0 |
| 13.0.1 | 595 | 5 | 0 | 821 | 350 | 65 | 0 | 435 | 45 / 0 |
| 13.0.2 | 952 | 8 | 0 | 1097 | 464 | 104 | 0 | 576 | 41 / 0 |
| 13.0.3 | 952 | 8 | 0 | 1097 | 464 | 104 | 0 | 576 | 41 / 0 |
| 13.1.0 | 714 | 6 | 0 | 822 | 348 | 78 | 0 | 432 | 41 / 0 |
| 13.1.1 | 840 | 6 | 0 | 894 | 402 | 78 | 0 | 432 | 44 / 0 |
| 13.2.0 | 642 | 6 | 0 | 270 | 456 | 78 | 0 | 810 | 51 / 0 |
| 13.3.0 | 876 | 6 | 0 | 216 | 504 | 78 | 0 | 828 | 61 / 0 |
| 13.3.1 | 876 | 6 | 0 | 216 | 504 | 78 | 0 | 828 | 61 / 0 |
| 13.4.1 | 1231 | 11 | 0 | 23 | 668 | 103 | 0 | 897 | 55 / 0 |
| 13.4.2 | 1231 | 11 | 0 | 23 | 668 | 103 | 0 | 897 | 55 / 0 |
| 13.4.3 | 1231 | 11 | 0 | 23 | 668 | 103 | 0 | 897 | 55 / 0 |
| 13.4.4 | 1659 | 15 | 0 | 31 | 900 | 139 | 0 | 1209 | 55 / 0 |
| 13.5.0 | 1358 | 14 | 0 | 28 | 840 | 126 | 0 | 1120 | 50 / 0 |
| 13.5.1 | 1358 | 14 | 0 | 28 | 840 | 126 | 0 | 1120 | 50 / 0 |

- no findings

### cuda-cccl

[PyPI](https://pypi.org/project/cuda-cccl/) · [NVIDIA/cccl](https://github.com/NVIDIA/cccl)

- pass: 0.4.0, 0.4.1, 0.4.3, 0.4.4, 0.4.5, 0.5.0, 0.5.1, 0.6.0, 0.7.0, 1.0.0, 1.0.1, 1.0.2, 1.1.0, 1.1.1, 1.2.0, 1.2.1, 1.3.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.4.0 | 15972 | 7968 | 0 | 36 | 56 | 36 | 0 | 48 | 1998 / 0 |
| 0.4.1 | 16012 | 7988 | 0 | 36 | 56 | 36 | 0 | 48 | 2003 / 0 |
| 0.4.3 | 16124 | 8044 | 0 | 36 | 56 | 36 | 0 | 48 | 2017 / 0 |
| 0.4.4 | 16220 | 8092 | 0 | 36 | 56 | 36 | 0 | 48 | 2029 / 0 |
| 0.4.5 | 16320 | 8148 | 0 | 36 | 56 | 36 | 0 | 48 | 2042 / 0 |
| 0.5.0 | 16488 | 8232 | 0 | 36 | 56 | 36 | 0 | 48 | 2063 / 0 |
| 0.5.1 | 16552 | 8264 | 0 | 36 | 56 | 36 | 0 | 48 | 2071 / 0 |
| 0.6.0 | 17352 | 8664 | 0 | 36 | 56 | 36 | 0 | 48 | 2171 / 0 |
| 0.7.0 | 18456 | 9216 | 0 | 36 | 56 | 36 | 0 | 36 | 2309 / 0 |
| 1.0.0 | 23140 | 11555 | 0 | 45 | 70 | 45 | 0 | 45 | 2316 / 0 |
| 1.0.1 | 23295 | 11625 | 0 | 45 | 70 | 45 | 0 | 45 | 2331 / 0 |
| 1.0.2 | 23455 | 11705 | 0 | 60 | 70 | 45 | 0 | 45 | 2348 / 0 |
| 1.1.0 | 23775 | 11865 | 0 | 60 | 70 | 45 | 0 | 45 | 2380 / 0 |
| 1.1.1 | 23835 | 11895 | 0 | 60 | 70 | 45 | 0 | 45 | 2386 / 0 |
| 1.2.0 | 30342 | 15144 | 0 | 72 | 84 | 54 | 0 | 54 | 2531 / 0 |
| 1.2.1 | 30366 | 15156 | 0 | 72 | 90 | 60 | 0 | 54 | 2533 / 0 |
| 1.3.0 | 31674 | 15810 | 0 | 72 | 90 | 60 | 0 | 54 | 2642 / 0 |

- no findings

### cuda-core

[PyPI](https://pypi.org/project/cuda-core/) · [NVIDIA/cuda-python](https://github.com/NVIDIA/cuda-python)

- pass: 0.5.0, 0.5.1, 0.6.0, 0.7.0, 1.0.0, 1.0.1, 1.1.0, 1.1.1, 1.2.0, 1.2.1, 1.2.2, 1.3.1

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5.0 | 2046 | 6 | 0 | 576 | 654 | 78 | 0 | 0 | 116 / 0 |
| 0.5.1 | 2046 | 6 | 0 | 576 | 654 | 78 | 0 | 0 | 116 / 0 |
| 0.6.0 | 1560 | 6 | 0 | 90 | 924 | 78 | 0 | 720 | 92 / 0 |
| 0.7.0 | 2064 | 6 | 0 | 90 | 1284 | 78 | 0 | 954 | 120 / 0 |
| 1.0.0 | 2298 | 6 | 0 | 90 | 1392 | 78 | 0 | 1098 | 133 / 0 |
| 1.0.1 | 2298 | 6 | 0 | 90 | 1392 | 78 | 0 | 1098 | 133 / 0 |
| 1.1.0 | 4350 | 6 | 0 | 90 | 1632 | 114 | 0 | 1224 | 247 / 0 |
| 1.1.1 | 4440 | 6 | 0 | 90 | 1632 | 78 | 0 | 1224 | 252 / 0 |
| 1.2.0 | 4692 | 6 | 0 | 90 | 1704 | 78 | 0 | 1260 | 266 / 0 |
| 1.2.1 | 5327 | 11 | 0 | 95 | 1939 | 103 | 0 | 1610 | 383 / 0 |
| 1.2.2 | 7145 | 15 | 0 | 127 | 2601 | 139 | 0 | 2170 | 383 / 0 |
| 1.3.0 | 6657 | 14 | 0 | 112 | 2443 | 126 | 0 | 2436 | 410 / 0 |
| 1.3.1 | 6657 | 14 | 0 | 112 | 2443 | 126 | 0 | 2436 | 410 / 0 |

- with findings: 1.3.0

#### 1.3.0: fail

> Acknowledged: every file of the version is yanked from PyPI

28 artifact(s) indexed, compared with [cuda-core-v1.3.0](https://github.com/NVIDIA/cuda-python/tree/cuda-core-v1.3.0) at [`8fa2bf71c4`](https://github.com/NVIDIA/cuda-python/commit/8fa2bf71c4c0545e0a38300307587d663b77c2be).

- release problem: yanked: cuda_core-1.3.0-cp311-cp311-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl (Enforce the version floor on cuda-bindings, see https://github.com/NVIDIA/cuda-python/issues/3459 for detail.)
- release problem: yanked: cuda_core-1.3.0-cp311-cp311-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl (Enforce the version floor on cuda-bindings, see https://github.com/NVIDIA/cuda-python/issues/3459 for detail.)
- release problem: yanked: cuda_core-1.3.0-cp311-cp311-win_amd64.whl (Enforce the version floor on cuda-bindings, see https://github.com/NVIDIA/cuda-python/issues/3459 for detail.)
- release problem: yanked: cuda_core-1.3.0-cp311-cp311-win_arm64.whl (Enforce the version floor on cuda-bindings, see https://github.com/NVIDIA/cuda-python/issues/3459 for detail.)
- release problem: yanked: cuda_core-1.3.0-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl (Enforce the version floor on cuda-bindings, see https://github.com/NVIDIA/cuda-python/issues/3459 for detail.)
- and 23 more release problems

### cuda-pathfinder

[PyPI](https://pypi.org/project/cuda-pathfinder/) · [NVIDIA/cuda-python](https://github.com/NVIDIA/cuda-python)

- pass: 1.3.3, 1.3.4, 1.3.5, 1.4.0, 1.4.1, 1.4.2, 1.4.3, 1.4.4, 1.5.0, 1.5.1, 1.5.2, 1.5.3, 1.5.4, 1.5.5, 1.5.6, 1.6.0, 1.6.1, 1.7.0, 1.8.0, 1.8.1, 1.8.2, 1.8.3, 1.8.4, 1.8.5, 1.8.6, 1.9.0, 1.9.1, 1.10.0, 1.10.1, 1.10.2

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.3.3 | 16 | 0 | 0 | 0 | 0 | 4 | 0 | 1 | none |
| 1.3.4 | 18 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.3.5 | 19 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.4.0 | 21 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.4.1 | 26 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.4.2 | 27 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.4.3 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.4.4 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.0 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.1 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.2 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.3 | 29 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.4 | 30 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.5 | 30 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.5.6 | 30 | 0 | 0 | 1 | 0 | 6 | 0 | 0 | none |
| 1.6.0 | 31 | 0 | 0 | 1 | 0 | 6 | 0 | 0 | none |
| 1.6.1 | 33 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.7.0 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.0 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.1 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.2 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.3 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.4 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.5 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.8.6 | 34 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.9.0 | 35 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.9.1 | 35 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.10.0 | 36 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.10.1 | 36 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |
| 1.10.2 | 36 | 0 | 0 | 1 | 0 | 4 | 0 | 0 | none |

- no findings

### cuda-python

[PyPI](https://pypi.org/project/cuda-python/) · [NVIDIA/cuda-python](https://github.com/NVIDIA/cuda-python)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 12.9.5 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 12.9.6 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 12.9.7 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 12.9.10 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 12.9.11 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.0.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.0.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.0.2 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.0.3 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.1.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.1.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.2.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.3.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.3.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.4.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.4.4 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.5.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 13.5.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |

- with findings: 12.9.5, 12.9.6, 12.9.7, 12.9.10, 12.9.11, 13.0.0, 13.0.1, 13.0.2, 13.0.3, 13.1.0, 13.1.1, 13.2.0, 13.3.0, 13.3.1, 13.4.1, 13.4.4, 13.5.0, 13.5.1

#### 12.9.5: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v12.9.5](https://github.com/NVIDIA/cuda-python/tree/v12.9.5) at [`b972c8e48a`](https://github.com/NVIDIA/cuda-python/commit/b972c8e48aa76b1da1c74ee99640ac6644408138).

- `cuda_python-12.9.5-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 12.9.6: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v12.9.6](https://github.com/NVIDIA/cuda-python/tree/v12.9.6) at [`721fb62d9c`](https://github.com/NVIDIA/cuda-python/commit/721fb62d9c83494b4c67deb3f5325e1902f0acad).

- `cuda_python-12.9.6-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 12.9.7: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v12.9.7](https://github.com/NVIDIA/cuda-python/tree/v12.9.7) at [`a4e89b567d`](https://github.com/NVIDIA/cuda-python/commit/a4e89b567d7fa367414b2a1fb1e2bcb706124967).

- `cuda_python-12.9.7-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 12.9.10: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v12.9.10](https://github.com/NVIDIA/cuda-python/tree/v12.9.10) at [`8508d0b0af`](https://github.com/NVIDIA/cuda-python/commit/8508d0b0afad61ad008c6984b97a43e78207a393).

- `cuda_python-12.9.10-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 12.9.11: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v12.9.11](https://github.com/NVIDIA/cuda-python/tree/v12.9.11) at [`382abe4d1e`](https://github.com/NVIDIA/cuda-python/commit/382abe4d1e9221a15324b749f39715d852ac4bba).

- `cuda_python-12.9.11-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.0.0: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.0.0](https://github.com/NVIDIA/cuda-python/tree/v13.0.0) at [`15e99e99ae`](https://github.com/NVIDIA/cuda-python/commit/15e99e99ae607e023f37cc791a6650c5ae38c076).

- `cuda_python-13.0.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.0.1: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.0.1](https://github.com/NVIDIA/cuda-python/tree/v13.0.1) at [`0932878e41`](https://github.com/NVIDIA/cuda-python/commit/0932878e41e99e89dcfbb0e33c564d711a925bf2).

- `cuda_python-13.0.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.0.2: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.0.2](https://github.com/NVIDIA/cuda-python/tree/v13.0.2) at [`84f5aaeb3c`](https://github.com/NVIDIA/cuda-python/commit/84f5aaeb3cfbab0a262b97689b94ba060e80b2f0).

- `cuda_python-13.0.2-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.0.3: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.0.3](https://github.com/NVIDIA/cuda-python/tree/v13.0.3) at [`83d4cf4795`](https://github.com/NVIDIA/cuda-python/commit/83d4cf4795db2b70f9a0bdac66d93e91e6d7e250).

- `cuda_python-13.0.3-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.1.0: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.1.0](https://github.com/NVIDIA/cuda-python/tree/v13.1.0) at [`df3c66103d`](https://github.com/NVIDIA/cuda-python/commit/df3c66103dd64537c70bf22eb973fc6e1804cf20).

- `cuda_python-13.1.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.1.1: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.1.1](https://github.com/NVIDIA/cuda-python/tree/v13.1.1) at [`476cf1df49`](https://github.com/NVIDIA/cuda-python/commit/476cf1df490bd770011b86afdf6f5686d6c31e6c).

- `cuda_python-13.1.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.2.0: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.2.0](https://github.com/NVIDIA/cuda-python/tree/v13.2.0) at [`06e60656c0`](https://github.com/NVIDIA/cuda-python/commit/06e60656c0dc2cd110b7603167fded0fff544833).

- `cuda_python-13.2.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.3.0: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.3.0](https://github.com/NVIDIA/cuda-python/tree/v13.3.0) at [`cc50515648`](https://github.com/NVIDIA/cuda-python/commit/cc50515648190d866cd4cd0ad269f33b7273513a).

- `cuda_python-13.3.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.3.1: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.3.1](https://github.com/NVIDIA/cuda-python/tree/v13.3.1) at [`96c7f518d7`](https://github.com/NVIDIA/cuda-python/commit/96c7f518d73e977ca9c9fbfd20f0c1293a479d56).

- `cuda_python-13.3.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.4.1: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.4.1](https://github.com/NVIDIA/cuda-python/tree/v13.4.1) at [`0770ab6ced`](https://github.com/NVIDIA/cuda-python/commit/0770ab6ced8931ae8b6c6e5f622f48cb07ea99fa).

- `cuda_python-13.4.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.4.4: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.4.4](https://github.com/NVIDIA/cuda-python/tree/v13.4.4) at [`0f6315c0a2`](https://github.com/NVIDIA/cuda-python/commit/0f6315c0a295fa509ab7024285b272549f9280e8).

- `cuda_python-13.4.4-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.5.0: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.5.0](https://github.com/NVIDIA/cuda-python/tree/v13.5.0) at [`3429cba9c4`](https://github.com/NVIDIA/cuda-python/commit/3429cba9c4a767f4b042f2eb8301401d3fbe8fe3).

- `cuda_python-13.5.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 13.5.1: unverified

> Known behavior: The metapackage wheel contains only packaging metadata and licenses matching the tag.

1 artifact(s) indexed, compared with [v13.5.1](https://github.com/NVIDIA/cuda-python/tree/v13.5.1) at [`e0ee0ef910`](https://github.com/NVIDIA/cuda-python/commit/e0ee0ef91019adfd4fde9fb59b2ca813b4bf7e24).

- `cuda_python-13.5.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

### cuda-tile

[PyPI](https://pypi.org/project/cuda-tile/) · [NVIDIA/cutile-python](https://github.com/NVIDIA/cutile-python)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0.0 | 380 | 184 | 12 | 0 | 12 | 48 | 0 | 0 | 48 / 0 |
| 1.0.1 | 380 | 184 | 12 | 0 | 12 | 48 | 0 | 0 | 48 / 0 |
| 1.1.0 | 404 | 196 | 12 | 0 | 12 | 48 | 0 | 0 | 51 / 0 |
| 1.2.0 | 452 | 220 | 12 | 0 | 12 | 48 | 0 | 0 | 57 / 0 |
| 1.3.0 | 524 | 256 | 12 | 0 | 12 | 48 | 0 | 0 | 66 / 0 |
| 1.4.0 | 810 | 396 | 18 | 0 | 18 | 72 | 0 | 0 | 68 / 0 |
| 1.5.0 | 906 | 444 | 18 | 0 | 18 | 72 | 0 | 0 | 76 / 0 |
| 1.6.0 | 978 | 480 | 18 | 0 | 18 | 90 | 0 | 0 | 82 / 0 |
| 1.7.0 | 1031 | 924 | 23 | 0 | 23 | 115 | 0 | 0 | 86 / 0 |
| 1.8.0 | 1190 | 1162 | 28 | 0 | 28 | 140 | 0 | 0 | 85 / 0 |
| 1.8.1 | 1190 | 1162 | 28 | 0 | 28 | 140 | 0 | 0 | 85 / 0 |
| 1.9.0 | 1204 | 1176 | 28 | 0 | 28 | 140 | 0 | 0 | 86 / 0 |

- with findings: 1.0.0, 1.0.1, 1.1.0, 1.2.0, 1.3.0, 1.4.0, 1.5.0, 1.6.0, 1.7.0, 1.8.0, 1.8.1, 1.9.0

#### 1.0.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

12 artifact(s) indexed, compared with [v1.0.0](https://github.com/NVIDIA/cutile-python/tree/v1.0.0) at [`7a86253d22`](https://github.com/NVIDIA/cutile-python/commit/7a86253d22446a24d68083584f01267325157891).

- 12 artifacts (all): 47 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.0.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.0.1: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

12 artifact(s) indexed, compared with [v1.0.1](https://github.com/NVIDIA/cutile-python/tree/v1.0.1) at [`3912ddac97`](https://github.com/NVIDIA/cutile-python/commit/3912ddac97ddee2e4c733fe6d4c972a46deef1ea).

- 12 artifacts (all): 47 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.0.1 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.1.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

12 artifact(s) indexed, compared with [v1.1.0](https://github.com/NVIDIA/cutile-python/tree/v1.1.0) at [`b6c61c59e7`](https://github.com/NVIDIA/cutile-python/commit/b6c61c59e78896a84a51d32c4ad8faa614e58479).

- 12 artifacts (all): 50 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.1.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.2.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

12 artifact(s) indexed, compared with [v1.2.0](https://github.com/NVIDIA/cutile-python/tree/v1.2.0) at [`9746ca598a`](https://github.com/NVIDIA/cutile-python/commit/9746ca598a444a0a66d89283317355b2e9ea24f5).

- 12 artifacts (all): 56 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.2.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.3.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

12 artifact(s) indexed, compared with [v1.3.0](https://github.com/NVIDIA/cutile-python/tree/v1.3.0) at [`bd1073c306`](https://github.com/NVIDIA/cutile-python/commit/bd1073c3061855b1fbc1f54bbed1e6fa26087972).

- 12 artifacts (all): 65 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.3.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.4.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

18 artifact(s) indexed, compared with [v1.4.0](https://github.com/NVIDIA/cutile-python/tree/v1.4.0) at [`1689841f14`](https://github.com/NVIDIA/cutile-python/commit/1689841f14f44d0d98613727b5c420bfefd252cf).

- 18 artifacts (all): 67 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.4.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.5.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

18 artifact(s) indexed, compared with [v1.5.0](https://github.com/NVIDIA/cutile-python/tree/v1.5.0) at [`ab2d436de4`](https://github.com/NVIDIA/cutile-python/commit/ab2d436de476df78d726b66a5d4c60764aedb021).

- 18 artifacts (all): 75 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.5.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.6.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

18 artifact(s) indexed, compared with [v1.6.0](https://github.com/NVIDIA/cutile-python/tree/v1.6.0) at [`068039e3a6`](https://github.com/NVIDIA/cutile-python/commit/068039e3a66c4523b111203b19fc744e8be01c77).

- 18 artifacts (all): 81 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.6.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.7.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

23 artifact(s) indexed, compared with [v1.7.0](https://github.com/NVIDIA/cutile-python/tree/v1.7.0) at [`770b493716`](https://github.com/NVIDIA/cutile-python/commit/770b4937164f7cf98b5e19b0f55d688854b8ada5).

- 23 artifacts (all): 85 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.7.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.8.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

28 artifact(s) indexed, compared with [v1.8.0](https://github.com/NVIDIA/cutile-python/tree/v1.8.0) at [`39e27725c3`](https://github.com/NVIDIA/cutile-python/commit/39e27725c333c26d49eef361a4f5e47c68113a96).

- 28 artifacts (all): 84 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.8.0 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.8.1: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

28 artifact(s) indexed, compared with [v1.8.1](https://github.com/NVIDIA/cutile-python/tree/v1.8.1) at [`5fe1aef19a`](https://github.com/NVIDIA/cutile-python/commit/5fe1aef19a12a74978590f13c96efe9a09133c43).

- 28 artifacts (all): 84 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.8.1 declares 9.9.99 in src/cuda/tile/VERSION

#### 1.9.0: fail

> Known behavior: Each wheel replaces the tagged VERSION placeholder with the published version.

28 artifact(s) indexed, compared with [v1.9.0](https://github.com/NVIDIA/cutile-python/tree/v1.9.0) at [`5fb1e5ef49`](https://github.com/NVIDIA/cutile-python/commit/5fb1e5ef49280fbdbcf83056c233ac858fb72bdc).

- 28 artifacts (all): 85 same, 1 differ
  - differ: `cuda/tile/VERSION`
- release problem: v1.9.0 declares 9.9.99 in src/cuda/tile/VERSION

### cupti-python

[PyPI](https://pypi.org/project/cupti-python/)

- no-repo: 13.0.1, 13.2.0, 13.3.0, 13.3.1, 13.4.0, 13.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 13.0.1 | 0 | 0 | 0 | 0 | 80 | 40 | 85 | 0 | 9 / 0 |
| 13.2.0 | 0 | 0 | 0 | 0 | 70 | 40 | 80 | 0 | 8 / 0 |
| 13.3.0 | 0 | 0 | 0 | 0 | 70 | 40 | 110 | 0 | 11 / 0 |
| 13.3.1 | 0 | 0 | 0 | 0 | 70 | 40 | 110 | 0 | 11 / 0 |
| 13.4.0 | 0 | 0 | 0 | 0 | 120 | 40 | 180 | 0 | 18 / 0 |
| 13.5.0 | 0 | 0 | 0 | 0 | 120 | 40 | 190 | 0 | 19 / 0 |

- no findings

### cuvs-cu12

[PyPI](https://pypi.org/project/cuvs-cu12/) · [NVIDIA/cuvs](https://github.com/NVIDIA/cuvs)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 332 | 0 | 0 | 4 | 56 | 6 | 0 | 0 | 168 / 0 |

- no findings

### cuvs-cu13

[PyPI](https://pypi.org/project/cuvs-cu13/) · [NVIDIA/cuvs](https://github.com/NVIDIA/cuvs)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 332 | 0 | 0 | 4 | 56 | 6 | 0 | 0 | 168 / 0 |

- no findings

### earth2studio

[PyPI](https://pypi.org/project/earth2studio/) · [NVIDIA/earth2studio](https://github.com/NVIDIA/earth2studio)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.11.0 | 251 | 0 | 0 | 0 | 0 | 4 | 0 | 260 | 124 / 0 |
| 0.12.0 | 263 | 0 | 2 | 0 | 0 | 4 | 0 | 264 | 130 / 0 |
| 0.12.1 | 263 | 0 | 2 | 0 | 0 | 4 | 0 | 264 | 130 / 0 |
| 0.13.0 | 315 | 0 | 2 | 0 | 0 | 4 | 0 | 334 | 156 / 0 |
| 0.14.0 | 343 | 0 | 2 | 0 | 0 | 4 | 0 | 448 | 170 / 0 |
| 0.15.0 | 373 | 0 | 2 | 0 | 0 | 4 | 0 | 479 | 185 / 0 |
| 0.16.0 | 399 | 0 | 2 | 0 | 0 | 4 | 0 | 598 | 198 / 0 |
| 0.17.0 | 417 | 0 | 0 | 0 | 0 | 4 | 0 | 620 | 208 / 0 |
| 0.18.0 | 443 | 0 | 2 | 0 | 0 | 4 | 0 | 693 | 220 / 0 |
| 0.19.0 | 463 | 0 | 2 | 0 | 0 | 4 | 0 | 724 | 230 / 0 |
| 0.20.0 | 467 | 0 | 0 | 0 | 0 | 4 | 0 | 740 | 233 / 0 |
| 1.0.0 | 505 | 0 | 2 | 0 | 0 | 4 | 0 | 777 | 251 / 0 |

- with findings: 0.11.0, 0.12.0, 0.12.1, 0.13.0, 0.14.0, 0.15.0, 0.16.0, 0.17.0, 0.18.0, 0.19.0, 0.20.0, 1.0.0

#### 0.11.0: fail

> Acknowledged: __init__.py's version is rewritten from the tag's pre-release version; msc_config.yaml left out

2 artifact(s) indexed, compared with [0.11.0](https://github.com/NVIDIA/earth2studio/tree/0.11.0) at [`b6da82ca0d`](https://github.com/NVIDIA/earth2studio/commit/b6da82ca0dc4cce5dc0dc37415b1632b45c068b9).

- `earth2studio-0.11.0-py3-none-any.whl`: 124 same, 1 differ, 1 missing
  - differ: `earth2studio/__init__.py`
  - missing: `earth2studio/data/msc_config.yaml`
- `earth2studio-0.11.0.tar.gz`: 127 same, 1 differ, 1 missing
  - differ: `earth2studio-0.11.0/earth2studio/__init__.py`
  - missing: `earth2studio/data/msc_config.yaml`
- release problem: 0.11.0 declares 0.11.0rc0 in earth2studio/__init__.py

#### 0.12.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.12.0](https://github.com/NVIDIA/earth2studio/tree/0.12.0) at [`59bfa5fbad`](https://github.com/NVIDIA/earth2studio/commit/59bfa5fbad1bb4a3baca27a224d5db8549530fb0).

- `earth2studio-0.12.0-py3-none-any.whl`: 130 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.12.0.tar.gz`: 133 same, 1 differ
  - differ: `earth2studio-0.12.0/earth2studio/__init__.py`
- release problem: 0.12.0 declares 0.12.0rc0 in earth2studio/__init__.py

#### 0.12.1: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.12.1](https://github.com/NVIDIA/earth2studio/tree/0.12.1) at [`2f9cd57815`](https://github.com/NVIDIA/earth2studio/commit/2f9cd57815b66fa90976a55a95287b9ee9dd9325).

- `earth2studio-0.12.1-py3-none-any.whl`: 130 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.12.1.tar.gz`: 133 same, 1 differ
  - differ: `earth2studio-0.12.1/earth2studio/__init__.py`
- release problem: 0.12.1 declares 0.12.1rc0 in earth2studio/__init__.py

#### 0.13.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.13.0](https://github.com/NVIDIA/earth2studio/tree/0.13.0) at [`c2d99b6feb`](https://github.com/NVIDIA/earth2studio/commit/c2d99b6febd7c71629374ee3b03ce1db22c7a8f6).

- `earth2studio-0.13.0-py3-none-any.whl`: 156 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.13.0.tar.gz`: 159 same, 1 differ
  - differ: `earth2studio-0.13.0/earth2studio/__init__.py`
- release problem: 0.13.0 declares 0.13.0rc0 in earth2studio/__init__.py

#### 0.14.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.14.0](https://github.com/NVIDIA/earth2studio/tree/0.14.0) at [`7d8a74f673`](https://github.com/NVIDIA/earth2studio/commit/7d8a74f6730c0c319c6ce813485e5f692ed4db23).

- `earth2studio-0.14.0-py3-none-any.whl`: 170 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.14.0.tar.gz`: 173 same, 1 differ
  - differ: `earth2studio-0.14.0/earth2studio/__init__.py`
- release problem: 0.14.0 declares 0.14.0rc0 in earth2studio/__init__.py

#### 0.15.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.15.0](https://github.com/NVIDIA/earth2studio/tree/0.15.0) at [`ea26d0ecf8`](https://github.com/NVIDIA/earth2studio/commit/ea26d0ecf8e64565d4861c69523adc67507aa37b).

- `earth2studio-0.15.0-py3-none-any.whl`: 185 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.15.0.tar.gz`: 188 same, 1 differ
  - differ: `earth2studio-0.15.0/earth2studio/__init__.py`
- release problem: 0.15.0 declares 0.15.0rc0 in earth2studio/__init__.py

#### 0.16.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.16.0](https://github.com/NVIDIA/earth2studio/tree/0.16.0) at [`c99422c3e7`](https://github.com/NVIDIA/earth2studio/commit/c99422c3e75ca29d200440ec1bd2d4ac8282683c).

- `earth2studio-0.16.0-py3-none-any.whl`: 198 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.16.0.tar.gz`: 201 same, 1 differ
  - differ: `earth2studio-0.16.0/earth2studio/__init__.py`
- release problem: 0.16.0 declares 0.16.0rc0 in earth2studio/__init__.py

#### 0.17.0: fail

> Acknowledged: __init__.py's version is rewritten from the tag's pre-release version; models/px/stormcastconus.py differs from the tag's

2 artifact(s) indexed, compared with [0.17.0](https://github.com/NVIDIA/earth2studio/tree/0.17.0) at [`d027d61277`](https://github.com/NVIDIA/earth2studio/commit/d027d61277229081f9e11c74638260f2ade67631).

- `earth2studio-0.17.0-py3-none-any.whl`: 207 same, 2 differ
  - differ: `earth2studio/__init__.py`, `earth2studio/models/px/stormcastconus.py`
- `earth2studio-0.17.0.tar.gz`: 210 same, 2 differ
  - differ: `earth2studio-0.17.0/earth2studio/__init__.py`, `earth2studio-0.17.0/earth2studio/models/px/stormcastconus.py`
- release problem: 0.17.0 declares 0.17.0rc0 in earth2studio/__init__.py

#### 0.18.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.18.0](https://github.com/NVIDIA/earth2studio/tree/0.18.0) at [`44ac7fc627`](https://github.com/NVIDIA/earth2studio/commit/44ac7fc627bead1d55da1aac782146928317e661).

- `earth2studio-0.18.0-py3-none-any.whl`: 220 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.18.0.tar.gz`: 223 same, 1 differ
  - differ: `earth2studio-0.18.0/earth2studio/__init__.py`
- release problem: 0.18.0 declares 0.18.0rc0 in earth2studio/__init__.py

#### 0.19.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [0.19.0](https://github.com/NVIDIA/earth2studio/tree/0.19.0) at [`1a6e3669db`](https://github.com/NVIDIA/earth2studio/commit/1a6e3669db0b04c1b42253cf0e631ed1ee8817ea).

- `earth2studio-0.19.0-py3-none-any.whl`: 230 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-0.19.0.tar.gz`: 233 same, 1 differ
  - differ: `earth2studio-0.19.0/earth2studio/__init__.py`
- release problem: 0.19.0 declares 0.19.0rc0 in earth2studio/__init__.py

#### 0.20.0: fail

> Acknowledged: __init__.py's version is rewritten from the tag's pre-release version; data/nnja.py differs from the tag's

2 artifact(s) indexed, compared with [0.20.0](https://github.com/NVIDIA/earth2studio/tree/0.20.0) at [`dd9552bbf0`](https://github.com/NVIDIA/earth2studio/commit/dd9552bbf0db061531f621f6149d03136a22f2b6).

- `earth2studio-0.20.0-py3-none-any.whl`: 232 same, 2 differ
  - differ: `earth2studio/__init__.py`, `earth2studio/data/nnja.py`
- `earth2studio-0.20.0.tar.gz`: 235 same, 2 differ
  - differ: `earth2studio-0.20.0/earth2studio/__init__.py`, `earth2studio-0.20.0/earth2studio/data/nnja.py`
- release problem: 0.20.0 declares 0.20.0rc0 in earth2studio/__init__.py

#### 1.0.0: fail

> Known behavior: Each artifact changes only the tagged prerelease version to the published version.

2 artifact(s) indexed, compared with [1.0.0](https://github.com/NVIDIA/earth2studio/tree/1.0.0) at [`295bef6df4`](https://github.com/NVIDIA/earth2studio/commit/295bef6df46ece602a0c11c5b790cb6ad294c3f7).

- `earth2studio-1.0.0-py3-none-any.whl`: 251 same, 1 differ
  - differ: `earth2studio/__init__.py`
- `earth2studio-1.0.0.tar.gz`: 254 same, 1 differ
  - differ: `earth2studio-1.0.0/earth2studio/__init__.py`
- release problem: 1.0.0 declares 1.0.0a0 in earth2studio/__init__.py

### hpccm

[PyPI](https://pypi.org/project/hpccm/) · [NVIDIA/hpc-container-maker](https://github.com/NVIDIA/hpc-container-maker)

- pass: 26.1.0, 26.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.1.0 | 321 | 0 | 0 | 1 | 0 | 14 | 0 | 8 | 91 / 0 |
| 26.5.0 | 318 | 0 | 0 | 1 | 0 | 14 | 0 | 8 | 91 / 0 |

- no findings

### libcuvs-cu12

[PyPI](https://pypi.org/project/libcuvs-cu12/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 6 | 10 | 242 | 0 | 121 / 0 |

- no findings

### libcuvs-cu13

[PyPI](https://pypi.org/project/libcuvs-cu13/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 6 | 10 | 242 | 0 | 121 / 0 |

- no findings

### libraft-cu12

[PyPI](https://pypi.org/project/libraft-cu12/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 4 | 10 | 6004 | 0 | 3002 / 0 |

- no findings

### libraft-cu13

[PyPI](https://pypi.org/project/libraft-cu13/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 4 | 10 | 6004 | 0 | 3002 / 0 |

- no findings

### librmm-cu12

[PyPI](https://pypi.org/project/librmm-cu12/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 2 | 8 | 5368 | 0 | 2684 / 0 |

- no findings

### librmm-cu13

[PyPI](https://pypi.org/project/librmm-cu13/)

- no-repo: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 0 | 0 | 0 | 0 | 2 | 8 | 5368 | 0 | 2684 / 0 |

- no findings

### nccl4py

[PyPI](https://pypi.org/project/nccl4py/) · [NVIDIA/nccl](https://github.com/NVIDIA/nccl)

- pass: 0.1.1, 0.2.0, 0.3.1, 0.4.1, 0.5.0, 0.6.0, 0.7.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1.1 | 190 | 0 | 0 | 0 | 40 | 40 | 0 | 70 | 19 / 0 |
| 0.2.0 | 190 | 0 | 0 | 0 | 40 | 40 | 0 | 70 | 19 / 0 |
| 0.3.1 | 576 | 0 | 0 | 0 | 96 | 48 | 0 | 324 | 48 / 0 |
| 0.3.1.post1 | 0 | 0 | 0 | 0 | 96 | 48 | 576 | 0 | 48 / 0 |
| 0.4.1 | 396 | 0 | 0 | 0 | 48 | 48 | 0 | 84 | 33 / 0 |
| 0.5.0 | 408 | 0 | 0 | 0 | 48 | 48 | 0 | 84 | 34 / 0 |
| 0.6.0 | 432 | 0 | 0 | 0 | 48 | 48 | 0 | 84 | 36 / 0 |
| 0.7.0 | 432 | 0 | 0 | 0 | 48 | 48 | 0 | 84 | 36 / 0 |

- with findings: 0.3.1.post1

#### 0.3.1.post1: no-tag

> Acknowledged: no tag nccl4py-v0.3.1.post1 exists

12 artifact(s) indexed; no tag: nccl4py-v0.3.1.post1.

- No source comparison; 48 shared paths, 0 differing.

### nemo-relay

[PyPI](https://pypi.org/project/nemo-relay/) · [NVIDIA/nemo-relay](https://github.com/NVIDIA/nemo-relay)

- pass: 0.3.0, 0.4.0, 0.5.0, 0.7.0, 0.8.0, 0.9.0, 0.10.0, 0.11.0, 1.0.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.3.0 | 104 | 66 | 0 | 0 | 5 | 20 | 0 | 0 | 34 / 0 |
| 0.4.0 | 110 | 70 | 0 | 0 | 5 | 20 | 0 | 0 | 36 / 0 |
| 0.5.0 | 116 | 74 | 0 | 0 | 5 | 20 | 0 | 0 | 38 / 0 |
| 0.6.0 | 537 | 76 | 0 | 4 | 9 | 31 | 0 | 737 | 39 / 0 |
| 0.7.0 | 573 | 80 | 0 | 5 | 9 | 31 | 0 | 760 | 41 / 0 |
| 0.7.1 | 573 | 80 | 0 | 5 | 9 | 31 | 0 | 760 | 41 / 0 |
| 0.7.2 | 573 | 80 | 0 | 5 | 9 | 31 | 0 | 760 | 41 / 0 |
| 0.7.3 | 573 | 80 | 0 | 5 | 9 | 31 | 0 | 761 | 41 / 0 |
| 0.8.0 | 604 | 84 | 0 | 5 | 9 | 31 | 0 | 824 | 43 / 0 |
| 0.8.1 | 608 | 84 | 0 | 5 | 9 | 31 | 0 | 824 | 43 / 0 |
| 0.8.2 | 608 | 84 | 0 | 5 | 9 | 31 | 0 | 826 | 43 / 0 |
| 0.8.3 | 607 | 84 | 0 | 6 | 9 | 31 | 0 | 826 | 43 / 0 |
| 0.8.4 | 607 | 84 | 0 | 6 | 9 | 31 | 0 | 826 | 43 / 0 |
| 0.9.0 | 628 | 86 | 0 | 5 | 9 | 31 | 0 | 946 | 44 / 0 |
| 0.9.1 | 628 | 86 | 0 | 6 | 9 | 31 | 0 | 946 | 44 / 0 |
| 0.9.2 | 628 | 86 | 0 | 6 | 9 | 31 | 0 | 946 | 44 / 0 |
| 0.9.3 | 628 | 86 | 0 | 6 | 9 | 31 | 0 | 946 | 44 / 0 |
| 0.9.4 | 628 | 86 | 0 | 6 | 9 | 31 | 0 | 947 | 44 / 0 |
| 0.10.0 | 678 | 88 | 0 | 5 | 9 | 31 | 0 | 971 | 45 / 0 |
| 0.10.1 | 680 | 88 | 0 | 6 | 9 | 31 | 0 | 975 | 45 / 0 |
| 0.10.2 | 681 | 88 | 0 | 6 | 9 | 31 | 0 | 975 | 45 / 0 |
| 0.10.3 | 681 | 88 | 0 | 6 | 9 | 31 | 0 | 977 | 45 / 0 |
| 0.10.4 | 681 | 88 | 0 | 6 | 9 | 31 | 0 | 977 | 45 / 0 |
| 0.11.0 | 911 | 142 | 0 | 5 | 9 | 31 | 0 | 1131 | 72 / 0 |
| 0.11.1 | 913 | 142 | 0 | 6 | 9 | 31 | 0 | 1135 | 72 / 0 |
| 0.11.2 | 914 | 142 | 0 | 6 | 9 | 31 | 0 | 1139 | 72 / 0 |
| 0.11.3 | 914 | 142 | 0 | 6 | 9 | 31 | 0 | 1139 | 72 / 0 |
| 1.0.0 | 1104 | 140 | 6 | 2 | 9 | 31 | 0 | 1501 | 71 / 0 |
| 1.0.1 | 1103 | 140 | 6 | 3 | 9 | 31 | 0 | 1504 | 71 / 0 |

- with findings: 0.6.0, 0.7.1, 0.7.2, 0.7.3, 0.8.1, 0.8.2, 0.8.3, 0.8.4, 0.9.1, 0.9.2, 0.9.3, 0.9.4, 0.10.1, 0.10.2, 0.10.3, 0.10.4, 0.11.1, 0.11.2, 0.11.3, 1.0.1

#### 0.6.0: fail

> Acknowledged: the sdist's pyproject.toml differs from the tag's; three files uploaded 7 and 11 days after the first

8 artifact(s) indexed, compared with [0.6.0](https://github.com/NVIDIA/nemo-relay/tree/0.6.0) at [`40c5990361`](https://github.com/NVIDIA/nemo-relay/commit/40c5990361afc26ae8b901ff1f49c2b03ddd9ede).

- `nemo_relay-0.6.0.tar.gz`: 340 same, 1 differ
  - differ: `nemo_relay-0.6.0/pyproject.toml`
- release problem: uploaded 7 day(s) after the version's first file: nemo_relay-0.6.0-cp311-abi3-musllinux_1_2_aarch64.whl
- release problem: uploaded 7 day(s) after the version's first file: nemo_relay-0.6.0-cp311-abi3-musllinux_1_2_x86_64.whl
- release problem: uploaded 11 day(s) after the version's first file: nemo_relay-0.6.0.tar.gz

#### 0.7.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.7.1](https://github.com/NVIDIA/nemo-relay/tree/0.7.1) at [`8986d525ee`](https://github.com/NVIDIA/nemo-relay/commit/8986d525ee6ed250395f6773f1462f134379530c).

- release problem: 0.7.1 declares 0.7.0 in Cargo.toml

#### 0.7.2: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.7.2](https://github.com/NVIDIA/nemo-relay/tree/0.7.2) at [`a6a8572ffc`](https://github.com/NVIDIA/nemo-relay/commit/a6a8572ffcaa3e40a747b96d9604aeb61e90b78a).

- release problem: 0.7.2 declares 0.7.0 in Cargo.toml

#### 0.7.3: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.7.3](https://github.com/NVIDIA/nemo-relay/tree/0.7.3) at [`fb65369e1c`](https://github.com/NVIDIA/nemo-relay/commit/fb65369e1c81e51c093357c7cbd8b001601e89eb).

- release problem: 0.7.3 declares 0.7.0 in Cargo.toml

#### 0.8.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.8.1](https://github.com/NVIDIA/nemo-relay/tree/0.8.1) at [`97466cd4cb`](https://github.com/NVIDIA/nemo-relay/commit/97466cd4cbe3147f28975453ac373b9a3033f5d6).

- release problem: 0.8.1 declares 0.8.0 in Cargo.toml

#### 0.8.2: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.8.2](https://github.com/NVIDIA/nemo-relay/tree/0.8.2) at [`3b60fdfc57`](https://github.com/NVIDIA/nemo-relay/commit/3b60fdfc57780ccd92a74b6cf1406aaa13d2f16c).

- release problem: 0.8.2 declares 0.8.0 in Cargo.toml

#### 0.8.3: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.8.3](https://github.com/NVIDIA/nemo-relay/tree/0.8.3) at [`843b6f60c3`](https://github.com/NVIDIA/nemo-relay/commit/843b6f60c39c4ab3767099a76c090063dd2e9920).

- release problem: 0.8.3 declares 0.8.0 in Cargo.toml

#### 0.8.4: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.8.4](https://github.com/NVIDIA/nemo-relay/tree/0.8.4) at [`6f0caf7aef`](https://github.com/NVIDIA/nemo-relay/commit/6f0caf7aefc1363943badf51a643d4c5e52f020a).

- release problem: 0.8.4 declares 0.8.0 in Cargo.toml

#### 0.9.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.9.1](https://github.com/NVIDIA/nemo-relay/tree/0.9.1) at [`f845d501ab`](https://github.com/NVIDIA/nemo-relay/commit/f845d501ab28ff0a37df2d529478f951addecc8c).

- release problem: 0.9.1 declares 0.9.0 in Cargo.toml

#### 0.9.2: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.9.2](https://github.com/NVIDIA/nemo-relay/tree/0.9.2) at [`046deb1203`](https://github.com/NVIDIA/nemo-relay/commit/046deb120385b59ad3da65f5df316c3e59bd187d).

- release problem: 0.9.2 declares 0.9.0 in Cargo.toml

#### 0.9.3: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.9.3](https://github.com/NVIDIA/nemo-relay/tree/0.9.3) at [`52ea6c06d9`](https://github.com/NVIDIA/nemo-relay/commit/52ea6c06d940342c8b20281389335bf60b70b6e0).

- release problem: 0.9.3 declares 0.9.0 in Cargo.toml

#### 0.9.4: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.9.4](https://github.com/NVIDIA/nemo-relay/tree/0.9.4) at [`6c18fd25b4`](https://github.com/NVIDIA/nemo-relay/commit/6c18fd25b442e26ee1d821e909a42a09ff072fee).

- release problem: 0.9.4 declares 0.9.0 in Cargo.toml

#### 0.10.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.10.1](https://github.com/NVIDIA/nemo-relay/tree/0.10.1) at [`005eb5bc88`](https://github.com/NVIDIA/nemo-relay/commit/005eb5bc88cb562764aa0d2dff9596e3e985078b).

- release problem: 0.10.1 declares 0.10.0 in Cargo.toml

#### 0.10.2: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.10.2](https://github.com/NVIDIA/nemo-relay/tree/0.10.2) at [`9ec4cd3187`](https://github.com/NVIDIA/nemo-relay/commit/9ec4cd3187c8a6746902b0f48245b55f5c1d237a).

- release problem: 0.10.2 declares 0.10.0 in Cargo.toml

#### 0.10.3: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.10.3](https://github.com/NVIDIA/nemo-relay/tree/0.10.3) at [`275ce381c0`](https://github.com/NVIDIA/nemo-relay/commit/275ce381c0db6077e7e95e2ed82eac79c8900681).

- release problem: 0.10.3 declares 0.10.0 in Cargo.toml

#### 0.10.4: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.10.4](https://github.com/NVIDIA/nemo-relay/tree/0.10.4) at [`538d116c2b`](https://github.com/NVIDIA/nemo-relay/commit/538d116c2bb016d1dc454569bb2ef1568a645eab).

- release problem: 0.10.4 declares 0.10.0 in Cargo.toml

#### 0.11.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.11.1](https://github.com/NVIDIA/nemo-relay/tree/0.11.1) at [`57184ba79b`](https://github.com/NVIDIA/nemo-relay/commit/57184ba79bf755c657adf994ec7fe7999107da4f).

- release problem: 0.11.1 declares 0.11.0 in Cargo.toml

#### 0.11.2: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.11.2](https://github.com/NVIDIA/nemo-relay/tree/0.11.2) at [`40f9191301`](https://github.com/NVIDIA/nemo-relay/commit/40f919130119ef9b5b161bf05fee454bf5ae07ba).

- release problem: 0.11.2 declares 0.11.0 in Cargo.toml

#### 0.11.3: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [0.11.3](https://github.com/NVIDIA/nemo-relay/tree/0.11.3) at [`2811816612`](https://github.com/NVIDIA/nemo-relay/commit/2811816612ac7a784182423ced2ff8950f96af32).

- release problem: 0.11.3 declares 0.11.0 in Cargo.toml

#### 1.0.1: fail

> Known behavior: The tagged Cargo workspace declares the base minor version for this patch release.

8 artifact(s) indexed, compared with [1.0.1](https://github.com/NVIDIA/nemo-relay/tree/1.0.1) at [`2e709eebed`](https://github.com/NVIDIA/nemo-relay/commit/2e709eebed567dce512d61e4a0f1d4776bb7f48a).

- release problem: 1.0.1 declares 1.0.0 in Cargo.toml

### numba-cuda

[PyPI](https://pypi.org/project/numba-cuda/) · [NVIDIA/numba-cuda](https://github.com/NVIDIA/numba-cuda)

- pass: 0.19.2

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.19.2 | 601 | 0 | 0 | 1 | 0 | 10 | 0 | 81 | 295 / 0 |
| 0.20.0 | 709 | 0 | 0 | 1 | 0 | 10 | 0 | 85 | 349 / 0 |
| 0.20.1 | 709 | 0 | 0 | 1 | 0 | 10 | 0 | 85 | 349 / 0 |
| 0.21.1 | 4338 | 1892 | 0 | 1 | 60 | 54 | 0 | 96 | 479 / 0 |
| 0.21.2 | 4329 | 1888 | 0 | 1 | 60 | 54 | 0 | 96 | 478 / 0 |
| 0.21.3 | 4329 | 1888 | 0 | 1 | 60 | 54 | 0 | 96 | 478 / 0 |
| 0.22.0 | 4329 | 1888 | 0 | 1 | 60 | 54 | 0 | 96 | 478 / 0 |
| 0.22.1 | 4338 | 1892 | 0 | 1 | 60 | 54 | 0 | 98 | 479 / 0 |
| 0.22.2 | 4347 | 1896 | 0 | 1 | 60 | 54 | 0 | 98 | 480 / 0 |
| 0.23.0 | 4347 | 1896 | 0 | 1 | 48 | 54 | 0 | 100 | 480 / 0 |
| 0.24.0 | 4356 | 1900 | 0 | 1 | 48 | 54 | 0 | 105 | 481 / 0 |
| 0.26.0 | 4850 | 2380 | 0 | 0 | 65 | 65 | 0 | 0 | 482 / 0 |
| 0.27.0 | 4910 | 2410 | 0 | 0 | 65 | 65 | 0 | 0 | 488 / 0 |
| 0.28.0 | 4890 | 2400 | 0 | 0 | 65 | 65 | 0 | 0 | 486 / 0 |
| 0.28.1 | 4900 | 2405 | 0 | 0 | 65 | 65 | 0 | 0 | 487 / 0 |
| 0.28.2 | 4900 | 2405 | 0 | 0 | 65 | 65 | 0 | 0 | 487 / 0 |
| 0.29.0 | 4900 | 2405 | 0 | 0 | 65 | 65 | 0 | 0 | 487 / 0 |
| 0.30.0 | 4950 | 2430 | 0 | 0 | 65 | 65 | 0 | 0 | 492 / 0 |
| 0.30.1 | 4950 | 2430 | 0 | 0 | 65 | 65 | 0 | 0 | 492 / 0 |
| 0.30.2 | 4950 | 2430 | 0 | 0 | 65 | 65 | 0 | 0 | 492 / 0 |
| 0.30.3 | 4950 | 2430 | 0 | 0 | 65 | 65 | 0 | 0 | 492 / 0 |
| 0.30.4 | 4950 | 2430 | 0 | 0 | 65 | 65 | 0 | 0 | 492 / 0 |

- with findings: 0.20.0, 0.20.1, 0.21.1, 0.21.2, 0.21.3, 0.22.0, 0.22.1, 0.22.2, 0.23.0, 0.24.0, 0.26.0, 0.27.0, 0.28.0, 0.28.1, 0.28.2, 0.29.0, 0.30.0, 0.30.1, 0.30.2, 0.30.3, 0.30.4

#### 0.20.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

2 artifact(s) indexed, compared with [v0.20.0](https://github.com/NVIDIA/numba-cuda/tree/v0.20.0) at [`ed5d280b96`](https://github.com/NVIDIA/numba-cuda/commit/ed5d280b96d0443df981e4140f02d6f648d5b6c5).

- `numba_cuda-0.20.0-py3-none-any.whl`: 353 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.20.0.tar.gz`: 356 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.20.1: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

2 artifact(s) indexed, compared with [v0.20.1](https://github.com/NVIDIA/numba-cuda/tree/v0.20.1) at [`aeceaefd37`](https://github.com/NVIDIA/numba-cuda/commit/aeceaefd37c5952e9839f4e017935c9121e84454).

- `numba_cuda-0.20.1-py3-none-any.whl`: 353 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.20.1.tar.gz`: 356 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.21.1: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.21.1](https://github.com/NVIDIA/numba-cuda/tree/v0.21.1) at [`9212523b2e`](https://github.com/NVIDIA/numba-cuda/commit/9212523b2e09f587e151a496bd1cf87f234f56c9).

- 12 artifacts: 479 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.21.1.tar.gz`: 482 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.21.2: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.21.2](https://github.com/NVIDIA/numba-cuda/tree/v0.21.2) at [`4727046276`](https://github.com/NVIDIA/numba-cuda/commit/4727046276279eb95a7bbe1cc77899e8f737e55a).

- 12 artifacts: 478 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.21.2.tar.gz`: 481 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.21.3: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.21.3](https://github.com/NVIDIA/numba-cuda/tree/v0.21.3) at [`1dd1e7a058`](https://github.com/NVIDIA/numba-cuda/commit/1dd1e7a05888d1c7f3d07e2eb2376ad721c0c7dd).

- 12 artifacts: 478 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.21.3.tar.gz`: 481 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.22.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.22.0](https://github.com/NVIDIA/numba-cuda/tree/v0.22.0) at [`9ff5fac699`](https://github.com/NVIDIA/numba-cuda/commit/9ff5fac699d8839d9d8ef8a4bf5247e5067500fc).

- 12 artifacts: 478 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.22.0.tar.gz`: 481 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.22.1: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.22.1](https://github.com/NVIDIA/numba-cuda/tree/v0.22.1) at [`bdb4c73e10`](https://github.com/NVIDIA/numba-cuda/commit/bdb4c73e10b07868915ad30f3369a12545e3e1b8).

- 12 artifacts: 479 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.22.1.tar.gz`: 482 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.22.2: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.22.2](https://github.com/NVIDIA/numba-cuda/tree/v0.22.2) at [`5d41fa8f3b`](https://github.com/NVIDIA/numba-cuda/commit/5d41fa8f3bf8f7b7f775f7fb0140a0402e2486af).

- 12 artifacts: 480 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.22.2.tar.gz`: 483 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.23.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.23.0](https://github.com/NVIDIA/numba-cuda/tree/v0.23.0) at [`1b8e3c098c`](https://github.com/NVIDIA/numba-cuda/commit/1b8e3c098c87146e877c681acf7345845d30a763).

- 12 artifacts: 480 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.23.0.tar.gz`: 483 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.24.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

13 artifact(s) indexed, compared with [v0.24.0](https://github.com/NVIDIA/numba-cuda/tree/v0.24.0) at [`c82ff483c1`](https://github.com/NVIDIA/numba-cuda/commit/c82ff483c1052d1a26c586ff7bf1e812ae2c6649).

- 12 artifacts: 481 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`
- `numba_cuda-0.24.0.tar.gz`: 484 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.26.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.26.0](https://github.com/NVIDIA/numba-cuda/tree/v0.26.0) at [`500b41f783`](https://github.com/NVIDIA/numba-cuda/commit/500b41f78363597a4592ba15a7d25e1a4c7605ff).

- 15 artifacts (all): 482 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.27.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.27.0](https://github.com/NVIDIA/numba-cuda/tree/v0.27.0) at [`ff49cc3136`](https://github.com/NVIDIA/numba-cuda/commit/ff49cc31369d9e822d14260b97ea0360d34379ab).

- 15 artifacts (all): 488 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.28.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.28.0](https://github.com/NVIDIA/numba-cuda/tree/v0.28.0) at [`b2c6522097`](https://github.com/NVIDIA/numba-cuda/commit/b2c65220977f535b39f7100c2dfbd9f307a99f66).

- 15 artifacts (all): 486 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.28.1: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.28.1](https://github.com/NVIDIA/numba-cuda/tree/v0.28.1) at [`09531d68c5`](https://github.com/NVIDIA/numba-cuda/commit/09531d68c51754264a5711533112616b6da39160).

- 15 artifacts (all): 487 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.28.2: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.28.2](https://github.com/NVIDIA/numba-cuda/tree/v0.28.2) at [`e2e23edb43`](https://github.com/NVIDIA/numba-cuda/commit/e2e23edb43ca3481a3ab275b2f9f77cc854c2828).

- 15 artifacts (all): 487 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.29.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.29.0](https://github.com/NVIDIA/numba-cuda/tree/v0.29.0) at [`a8221c7b4b`](https://github.com/NVIDIA/numba-cuda/commit/a8221c7b4b07fe7e8d94564fb013223e62a49e60).

- 15 artifacts (all): 487 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.30.0: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.30.0](https://github.com/NVIDIA/numba-cuda/tree/v0.30.0) at [`7928b8bc12`](https://github.com/NVIDIA/numba-cuda/commit/7928b8bc12d0b9b977ee748daa6fc6ae40119949).

- 15 artifacts (all): 492 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.30.1: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.30.1](https://github.com/NVIDIA/numba-cuda/tree/v0.30.1) at [`0fb91faff0`](https://github.com/NVIDIA/numba-cuda/commit/0fb91faff07456f2b527249611abde1f4ac1fade).

- 15 artifacts (all): 492 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.30.2: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.30.2](https://github.com/NVIDIA/numba-cuda/tree/v0.30.2) at [`c5d2d709a4`](https://github.com/NVIDIA/numba-cuda/commit/c5d2d709a4e5b162de8795c06dcbbf7289e3e7f9).

- 15 artifacts (all): 492 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.30.3: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.30.3](https://github.com/NVIDIA/numba-cuda/tree/v0.30.3) at [`4353dc96b6`](https://github.com/NVIDIA/numba-cuda/commit/4353dc96b66f95aa8c061ed2acb3ceff0ae5c3c7).

- 15 artifacts (all): 492 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

#### 0.30.4: fail

> Acknowledged: left out, and loaded at run time: numba_cuda/numba/cuda/core/annotations/template.html

15 artifact(s) indexed, compared with [v0.30.4](https://github.com/NVIDIA/numba-cuda/tree/v0.30.4) at [`152868224d`](https://github.com/NVIDIA/numba-cuda/commit/152868224df441cf7250c63b6e0545bb99f16c5d).

- 15 artifacts (all): 492 same, 1 missing
  - missing: `numba_cuda/numba/cuda/core/annotations/template.html`

### nvdlfw-inspect

[PyPI](https://pypi.org/project/nvdlfw-inspect/) · [NVIDIA/nvidia-dlfw-inspect](https://github.com/NVIDIA/nvidia-dlfw-inspect)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2.2 | 0 | 0 | 0 | 0 | 0 | 4 | 12 | 0 | none |

- with findings: 0.2.2

#### 0.2.2: no-tag

> Acknowledged: no tag v0.2.2 exists

1 artifact(s) indexed; no tag: v0.2.2.

- No source comparison; no shared comparable paths.

### nvidia-cudnn-frontend

[PyPI](https://pypi.org/project/nvidia-cudnn-frontend/) · [NVIDIA/cudnn-frontend](https://github.com/NVIDIA/cudnn-frontend)

- pass: 1.28.0, 1.29.0, 1.31.0, 1.32.0, 1.32.3, 1.33.0, 1.34.0, 1.35.0, 1.35.1

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.28.0 | 6944 | 3472 | 0 | 0 | 21 | 84 | 0 | 126 | 496 / 0 |
| 1.29.0 | 8244 | 4122 | 0 | 0 | 18 | 72 | 0 | 144 | 687 / 0 |
| 1.29.1 | 0 | 0 | 0 | 0 | 18 | 72 | 12366 | 0 | 687 / 0 |
| 1.30.0 | 10716 | 5358 | 0 | 0 | 18 | 72 | 0 | 162 | 893 / 0 |
| 1.31.0 | 11952 | 5976 | 0 | 0 | 18 | 72 | 0 | 162 | 996 / 0 |
| 1.32.0 | 14064 | 14064 | 0 | 0 | 24 | 96 | 0 | 288 | 1172 / 0 |
| 1.32.1 | 11268 | 11268 | 0 | 0 | 24 | 96 | 0 | 288 | 1172 / 0 |
| 1.32.2 | 9396 | 9396 | 0 | 0 | 24 | 96 | 0 | 288 | 1172 / 0 |
| 1.32.3 | 14076 | 14076 | 0 | 0 | 24 | 96 | 0 | 288 | 1173 / 0 |
| 1.33.0 | 42444 | 42420 | 0 | 0 | 24 | 96 | 0 | 1656 | 3536 / 0 |
| 1.34.0 | 44652 | 44628 | 0 | 0 | 24 | 96 | 0 | 1656 | 3720 / 0 |
| 1.35.0 | 45144 | 45120 | 0 | 0 | 24 | 96 | 0 | 1656 | 3761 / 0 |
| 1.35.1 | 45144 | 45120 | 0 | 0 | 24 | 96 | 0 | 1656 | 3761 / 0 |

- with findings: 1.29.1, 1.30.0, 1.32.1, 1.32.2

#### 1.29.1: no-tag

> Acknowledged: no tag v1.29.1 exists

18 artifact(s) indexed; no tag: v1.29.1.

- No source comparison; 687 shared paths, 0 differing.

#### 1.30.0: fail

> Acknowledged: two CUDA kernels left out: python/cudnn/linear_attention/hopper/cuda_kernels/kda_bwd_sm90.cu, python/cudnn/linear_attention/hopper/cuda_kernels/kda_fused_sm90.cu

18 artifact(s) indexed, compared with [v1.30.0](https://github.com/NVIDIA/cudnn-frontend/tree/v1.30.0) at [`42286a6fb8`](https://github.com/NVIDIA/cudnn-frontend/commit/42286a6fb8792055f3db80403350e80114ea086c).

- 18 artifacts (all): 893 same, 2 missing
  - missing: `python/cudnn/linear_attention/hopper/cuda_kernels/kda_bwd_sm90.cu`, `python/cudnn/linear_attention/hopper/cuda_kernels/kda_fused_sm90.cu`

#### 1.32.1: fail

> Acknowledged: built from the release commit; the tag is on develop, and differs

24 artifact(s) indexed, compared with [v1.32.1](https://github.com/NVIDIA/cudnn-frontend/tree/v1.32.1) at [`73f69cf0d7`](https://github.com/NVIDIA/cudnn-frontend/commit/73f69cf0d704bbc384da4ecd1358f36579bf1d80).

- 24 artifacts (all): 939 same, 223 differ, 10 not in tag, 62 missing
  - differ: `cudnn/QSA/_contract.py`, `cudnn/QSA/_forward.py`, `cudnn/QSA/_metadata.py`, `cudnn/QSA/api.py`, `cudnn/QSA/indexed/_metadata.py`, and 218 more
  - not in tag: `cudnn/linear_attention/frost/common/steep_scratch.py`, `cudnn/sdpa/bwd/kernels/sm80/staged_copy.py`, `cudnn/sdpa/bwd/staged_sm80.py`, `cudnn/sdpa/fwd/kernels/sm80/rope_table.py`, `cudnn/sdpa/fwd/kernels/sm80/staged_copy.py`, and 5 more
  - missing: `python/cudnn/QSA/_metadata_fast.py`, `python/cudnn/QSA/kernels/_fprop_n64_ops.py`, `python/cudnn/QSA/kernels/fprop_n64_sm107.py`, `python/cudnn/block_sparse_attention/_kpage_api.py`, `python/cudnn/block_sparse_attention/csrc/bwd/sm100_blk128/bsa_bwd_sm100_kpage.py`, and 57 more
- release problem: v1.32.1 declares 1.33.0 in python/cudnn/__init__.py

#### 1.32.2: fail

> Acknowledged: built from the release commit; the tag is on develop, and differs

24 artifact(s) indexed, compared with [v1.32.2](https://github.com/NVIDIA/cudnn-frontend/tree/v1.32.2) at [`17f573d3f5`](https://github.com/NVIDIA/cudnn-frontend/commit/17f573d3f54d2b98bff66c03518d3419c6f3f710).

- 24 artifacts (all): 783 same, 377 differ, 12 not in tag, 95 missing
  - differ: `cudnn/QSA/_contract.py`, `cudnn/QSA/_forward.py`, `cudnn/QSA/_metadata.py`, `cudnn/QSA/api.py`, `cudnn/QSA/indexed/_metadata.py`, and 372 more
  - not in tag: `cudnn/deepseek_sparse_attention/indexer_backward/indexer_backward_v2_sm100.py`, `cudnn/linear_attention/frost/common/steep_scratch.py`, `cudnn/moe_ep/_megamoe_backend/cutedsl_src/dgrad_config.py`, `cudnn/sdpa/bwd/kernels/sm80/staged_copy.py`, `cudnn/sdpa/bwd/staged_sm80.py`, and 7 more
  - missing: `python/cudnn/QSA/_metadata_fast.py`, `python/cudnn/QSA/kernels/_fprop_n64_ops.py`, `python/cudnn/QSA/kernels/fprop_n64_sm107.py`, `python/cudnn/block_sparse_attention/_kpage_api.py`, `python/cudnn/block_sparse_attention/csrc/bwd/sm100_blk128/bsa_bwd_sm100_kpage.py`, and 90 more
- release problem: v1.32.2 declares 1.33.0 in python/cudnn/__init__.py

### nvidia-cutlass

[PyPI](https://pypi.org/project/nvidia-cutlass/) · [NVIDIA/cutlass](https://github.com/NVIDIA/cutlass)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4.2.0.0 | 1533 | 0 | 0 | 0 | 0 | 4 | 0 | 41 | none |

- with findings: 4.2.0.0

#### 4.2.0.0: fail

> Acknowledged: the wheel ships cutlass_library/source/tools/library/scripts/__pycache__/*.cpython-36.pyc: stale Python 3.6 bytecode no tag holds

1 artifact(s) indexed, compared with [v4.2.0](https://github.com/NVIDIA/cutlass/tree/v4.2.0) at [`59b61c606f`](https://github.com/NVIDIA/cutlass/commit/59b61c606fe7aa4d33e60d3e6352cbfde98361c3).

- `nvidia_cutlass-4.2.0.0-py3-none-any.whl`: 1533 same, 9 not in tag
  - not in tag: `cutlass_library/source/tools/library/scripts/__pycache__/conv2d_operation.cpython-36.pyc`, `cutlass_library/source/tools/library/scripts/__pycache__/conv3d_operation.cpython-36.pyc`, `cutlass_library/source/tools/library/scripts/__pycache__/gemm_operation.cpython-36.pyc`, `cutlass_library/source/tools/library/scripts/__pycache__/library.cpython-36.pyc`, `cutlass_library/source/tools/library/scripts/__pycache__/manifest.cpython-36.pyc`, and 4 more

### nvidia-cutlass-dsl

[PyPI](https://pypi.org/project/nvidia-cutlass-dsl/) · [NVIDIA/cutlass](https://github.com/NVIDIA/cutlass)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4.3.1 | 792 | 0 | 0 | 0 | 32 | 32 | 0 | 32 | 155 / 0 |
| 4.3.2 | 792 | 0 | 0 | 0 | 32 | 32 | 0 | 32 | 155 / 0 |
| 4.3.3 | 792 | 0 | 0 | 0 | 32 | 32 | 0 | 32 | 155 / 0 |
| 4.3.4 | 792 | 0 | 0 | 0 | 32 | 32 | 0 | 32 | 155 / 0 |
| 4.3.5 | 784 | 0 | 0 | 0 | 32 | 32 | 0 | 32 | 155 / 0 |
| 4.4.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.4.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.4.2 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.5.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.5.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.5.2 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.5.3 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.6.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.6.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.6.2 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.6.3 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.7.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.7.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.8.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.8.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.9.0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.9.1 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |

- with findings: 4.3.1, 4.3.2, 4.3.3, 4.3.4, 4.3.5, 4.4.0, 4.4.1, 4.4.2, 4.5.0, 4.5.1, 4.5.2, 4.5.3, 4.6.0, 4.6.1, 4.6.2, 4.6.3, 4.7.0, 4.7.1, 4.8.0, 4.8.1, 4.9.0, 4.9.1

#### 4.3.1: fail

> Acknowledged: hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds

8 artifact(s) indexed, compared with [v4.3.1](https://github.com/NVIDIA/cutlass/tree/v4.3.1) at [`f88806b1e3`](https://github.com/NVIDIA/cutlass/commit/f88806b1e31dfa579842638740216dd41fc6c588).

- 8 artifacts (all): 99 same, 56 not in tag, 5 missing
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/ir.pyi`, and 51 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/utils/distributed_helpers.py`, `python/CuTeDSL/cutlass/utils/gemm_helper.py`

#### 4.3.2: fail

> Acknowledged: hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds

8 artifact(s) indexed, compared with [v4.3.2](https://github.com/NVIDIA/cutlass/tree/v4.3.2) at [`5c149f52a4`](https://github.com/NVIDIA/cutlass/commit/5c149f52a436782210263fb2f19b354443a61c6a).

- 8 artifacts (all): 99 same, 56 not in tag, 4 missing
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/ir.pyi`, and 51 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/utils/gemm_helper.py`

#### 4.3.3: fail

> Acknowledged: hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds; a file uploaded 7 days after the first

8 artifact(s) indexed, compared with [v4.3.3](https://github.com/NVIDIA/cutlass/tree/v4.3.3) at [`d55f6beeeb`](https://github.com/NVIDIA/cutlass/commit/d55f6beeebb6df501a250dc82827db97660f06e0).

- 8 artifacts (all): 99 same, 56 not in tag, 4 missing
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/ir.pyi`, and 51 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/utils/gemm_helper.py`
- release problem: uploaded 7 day(s) after the version's first file: nvidia_cutlass_dsl-4.3.3-cp311-cp311-manylinux_2_28_aarch64.whl

#### 4.3.4: fail

> Acknowledged: hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds

8 artifact(s) indexed, compared with [v4.3.4](https://github.com/NVIDIA/cutlass/tree/v4.3.4) at [`1810164f27`](https://github.com/NVIDIA/cutlass/commit/1810164f27f2c7a499fcfc86681392662375327d).

- 8 artifacts (all): 99 same, 56 not in tag, 4 missing
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/ir.pyi`, and 51 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/utils/gemm_helper.py`

#### 4.3.5: fail

> Acknowledged: hand-written files differ from the tag's, MLIR bindings no tag holds, and a .pth no tag holds

8 artifact(s) indexed, compared with [v4.3.5](https://github.com/NVIDIA/cutlass/tree/v4.3.5) at [`4faf1a1568`](https://github.com/NVIDIA/cutlass/commit/4faf1a1568cf1e4ad8ff71846a13e16f2a6a6f6b).

- 8 artifacts (all): 98 same, 1 differ, 56 not in tag, 4 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/cute/algorithm.py`
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/ir.pyi`, and 51 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/utils/gemm_helper.py`

#### 4.4.0: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.4.0](https://github.com/NVIDIA/cutlass/tree/v4.4.0) at [`c213bfdfc1`](https://github.com/NVIDIA/cutlass/commit/c213bfdfc1f4ffb156c69d51d07efcf7f367f2fb).

- `nvidia_cutlass_dsl-4.4.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.4.1: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.4.1](https://github.com/NVIDIA/cutlass/tree/v4.4.1) at [`4370102f9d`](https://github.com/NVIDIA/cutlass/commit/4370102f9dacab813282e1d67722fceb0b90a019).

- `nvidia_cutlass_dsl-4.4.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.4.2: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.4.2](https://github.com/NVIDIA/cutlass/tree/v4.4.2) at [`da5e086dab`](https://github.com/NVIDIA/cutlass/commit/da5e086dab31d63815acafdac9a9c5893b1c69e2).

- `nvidia_cutlass_dsl-4.4.2-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.5.0: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.5.0](https://github.com/NVIDIA/cutlass/tree/v4.5.0) at [`e406c186f5`](https://github.com/NVIDIA/cutlass/commit/e406c186f510a15091cce01f782020ceb7ba8eb5).

- `nvidia_cutlass_dsl-4.5.0-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.5.1: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.5.1](https://github.com/NVIDIA/cutlass/tree/v4.5.1) at [`2e602843e7`](https://github.com/NVIDIA/cutlass/commit/2e602843e75100d0e03934efb386b3e1e35d7907).

- `nvidia_cutlass_dsl-4.5.1-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.5.2: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.5.2](https://github.com/NVIDIA/cutlass/tree/v4.5.2) at [`db1c288993`](https://github.com/NVIDIA/cutlass/commit/db1c288993354c88e551c40c19a8fb93a774a241).

- `nvidia_cutlass_dsl-4.5.2-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.5.3: unverified

> Acknowledged: a metapackage: it holds only its license (the tag's) and its metadata, which no source tree can be compared with

1 artifact(s) indexed, compared with [v4.5.3](https://github.com/NVIDIA/cutlass/tree/v4.5.3) at [`4552152794`](https://github.com/NVIDIA/cutlass/commit/4552152794e8bd3bcfd63cf9b44369e590420dba).

- `nvidia_cutlass_dsl-4.5.3-py3-none-any.whl`: 1 same (licenses only: nothing built is compared)

#### 4.6.0: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.6.0](https://github.com/NVIDIA/cutlass/tree/v4.6.0) at [`e6233cbac5`](https://github.com/NVIDIA/cutlass/commit/e6233cbac5d7c7a865c19c91cd684ceece19513c).

- `nvidia_cutlass_dsl-4.6.0-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.6.1: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.6.1](https://github.com/NVIDIA/cutlass/tree/v4.6.1) at [`e05f953a5b`](https://github.com/NVIDIA/cutlass/commit/e05f953a5b3d38adc240df2ff928e0421c2abba3).

- `nvidia_cutlass_dsl-4.6.1-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.6.2: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.6.2](https://github.com/NVIDIA/cutlass/tree/v4.6.2) at [`6c65a17566`](https://github.com/NVIDIA/cutlass/commit/6c65a175668952f09bcbf66cb97a8de1b734b4a0).

- `nvidia_cutlass_dsl-4.6.2-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.6.3: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.6.3](https://github.com/NVIDIA/cutlass/tree/v4.6.3) at [`93d689c525`](https://github.com/NVIDIA/cutlass/commit/93d689c525b629c904715ab12977ac64370ed72c).

- `nvidia_cutlass_dsl-4.6.3-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.7.0: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.7.0](https://github.com/NVIDIA/cutlass/tree/v4.7.0) at [`dcf215af68`](https://github.com/NVIDIA/cutlass/commit/dcf215af68a2d08d305076c152a06f201728cd53).

- `nvidia_cutlass_dsl-4.7.0-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.7.1: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.7.1](https://github.com/NVIDIA/cutlass/tree/v4.7.1) at [`cb4247394d`](https://github.com/NVIDIA/cutlass/commit/cb4247394dd82148787aed73e5dc7cef33cbf862).

- `nvidia_cutlass_dsl-4.7.1-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.8.0: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.8.0](https://github.com/NVIDIA/cutlass/tree/v4.8.0) at [`098de2a652`](https://github.com/NVIDIA/cutlass/commit/098de2a652cf8f00fd70b2df54051c7eccbb855a).

- `nvidia_cutlass_dsl-4.8.0-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.8.1: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.8.1](https://github.com/NVIDIA/cutlass/tree/v4.8.1) at [`2c85f49754`](https://github.com/NVIDIA/cutlass/commit/2c85f497547eb441f0fe80bfb0fb2e6f9add1719).

- `nvidia_cutlass_dsl-4.8.1-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.9.0: fail

> Acknowledged: a metapackage whose .pth, run at interpreter start, is written by packaging the repository lacks

1 artifact(s) indexed, compared with [v4.9.0](https://github.com/NVIDIA/cutlass/tree/v4.9.0) at [`0383f97e16`](https://github.com/NVIDIA/cutlass/commit/0383f97e16189dd5872503395e2f9be7dcf26c3f).

- `nvidia_cutlass_dsl-4.9.0-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

#### 4.9.1: fail

> **Fails the run:** not acknowledged.

1 artifact(s) indexed, compared with [v4.9.1](https://github.com/NVIDIA/cutlass/tree/v4.9.1) at [`655a0b9c24`](https://github.com/NVIDIA/cutlass/commit/655a0b9c24b365acb530a28cc9e90e7c67f61c7b).

- `nvidia_cutlass_dsl-4.9.1-py3-none-any.whl`: 1 same, 1 not in tag
  - not in tag: `nvidia_cutlass_dsl_packages.pth`

### nvidia-cutlass-dsl-libs-base

[PyPI](https://pypi.org/project/nvidia-cutlass-dsl-libs-base/) · [NVIDIA/cutlass](https://github.com/NVIDIA/cutlass)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4.4.0 | 408 | 0 | 0 | 0 | 24 | 32 | 0 | 64 | 173 / 0 |
| 4.4.1 | 408 | 0 | 0 | 0 | 24 | 32 | 0 | 64 | 173 / 0 |
| 4.4.2 | 520 | 0 | 0 | 0 | 30 | 40 | 0 | 80 | 174 / 0 |
| 4.5.0 | 490 | 0 | 0 | 0 | 30 | 40 | 0 | 70 | 179 / 0 |
| 4.5.1 | 500 | 0 | 0 | 0 | 30 | 40 | 0 | 70 | 179 / 0 |
| 4.5.2 | 600 | 0 | 0 | 0 | 36 | 48 | 0 | 84 | 179 / 0 |
| 4.5.3 | 528 | 0 | 0 | 0 | 36 | 48 | 0 | 84 | 179 / 0 |
| 4.6.0 | 120 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 91 / 0 |
| 4.6.1 | 120 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 91 / 0 |
| 4.6.2 | 108 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 91 / 0 |
| 4.6.3 | 108 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 91 / 0 |
| 4.7.0 | 108 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 93 / 0 |
| 4.7.1 | 120 | 0 | 0 | 0 | 48 | 60 | 0 | 96 | 93 / 0 |
| 4.8.0 | 108 | 54 | 0 | 0 | 48 | 90 | 0 | 96 | 95 / 0 |
| 4.8.1 | 108 | 54 | 0 | 0 | 48 | 90 | 0 | 96 | 95 / 0 |
| 4.9.0 | 12 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 4.9.1 | 12 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |

- with findings: 4.4.0, 4.4.1, 4.4.2, 4.5.0, 4.5.1, 4.5.2, 4.5.3, 4.6.0, 4.6.1, 4.6.2, 4.6.3, 4.7.0, 4.7.1, 4.8.0, 4.8.1, 4.9.0, 4.9.1

#### 4.4.0: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

8 artifact(s) indexed, compared with [v4.4.0](https://github.com/NVIDIA/cutlass/tree/v4.4.0) at [`c213bfdfc1`](https://github.com/NVIDIA/cutlass/commit/c213bfdfc1f4ffb156c69d51d07efcf7f367f2fb).

- 8 artifacts (all): 51 same, 65 differ, 57 not in tag, 10 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/compiler.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/env_manager.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/export/external_binary_module.py`, and 60 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 5 more

#### 4.4.1: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

8 artifact(s) indexed, compared with [v4.4.1](https://github.com/NVIDIA/cutlass/tree/v4.4.1) at [`4370102f9d`](https://github.com/NVIDIA/cutlass/commit/4370102f9dacab813282e1d67722fceb0b90a019).

- 8 artifacts (all): 51 same, 65 differ, 57 not in tag, 10 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/compiler.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/env_manager.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/export/external_binary_module.py`, and 60 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 5 more

#### 4.4.2: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

10 artifact(s) indexed, compared with [v4.4.2](https://github.com/NVIDIA/cutlass/tree/v4.4.2) at [`da5e086dab`](https://github.com/NVIDIA/cutlass/commit/da5e086dab31d63815acafdac9a9c5893b1c69e2).

- 10 artifacts (all): 52 same, 65 differ, 57 not in tag, 10 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/compiler.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/env_manager.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/export/external_binary_module.py`, and 60 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 5 more

#### 4.5.0: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

10 artifact(s) indexed, compared with [v4.5.0](https://github.com/NVIDIA/cutlass/tree/v4.5.0) at [`e406c186f5`](https://github.com/NVIDIA/cutlass/commit/e406c186f510a15091cce01f782020ceb7ba8eb5).

- 10 artifacts (all): 49 same, 72 differ, 58 not in tag, 12 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/_mlir_helpers/arith.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/arch.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/ast_preprocessor.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, and 67 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 53 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 7 more

#### 4.5.1: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

10 artifact(s) indexed, compared with [v4.5.1](https://github.com/NVIDIA/cutlass/tree/v4.5.1) at [`2e602843e7`](https://github.com/NVIDIA/cutlass/commit/2e602843e75100d0e03934efb386b3e1e35d7907).

- 10 artifacts (all): 50 same, 72 differ, 57 not in tag, 12 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/_mlir_helpers/arith.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/arch.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/env_manager.py`, and 67 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 7 more

#### 4.5.2: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.5.2](https://github.com/NVIDIA/cutlass/tree/v4.5.2) at [`db1c288993`](https://github.com/NVIDIA/cutlass/commit/db1c288993354c88e551c40c19a8fb93a774a241).

- 12 artifacts (all): 50 same, 72 differ, 57 not in tag, 12 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/_mlir_helpers/arith.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/arch.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/dsl.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/env_manager.py`, and 67 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 7 more

#### 4.5.3: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.5.3](https://github.com/NVIDIA/cutlass/tree/v4.5.3) at [`4552152794`](https://github.com/NVIDIA/cutlass/commit/4552152794e8bd3bcfd63cf9b44369e590420dba).

- 12 artifacts (all): 44 same, 78 differ, 57 not in tag, 12 missing
  - differ: `nvidia_cutlass_dsl/python_packages/cutlass/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/_mlir_helpers/arith.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/_mlir_helpers/op.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/arch.py`, `nvidia_cutlass_dsl/python_packages/cutlass/base_dsl/ast_preprocessor.py`, and 73 more
  - not in tag: `nvidia_cutlass_dsl.pth`, `nvidia_cutlass_dsl/LICENSE`, `nvidia_cutlass_dsl/include/CuteDSLRuntime.h`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/python_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/__init__.pyi`, and 52 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/base_dsl/runtime/device_tensor.py`, `python/CuTeDSL/cutlass/base_dsl/runtime/tensor_descriptor.py`, `python/CuTeDSL/cutlass/cute/experimental/algorithm.py`, `python/CuTeDSL/cutlass/cute/experimental/core.py`, and 7 more

#### 4.6.0: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.6.0](https://github.com/NVIDIA/cutlass/tree/v4.6.0) at [`e6233cbac5`](https://github.com/NVIDIA/cutlass/commit/e6233cbac5d7c7a865c19c91cd684ceece19513c).

- 12 artifacts (all): 10 same, 81 not in tag, 145 missing
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 76 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/address_space.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/address_space.py`, and 140 more

#### 4.6.1: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.6.1](https://github.com/NVIDIA/cutlass/tree/v4.6.1) at [`e05f953a5b`](https://github.com/NVIDIA/cutlass/commit/e05f953a5b3d38adc240df2ff928e0421c2abba3).

- 12 artifacts (all): 10 same, 81 not in tag, 145 missing
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 76 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/address_space.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/address_space.py`, and 140 more

#### 4.6.2: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.6.2](https://github.com/NVIDIA/cutlass/tree/v4.6.2) at [`6c65a17566`](https://github.com/NVIDIA/cutlass/commit/6c65a175668952f09bcbf66cb97a8de1b734b4a0).

- 12 artifacts (all): 9 same, 1 differ, 81 not in tag, 145 missing
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 76 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/address_space.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/address_space.py`, and 140 more

#### 4.6.3: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.6.3](https://github.com/NVIDIA/cutlass/tree/v4.6.3) at [`93d689c525`](https://github.com/NVIDIA/cutlass/commit/93d689c525b629c904715ab12977ac64370ed72c).

- 12 artifacts (all): 9 same, 1 differ, 81 not in tag, 145 missing
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 76 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/address_space.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/address_space.py`, and 140 more

#### 4.7.0: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.7.0](https://github.com/NVIDIA/cutlass/tree/v4.7.0) at [`dcf215af68`](https://github.com/NVIDIA/cutlass/commit/dcf215af68a2d08d305076c152a06f201728cd53).

- 12 artifacts (all): 9 same, 1 differ, 83 not in tag, 176 missing
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 78 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/arch.py`, `python/CuTeDSL/cutlass/base_dsl/array.py`, and 171 more

#### 4.7.1: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

12 artifact(s) indexed, compared with [v4.7.1](https://github.com/NVIDIA/cutlass/tree/v4.7.1) at [`cb4247394d`](https://github.com/NVIDIA/cutlass/commit/cb4247394dd82148787aed73e5dc7cef33cbf862).

- 12 artifacts (all): 10 same, 83 not in tag, 176 missing
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 78 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/arch.py`, `python/CuTeDSL/cutlass/base_dsl/array.py`, and 171 more

#### 4.8.0: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

18 artifact(s) indexed, compared with [v4.8.0](https://github.com/NVIDIA/cutlass/tree/v4.8.0) at [`098de2a652`](https://github.com/NVIDIA/cutlass/commit/098de2a652cf8f00fd70b2df54051c7eccbb855a).

- 12 artifacts: 9 same, 2 differ, 84 not in tag, 204 missing
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/vector.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 79 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/arch.py`, `python/CuTeDSL/cutlass/base_dsl/array.py`, and 199 more
- 6 artifacts: 9 same, 2 differ, 64 not in tag
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/vector.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 59 more

#### 4.8.1: fail

> Acknowledged: hand-written files differ from the tag's, and MLIR bindings and other files no tag holds

18 artifact(s) indexed, compared with [v4.8.1](https://github.com/NVIDIA/cutlass/tree/v4.8.1) at [`2c85f49754`](https://github.com/NVIDIA/cutlass/commit/2c85f497547eb441f0fe80bfb0fb2e6f9add1719).

- 12 artifacts: 9 same, 2 differ, 84 not in tag, 204 missing
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/vector.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 79 more
  - missing: `python/CuTeDSL/EULA.txt`, `python/CuTeDSL/cutlass/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/__init__.py`, `python/CuTeDSL/cutlass/base_dsl/arch.py`, `python/CuTeDSL/cutlass/base_dsl/array.py`, and 199 more
- 6 artifacts: 9 same, 2 differ, 64 not in tag
  - differ: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/math.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir_helpers/vector.py`
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 59 more

#### 4.9.0: fail

> Acknowledged: the tagged editable backend takes cutlass._mlir from the installed wheel and _mlir_helpers from the checkout; the released wheel contains MLIR bindings absent from the tag

1 artifact(s) indexed, compared with [v4.9.0](https://github.com/NVIDIA/cutlass/tree/v4.9.0) at [`0383f97e16`](https://github.com/NVIDIA/cutlass/commit/0383f97e16189dd5872503395e2f9be7dcf26c3f).

- `nvidia_cutlass_dsl_libs_base-4.9.0-py3-none-any.whl`: 12 same, 67 not in tag
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 62 more

#### 4.9.1: fail

> **Fails the run:** not acknowledged.

1 artifact(s) indexed, compared with [v4.9.1](https://github.com/NVIDIA/cutlass/tree/v4.9.1) at [`655a0b9c24`](https://github.com/NVIDIA/cutlass/commit/655a0b9c24b365acb530a28cc9e90e7c67f61c7b).

- `nvidia_cutlass_dsl_libs_base-4.9.1-py3-none-any.whl`: 12 same, 67 not in tag
  - not in tag: `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/__init__.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlir/py.typed`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/_mlir_libs/_cutlass_ir/_mlirExecutionEngine.pyi`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_enum_gen.py`, `nvidia_cutlass_dsl/dsl_packages/cutlass/_mlir/dialects/_arith_ops_gen.py`, and 62 more

### nvidia-cutlass-operators

[PyPI](https://pypi.org/project/nvidia-cutlass-operators/) · [NVIDIA/cutlass](https://github.com/NVIDIA/cutlass)

- pass: 0.1.0, 0.1.1, 0.2.0, 0.4.0, 0.4.1

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1.0 | 111 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.1.1 | 111 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.2.0 | 122 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.3.0 | 136 | 0 | 0 | 0 | 0 | 4 | 0 | 1 | none |
| 0.4.0 | 215 | 0 | 0 | 0 | 0 | 5 | 0 | 2 | none |
| 0.4.1 | 215 | 0 | 0 | 0 | 0 | 5 | 0 | 2 | none |

- with findings: 0.3.0

#### 0.3.0: fail

> Acknowledged: matches none of the tags declaring it (v4.8.0, v4.8.1): cutlass/operators/heuristics/base.py, cutlass/operators/heuristics/nvmatmul/ranker.py differ

1 artifact(s) indexed, compared with [v4.8.0](https://github.com/NVIDIA/cutlass/tree/v4.8.0) at [`098de2a652`](https://github.com/NVIDIA/cutlass/commit/098de2a652cf8f00fd70b2df54051c7eccbb855a) (the tags declaring the version: v4.8.0, v4.8.1).

- `nvidia_cutlass_operators-0.3.0-py3-none-any.whl`: 136 same, 2 differ
  - differ: `cutlass/operators/heuristics/base.py`, `cutlass/operators/heuristics/nvmatmul/ranker.py`

### nvidia-dali-cuda120

[PyPI](https://pypi.org/project/nvidia-dali-cuda120/) · [NVIDIA/DALI](https://github.com/NVIDIA/DALI)

- pass: 1.53.0, 2.0.0, 2.1.0, 2.1.1, 2.2.0, 2.3.0, 2.4.0, 2.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.53.0 | 2438 | 0 | 0 | 88 | 96 | 10 | 0 | 1822 | 1222 / 0 |
| 2.0.0 | 2458 | 0 | 0 | 88 | 104 | 10 | 0 | 1822 | 1230 / 0 |
| 2.1.0 | 2512 | 0 | 0 | 88 | 104 | 10 | 0 | 1824 | 1257 / 0 |
| 2.1.1 | 2512 | 0 | 0 | 88 | 104 | 10 | 0 | 1824 | 1257 / 0 |
| 2.2.0 | 2480 | 0 | 0 | 88 | 98 | 10 | 0 | 1748 | 1241 / 0 |
| 2.3.0 | 2490 | 0 | 0 | 88 | 98 | 10 | 0 | 1748 | 1244 / 0 |
| 2.4.0 | 2498 | 0 | 0 | 88 | 108 | 10 | 0 | 1762 | 1248 / 0 |
| 2.5.0 | 2504 | 0 | 2 | 88 | 104 | 10 | 0 | 1774 | 1252 / 0 |

- no findings

### nvidia-dali-cuda130

[PyPI](https://pypi.org/project/nvidia-dali-cuda130/) · [NVIDIA/DALI](https://github.com/NVIDIA/DALI)

- pass: 2.4.0, 2.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.4.0 | 2498 | 0 | 0 | 88 | 108 | 10 | 0 | 1762 | 1248 / 0 |
| 2.5.0 | 2504 | 0 | 2 | 88 | 104 | 10 | 0 | 1774 | 1252 / 0 |

- no findings

### nvidia-libmathdx-cu13

[PyPI](https://pypi.org/project/nvidia-libmathdx-cu13/)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5.0.7 | 0 | 0 | 0 | 0 | 6 | 16 | 100 | 0 | 25 / 4 |

- with findings: 0.5.0.7

#### 0.5.0.7: fail

> Acknowledged: The four Linux .tilelib differences are platform-specific: all 16 wheel library entries match the corresponding NVIDIA mathdx-tile 0.5.0 (build 0.5.0.7) redistribution for Linux x86_64/SBSA and Windows x86_64/ARM64.

4 artifact(s) indexed.

- No source comparison; 25 shared paths, 4 differing.
- artifacts disagree:
  - on: `nvidia/cu13/lib/cublasdx.tilelib: nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_aarch64.whl and nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_x86_64.whl differ`, `nvidia/cu13/lib/cufftdx.tilelib: nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_aarch64.whl and nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_x86_64.whl differ`, `nvidia/cu13/lib/cusolverdx.tilelib: nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_aarch64.whl and nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_x86_64.whl differ`, `nvidia/cu13/lib/nvcompdx.tilelib: nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_aarch64.whl and nvidia_libmathdx_cu13-0.5.0.7-py3-none-manylinux_2_28_x86_64.whl differ`

### nvidia-matmul-heuristics

[PyPI](https://pypi.org/project/nvidia-matmul-heuristics/)

- no-repo: 0.1.0.27, 0.2.0.6, 0.2.1.3

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1.0.27 | 0 | 0 | 0 | 0 | 2 | 8 | 8 | 0 | 4 / 0 |
| 0.2.0.6 | 0 | 0 | 0 | 0 | 2 | 8 | 8 | 0 | 4 / 0 |
| 0.2.1.3 | 0 | 0 | 0 | 0 | 2 | 8 | 8 | 0 | 4 / 0 |

- no findings

### nvidia-ml-py

[PyPI](https://pypi.org/project/nvidia-ml-py/)

- no-repo: 13.580.126, 13.590.44, 13.590.48, 13.595.45, 13.610.43, 13.615.71, 13.620.70

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 13.580.126 | 0 | 0 | 0 | 0 | 0 | 9 | 7 | 0 | 2 / 0 |
| 13.590.44 | 0 | 0 | 0 | 0 | 0 | 9 | 7 | 0 | 2 / 0 |
| 13.590.48 | 0 | 0 | 0 | 0 | 0 | 9 | 7 | 0 | 2 / 0 |
| 13.595.45 | 0 | 0 | 0 | 0 | 0 | 9 | 7 | 0 | 2 / 0 |
| 13.610.43 | 0 | 0 | 0 | 0 | 0 | 9 | 7 | 0 | 2 / 0 |
| 13.615.71 | 0 | 0 | 0 | 0 | 0 | 9 | 8 | 0 | 2 / 0 |
| 13.620.70 | 0 | 0 | 0 | 0 | 0 | 9 | 8 | 0 | 2 / 0 |

- no findings

### nvidia-modelopt

[PyPI](https://pypi.org/project/nvidia-modelopt/) · [NVIDIA/Model-Optimizer](https://github.com/NVIDIA/Model-Optimizer)

- pass: 0.40.0, 0.41.0, 0.42.0, 0.43.0, 0.44.0, 0.45.0, 0.46.0, 0.46.1, 0.47.0, 0.47.1, 0.48.0, 0.48.1, 0.49.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.40.0 | 291 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.41.0 | 302 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.42.0 | 312 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.43.0 | 357 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.44.0 | 496 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.45.0 | 649 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.46.0 | 698 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.46.1 | 698 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.47.0 | 716 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.47.1 | 716 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.48.0 | 898 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.48.1 | 898 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.49.0 | 995 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |

- no findings

### nvidia-nvimgcodec-cu12

[PyPI](https://pypi.org/project/nvidia-nvimgcodec-cu12/) · [NVIDIA/nvImageCodec](https://github.com/NVIDIA/nvImageCodec)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.10.0.9 | 18 | 9 | 0 | 6 | 52 | 12 | 0 | 3 | 12 / 0 |
| 0.10.1.12 | 18 | 9 | 0 | 6 | 52 | 12 | 0 | 3 | 12 / 0 |

- with findings: 0.10.0.9, 0.10.1.12

#### 0.10.0.9: fail

> **Fails the run:** not acknowledged.

3 artifact(s) indexed, compared with [v0.10.0](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.0) at [`77a7d15b22`](https://github.com/NVIDIA/nvImageCodec/commit/77a7d15b22c47bf6eb5dde6afff9a26038e48788).

- 3 artifacts (all): 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_cu12-0.10.0.9.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_cu12-0.10.0.9.dist-info/licenses/LICENSE.txt`

#### 0.10.1.12: fail

> **Fails the run:** not acknowledged.

3 artifact(s) indexed, compared with [v0.10.1](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.1) at [`66a43a0f88`](https://github.com/NVIDIA/nvImageCodec/commit/66a43a0f88de8896392e58b2027ea6e8cf4b7a25).

- 3 artifacts (all): 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_cu12-0.10.1.12.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_cu12-0.10.1.12.dist-info/licenses/LICENSE.txt`

### nvidia-nvimgcodec-cu13

[PyPI](https://pypi.org/project/nvidia-nvimgcodec-cu13/) · [NVIDIA/nvImageCodec](https://github.com/NVIDIA/nvImageCodec)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.10.0.9 | 18 | 9 | 0 | 6 | 52 | 12 | 0 | 3 | 12 / 0 |
| 0.10.1.12 | 18 | 9 | 0 | 6 | 52 | 12 | 0 | 3 | 12 / 0 |

- with findings: 0.10.0.9, 0.10.1.12

#### 0.10.0.9: fail

> **Fails the run:** not acknowledged.

3 artifact(s) indexed, compared with [v0.10.0](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.0) at [`77a7d15b22`](https://github.com/NVIDIA/nvImageCodec/commit/77a7d15b22c47bf6eb5dde6afff9a26038e48788).

- 3 artifacts (all): 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_cu13-0.10.0.9.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_cu13-0.10.0.9.dist-info/licenses/LICENSE.txt`

#### 0.10.1.12: fail

> **Fails the run:** not acknowledged.

3 artifact(s) indexed, compared with [v0.10.1](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.1) at [`66a43a0f88`](https://github.com/NVIDIA/nvImageCodec/commit/66a43a0f88de8896392e58b2027ea6e8cf4b7a25).

- 3 artifacts (all): 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_cu13-0.10.1.12.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_cu13-0.10.1.12.dist-info/licenses/LICENSE.txt`

### nvidia-nvimgcodec-tegra-cu12

[PyPI](https://pypi.org/project/nvidia-nvimgcodec-tegra-cu12/) · [NVIDIA/nvImageCodec](https://github.com/NVIDIA/nvImageCodec)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.10.0.9 | 9 | 0 | 0 | 2 | 16 | 4 | 0 | 1 | none |
| 0.10.1.12 | 9 | 0 | 0 | 2 | 16 | 4 | 0 | 1 | none |

- with findings: 0.10.0.9, 0.10.1.12

#### 0.10.0.9: fail

> **Fails the run:** not acknowledged.

1 artifact(s) indexed, compared with [v0.10.0](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.0) at [`77a7d15b22`](https://github.com/NVIDIA/nvImageCodec/commit/77a7d15b22c47bf6eb5dde6afff9a26038e48788).

- `nvidia_nvimgcodec_tegra_cu12-0.10.0.9-py3-none-manylinux_2_28_aarch64.whl`: 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_tegra_cu12-0.10.0.9.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_tegra_cu12-0.10.0.9.dist-info/licenses/LICENSE.txt`

#### 0.10.1.12: fail

> **Fails the run:** not acknowledged.

1 artifact(s) indexed, compared with [v0.10.1](https://github.com/NVIDIA/nvImageCodec/tree/v0.10.1) at [`66a43a0f88`](https://github.com/NVIDIA/nvImageCodec/commit/66a43a0f88de8896392e58b2027ea6e8cf4b7a25).

- `nvidia_nvimgcodec_tegra_cu12-0.10.1.12-py3-none-manylinux_2_28_aarch64.whl`: 9 same, 1 differ
  - differ: `nvidia_nvimgcodec_tegra_cu12-0.10.1.12.dist-info/licenses/LICENSE.txt`
- **License discrepancy** (packaged license not matched to the tag):
  - files: `nvidia_nvimgcodec_tegra_cu12-0.10.1.12.dist-info/licenses/LICENSE.txt`

### nvidia-nvshmem-cu12

[PyPI](https://pypi.org/project/nvidia-nvshmem-cu12/)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.9.1 | 0 | 0 | 0 | 0 | 80 | 6 | 330 | 0 | 165 / 13 |

- with findings: 3.9.1

#### 3.9.1: fail

> Acknowledged: The differing device libraries match NVIDIA’s nvshmem 3.9.1 libnvshmem redistribution for each Linux target (SBSA or x86_64) and CUDA variant: 56/56 entries including libnvshmem_device.bc resolved to libnvshmem_device_sm_90.bc.

2 artifact(s) indexed.

- No source comparison; 165 shared paths, 13 differing.
- artifacts disagree:
  - on: `nvidia/nvshmem/lib/libnvshmem_device.bc: nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device.ltoir.fatbin: nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device_sm_100.bc: nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device_sm_100.ltoir: nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device_sm_120.ltoir: nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu12-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, and 8 more

### nvidia-nvshmem-cu13

[PyPI](https://pypi.org/project/nvidia-nvshmem-cu13/)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.9.1 | 0 | 0 | 0 | 0 | 80 | 6 | 334 | 0 | 167 / 15 |

- with findings: 3.9.1

#### 3.9.1: fail

> Acknowledged: The differing device libraries match NVIDIA’s nvshmem 3.9.1 libnvshmem redistribution for each Linux target (SBSA or x86_64) and CUDA variant: 56/56 entries including libnvshmem_device.bc resolved to libnvshmem_device_sm_90.bc.

2 artifact(s) indexed.

- No source comparison; 167 shared paths, 15 differing.
- artifacts disagree:
  - on: `nvidia/nvshmem/lib/libnvshmem_device.bc: nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device.ltoir.fatbin: nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device.tilelib: nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device_sm_100.bc: nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, `nvidia/nvshmem/lib/libnvshmem_device_sm_100.ltoir: nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_aarch64.whl and nvidia_nvshmem_cu13-3.9.1-py3-none-manylinux_2_27_x86_64.whl differ`, and 10 more

### nvidia-resiliency-ext

[PyPI](https://pypi.org/project/nvidia-resiliency-ext/) · [NVIDIA/nvidia-resiliency-ext](https://github.com/NVIDIA/nvidia-resiliency-ext)

- pass: 0.6.0, 0.7.0, 0.7.1

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 1086 | 0 | 0 | 54 | 6 | 24 | 0 | 36 | 190 / 0 |
| 0.7.0 | 912 | 0 | 0 | 36 | 4 | 16 | 0 | 100 | 237 / 0 |
| 0.7.1 | 916 | 0 | 0 | 36 | 8 | 16 | 0 | 88 | 238 / 0 |

- no findings

### nvmath-python

[PyPI](https://pypi.org/project/nvmath-python/) · [NVIDIA/nvmath-python](https://github.com/NVIDIA/nvmath-python)

- pass: 1.0.0, 1.0.1, 1.1.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.8.0 | 2604 | 0 | 0 | 0 | 624 | 48 | 0 | 828 | 238 / 0 |
| 0.9.0 | 3780 | 0 | 0 | 0 | 795 | 60 | 0 | 1050 | 258 / 0 |
| 1.0.0 | 5022 | 0 | 0 | 0 | 1026 | 72 | 0 | 1404 | 279 / 0 |
| 1.0.1 | 3393 | 1350 | 0 | 0 | 977 | 68 | 0 | 1343 | 279 / 0 |
| 1.1.0 | 4648 | 4424 | 0 | 0 | 1778 | 112 | 0 | 2492 | 324 / 0 |

- with findings: 0.8.0, 0.9.0

#### 0.8.0: fail

> Acknowledged: the Windows wheels hold files no tag has (stale or extra)

12 artifact(s) indexed, compared with [v0.8.0](https://github.com/NVIDIA/nvmath-python/tree/v0.8.0) at [`711b2cdeec`](https://github.com/NVIDIA/nvmath-python/commit/711b2cdeeceaf0acad05742127e8eee1b03b653f).

- 3 artifacts: 217 same, 21 not in tag
  - not in tag: `nvmath/_internal/enum_utils.py`, `nvmath/_internal/formatters.py`, `nvmath/_internal/mem_limit.py`, `nvmath/_internal/package_ifc.py`, `nvmath/_internal/package_ifc_cupy.py`, and 16 more
- `nvmath_python-0.8.0-cp313-cp313-win_amd64.whl`: 217 same, 4 not in tag
  - not in tag: `nvmath/device/caching.py`, `nvmath/device/common_mathdx.py`, `nvmath/device/nvrtc.py`, `nvmath/device/patch.py`

#### 0.9.0: fail

> Acknowledged: the Windows wheels hold files no tag has (stale or extra)

15 artifact(s) indexed, compared with [v0.9.0](https://github.com/NVIDIA/nvmath-python/tree/v0.9.0) at [`48f5b643c8`](https://github.com/NVIDIA/nvmath-python/commit/48f5b643c8b7c04f8be1745b9b700eae17af7319).

- 5 artifacts: 252 same, 6 not in tag
  - not in tag: `nvmath/sparse/ust/semiring_ops.py`, `nvmath/sparse/ust/tensor_drawer.py`, `nvmath/sparse/ust/tensor_emitter.py`, `nvmath/sparse/ust/tensor_jit.py`, `nvmath/sparse/ust/tensor_kernel.py`, and 1 more

### nvshmem4py-cu12

[PyPI](https://pypi.org/project/nvshmem4py-cu12/) · [NVIDIA/nvshmem](https://github.com/NVIDIA/nvshmem)

- pass: 0.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5.0 | 708 | 0 | 0 | 96 | 48 | 48 | 0 | 0 | 60 / 0 |

- no findings

### nvshmem4py-cu13

[PyPI](https://pypi.org/project/nvshmem4py-cu13/) · [NVIDIA/nvshmem](https://github.com/NVIDIA/nvshmem)

- pass: 0.5.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5.0 | 708 | 0 | 0 | 168 | 48 | 48 | 0 | 0 | 66 / 0 |

- no findings

### pylibraft-cu12

[PyPI](https://pypi.org/project/pylibraft-cu12/) · [NVIDIA/raft](https://github.com/NVIDIA/raft)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 84 | 0 | 0 | 4 | 16 | 8 | 0 | 24 | 44 / 0 |

- no findings

### pylibraft-cu13

[PyPI](https://pypi.org/project/pylibraft-cu13/) · [NVIDIA/raft](https://github.com/NVIDIA/raft)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 84 | 0 | 0 | 4 | 16 | 8 | 0 | 24 | 44 / 0 |

- no findings

### rmm-cu12

[PyPI](https://pypi.org/project/rmm-cu12/) · [rapidsai/rmm](https://github.com/rapidsai/rmm)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 112 | 0 | 0 | 4 | 20 | 6 | 0 | 56 | 58 / 0 |

- no findings

### rmm-cu13

[PyPI](https://pypi.org/project/rmm-cu13/) · [rapidsai/rmm](https://github.com/rapidsai/rmm)

- pass: 26.12.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26.12.0 | 112 | 0 | 0 | 4 | 20 | 6 | 0 | 56 | 58 / 0 |

- no findings

### sphinx-llm

[PyPI](https://pypi.org/project/sphinx-llm/) · [NVIDIA/sphinx-llm](https://github.com/NVIDIA/sphinx-llm)

- pass: 0.3.0, 0.4.0, 0.4.1, 1.0.0, 1.1.0, 1.2.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1.4 | 33 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 0.2.0 | 34 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 0.2.1 | 34 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 0.3.0 | 38 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 0.4.0 | 43 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 0.4.1 | 43 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 1.0.0 | 55 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 1.1.0 | 69 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |
| 1.2.0 | 128 | 0 | 0 | 2 | 0 | 4 | 0 | 0 | none |

- with findings: 0.1.4, 0.2.0, 0.2.1

#### 0.1.4: fail

> Acknowledged: the release holds .vscode/settings.json, which no tag has

2 artifact(s) indexed, compared with [0.1.4](https://github.com/NVIDIA/sphinx-llm/tree/0.1.4) at [`f9b695ff20`](https://github.com/NVIDIA/sphinx-llm/commit/f9b695ff200ffa41b57fd3a234d47c4dd8d117d1).

- `sphinx_llm-0.1.4.tar.gz`: 26 same, 1 not in tag
  - not in tag: `sphinx_llm-0.1.4/.vscode/settings.json`

#### 0.2.0: fail

> Acknowledged: the release holds .vscode/settings.json, which no tag has

2 artifact(s) indexed, compared with [0.2.0](https://github.com/NVIDIA/sphinx-llm/tree/0.2.0) at [`2bf8f8e709`](https://github.com/NVIDIA/sphinx-llm/commit/2bf8f8e709f0d019b783199c91e4a2d47f5f1b4d).

- `sphinx_llm-0.2.0.tar.gz`: 27 same, 1 not in tag
  - not in tag: `sphinx_llm-0.2.0/.vscode/settings.json`

#### 0.2.1: fail

> Acknowledged: the release holds .vscode/settings.json, which no tag has

2 artifact(s) indexed, compared with [0.2.1](https://github.com/NVIDIA/sphinx-llm/tree/0.2.1) at [`ee4c9c2118`](https://github.com/NVIDIA/sphinx-llm/commit/ee4c9c2118e7ceb60757282b103ccc62e9029074).

- `sphinx_llm-0.2.1.tar.gz`: 27 same, 1 not in tag
  - not in tag: `sphinx_llm-0.2.1/.vscode/settings.json`

### tensorrt-cu12-bindings

[PyPI](https://pypi.org/project/tensorrt-cu12-bindings/)

- no-repo: 11.5.0.63

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11.5.0.63 | 0 | 0 | 0 | 0 | 14 | 77 | 147 | 0 | 11 / 0 |

- no findings

### tensorrt-cu13-bindings

[PyPI](https://pypi.org/project/tensorrt-cu13-bindings/)

- no-repo: 11.5.0.63

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11.5.0.63 | 0 | 0 | 0 | 0 | 25 | 143 | 257 | 0 | 11 / 0 |

- no findings

### transformer-engine

[PyPI](https://pypi.org/project/transformer-engine/) · [NVIDIA/TransformerEngine](https://github.com/NVIDIA/TransformerEngine)

- pass: 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.14.0, 2.14.1, 2.15.0, 2.16.0, 2.16.1, 2.17.0, 2.17.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0, 2.22.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.10.0 | 163 | 0 | 0 | 0 | 0 | 4 | 0 | 77 | none |
| 2.11.0 | 168 | 0 | 0 | 0 | 0 | 4 | 0 | 79 | none |
| 2.12.0 | 168 | 0 | 0 | 0 | 0 | 4 | 0 | 81 | none |
| 2.13.0 | 177 | 0 | 0 | 0 | 0 | 4 | 0 | 85 | none |
| 2.14.0 | 183 | 0 | 0 | 0 | 0 | 4 | 0 | 87 | none |
| 2.14.1 | 183 | 0 | 0 | 0 | 0 | 4 | 0 | 87 | none |
| 2.15.0 | 189 | 0 | 0 | 0 | 0 | 4 | 0 | 88 | none |
| 2.16.0 | 192 | 0 | 0 | 0 | 0 | 4 | 0 | 88 | none |
| 2.16.1 | 193 | 0 | 0 | 0 | 0 | 4 | 0 | 88 | none |
| 2.17.0 | 198 | 0 | 0 | 0 | 0 | 4 | 0 | 103 | none |
| 2.17.1 | 199 | 0 | 0 | 0 | 0 | 4 | 0 | 103 | none |
| 2.18.0 | 201 | 0 | 0 | 0 | 0 | 4 | 0 | 111 | none |
| 2.19.0 | 211 | 0 | 0 | 0 | 0 | 4 | 0 | 112 | none |
| 2.20.2 | 223 | 0 | 0 | 0 | 0 | 4 | 0 | 126 | none |
| 2.21.0 | 228 | 0 | 0 | 0 | 0 | 4 | 0 | 130 | none |
| 2.22.0 | 252 | 0 | 0 | 0 | 0 | 4 | 0 | 133 | none |

- no findings

### transformer-engine-cu12

[PyPI](https://pypi.org/project/transformer-engine-cu12/) · [NVIDIA/TransformerEngine](https://github.com/NVIDIA/TransformerEngine)

- pass: 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.14.0, 2.14.1, 2.15.0, 2.16.0, 2.16.1, 2.17.0, 2.17.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0, 2.22.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.10.0 | 370 | 0 | 0 | 0 | 2 | 8 | 0 | 154 | 185 / 0 |
| 2.11.0 | 380 | 0 | 0 | 0 | 2 | 8 | 0 | 158 | 190 / 0 |
| 2.12.0 | 380 | 0 | 0 | 0 | 2 | 8 | 0 | 162 | 190 / 0 |
| 2.13.0 | 398 | 0 | 0 | 0 | 2 | 8 | 0 | 170 | 199 / 0 |
| 2.14.0 | 412 | 0 | 0 | 0 | 2 | 8 | 0 | 174 | 206 / 0 |
| 2.14.1 | 412 | 0 | 0 | 0 | 2 | 8 | 0 | 174 | 206 / 0 |
| 2.15.0 | 426 | 0 | 0 | 0 | 2 | 8 | 0 | 176 | 213 / 0 |
| 2.16.0 | 434 | 0 | 0 | 0 | 2 | 8 | 0 | 176 | 217 / 0 |
| 2.16.1 | 218 | 0 | 0 | 0 | 1 | 4 | 0 | 88 | none |
| 2.17.0 | 225 | 0 | 0 | 0 | 1 | 4 | 0 | 103 | none |
| 2.17.1 | 452 | 0 | 0 | 0 | 2 | 8 | 0 | 206 | 226 / 0 |
| 2.18.0 | 458 | 0 | 0 | 0 | 2 | 8 | 0 | 222 | 229 / 0 |
| 2.19.0 | 500 | 0 | 0 | 2 | 4 | 8 | 0 | 260 | 251 / 0 |
| 2.20.2 | 548 | 0 | 0 | 2 | 4 | 8 | 0 | 292 | 275 / 0 |
| 2.21.0 | 566 | 0 | 0 | 2 | 4 | 8 | 0 | 300 | 284 / 0 |
| 2.22.0 | 616 | 0 | 0 | 2 | 4 | 8 | 0 | 306 | 309 / 0 |

- no findings

### transformer-engine-torch

[PyPI](https://pypi.org/project/transformer-engine-torch/) · [NVIDIA/TransformerEngine](https://github.com/NVIDIA/TransformerEngine)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.10.0 | 121 | 0 | 0 | 1 | 0 | 6 | 0 | 77 | none |
| 2.11.0 | 125 | 0 | 0 | 1 | 0 | 6 | 0 | 79 | none |
| 2.12.0 | 130 | 0 | 0 | 1 | 0 | 6 | 0 | 81 | none |
| 2.13.0 | 131 | 0 | 0 | 1 | 0 | 6 | 0 | 85 | none |
| 2.14.0 | 131 | 0 | 0 | 1 | 0 | 6 | 0 | 87 | none |
| 2.14.1 | 131 | 0 | 0 | 1 | 0 | 6 | 0 | 87 | none |
| 2.15.0 | 136 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.16.0 | 138 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.16.1 | 139 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.17.0 | 145 | 0 | 0 | 1 | 0 | 6 | 0 | 103 | none |
| 2.17.1 | 145 | 0 | 0 | 1 | 0 | 6 | 0 | 103 | none |
| 2.18.0 | 156 | 0 | 0 | 1 | 0 | 6 | 0 | 111 | none |
| 2.19.0 | 157 | 0 | 0 | 1 | 0 | 6 | 0 | 112 | none |
| 2.20.2 | 168 | 0 | 0 | 1 | 0 | 6 | 0 | 126 | none |
| 2.21.0 | 173 | 0 | 0 | 1 | 0 | 6 | 0 | 130 | none |
| 2.22.0 | 176 | 0 | 0 | 1 | 0 | 6 | 0 | 133 | none |

- with findings: 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.14.0, 2.14.1, 2.15.0, 2.16.0, 2.16.1, 2.17.0, 2.17.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0, 2.22.0

#### 2.10.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.10](https://github.com/NVIDIA/TransformerEngine/tree/v2.10) at [`769ed77834`](https://github.com/NVIDIA/TransformerEngine/commit/769ed778341a32c8c593fda391700c0a80f65f1f).

- `transformer_engine_torch-2.10.0.tar.gz`: 121 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.10.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.10.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.10.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.10.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.10.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.11.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.11](https://github.com/NVIDIA/TransformerEngine/tree/v2.11) at [`c188b533cc`](https://github.com/NVIDIA/TransformerEngine/commit/c188b533cc3721ca9c6bbfd26148f5cf60108c25).

- `transformer_engine_torch-2.11.0.tar.gz`: 125 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.11.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.11.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.11.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.11.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.11.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.12.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.12](https://github.com/NVIDIA/TransformerEngine/tree/v2.12) at [`5671fd3675`](https://github.com/NVIDIA/TransformerEngine/commit/5671fd3675906cda1ade26c24a65d3dedd88eb89).

- `transformer_engine_torch-2.12.0.tar.gz`: 130 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.12.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.12.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.12.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.12.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.12.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.13.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.13](https://github.com/NVIDIA/TransformerEngine/tree/v2.13) at [`287770466f`](https://github.com/NVIDIA/TransformerEngine/commit/287770466f0f4433052260a765db5ff7b8be1320).

- `transformer_engine_torch-2.13.0.tar.gz`: 131 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.13.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.13.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.13.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.13.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.13.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.14.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.aarch and Dockerfile.x86, and launch_x86.sh's Docker images renamed x86_wheel1 and x86_wheel2; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.14](https://github.com/NVIDIA/TransformerEngine/tree/v2.14) at [`f031cf87bd`](https://github.com/NVIDIA/TransformerEngine/commit/f031cf87bd054c7558b887df7bed93975456667f).

- `transformer_engine_torch-2.14.0.tar.gz`: 131 same, 3 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.14.0/build_tools/wheel_utils/Dockerfile.aarch`, `transformer_engine_torch-2.14.0/build_tools/wheel_utils/Dockerfile.x86`, `transformer_engine_torch-2.14.0/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_torch-2.14.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.14.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.14.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.14.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.14.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.14.1: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from both Dockerfiles, Dockerfile.aarch's CMD commented out, and launch_aarch.sh cut down to the CUDA 13 build with its image renamed aarch_wheel3; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.14.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.14.1) at [`366798ef8a`](https://github.com/NVIDIA/TransformerEngine/commit/366798ef8a0a00d8f2c1650d11e7e623d7c33e26).

- `transformer_engine_torch-2.14.1.tar.gz`: 131 same, 3 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.14.1/build_tools/wheel_utils/Dockerfile.aarch`, `transformer_engine_torch-2.14.1/build_tools/wheel_utils/Dockerfile.x86`, `transformer_engine_torch-2.14.1/build_tools/wheel_utils/launch_aarch.sh`
  - not in tag: `transformer_engine_torch-2.14.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.14.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.14.1/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.14.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.14.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.15.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.x86; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.15](https://github.com/NVIDIA/TransformerEngine/tree/v2.15) at [`42b8400516`](https://github.com/NVIDIA/TransformerEngine/commit/42b840051647eef89761a16dfdff87e82bb253ab).

- `transformer_engine_torch-2.15.0.tar.gz`: 136 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.15.0/build_tools/wheel_utils/Dockerfile.x86`
  - not in tag: `transformer_engine_torch-2.15.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.15.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.15.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.15.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.15.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.16.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: build_wheels.sh gained a sed rewriting the CUDA wheels' WHEEL tag from cp310-cp310 to py3-none; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.16](https://github.com/NVIDIA/TransformerEngine/tree/v2.16) at [`4220403e83`](https://github.com/NVIDIA/TransformerEngine/commit/4220403e831d29e93868f7793693ea83f6b8b05b).

- `transformer_engine_torch-2.16.0.tar.gz`: 138 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.16.0/build_tools/wheel_utils/build_wheels.sh`
  - not in tag: `transformer_engine_torch-2.16.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.16.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.16.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.16.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.16.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.16.1: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.16.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.16.1) at [`c9877beb87`](https://github.com/NVIDIA/TransformerEngine/commit/c9877beb87ad7e711e1869dd0b5062167ede447a).

- `transformer_engine_torch-2.16.1.tar.gz`: 139 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.16.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.16.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.16.1/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.16.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.16.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.17.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh's CUDA 13 build removed; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.17](https://github.com/NVIDIA/TransformerEngine/tree/v2.17) at [`2e559f0624`](https://github.com/NVIDIA/TransformerEngine/commit/2e559f062497bef768dfbe9d7e45548fadeca80a).

- `transformer_engine_torch-2.17.0.tar.gz`: 145 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.17.0/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_torch-2.17.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.17.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.17.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.17.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.17.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.17.1: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh gained a CUDA 13 build; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.17.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.17.1) at [`4329ff84bf`](https://github.com/NVIDIA/TransformerEngine/commit/4329ff84bfbdaa778a33cba02a15fb0807c64689).

- `transformer_engine_torch-2.17.1.tar.gz`: 145 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_torch-2.17.1/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_torch-2.17.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.17.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.17.1/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.17.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.17.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.18.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.18](https://github.com/NVIDIA/TransformerEngine/tree/v2.18) at [`27486e03cf`](https://github.com/NVIDIA/TransformerEngine/commit/27486e03cfc1fa41f6932dcecdc47c71c47eac3e).

- `transformer_engine_torch-2.18.0.tar.gz`: 156 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.18.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.18.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.18.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.18.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.18.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.19.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.19.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.19.0) at [`5e52befd52`](https://github.com/NVIDIA/TransformerEngine/commit/5e52befd5262c06289106338c308079d6adb391f).

- `transformer_engine_torch-2.19.0.tar.gz`: 157 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.19.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.19.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.19.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.19.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.19.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.20.2: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.20.2](https://github.com/NVIDIA/TransformerEngine/tree/v2.20.2) at [`6ea2a74a9e`](https://github.com/NVIDIA/TransformerEngine/commit/6ea2a74a9e98c99e6d7b164a33775cc457520027).

- `transformer_engine_torch-2.20.2.tar.gz`: 168 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.20.2/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.20.2/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.20.2/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.20.2/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.20.2/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.21.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.21.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.21.0) at [`7457e47d26`](https://github.com/NVIDIA/TransformerEngine/commit/7457e47d26d9d02dfb783007335dfbe75e1b90a8).

- `transformer_engine_torch-2.21.0.tar.gz`: 173 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.21.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.21.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.21.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.21.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.21.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.22.0: fail

> Acknowledged: Each 2.22.0 sdist contains five unexpected CPython 3.10 cache files under build_tools/__pycache__. All ten matched recompilation of tag-verified source after accounting for the build paths, timestamps and CPython string references. See RELEASE-REVIEW.md.

1 artifact(s) indexed, compared with [v2.22.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.22.0) at [`25c4235227`](https://github.com/NVIDIA/TransformerEngine/commit/25c42352271bbd5e5d9751ff0b7ff4a14cd109cc).

- `transformer_engine_torch-2.22.0.tar.gz`: 176 same, 5 not in tag
  - not in tag: `transformer_engine_torch-2.22.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_torch-2.22.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_torch-2.22.0/build_tools/__pycache__/pytorch.cpython-310.pyc`, `transformer_engine_torch-2.22.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_torch-2.22.0/build_tools/__pycache__/utils.cpython-310.pyc`

### transformer-engine-cu13

[PyPI](https://pypi.org/project/transformer-engine-cu13/) · [NVIDIA/TransformerEngine](https://github.com/NVIDIA/TransformerEngine)

- pass: 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.14.0, 2.14.1, 2.15.0, 2.16.0, 2.16.1, 2.17.0, 2.17.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0, 2.22.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.10.0 | 370 | 0 | 0 | 0 | 2 | 8 | 0 | 154 | 185 / 0 |
| 2.11.0 | 380 | 0 | 0 | 0 | 2 | 8 | 0 | 158 | 190 / 0 |
| 2.12.0 | 380 | 0 | 0 | 0 | 2 | 8 | 0 | 162 | 190 / 0 |
| 2.13.0 | 398 | 0 | 0 | 0 | 2 | 8 | 0 | 170 | 199 / 0 |
| 2.14.0 | 412 | 0 | 0 | 0 | 2 | 8 | 0 | 174 | 206 / 0 |
| 2.14.1 | 412 | 0 | 0 | 0 | 2 | 8 | 0 | 174 | 206 / 0 |
| 2.15.0 | 426 | 0 | 0 | 0 | 2 | 8 | 0 | 176 | 213 / 0 |
| 2.16.0 | 434 | 0 | 0 | 0 | 2 | 8 | 0 | 176 | 217 / 0 |
| 2.16.1 | 218 | 0 | 0 | 0 | 1 | 4 | 0 | 88 | none |
| 2.17.0 | 225 | 0 | 0 | 0 | 1 | 4 | 0 | 103 | none |
| 2.17.1 | 452 | 0 | 0 | 0 | 2 | 8 | 0 | 206 | 226 / 0 |
| 2.18.0 | 458 | 0 | 0 | 0 | 2 | 8 | 0 | 222 | 229 / 0 |
| 2.19.0 | 500 | 0 | 0 | 2 | 4 | 8 | 0 | 260 | 251 / 0 |
| 2.20.2 | 548 | 0 | 0 | 2 | 4 | 8 | 0 | 292 | 275 / 0 |
| 2.21.0 | 566 | 0 | 0 | 2 | 4 | 8 | 0 | 300 | 284 / 0 |
| 2.22.0 | 616 | 0 | 0 | 2 | 4 | 8 | 0 | 306 | 309 / 0 |

- no findings

### transformer-engine-jax

[PyPI](https://pypi.org/project/transformer-engine-jax/) · [NVIDIA/TransformerEngine](https://github.com/NVIDIA/TransformerEngine)


| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.10.0 | 108 | 0 | 0 | 1 | 0 | 6 | 0 | 77 | none |
| 2.11.0 | 112 | 0 | 0 | 1 | 0 | 6 | 0 | 79 | none |
| 2.12.0 | 117 | 0 | 0 | 1 | 0 | 6 | 0 | 81 | none |
| 2.13.0 | 119 | 0 | 0 | 1 | 0 | 6 | 0 | 85 | none |
| 2.14.0 | 118 | 0 | 0 | 1 | 0 | 6 | 0 | 87 | none |
| 2.14.1 | 118 | 0 | 0 | 1 | 0 | 6 | 0 | 87 | none |
| 2.15.0 | 122 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.16.0 | 124 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.16.1 | 125 | 0 | 0 | 1 | 0 | 6 | 0 | 88 | none |
| 2.17.0 | 130 | 0 | 0 | 1 | 0 | 6 | 0 | 103 | none |
| 2.17.1 | 130 | 0 | 0 | 1 | 0 | 6 | 0 | 103 | none |
| 2.18.0 | 141 | 0 | 0 | 1 | 0 | 6 | 0 | 111 | none |
| 2.19.0 | 142 | 0 | 0 | 1 | 0 | 6 | 0 | 112 | none |
| 2.20.2 | 155 | 0 | 0 | 1 | 0 | 6 | 0 | 126 | none |
| 2.21.0 | 159 | 0 | 0 | 1 | 0 | 6 | 0 | 130 | none |
| 2.22.0 | 162 | 0 | 0 | 1 | 0 | 6 | 0 | 132 | none |

- with findings: 2.10.0, 2.11.0, 2.12.0, 2.13.0, 2.14.0, 2.14.1, 2.15.0, 2.16.0, 2.16.1, 2.17.0, 2.17.1, 2.18.0, 2.19.0, 2.20.2, 2.21.0, 2.22.0

#### 2.10.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.10](https://github.com/NVIDIA/TransformerEngine/tree/v2.10) at [`769ed77834`](https://github.com/NVIDIA/TransformerEngine/commit/769ed778341a32c8c593fda391700c0a80f65f1f).

- `transformer_engine_jax-2.10.0.tar.gz`: 108 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.10.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.10.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.10.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.10.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.10.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.11.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.11](https://github.com/NVIDIA/TransformerEngine/tree/v2.11) at [`c188b533cc`](https://github.com/NVIDIA/TransformerEngine/commit/c188b533cc3721ca9c6bbfd26148f5cf60108c25).

- `transformer_engine_jax-2.11.0.tar.gz`: 112 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.11.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.11.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.11.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.11.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.11.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.12.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.12](https://github.com/NVIDIA/TransformerEngine/tree/v2.12) at [`5671fd3675`](https://github.com/NVIDIA/TransformerEngine/commit/5671fd3675906cda1ade26c24a65d3dedd88eb89).

- `transformer_engine_jax-2.12.0.tar.gz`: 117 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.12.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.12.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.12.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.12.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.12.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.13.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.13](https://github.com/NVIDIA/TransformerEngine/tree/v2.13) at [`287770466f`](https://github.com/NVIDIA/TransformerEngine/commit/287770466f0f4433052260a765db5ff7b8be1320).

- `transformer_engine_jax-2.13.0.tar.gz`: 119 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.13.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.13.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.13.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.13.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.13.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.14.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.aarch and Dockerfile.x86, and launch_x86.sh's Docker images renamed x86_wheel1 and x86_wheel2; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.14](https://github.com/NVIDIA/TransformerEngine/tree/v2.14) at [`f031cf87bd`](https://github.com/NVIDIA/TransformerEngine/commit/f031cf87bd054c7558b887df7bed93975456667f).

- `transformer_engine_jax-2.14.0.tar.gz`: 118 same, 3 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.14.0/build_tools/wheel_utils/Dockerfile.aarch`, `transformer_engine_jax-2.14.0/build_tools/wheel_utils/Dockerfile.x86`, `transformer_engine_jax-2.14.0/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_jax-2.14.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.14.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.14.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.14.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.14.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.14.1: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from both Dockerfiles, Dockerfile.aarch's CMD commented out, and launch_aarch.sh cut down to the CUDA 13 build with its image renamed aarch_wheel3; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.14.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.14.1) at [`366798ef8a`](https://github.com/NVIDIA/TransformerEngine/commit/366798ef8a0a00d8f2c1650d11e7e623d7c33e26).

- `transformer_engine_jax-2.14.1.tar.gz`: 118 same, 3 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.14.1/build_tools/wheel_utils/Dockerfile.aarch`, `transformer_engine_jax-2.14.1/build_tools/wheel_utils/Dockerfile.x86`, `transformer_engine_jax-2.14.1/build_tools/wheel_utils/launch_aarch.sh`
  - not in tag: `transformer_engine_jax-2.14.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.14.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.14.1/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.14.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.14.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.15.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: `dnf -y install epel-release` removed from Dockerfile.x86; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.15](https://github.com/NVIDIA/TransformerEngine/tree/v2.15) at [`42b8400516`](https://github.com/NVIDIA/TransformerEngine/commit/42b840051647eef89761a16dfdff87e82bb253ab).

- `transformer_engine_jax-2.15.0.tar.gz`: 122 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.15.0/build_tools/wheel_utils/Dockerfile.x86`
  - not in tag: `transformer_engine_jax-2.15.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.15.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.15.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.15.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.15.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.16.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: build_wheels.sh gained a sed rewriting the CUDA wheels' WHEEL tag from cp310-cp310 to py3-none; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.16](https://github.com/NVIDIA/TransformerEngine/tree/v2.16) at [`4220403e83`](https://github.com/NVIDIA/TransformerEngine/commit/4220403e831d29e93868f7793693ea83f6b8b05b).

- `transformer_engine_jax-2.16.0.tar.gz`: 124 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.16.0/build_tools/wheel_utils/build_wheels.sh`
  - not in tag: `transformer_engine_jax-2.16.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.16.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.16.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.16.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.16.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.16.1: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.16.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.16.1) at [`c9877beb87`](https://github.com/NVIDIA/TransformerEngine/commit/c9877beb87ad7e711e1869dd0b5062167ede447a).

- `transformer_engine_jax-2.16.1.tar.gz`: 125 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.16.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.16.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.16.1/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.16.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.16.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.17.0: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh's CUDA 13 build removed; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.17](https://github.com/NVIDIA/TransformerEngine/tree/v2.17) at [`2e559f0624`](https://github.com/NVIDIA/TransformerEngine/commit/2e559f062497bef768dfbe9d7e45548fadeca80a).

- `transformer_engine_jax-2.17.0.tar.gz`: 130 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.17.0/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_jax-2.17.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.17.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.17.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.17.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.17.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.17.1: fail

> Acknowledged: released from a modified checkout: the sdist's build_tools/wheel_utils differs from the tag's: launch_x86.sh gained a CUDA 13 build; and it holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.17.1](https://github.com/NVIDIA/TransformerEngine/tree/v2.17.1) at [`4329ff84bf`](https://github.com/NVIDIA/TransformerEngine/commit/4329ff84bfbdaa778a33cba02a15fb0807c64689).

- `transformer_engine_jax-2.17.1.tar.gz`: 130 same, 1 differ, 5 not in tag
  - differ: `transformer_engine_jax-2.17.1/build_tools/wheel_utils/launch_x86.sh`
  - not in tag: `transformer_engine_jax-2.17.1/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.17.1/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.17.1/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.17.1/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.17.1/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.18.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.18](https://github.com/NVIDIA/TransformerEngine/tree/v2.18) at [`27486e03cf`](https://github.com/NVIDIA/TransformerEngine/commit/27486e03cfc1fa41f6932dcecdc47c71c47eac3e).

- `transformer_engine_jax-2.18.0.tar.gz`: 141 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.18.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.18.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.18.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.18.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.18.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.19.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.19.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.19.0) at [`5e52befd52`](https://github.com/NVIDIA/TransformerEngine/commit/5e52befd5262c06289106338c308079d6adb391f).

- `transformer_engine_jax-2.19.0.tar.gz`: 142 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.19.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.19.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.19.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.19.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.19.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.20.2: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.20.2](https://github.com/NVIDIA/TransformerEngine/tree/v2.20.2) at [`6ea2a74a9e`](https://github.com/NVIDIA/TransformerEngine/commit/6ea2a74a9e98c99e6d7b164a33775cc457520027).

- `transformer_engine_jax-2.20.2.tar.gz`: 155 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.20.2/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.20.2/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.20.2/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.20.2/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.20.2/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.21.0: fail

> Acknowledged: the sdist holds build_tools/__pycache__/*.cpython-310.pyc: bytecode an earlier build left in the checkout it was packed from

1 artifact(s) indexed, compared with [v2.21.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.21.0) at [`7457e47d26`](https://github.com/NVIDIA/TransformerEngine/commit/7457e47d26d9d02dfb783007335dfbe75e1b90a8).

- `transformer_engine_jax-2.21.0.tar.gz`: 159 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.21.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.21.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.21.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.21.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.21.0/build_tools/__pycache__/utils.cpython-310.pyc`

#### 2.22.0: fail

> Acknowledged: Each 2.22.0 sdist contains five unexpected CPython 3.10 cache files under build_tools/__pycache__. All ten matched recompilation of tag-verified source after accounting for the build paths, timestamps and CPython string references. See RELEASE-REVIEW.md.

1 artifact(s) indexed, compared with [v2.22.0](https://github.com/NVIDIA/TransformerEngine/tree/v2.22.0) at [`25c4235227`](https://github.com/NVIDIA/TransformerEngine/commit/25c42352271bbd5e5d9751ff0b7ff4a14cd109cc).

- `transformer_engine_jax-2.22.0.tar.gz`: 162 same, 5 not in tag
  - not in tag: `transformer_engine_jax-2.22.0/build_tools/__pycache__/__init__.cpython-310.pyc`, `transformer_engine_jax-2.22.0/build_tools/__pycache__/build_ext.cpython-310.pyc`, `transformer_engine_jax-2.22.0/build_tools/__pycache__/jax.cpython-310.pyc`, `transformer_engine_jax-2.22.0/build_tools/__pycache__/te_version.cpython-310.pyc`, `transformer_engine_jax-2.22.0/build_tools/__pycache__/utils.cpython-310.pyc`

### warp-lang

[PyPI](https://pypi.org/project/warp-lang/) · [NVIDIA/warp](https://github.com/NVIDIA/warp)

- pass: 1.13.0, 1.14.0, 1.15.0, 1.16.0, 1.17.0, 1.18.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.10.1 | 1868 | 12 | 0 | 0 | 8 | 16 | 0 | 80 | 470 / 0 |
| 1.11.0 | 1932 | 12 | 0 | 0 | 8 | 16 | 0 | 148 | 486 / 0 |
| 1.11.1 | 1936 | 12 | 0 | 0 | 8 | 16 | 0 | 148 | 487 / 0 |
| 1.12.0 | 1984 | 12 | 0 | 0 | 8 | 16 | 0 | 152 | 499 / 0 |
| 1.12.1 | 2016 | 12 | 0 | 0 | 8 | 16 | 0 | 152 | 507 / 0 |
| 1.13.0 | 2072 | 0 | 0 | 0 | 8 | 16 | 0 | 412 | 518 / 0 |
| 1.14.0 | 2148 | 12 | 0 | 0 | 8 | 16 | 0 | 412 | 540 / 0 |
| 1.15.0 | 2252 | 0 | 0 | 0 | 8 | 16 | 0 | 412 | 563 / 0 |
| 1.16.0 | 2292 | 0 | 0 | 0 | 8 | 16 | 0 | 364 | 573 / 0 |
| 1.17.0 | 2336 | 12 | 0 | 0 | 8 | 16 | 0 | 368 | 587 / 0 |
| 1.18.0 | 2448 | 12 | 0 | 0 | 10 | 16 | 0 | 368 | 615 / 0 |
| 1.19.0 | 2544 | 605 | 1 | 0 | 14 | 20 | 0 | 460 | 630 / 1 |
| 1.20.0 | 2739 | 635 | 1 | 0 | 14 | 20 | 0 | 460 | 675 / 1 |
| 1.20.1 | 2743 | 636 | 1 | 0 | 14 | 20 | 0 | 460 | 676 / 1 |

- with findings: 1.10.1, 1.11.0, 1.11.1, 1.12.0, 1.12.1, 1.19.0, 1.20.0, 1.20.1

#### 1.10.1: fail

> Acknowledged: left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc

4 artifact(s) indexed, compared with [v1.10.1](https://github.com/NVIDIA/warp/tree/v1.10.1) at [`7e719ed52a`](https://github.com/NVIDIA/warp/commit/7e719ed52aaf813922af91b3a0092704f3ae5f9d).

- 4 artifacts (all): 470 same, 1 missing
  - missing: `warp/native/libdevice/libdevice.10.bc`

#### 1.11.0: fail

> Acknowledged: left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc

4 artifact(s) indexed, compared with [v1.11.0](https://github.com/NVIDIA/warp/tree/v1.11.0) at [`8a3c350896`](https://github.com/NVIDIA/warp/commit/8a3c3508961bcb62049c703e8ad87e8788b5676b).

- 4 artifacts (all): 486 same, 1 missing
  - missing: `warp/native/libdevice/libdevice.10.bc`

#### 1.11.1: fail

> Acknowledged: left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc

4 artifact(s) indexed, compared with [v1.11.1](https://github.com/NVIDIA/warp/tree/v1.11.1) at [`173e17943c`](https://github.com/NVIDIA/warp/commit/173e17943c00de8d47fb19ccd4692fa0e006e175).

- 4 artifacts (all): 487 same, 1 missing
  - missing: `warp/native/libdevice/libdevice.10.bc`

#### 1.12.0: fail

> Acknowledged: left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc

4 artifact(s) indexed, compared with [v1.12.0](https://github.com/NVIDIA/warp/tree/v1.12.0) at [`e6c3ba2d54`](https://github.com/NVIDIA/warp/commit/e6c3ba2d54bb048115760b5cd7a4bb2573329ae7).

- 4 artifacts (all): 499 same, 1 missing
  - missing: `warp/native/libdevice/libdevice.10.bc`

#### 1.12.1: fail

> Acknowledged: left out, and loaded at run time: warp/native/libdevice/libdevice.10.bc

4 artifact(s) indexed, compared with [v1.12.1](https://github.com/NVIDIA/warp/tree/v1.12.1) at [`fbceb2aab6`](https://github.com/NVIDIA/warp/commit/fbceb2aab6824c0517dd4434d58275e8ae98556b).

- 4 artifacts (all): 507 same, 1 missing
  - missing: `warp/native/libdevice/libdevice.10.bc`

#### 1.19.0: fail

> Known behavior: The Windows ARM64 wheel's warp/config.py differs only by the build stamping the tagged commit.

5 artifact(s) indexed, compared with [v1.19.0](https://github.com/NVIDIA/warp/tree/v1.19.0) at [`dca5011a3f`](https://github.com/NVIDIA/warp/commit/dca5011a3fd9857756ccd9824c637ca6f8b436d6).

- `warp_lang-1.19.0-py3-none-win_arm64.whl`: 629 same, 1 differ
  - differ: `warp/config.py`
- artifacts disagree:
  - on: `warp/config.py: warp_lang-1.19.0-py3-none-macosx_11_0_arm64.whl and warp_lang-1.19.0-py3-none-win_arm64.whl differ`

#### 1.20.0: fail

> Known behavior: The Windows ARM64 wheel's warp/config.py differs only by the build stamping the tagged commit.

5 artifact(s) indexed, compared with [v1.20.0](https://github.com/NVIDIA/warp/tree/v1.20.0) at [`40c0224dcf`](https://github.com/NVIDIA/warp/commit/40c0224dcff24eddfdccfc0dd74eaa04ef69c8e9).

- `warp_lang-1.20.0-py3-none-win_arm64.whl`: 674 same, 1 differ
  - differ: `warp/config.py`
- artifacts disagree:
  - on: `warp/config.py: warp_lang-1.20.0-py3-none-macosx_11_0_arm64.whl and warp_lang-1.20.0-py3-none-win_arm64.whl differ`

#### 1.20.1: fail

> Known behavior: The Windows ARM64 wheel's warp/config.py differs only by the build stamping the tagged commit.

5 artifact(s) indexed, compared with [v1.20.1](https://github.com/NVIDIA/warp/tree/v1.20.1) at [`74026ae841`](https://github.com/NVIDIA/warp/commit/74026ae841bef9dd2d33328078cd34da60c8ec2a).

- `warp_lang-1.20.1-py3-none-win_arm64.whl`: 675 same, 1 differ
  - differ: `warp/config.py`
- artifacts disagree:
  - on: `warp/config.py: warp_lang-1.20.1-py3-none-macosx_11_0_arm64.whl and warp_lang-1.20.1-py3-none-win_arm64.whl differ`

### warp-nn

[PyPI](https://pypi.org/project/warp-nn/) · [NVIDIA/warp-nn](https://github.com/NVIDIA/warp-nn)

- pass: 0.1.0, 0.2.0, 0.3.0, 0.3.1, 0.4.0, 0.4.1, 0.5.0, 0.6.0

| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1.0 | 42 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.2.0 | 43 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.3.0 | 45 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.3.1 | 45 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.4.0 | 110 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.4.1 | 110 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.5.0 | 114 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |
| 0.6.0 | 139 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | none |

- no findings

<!-- released-bot:blockers-v1 {"pypi/nvidia-cutlass-dsl 4.9.1":"b9759742db53adcfabea9329f988ca220694689009933cd9d7fbfb66d5e71e74","pypi/nvidia-cutlass-dsl-libs-base 4.9.1":"11a684aa3b4dea3218f80836c77c607f43c3a0bd742d1c690062d119aa309acb","pypi/nvidia-nvimgcodec-cu12 0.10.0.9":"cc67c5e476ae332bdc6964c78a796aed652c6fcd5af6936247168c9ff7731e71","pypi/nvidia-nvimgcodec-cu12 0.10.1.12":"424904760893d0b768fbcfa7c978ee8a142495b297bde8c7dbb824dd8f02bfda","pypi/nvidia-nvimgcodec-cu13 0.10.0.9":"b7185f919f84b689c3a5c1fe162406c951e9908450005467a3aa5cd35b047a5a","pypi/nvidia-nvimgcodec-cu13 0.10.1.12":"f75846f34b856e72ba8e638928da78d16db2ec6638845cf74960655420407be3","pypi/nvidia-nvimgcodec-tegra-cu12 0.10.0.9":"44d7829dff8a8e89738409f8aa2f2a561e35a1954199020e7cbe9a54279d3297","pypi/nvidia-nvimgcodec-tegra-cu12 0.10.1.12":"61e6183a1b4d72d8cfec08885cc747e8496992bb763c10eeb64da9cff892001b"} -->
