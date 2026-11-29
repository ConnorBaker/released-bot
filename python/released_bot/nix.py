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


@dataclass(frozen=True)
class Derivations:
    index: str  # the index's .drv
    fetch: str  # the archive's .drv
    archive: str  # the archive's store path


class _Derivations(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    index: str
    fetch: str
    archive: str


_DERIVATIONS: TypeAdapter[list[_Derivations]] = TypeAdapter(list[_Derivations])


def index_derivations(artifacts: list[Artifact]) -> list[Derivations]:
    """The derivations of each artifact's index and archive (index.nix), in one evaluation."""
    if not artifacts:
        return []
    with tempfile.TemporaryDirectory() as tmp:
        spec = Path(tmp) / "artifacts.json"
        spec.write_text(json.dumps([{"url": a.url, "sha256": a.sha256} for a in artifacts]))
        expr = (
            f"map (d: {{ index = d.drvPath; fetch = d.archive.drvPath; archive = d.archive.outPath; }}) "
            f"(import {json.dumps(str(_INDEX_NIX))} {{ nixpkgs = {json.dumps(nixpkgs())}; "
            f"artifacts = builtins.fromJSON (builtins.readFile {json.dumps(str(spec))}); }})"
        )
        result = _nix("eval", "--impure", "--json", "--expr", expr, timeout=config.TIMEOUT)
    if result.returncode != 0:
        raise RuntimeError(f"nix eval of the index derivations failed: {result.stderr.strip()[-1000:]}")
    return [Derivations(d.index, d.fetch, d.archive) for d in _DERIVATIONS.validate_json(result.stdout)]


def build(drv: str) -> tuple[str | None, str]:
    """Build a derivation's outputs: its out path, or None and Nix's error output. No overall timeout, since an archive
    can be gigabytes: Nix's max-silent-time bounds a stuck build."""
    result = _nix("build", "--no-link", "--print-out-paths", "--max-silent-time", "3600", f"{drv}^*", timeout=None)
    return (result.stdout.strip() or None, "") if result.returncode == 0 else (None, result.stderr.strip()[-4000:])


def delete(path: str) -> None:
    """Delete a store path if it is garbage; a path something still uses is left as it is. Best effort: a store path left
    behind costs disk, never correctness."""
    try:
        _nix("store", "delete", path, timeout=config.TIMEOUT)
    except RuntimeError:  # it timed out
        pass
