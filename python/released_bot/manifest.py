"""The archives a redist manifest names.

An archive is a JSON object with a `relative_path`, wherever it sits: under a component and platform
(`libnpp/windows-arm64`), under a CUDA variant (`cudnn/linux-x86_64/cuda12`), and also inside another archive's object
(cudnn's windows-arm64 entries hold a `cuda13` archive inside the object that is itself an archive). The walk therefore
descends into every object, archive or not, and into lists.

A manifest is recorded as served, whatever its archive entries hold; the entries are checked where they are used.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, JsonValue, StringConstraints, TypeAdapter, ValidationError

_Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class Archive(BaseModel):
    """The fields of an archive entry the tool uses; the entry's other fields are not read here."""

    model_config = ConfigDict(extra="ignore", strict=True, frozen=True)

    relative_path: str
    sha256: _Sha256
    size: str | None = None  # NVIDIA writes sizes as strings


MANIFEST: TypeAdapter[dict[str, JsonValue]] = TypeAdapter(dict[str, JsonValue])


def _entries(manifest: JsonValue, path: tuple[str, ...]) -> dict[str, JsonValue]:
    found: dict[str, JsonValue] = {}
    if isinstance(manifest, dict):
        if "relative_path" in manifest:
            found["/".join(path)] = manifest
        for key, value in manifest.items():
            for position, entry in _entries(value, (*path, key)).items():
                if position in found:
                    raise ValueError(f"two archives at {position}")
                found[position] = entry
    elif isinstance(manifest, list):
        for i, value in enumerate(manifest):
            found.update(_entries(value, (*path, str(i))))
    return found


def archives(manifest: JsonValue) -> tuple[dict[str, Archive], list[str]]:
    """Every archive in a manifest that Archive accepts, keyed by its position ("libnpp/windows-arm64"); and a problem
    for each entry it does not, by position and field ("other/linux-x86_64/sha256: Field required"). Raises
    ValueError on two archives at one position."""
    found: dict[str, Archive] = {}
    problems: list[str] = []
    for position, entry in _entries(manifest, ()).items():
        try:
            found[position] = Archive.model_validate(entry)
        except ValidationError as error:
            problems += [f"{'/'.join([position, *map(str, e['loc'])])}: {e['msg']}" for e in error.errors()]
    return found, problems


def parse(data: bytes) -> dict[str, JsonValue]:
    """A manifest's bytes as JSON: an object, or ValueError."""
    return MANIFEST.validate_json(data)
