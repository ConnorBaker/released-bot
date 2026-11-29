"""Nix, run as a subprocess: the hash of a source archive, and building artifact indexes.

Nothing is fetched at evaluation time. An archive is fetched by a fixed-output derivation, at build time, wherever Nix
builds it (a remote builder, a farm). The nixpkgs used is the one the tool was built with (RELEASED_BOT_NIXPKGS), which
index.nix imports with no user configuration or overlays (as the flake's own checks see it), so index derivations and
archive paths are the same on every machine that runs the same tool.
"""

import json
import os
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, TypeAdapter

from . import config

_INDEX_NIX = Path(__file__).with_name("index.nix")
_PATHS: TypeAdapter[list[str]] = TypeAdapter(list[str])


def _nix(*args: str, timeout: int | None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["nix", "--extra-experimental-features", "nix-command", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"nix {args[0]} timed out after {timeout}s") from error


class Prefetched(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)
    hash: str
    storePath: str


def prefetch_unpacked(url: str) -> Prefetched:
    """The unpacked tree of a tarball, in the store, and its SRI hash as fetchzip and fetchFromGitHub verify it."""
    # Named `source` (and hashed: sha256 is the default) as fetchFromGitHub and nix/releases.nix name it: unless
    # export-subst files are put back, the store path is the one they fetch the release to, which they then find there.
    result = _nix("store", "prefetch-file", "--unpack", "--name", "source", "--json", url, timeout=config.TIMEOUT)
    if result.returncode != 0:
        raise RuntimeError(f"nix store prefetch-file {url} failed: {result.stderr.strip()[-500:]}")
    return Prefetched.model_validate_json(result.stdout)


def hash_with(tree: str, files: dict[str, str]) -> str:
    """The SRI hash of `tree` with these files' contents replaced, as a fetchzip postFetch replaces them."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "tree"
        shutil.copytree(tree, copy, symlinks=True)
        for path in [copy, *copy.rglob("*")]:
            if not path.is_symlink():
                path.chmod(path.stat().st_mode | stat.S_IWUSR)  # a store copy is read-only; its x bits are kept
        for name, content in files.items():
            (copy / name).write_bytes(content.encode())
        result = _nix("hash", "path", "--algo", "sha256", str(copy), timeout=config.TIMEOUT)
    if result.returncode != 0:
        raise RuntimeError(f"nix hash path failed: {result.stderr.strip()[-500:]}")
    return result.stdout.strip()


def nixpkgs() -> str:
    path = os.environ.get("RELEASED_BOT_NIXPKGS")
    if not path:
        raise RuntimeError("RELEASED_BOT_NIXPKGS is not set (the package's wrapper and the dev shell set it)")
    return path


@dataclass(frozen=True)
class Artifact:
    url: str
    sha256: str


def build_indexes(artifacts: list[Artifact]) -> tuple[dict[str, str], str]:
    """Build the index of each artifact, as many as succeed (`--keep-going`). Returns the indexes built, by sha256,
    and Nix's error output when some did not build."""
    if not artifacts:
        return {}, ""
    with tempfile.TemporaryDirectory() as tmp:
        spec = Path(tmp) / "artifacts.json"
        spec.write_text(json.dumps([{"url": a.url, "sha256": a.sha256} for a in artifacts]))
        expr = (
            f"import {json.dumps(str(_INDEX_NIX))} {{ nixpkgs = {json.dumps(nixpkgs())}; "
            f"artifacts = builtins.fromJSON (builtins.readFile {json.dumps(str(spec))}); }}"
        )
        paths = _nix("eval", "--impure", "--json", "--expr", f"map (d: d.outPath) ({expr})", timeout=config.TIMEOUT)
        if paths.returncode != 0:
            raise RuntimeError(f"nix eval of the index derivations failed: {paths.stderr.strip()[-1000:]}")
        outs = _PATHS.validate_json(paths.stdout)
        # No overall timeout: an archive can be gigabytes. Nix's own max-silent-time bounds a stuck build.
        built = _nix(
            "build", "--impure", "--no-link", "--keep-going", "--max-silent-time", "3600", "--expr", expr, timeout=None
        )
    done = {a.sha256: Path(out).read_text() for a, out in zip(artifacts, outs, strict=True) if Path(out).is_file()}
    return done, "" if built.returncode == 0 else built.stderr.strip()[-4000:]
