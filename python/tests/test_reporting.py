"""Reporting never substitutes a policy decision for missing evidence or for a failed analysis."""

import json
from pathlib import Path

import pytest
from fakes import Upstream, published, sources_json, tagged, verified
from released_bot import cli, facts, git, report, verify

WHEEL = "pkg-1.0-py3-none-any.whl"


def test_distinct_conflicts_and_no_comparison_are_not_reported_as_agreement(
    tmp_path: Path, released: Upstream, capsys: pytest.CaptureFixture[str]
) -> None:
    wheels = {
        f"pkg-1.0-py3-none-{target}.whl": {"a.bc": target.encode(), "b.py": b"x"}
        for target in ("linux_x86_64", "linux_aarch64", "win_amd64")
    }
    wheels["pkg-1.1-py3-none-any.whl"] = {"only.py": b"single"}
    root, source, _ = published(tmp_path, released, wheels)
    solo = source.model_copy(update={"repo": None, "tag": []})
    first, second = verified(root, solo)
    assert first.shared == 2 and len(first.disagreements) == 2 and first.conflicting_paths == ["a.bc"]
    assert second.verdict == "no-repo" and second.artifacts[0].without_tree == 1
    config = sources_json(tmp_path, solo)
    md = tmp_path / "report.md"
    assert (
        cli.main(
            [
                "--data",
                str(root),
                "--sources",
                str(config),
                "verify",
                "--acknowledged",
                str(tmp_path / "none"),
                "--markdown",
                str(md),
            ]
        )
        == 1
    )
    text = capsys.readouterr().out
    assert "no shared comparable paths" in text
    for output in [text, md.read_text()]:
        assert "2 shared paths, 1 differing" in output and "agree on" not in output


def test_coverage_separates_exclusions_and_identifies_license_discrepancies(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"pkg/a.py": "x\n", "pkg/b.py": "b", "pkg/test.py": "test", "LICENSE": "original"})
    license_path = "pkg-1.0.dist-info/licenses/LICENSE"
    files = {
        "pkg/a.py": b"x\r\n",
        "pkg/b.py": b"b",
        "pkg/build.txt": b"out",
        "pkg/bin.so": b"compiled",
        "pkg-1.0.dist-info/METADATA": b"text",
        license_path: b"different",
    }
    root, source, repo = published(tmp_path, up, {WHEEL: files})
    source = source.model_copy(update={"generated": ["pkg/build.txt"], "unshipped": ["pkg/test.py"]})
    [r] = verified(root, source, repo)
    [a] = r.artifacts
    assert r.verdict == "fail" and a.license_findings == [license_path]
    assert a.unshipped == ["pkg/test.py"] and a.generated == ["pkg/build.txt"]
    assert a.same == 2 and a.crlf == 1 and a.metadata == 1 and len(a.unverifiable) == 2
    md = report.markdown([(source.id, r)], [source], [])
    assert "**License discrepancy**" in md
    assert "| 1.0 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | none |" in md


def test_change_summary_uses_the_prior_report_and_handles_legacy_and_unmatched() -> None:
    def result(v: str, digest: str) -> tuple[str, verify.VersionResult]:
        return "pypi/two--parts", verify.VersionResult(v, "v" + v, "fail", findings=digest * 64)

    before = [result("1", "a"), result("2", "b"), result("3", "c")]
    after = [result("1", "a"), result("2", "d"), result("4", "e")]
    current = report.blockers(after, [])
    baseline = report.markdown(before, [], [])
    assert report.markdown(before, [], []) == baseline
    summary = report.summary(baseline, current)
    for title, version in [("Outstanding", "1"), ("Changed", "2"), ("Resolved", "3"), ("New", "4")]:
        assert f"**{title} (1)**\n- `pypi/two--parts {version}`" in summary
    assert "Outstanding (3)" in report.summary(baseline, report.blockers(before, []))
    assert "New (3)" in report.summary(report.markdown([], [], []), current)
    assert "Resolved (3)" in report.summary(baseline, {})
    for previous in ("", "legacy report\n", "<!-- released-bot:blockers-v1 malformed -->"):
        initial = report.summary(previous, current)
        assert "No comparable prior" in initial and "New (3)" not in initial
    assert "missing-version" in report.summary(baseline, report.blockers([], ["missing-version"]))


def test_complete_reports_only_after_a_valid_analysis(
    tmp_path: Path, released: Upstream, capsys: pytest.CaptureFixture[str]
) -> None:
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"wrong"}})
    verified(root, source, repo)
    git.run(["init", "-q", str(root)])
    config = sources_json(tmp_path, repo.model_dump() | {"url": "https://example.invalid/o/r"}, source)
    bundle = tmp_path / "bundle.json"
    status, summary, md = [tmp_path / name for name in ["status.json", "summary.md", "report.md"]]
    verify_args = ["--data", str(root), "--sources", str(config), "verify"]
    assert cli.main([*verify_args, "--raw"]) == 0
    bundle.write_text(capsys.readouterr().out)
    cmd = [
        *verify_args,
        "--json",
        "--commit",
        "--acknowledged",
        str(tmp_path / "none"),
        "--summary",
        str(summary),
        "--status",
        str(status),
        "--markdown",
        str(md),
        "--from",
        str(bundle),
    ]
    assert cli.main(cmd) == 1
    machine = capsys.readouterr()
    rows = json.loads(machine.out)
    assert len(rows) == 1 and rows[0]["verdict"] == "fail" and "committed" in machine.err
    assert json.loads(status.read_text())["blocking"] == 1 and "Establishing" in summary.read_text()
    assert (root / report.FILE).read_bytes() == md.read_bytes()
    head = git.run(["-C", str(root), "rev-parse", "HEAD"])
    with pytest.raises(SystemExit) as stale:
        cli.main(cmd)
    assert stale.value.code == 2 and "--status requires a new path" in capsys.readouterr().err
    status.unlink()
    assert cli.main(cmd) == 1
    assert "Outstanding (1)" in summary.read_text() and "New (0)" in summary.read_text()
    assert git.run(["-C", str(root), "rev-parse", "HEAD"]) == head
    status.unlink()
    bundle.write_text("[]")
    with pytest.raises(SystemExit) as stopped:
        cli.main(cmd)
    assert stopped.value.code == 2 and not status.exists()
    assert git.run(["-C", str(root), "rev-parse", "HEAD"]) == head


def test_cli_integrity_combines_format_and_continuity_checks(root: Path) -> None:
    git.run(["init", "-q", str(root)])
    path = facts.index_path(root, "a" * 64)
    facts.write(path, b"")
    git.commit(root, "index", [])
    cmd = ["--data", str(root), "check", "--against", "HEAD"]
    assert cli.main(cmd) == 0
    path.unlink()
    assert cli.main(cmd[:3]) == 0 and cli.main(cmd) == 1


@pytest.mark.parametrize("reverse", [True, False])
def test_binary_only_wheel_is_named_even_alongside_an_exact_match(reverse: bool) -> None:
    artifacts = [
        verify.ArtifactResult("source.whl", same=1),
        verify.ArtifactResult("binary.whl", unverifiable=["lib.so"]),
    ]
    if reverse:
        artifacts.reverse()
    result = verify.VersionResult("1", "v1", "unverified", commit="f" * 40, artifacts=artifacts)
    text = report.markdown([("pypi/pkg", result)], [], [])
    assert "`binary.whl`: 0 same (no comparable source files)" in text
    assert "source.whl" not in text


def test_installed_path_collisions_are_release_problems_even_without_a_repository(
    tmp_path: Path, released: Upstream
) -> None:
    files = {"pkg/a.py": b"wrong", "pkg-1.0.data/purelib/pkg/a.py": b"release = True\n"}
    root, source, repo = published(tmp_path, released, {WHEEL: files})
    for configured in [source, source.model_copy(update={"repo": None, "tag": []})]:
        [result] = verified(root, configured, repo)
        assert result.verdict == "fail" and "both install at pkg/a.py" in result.problems[0]


def test_directly_mapped_license_is_a_license_finding(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"LICENSE": "old", "a.py": "x"})
    root, source, repo = published(tmp_path, up, {"pkg-1.0.tar.gz": {"pkg-1.0/LICENSE": b"new", "pkg-1.0/a.py": b"x"}})
    [result] = verified(root, source, repo)
    assert result.artifacts[0].license_findings == result.artifacts[0].differs == ["pkg-1.0/LICENSE"]


def test_missing_observation_never_publishes_success_for_an_empty_project(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = sources_json(tmp_path, {"id": "pypi/pkg", "project": "pkg", "kind": "pypi", "floor": "1"})
    md, status = tmp_path / "report", tmp_path / "status"
    cmd = [
        "--data",
        str(root),
        "--sources",
        str(config),
        "verify",
        "--markdown",
        str(md),
        "--status",
        str(status),
        "--acknowledged",
        str(tmp_path / "empty"),
    ]
    with pytest.raises(SystemExit):
        cli.main(cmd)
    assert "missing source observation(s): pypi/pkg.json" in capsys.readouterr().err
    assert not status.exists() and not md.exists()
    facts.write_json(root / "pypi/pkg.json", facts.PYPI, {})
    assert cli.main(cmd) == 0 and "Listing observed; no eligible versions" in md.read_text()


def test_report_identifies_each_index_gap_even_when_other_problems_take_priority(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from fakes import pypi_file

    config = sources_json(tmp_path, {"id": "pypi/pkg", "project": "pkg", "kind": "pypi", "floor": "1"})
    names = [f"pkg-1.0-py3-none-{c}.whl" for c in "abcdef"]
    files = {n: pypi_file(c * 64, yanked=c == "a") for n, c in zip(names, "abcdef", strict=True)}
    facts.write_json(root / "pypi/pkg.json", facts.PYPI, files)
    facts.write_json(
        facts.unavailable_path(root, "b" * 64),
        facts.UNAVAILABLE,
        {"observed": "2026-01-01T00:00:00Z", "error": "HTTP 410"},
    )
    outcomes = tmp_path / "outcomes.json"
    states = ["pending", "unavailable", "fetch-failed", "index-failed", "missing", "invalid"]
    outcomes.write_text(json.dumps({k * 64: v for k, v in zip("bcdef", states[1:], strict=True)}))
    git.run(["init", "-q", str(root)])
    cmd = [
        "--data",
        str(root),
        "--sources",
        str(config),
        "verify",
        "--acknowledged",
        str(tmp_path / "empty"),
        "--commit",
        "--json",
    ]
    md = tmp_path / "report"
    assert cli.main([*cmd, "--index-outcomes", str(outcomes), "--markdown", str(md)]) == 1
    row = json.loads(capsys.readouterr().out)[0]
    assert row["verdict"] == "fail" and [gap["state"] for gap in row["unindexed"]] == states
    assert all(name in md.read_text() for name in names) and "HTTP 410" in md.read_text()
    committed = (root / report.FILE).read_text()
    assert "fetch-failed" not in committed and "HTTP 410" in committed
    assert cli.main(cmd) == 1 and "nothing to commit" in capsys.readouterr().err
