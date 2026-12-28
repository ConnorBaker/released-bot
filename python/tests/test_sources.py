"""sources.json: what each kind of source may say, the rules across entries, and how a PyPI source's tags are
spelled."""

import json
import traceback
from collections.abc import Mapping
from pathlib import Path

import pytest
from fakes import sources_json
from released_bot import sources

G = {"id": "github/o/r", "kind": "git", "url": "https://h/o/r"}
P = {"id": "pypi/p", "kind": "pypi", "project": "p", "repo": "github/o/r", "tag": ["v{version}"], "floor": "1"}
Q = P | {"id": "pypi/q", "project": "q"}
NO_TAG = {k: v for k, v in P.items() if k != "tag"}
NO_REPO = {k: v for k, v in NO_TAG.items() if k != "repo"}  # a project with no public repository
DECLARED = {"tags": "^v", "file": "a/b.py", "pattern": '"(.*)"'}
VERSION = {"file": "pyproject.toml", "pattern": '^version = "(.*)"'}


@pytest.mark.parametrize(
    "entries",
    [
        [G | {"releaseTags": "(unclosed"}],
        [G | {"url": "https://u:p@h/o/r"}],
        [G | {"url": "http://h/o/r"}],
        [G | {"url": "https://h/o/r?t=x"}],
        [G | {"url": "https://h/o/r#x"}],
        [{"id": "redist/nvidia/cuda", "kind": "redist", "product": "cuda", "floor": "12.x"}],
        [G, P | {"tag": ["v"]}],  # a tag without the version
        [G, P | {"tag": ["v{major}"]}],
        [G, P | {"tag": "v{version}"}],  # a string, not a list
        [G, P | {"tag": []}],  # a repo without tags
        [G, P | {"repo": None}],  # tags without a repo
        [G, NO_TAG],
        [G, P | {"declared": DECLARED}],  # tags and declared, not both
        [G, NO_TAG | {"declared": DECLARED | {"tags": "("}}],
        [G, NO_TAG | {"declared": DECLARED, "version": VERSION}],  # version goes with tag
        [G, P | {"version": VERSION | {"pattern": "("}}],
        [G, P | {"group": "x", "version": VERSION}, Q | {"group": "x"}],  # a group shares its version
        [G, G],  # one id twice
        [G, P | {"repo": "github/o/x"}],  # a repo no entry is
        [G, P | {"group": "x"}],  # a group of one
        [G, P | {"group": "x"}, Q | {"group": "x", "tag": ["{version}"]}],  # a group shares one repo and its tags
    ],
)
def test_sources_rejects(tmp_path: Path, entries: list[Mapping[str, object]]) -> None:
    with pytest.raises(ValueError):
        sources.load(sources_json(tmp_path, *entries))


@pytest.mark.parametrize(
    "entries",
    [
        [G | {"releaseTags": "^v2\\.3[0-9]\\."}, P],
        [G, NO_REPO],
        [G, NO_TAG | {"declared": DECLARED}],
        [G, P | {"version": VERSION}],
        [G, P | {"group": "x"}, Q | {"group": "x"}],
    ],
)
def test_sources_accepts(tmp_path: Path, entries: list[Mapping[str, object]]) -> None:
    assert len(sources.load(sources_json(tmp_path, *entries))) == len(entries)


@pytest.mark.parametrize("field", ["generated", "unshipped", "varies"])
def test_glob_rules_keep_the_order_of_plain_lists(tmp_path: Path, field: str) -> None:
    rules = [
        {"reason": "Cython output", "globs": ["pkg/*.cpp", "**/z.cpp"]},
        {"reason": "Version stamps", "globs": ["_version.py", "a/version.py"]},
    ]
    globs = ["pkg/*.cpp", "**/z.cpp", "_version.py", "a/version.py"]
    explained = sources.load(sources_json(tmp_path, G, P | {field: rules}))
    assert explained == sources.load(sources_json(tmp_path, G, P | {field: globs}))
    assert getattr(explained[1], field) == globs


@pytest.mark.parametrize(
    "rules",
    [
        [{"globs": ["a"]}],
        [{"globs": ["a"], "reason": ""}],
        [{"globs": ["a"], "reason": " \t"}],
        [{"globs": ["a"], "reason": 1}],
        [{"reason": "test files"}],
        [{"globs": [], "reason": "test files"}],
        [{"globs": [""], "reason": "test files"}],
        [{"globs": "a", "reason": "test files"}],
        [{"globs": ["a"], "reason": "test files", "extra": True}],
        [{"globs": ["a"], "reason": "test files"}, "b"],
    ],
)
def test_glob_rules_require_paths_and_a_reason(tmp_path: Path, rules: object) -> None:
    with pytest.raises(ValueError, match="unshipped"):
        sources.load(sources_json(tmp_path, G, P | {"unshipped": rules}))


CONFIGURED = Path(__file__).parents[2] / "sources.json"


def test_every_configured_glob_is_explained() -> None:
    sources.load(CONFIGURED)
    for source in json.loads(CONFIGURED.read_bytes()):
        for field in ("generated", "unshipped", "varies"):
            for rule in source.get(field, []):
                assert isinstance(rule, dict), (source["id"], field, rule)  # no legacy entries in our own config


def test_a_rejected_url_is_not_in_the_traceback(tmp_path: Path) -> None:
    config = sources_json(tmp_path, G | {"url": "https://u:secret@h/o/r"})
    with pytest.raises(ValueError) as caught:
        sources.load(config)
    assert "secret" not in "".join(traceback.format_exception(caught.value))


def test_tags_are_tried_in_order_and_short_drops_one_trailing_zero() -> None:
    s = sources.PypiSource.model_validate(P | {"tag": ["v{version}", "v{short}"]})
    assert s.tags_for("2.12.0") == ["v2.12.0", "v2.12"]
    assert s.tags_for("4.2.0.0") == ["v4.2.0.0", "v4.2.0"]
    assert s.tags_for("2.14.1") == ["v2.14.1"]  # nothing to drop: no {short} tag
    assert s.tags_for("1.0") == ["v1.0"]  # never down to one component


def test_tags_can_pad_calendar_versions_or_drop_a_wheel_build_component() -> None:
    s = sources.PypiSource.model_validate(P | {"tag": ["v{padded}", "v{base}", "v{version}"]})
    assert s.tags_for("26.2.1") == ["v26.02.01", "v26.2.1"]
    assert s.tags_for("0.10.1.12") == ["v0.10.1", "v0.10.1.12"]
    assert s.tags_for("26.2.1rc1") == ["v26.2.1rc1"]


def test_named_policy_expands_in_order_without_affecting_other_sources(tmp_path: Path) -> None:
    rule = {"reason": "built by the tool", "globs": ["shared/*"]}
    policy = {"id": "policy/libs", "kind": "policy", "generated": [rule], "varies": [rule]}
    configured = sources.load(sources_json(tmp_path, G, P | {"policy": "policy/libs", "generated": ["own"]}, Q, policy))
    assert configured == sources.load(
        sources_json(tmp_path, G, P | {"generated": ["shared/*", "own"], "varies": ["shared/*"]}, Q)
    )
    assert len(configured) == 3
    for invalid in [
        [G, P | {"policy": "policy/unknown"}],
        [G, P, policy, policy],
        [G, P, policy | {"floor": "9"}],
        [G, P, policy | {"policy": "policy/libs"}],
        [G, P, policy | {"varies": ["*"]}],
    ]:
        with pytest.raises(ValueError):
            sources.load(sources_json(tmp_path, *invalid))
