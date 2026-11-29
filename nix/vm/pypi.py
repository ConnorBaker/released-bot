"""The VM tests' PyPI, run on the forge: wheels made from the forge repository's tags, and the simple index listing them.

pypi-publish wheel <tag> <version> [<member>]   the wheel of python/tool at the tag; <member> gets a line the tag
                                                does not have
pypi-publish index                              /srv/pypi/simple/tool/index.json (PEP 691, with PEP 700's fields)
"""

import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = "https://forge/alice/tool"
ROOT = Path("/srv/pypi")


def wheel(tag: str, version: str, changed: str | None) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        subprocess.run(["git", "clone", "--quiet", "--depth=1", "--branch", tag, REPO, str(src)], check=True)
        package = src / "python"
        members = {p.relative_to(package).as_posix(): p.read_bytes() for p in sorted((package / "tool").rglob("*.py"))}
    if changed is not None:
        members[changed] += b"# not in the tag\n"
    dist = f"tool-{version}.dist-info"
    members[f"{dist}/METADATA"] = f"Metadata-Version: 2.1\nName: tool\nVersion: {version}\n".encode()
    members[f"{dist}/WHEEL"] = b"Wheel-Version: 1.0\nGenerator: vm-test\nRoot-Is-Purelib: true\nTag: py3-none-any\n"

    def digest(data: bytes) -> str:
        return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()

    record = "".join(f"{name},sha256={digest(data)},{len(data)}\n" for name, data in members.items())
    members[f"{dist}/RECORD"] = (record + f"{dist}/RECORD,,\n").encode()
    out = ROOT / "files" / f"tool-{version}-py3-none-any.whl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in members.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 2, 3, 4, 5))
            info.create_system = 3  # Unix, so the mode bits below are read
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)


def index() -> None:
    files = [
        {
            "filename": whl.name,
            "url": f"https://forge/pypi/files/{whl.name}",
            "hashes": {"sha256": hashlib.sha256(whl.read_bytes()).hexdigest()},
            "size": whl.stat().st_size,
            "upload-time": "2026-01-02T03:04:05.123456Z",
            "yanked": False,
        }
        for whl in sorted((ROOT / "files").glob("*.whl"))
    ]
    page = ROOT / "simple" / "tool" / "index.json"
    page.parent.mkdir(parents=True, exist_ok=True)
    versions = sorted({f["filename"].split("-")[1] for f in files})
    page.write_text(json.dumps({"meta": {"api-version": "1.1"}, "name": "tool", "files": files, "versions": versions}))


if __name__ == "__main__":
    if sys.argv[1] == "wheel":
        wheel(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        index()
