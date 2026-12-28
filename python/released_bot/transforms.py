"""Small, byte-exact packaging transformations. Never run upstream code or infer a rule from the output.

Only verified, regular tagged blobs are inputs. A missing input, a template we don't understand or a different
output leaves the original finding intact. Configuration specifies literal paths, not executable expressions.
"""

import re
import tomllib
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from . import facts, indexer

Relative = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*(/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*)*$")]


class _Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class VersionHeader(_Rule):
    kind: Literal["version-header"]
    template: Relative
    output: Relative
    variable: Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]*$")]


class CargoReadme(_Rule):
    kind: Literal["cargo-readme"]
    manifest: Annotated[Relative, StringConstraints(pattern=r"^([a-zA-Z0-9_-][a-zA-Z0-9_.-]*/)+Cargo\.toml$")]


type Rule = VersionHeader | CargoReadme


def inputs(rules: list[Rule]) -> set[bytes]:
    return {(r.template if isinstance(r, VersionHeader) else r.manifest).encode() for r in rules}


def tagged_blob(root: Path, repo: str, entry: indexer.Entry | None) -> bytes | None:
    if (
        entry is None or entry.mode not in (indexer.REGULAR, indexer.EXECUTABLE) or entry.alt
    ):  # including a followed symlink
        return None
    blob = facts.blob_path(root, repo, entry.blob)
    if not blob.is_file():
        return None
    original = blob.read_bytes()
    return original if indexer.blob_id(original) == entry.blob else None


def matches(output: indexer.Entry | None, expected: bytes) -> bool:
    return (
        output is not None and output.mode == indexer.REGULAR and indexer.blob_id(expected) in (output.blob, output.lf)
    )


def version_header(template: bytes, version: str, variable: str) -> bytes | None:
    """CMake configure_file for an X.Y.Z release and the five known version substitutions only."""
    parts = re.fullmatch(rb"([0-9]+)\.([0-9]+)\.([0-9]+)", version.encode())
    if parts is None or re.search(rb"\$(?:ENV|CACHE)?\{|#[ \t]*cmakedefine", template):
        return None
    for suffix, value in zip(
        ("", "_MAJOR", "_MINOR", "_PATCH", "_SUFFIX"), (parts[0], *parts.groups(), b""), strict=True
    ):
        token = f"@{variable}{suffix}@".encode()
        if token not in template:
            return None
        template = template.replace(token, value)
    return None if re.search(rb"@[\w.-]+@", template) else template


def cargo_readme(original: bytes) -> bytes | None:
    """Maturin makes the crate's implicit README explicit. No reserialization of the rest of the TOML."""
    marker = b"\n\n[lints]\n"
    if original.count(marker) != 1:
        return None
    expected = original.replace(marker, b'\nreadme = "README.md"' + marker)
    try:
        before = tomllib.loads(original.decode())
        after = tomllib.loads(expected.decode())
    except ValueError, UnicodeDecodeError:
        return None
    if not isinstance(package := before.get("package"), dict) or "readme" in package:
        return None
    package["readme"] = "README.md"
    return expected if before == after else None


def commit_stamp(original: bytes, assignment: re.Pattern[bytes], commit: str) -> bytes | None:
    expected, count = assignment.subn(lambda m: m[1] + b'"' + commit.encode() + b'"', original)
    return expected if count == 1 else None


def substitute_version(original: bytes, pattern: str, declared: str, version: str) -> bytes | None:
    match = re.search(pattern.encode(), original, re.MULTILINE)
    if match is None or match[1] != declared.encode():
        return None
    return original[: match.start(1)] + version.encode() + original[match.end(1) :]
