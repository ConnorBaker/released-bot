# PyPI wheels declare Apache 2.0 but include the NVIDIA Software License Agreement

Could you clarify the intended licensing of the nvImageCodec Python distributions, and align the packaged
license text and metadata or document the distinction between components?

For versions **0.10.0.9** and **0.10.1.12** of `nvidia-nvimgcodec-cu12`, `nvidia-nvimgcodec-cu13` and
`nvidia-nvimgcodec-tegra-cu12`, the wheels' `METADATA` contains `License: Apache License 2.0` and
`License-File: LICENSE.txt`. But the referenced `.dist-info/licenses/LICENSE.txt` begins with
`NVIDIA Software License Agreement`. All 14 wheels have the same license content after newline normalization.

The tagged [0.10.0](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.0/LICENSE.txt) and
[0.10.1](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/LICENSE.txt) source licenses are Apache 2.0.
The [Python package definition](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/python/setup.py.in#L45)
declares Apache 2.0 and [CMake](https://github.com/NVIDIA/nvImageCodec/blob/v0.10.1/python/CMakeLists.txt#L144)
copies the repository license. NVIDIA's [binary downloads](https://developer.nvidia.com/nvimgcodec-0-10-0-download-archive)
refer to the [SLA](https://docs.nvidia.com/cuda/nvimagecodec/license.html).

## Example, without installing the wheel

Download `nvidia_nvimgcodec_cu12-0.10.1.12-py3-none-win_amd64.whl` from
[the PyPI release](https://pypi.org/project/nvidia-nvimgcodec-cu12/0.10.1.12/#files). Run in its directory:

```python
import hashlib
import zipfile
from pathlib import Path

wheel = Path('nvidia_nvimgcodec_cu12-0.10.1.12-py3-none-win_amd64.whl')
assert hashlib.sha256(wheel.read_bytes()).hexdigest() == '9308e049456a4eb53e03f89745d81bf9a7693fe929b77b49af64d8b3bdb0b8f3'
with zipfile.ZipFile(wheel) as z:
    meta, = [n for n in z.namelist() if n.endswith('.dist-info/METADATA')]
    print([s for s in z.read(meta).decode().splitlines() if s.startswith('License')])
    text = z.read(meta.removesuffix('METADATA') + 'licenses/LICENSE.txt')
    print(text.splitlines()[0])
    print(hashlib.sha256(text.replace(b'\r\n', b'\n')).hexdigest())
```

The last two outputs are the NVIDIA SLA title and
`42b961e834f88265f4a4c21592bbf12f9636be4d87c842be9e542821ea79dfbb`. The source license has SHA-256
`e3f468f4c7b063d69855d324ddc363a68c4b48e83f3b1c0c62f85c749df46a6d`.

Are the Python code and bundled native libraries intentionally under different terms? If so, could the
wheels include the corresponding notices and specify which files they cover? This would help downstream
packagers accurately describe the distributions.
