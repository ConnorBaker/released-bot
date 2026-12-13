"""The provenance report, in Markdown: every version's verdict, and for each version with findings, what they are and
the acknowledgment that accepts them (or that none does). `verify --commit` keeps it in the data branch (FILE), and
`verify --markdown` writes it anywhere. It holds no time, so it changes only when a verdict or a finding does."""

import collections
from collections.abc import Sequence

from . import sources, verify

FILE = "PROVENANCE.md"  # in the data root: the data branch's one file derived from the others
SHOWN = 5  # paths listed per kind of finding; the rest are counted


def _paths(kind: str, paths: list[str]) -> str:
    shown = ", ".join(f"`{p}`" for p in paths[:SHOWN])
    more = f", and {len(paths) - SHOWN} more" if len(paths) > SHOWN else ""
    return f"  - {kind}: {shown}{more}"


def _artifacts(artifacts: list[verify.ArtifactResult]) -> list[str]:
    """The artifacts' findings against the tag, those with the same findings together (a version's wheels mostly share
    theirs)."""
    alike: dict[tuple[tuple[str, ...], ...], list[verify.ArtifactResult]] = collections.defaultdict(list)
    for a in artifacts:
        alike[(tuple(a.differs), tuple(a.not_in_tag), tuple(a.missing))].append(a)
    lines: list[str] = []
    for (differs, not_in_tag, missing), same in alike.items():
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
        only_licenses = " (licenses only: nothing built is compared)" if first.same == first.licenses else ""
        lines.append(f"- {which}: {counts}{only_licenses}")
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
        where += f"; no tag: {r.tag}"
    if r.tried:
        where += f" (the tags declaring the version: {', '.join(r.tried)})"
    lines += [f"{where}.", ""]
    body = _artifacts(r.artifacts) if r.commit is not None else [f"- the artifacts agree on {r.shared} shared file(s)"]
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

    verdicts = collections.Counter(r.verdict for _, r in results)
    acknowledged = collections.Counter(r.verdict for _, r in results if r.acknowledged is not None)
    failing = [(s, r) for s, r in results if verify.fails(r)]
    reasons: dict[str, dict[str, list[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for source_id, r in results:
        if r.acknowledged is not None:
            reasons[r.acknowledged][source_id].append(r.version)
    lines = [
        "# Provenance",
        "",
        (
            f"{len(results)} version(s) of {len(by_source)} PyPI project(s), each artifact compared file by file with the "
            "tag its version claims, by `released-bot verify` from the data on this branch (the rules are in the "
            "[README](../../blob/main/README.md#provenance-verify)). Findings fail the run unless they match "
            "a configured known behavior or [`acknowledged.json`](../../blob/main/acknowledged.json) accepts them."
        ),
        "",
        "| Verdict | Versions | Acknowledged |",
        "|---|--:|--:|",
        *(f"| {v} | {n} | {acknowledged[v] or ''} |" for v, n in sorted(verdicts.items(), key=lambda i: -i[1])),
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
    lines += ["", "## By project", ""]
    for source_id, versions in by_source.items():
        source = by_id.get(source_id)
        name = _name(by_id, source_id)
        repo = repos.get(source.repo) if source and source.repo else None
        links = [f"[PyPI](https://pypi.org/project/{name}/)"] + ([f"[{repo.split('/', 3)[3]}]({repo})"] if repo else [])
        lines += [f"### {name}", "", " · ".join(links), ""]
        good = collections.defaultdict[str, list[str]](list)
        for r in versions:
            if r.verdict in verify.GOOD and r.stale_acknowledgment is None:
                good[r.verdict].append(r.version)
        lines += [f"- {verdict}: {', '.join(vs)}" for verdict, vs in good.items()]
        found = [r for r in versions if r.verdict not in verify.GOOD or r.stale_acknowledgment is not None]
        lines += [f"- with findings: {', '.join(r.version for r in found)}" if found else "- no findings", ""]
        for r in found:
            lines += _version(r, repo)
    return "\n".join(lines).rstrip() + "\n"
