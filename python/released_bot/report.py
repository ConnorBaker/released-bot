"""The provenance report, in Markdown: every version's verdict, and for each version with findings, what they are and
the acknowledgment that accepts them (or that none does). `verify --commit` keeps it in the data branch (FILE), and
`verify --markdown` writes it anywhere. It holds no time, so it changes only when a verdict or a finding does."""

import collections
import json
from collections.abc import Sequence

from pydantic import TypeAdapter, ValidationError

from . import sources, verify

FILE = "PROVENANCE.md"  # in the data root: the data branch's one file derived from the others
SHOWN = 5  # paths listed per kind of finding; the rest are counted


def gap(item: verify.IndexGap) -> str:
    detail = f" ({item.detail})" if item.detail else ""
    return f"{item.name}: {item.state}{detail}, sha256 {item.sha256}"


def agreement(r: verify.VersionResult) -> str:
    if not r.shared:
        return "no shared comparable paths"
    return f"{r.shared} shared paths, {len(r.conflicting_paths)} differing"


def _coverage(versions: list[verify.VersionResult]) -> list[str]:
    """Count artifact files, not unique repository paths. A license is part of the matched count; missing and
    unshipped paths describe the other direction. A recognized stamp retains its original finding too."""
    lines = [
        "| Version | Direct | Normalized | Reconstructed | Generated (unchecked) | Compiled | Metadata | No tree | Unshipped | Shared / differing |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in versions:
        files = r.artifacts
        normalized = sum(a.crlf + a.delvewheel for a in files)
        counts = [
            sum(a.same for a in files) - normalized,
            normalized,
            sum(len(a.transformed) for a in files),
            sum(len(a.generated) for a in files),
            sum(len(a.unverifiable) - a.metadata for a in files),
            sum(a.metadata for a in files),
            sum(a.without_tree for a in files),
            sum(len(a.unshipped) for a in files),
        ]
        shared = f"{r.shared} / {len(r.conflicting_paths)}" if r.shared else "none"
        lines.append(f"| {r.version} | " + " | ".join(map(str, counts)) + f" | {shared} |")
    return lines + [""]


# Only current blockers are carried in the committed Markdown. Comparing to the previous report requires neither
# Git history nor persistent copies of CI artifacts. An old-format report is not a baseline of zero blockers.
_MARKER = "<!-- released-bot:blockers-v1 "
_BASELINE: TypeAdapter[dict[str, str]] = TypeAdapter(dict[str, str])


def blockers(results: list[tuple[str, verify.VersionResult]], unmatched: list[str]) -> dict[str, str]:
    current = {
        f"{s} {r.version}": (r.findings or r.verdict) + (" (stale acknowledgment)" if r.stale_acknowledgment else "")
        for s, r in results
        if verify.fails(r)
    }
    return current | {u: "unmatched" for u in unmatched}


def _marker(current: dict[str, str]) -> str:
    # Escape characters that could close a comment, including a hyphen pair in a package name.
    encoded = (
        json.dumps(current, sort_keys=True, separators=(",", ":"))
        .replace("--", r"\u002d\u002d")
        .replace(">", r"\u003e")
    )
    return _MARKER + encoded + " -->"


def summary(previous: str, current: dict[str, str]) -> str:
    lines = [f"## Provenance: {len(current)} blocking finding(s)", ""]
    prior = None
    last = previous.rstrip().split("\n")[-1]
    if last.startswith(_MARKER) and last.endswith(" -->"):
        try:
            prior = _BASELINE.validate_json(last[len(_MARKER) : -4])
        except ValidationError:
            pass
    if prior is None:
        lines += ["No comparable prior report. Establishing a baseline.", ""]
        categories = {"Outstanding": set(current)}
    else:
        common = current.keys() & prior.keys()
        changed = {k for k in common if current[k] != prior[k]}
        categories = {
            "New": current.keys() - prior.keys(),
            "Changed": changed,
            "Outstanding": common - changed,
            "Resolved": prior.keys() - current.keys(),
        }
    for title, keys in categories.items():
        lines.append(f"**{title} ({len(keys)})**")
        lines += [f"- `{key}`" for key in sorted(keys)[:30]]
        if len(keys) > 30:
            lines.append(f"- … and {len(keys) - 30} more")
        lines.append("")
    return "\n".join(
        [*lines, "See the provenance artifact for complete JSON and Markdown. Resolved means no longer blocking.", ""]
    )


def _paths(kind: str, paths: list[str]) -> str:
    shown = ", ".join(f"`{p}`" for p in paths[:SHOWN])
    more = f", and {len(paths) - SHOWN} more" if len(paths) > SHOWN else ""
    return f"  - {kind}: {shown}{more}"


type _Group = tuple[int, int, tuple[str, ...], tuple[str, ...], tuple[str, ...]]


def _artifacts(artifacts: list[verify.ArtifactResult]) -> list[str]:
    """The artifacts' findings against the tag, those with the same findings together (a version's wheels mostly share
    theirs)."""
    alike: dict[_Group, list[verify.ArtifactResult]] = collections.defaultdict(list)
    for a in artifacts:
        alike[(a.same, a.licenses, tuple(a.differs), tuple(a.not_in_tag), tuple(a.missing))].append(a)
    lines: list[str] = []
    for (_, _, differs, not_in_tag, missing), same in alike.items():
        first = same[0]
        counts = ", ".join(
            f"{n} {what}"
            for what, n in (
                ("same", first.same),
                ("differ", len(differs)),
                ("not in tag", len(not_in_tag)),
                ("missing", len(missing)),
            )
            if n or what == "same"
        )
        if not (differs or not_in_tag or missing) and first.same > first.licenses:
            continue  # nothing to say of these
        which = f"`{first.name}`" if len(same) == 1 else f"{len(same)} artifacts"
        if len(same) == len(artifacts) > 1:
            which += " (all)"
        note = ""
        if not (differs or not_in_tag or missing) and first.same == first.licenses:
            note = " (licenses only: nothing built is compared)" if first.licenses else " (no comparable source files)"
        lines.append(f"- {which}: {counts}{note}")
        lines += [
            _paths(k, list(p)) for k, p in (("differ", differs), ("not in tag", not_in_tag), ("missing", missing)) if p
        ]
    return lines


def _version(r: verify.VersionResult, repo: str | None) -> list[str]:
    lines = [f"#### {r.version}: {r.verdict}", ""]
    if r.acknowledged is not None:
        lines += [f"> Acknowledged: {r.acknowledged}", ""]
    elif r.stale_acknowledgment is not None:
        lines += [f"> **Fails the run.** Acknowledged for other findings: {r.stale_acknowledgment}", ""]
    elif r.known_behavior is not None:
        lines += [f"> Known behavior: {r.known_behavior}", ""]
    else:
        lines += ["> **Fails the run:** not acknowledged.", ""]
    where = f"{len(r.artifacts)} artifact(s) indexed"
    if r.commit is not None and r.tag is not None:
        tag = f"[{r.tag}]({repo}/tree/{r.tag})" if repo else r.tag
        commit = f"[`{r.commit[:10]}`]({repo}/commit/{r.commit})" if repo else f"`{r.commit[:10]}`"
        where += f", compared with {tag} at {commit}"
    elif r.tag is not None:
        where += f"; no tag: {r.tag}" if r.verdict == "no-tag" else f"; source tree unavailable: {r.tag}"
    if r.tried:
        where += f" (the tags declaring the version: {', '.join(r.tried)})"
    lines += [f"{where}.", ""]
    body = _artifacts(r.artifacts) if r.commit is not None else [f"- No source comparison; {agreement(r)}."]
    body += [f"- Missing index: {gap(item)}" for item in r.unindexed]
    if licenses := sorted({p for a in r.artifacts for p in a.license_findings}):
        body += ["- **License discrepancy** (packaged license not matched to the tag):", _paths("files", licenses)]
    body += [f"- release problem: {p}" for p in r.problems[:SHOWN]]
    body += [f"- and {len(r.problems) - SHOWN} more release problems"] if len(r.problems) > SHOWN else []
    if r.disagreements:
        body += ["- artifacts disagree:", _paths("on", r.disagreements)]
    return lines + ([*body, ""] if body else [])


def _name(by_id: dict[str, sources.PypiSource], source_id: str) -> str:
    """The project's name, which is also its section's anchor (a PEP 503 name is one already)."""
    return by_id[source_id].project if source_id in by_id else source_id


def markdown(
    results: list[tuple[str, verify.VersionResult]],
    configured: Sequence[sources.GitSource | sources.RedistSource | sources.PypiSource],
    unmatched: list[str],
) -> str:
    """The report of these results, acknowledgments applied (verify.acknowledge); `unmatched` are the acknowledgments
    that name no version."""
    repos = {s.id: str(s.url).removesuffix(".git") for s in configured if isinstance(s, sources.GitSource)}
    by_id = {s.id: s for s in configured if isinstance(s, sources.PypiSource)}
    by_source: dict[str, list[verify.VersionResult]] = collections.defaultdict(list)
    for source_id, r in results:
        by_source[source_id].append(r)

    for source_id in by_id:
        by_source.setdefault(source_id, [])
    verdicts = collections.Counter(r.verdict for _, r in results)
    acknowledged = collections.Counter(r.verdict for _, r in results if r.acknowledged is not None)
    known = collections.Counter(
        r.verdict for _, r in results if r.known_behavior and not r.acknowledged and not verify.fails(r)
    )
    failing = [(s, r) for s, r in results if verify.fails(r)]
    blocking = collections.Counter(r.verdict for _, r in failing)
    reasons: dict[str, dict[str, list[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for source_id, r in results:
        if r.acknowledged is not None:
            reasons[r.acknowledged][source_id].append(r.version)
    lines = [
        "# Provenance",
        "",
        (
            f"{len(results)} version(s) of {len(by_source)} PyPI project(s), "
            f"{sum(len(r.artifacts) for _, r in results)} indexed artifacts. "
            "`released-bot verify` compares eligible files with recorded source trees where available, "
            "not the provenance of compiled code (the rules are in the "
            "[README](../../blob/main/README.md#provenance-verify)). Findings fail the run unless they match "
            "a configured known behavior or [`acknowledged.json`](../../blob/main/acknowledged.json) accepts them."
        ),
        "",
        "| Verdict | Versions | Acknowledged | Known behavior | Blocking |",
        "|---|--:|--:|--:|--:|",
        *(
            f"| {v} | {n} | {acknowledged[v]} | {known[v]} | {blocking[v]} |"
            for v, n in sorted(verdicts.items(), key=lambda i: -i[1])
        ),
        "",
    ]
    if failing or unmatched:
        lines += ["## Failing the run", ""]
        lines += [f"- {s} {r.version}: {r.verdict}" for s, r in failing]
        lines += [f"- {u}" for u in unmatched]
        lines.append("")
    lines += ["## Acknowledgments", "", "What `acknowledged.json` accepts, by reason.", ""]
    for reason, versions in reasons.items():
        lines.append(f"- {reason}")
        lines += [f"  - [{_name(by_id, s)}](#{_name(by_id, s)}) {', '.join(vs)}" for s, vs in versions.items()]
    lines += [
        "",
        "## By project",
        "",
        (
            "Counts are per indexed artifact, summed by version. Direct and normalized (LF or delvewheel) include licenses. "
            "Reconstructed files match an exact transformation; stamps may also appear as known findings. "
            "Compiled files, packaging metadata and generated exclusions are not verified against source. "
            "No tree counts other files without a source comparison. Unshipped counts excused source omissions. "
            "Shared and differing count distinct comparable paths across artifacts, not file pairs. "
            "No shared paths means no cross-artifact evidence."
        ),
        "",
    ]
    for source_id, versions in by_source.items():
        source = by_id.get(source_id)
        name = _name(by_id, source_id)
        repo = repos.get(source.repo) if source and source.repo else None
        links = [f"[PyPI](https://pypi.org/project/{name}/)"] + ([f"[{repo.split('/', 3)[3]}]({repo})"] if repo else [])
        lines += [f"### {name}", "", " · ".join(links), ""]
        if not versions:
            lines += ["Listing observed; no eligible versions.", ""]
            continue
        good = collections.defaultdict[str, list[str]](list)
        for r in versions:
            if r.verdict in verify.GOOD and r.stale_acknowledgment is None:
                good[r.verdict].append(r.version)
        lines += [f"- {verdict}: {', '.join(vs)}" for verdict, vs in good.items()]
        lines += ["", *_coverage(versions)]
        found = [r for r in versions if r.verdict not in verify.GOOD or r.stale_acknowledgment is not None]
        lines += [f"- with findings: {', '.join(r.version for r in found)}" if found else "- no findings", ""]
        for r in found:
            lines += _version(r, repo)
    return "\n".join(lines).rstrip() + "\n\n" + _marker(blockers(results, unmatched)) + "\n"
