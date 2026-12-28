"""released-bot <command>: observe upstream into a data root (a checkout of the data branch), index artifacts, diff
manifests, verify provenance, check the data. Commands that change data take --commit, which commits the change as one
commit whose body names each changed file."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic import TypeAdapter

from . import check, diff, facts, git, index, observe, report, shards, sources, verify

_PLAN: TypeAdapter[list[index.Wanted]] = TypeAdapter(list[index.Wanted])


def _commit(
    root: Path, subject: str, notes: list[str], only: list[str] = git.DATA_PATHS, *, machine: bool = False
) -> None:
    revision = os.environ.get("RELEASED_BOT_REVISION")
    changed = git.commit(root, subject, notes + ([f"tool: {revision}"] if revision else []), only)
    print(
        f"committed {len(changed)} changed file(s)" if changed else "nothing to commit",
        file=sys.stderr if machine else sys.stdout,
    )


def _summary(source_id: str, r: verify.VersionResult) -> str:
    """A version's verdict on one line, then its release problems, the digest of unacknowledged findings, and an
    acknowledgment that no longer applies."""
    crlf = sum(a.crlf for a in r.artifacts)
    delvewheel = sum(a.delvewheel for a in r.artifacts)
    same = f"{sum(a.same for a in r.artifacts)} same" + "".join(
        f" ({n} {how})"
        for n, how in ((crlf, "with CRLF line endings"), (delvewheel, "without delvewheel's patch"))
        if n
    )
    counts = ", ".join(
        [same]
        + [
            f"{n} {what}"
            for what, n in (
                ("differ", sum(len(a.differs) for a in r.artifacts)),
                ("not in tag", sum(len(a.not_in_tag) for a in r.artifacts)),
                ("missing", sum(len(a.missing) for a in r.artifacts)),
                ("reconstructed", sum(len(a.transformed) for a in r.artifacts)),
                ("generated (not checked)", sum(len(a.generated) for a in r.artifacts)),
                ("compiled (not checked)", sum(len(a.unverifiable) - a.metadata for a in r.artifacts)),
                ("metadata", sum(a.metadata for a in r.artifacts)),
                ("license discrepancies", sum(len(a.license_findings) for a in r.artifacts)),
                ("release problem(s)", len(r.problems)),
                ("unshipped (not checked)", sum(len(a.unshipped) for a in r.artifacts)),
            )
            if n
        ]
    )
    if r.commit is None:
        counts = f"{len(r.artifacts)} artifact(s), no source comparison, {report.agreement(r)}" + (
            f", {len(r.problems)} release problem(s)" if r.problems else ""
        )
    elif len(r.artifacts) > 1:
        counts += f", {report.agreement(r)}"
    note = f" (acknowledged: {r.acknowledged})" if r.acknowledged else ""
    if r.known_behavior and not r.acknowledged:
        note = f" (known behavior: {r.known_behavior})"
    lines = [
        f"{source_id} {r.version} [{r.tag or '-'} {r.commit[:10] if r.commit else '-'}]: {r.verdict.upper()} {counts}{note}"
    ]
    lines += [f"  {report.gap(g)}" for g in r.unindexed]
    lines += [f"  {problem}" for problem in r.problems]
    if r.findings is not None and r.acknowledged is None:
        lines.append(f"  findings {r.findings}")  # what an acknowledgment of these findings names
    if r.stale_acknowledgment is not None:
        lines.append(f"  acknowledged for other findings: {r.stale_acknowledgment}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="released-bot", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path.cwd(), help="the data root (default: the current directory)")
    parser.add_argument(
        "--sources", type=Path, default=Path("sources.json"), help="the sources (default: ./sources.json)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("observe", help="one pass over every source")
    p.add_argument("--commit", action="store_true")

    p = sub.add_parser("index", help="build the indexes of artifacts that have none")
    p.add_argument("--source", action="append", default=[], help="only this source (repeatable)")
    p.add_argument("--retry-unavailable", action="store_true", help="also those found unavailable before")
    p.add_argument("--dry-run", action="store_true", help="list what would be indexed")
    p.add_argument("--json", action="store_true", help="with --dry-run: the list as JSON, a plan for --plan")
    p.add_argument("--plan", type=Path, help="index exactly the artifacts of this plan (see --json)")
    p.add_argument("--from", dest="built", type=Path, help="merge worker results against the original --plan")
    p.add_argument("--outcomes", type=Path, help="write one status per planned SHA-256, outside the record")
    p.add_argument("--jobs", type=int, default=4, help="builds at once (default 4)")
    p.add_argument("--commit", action="store_true")

    p = sub.add_parser("diff", help="diff a manifest between two commits of the data, or two manifest files")
    p.add_argument("old", help="<commit>:<path> or a file")
    p.add_argument("new", help="<commit>:<path> or a file")

    p = sub.add_parser("verify", help="check published files against the tags they claim")
    p.add_argument("--json", action="store_true", help="the full report as JSON")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--raw", action="store_true", help="write an input-bound raw verdict bundle without policy")
    mode.add_argument("--from", dest="results", type=Path, nargs="+", help="merge a complete set of --raw bundles")
    p.add_argument(
        "--summary", type=Path, help="compare blockers to the previous data report and write a short summary"
    )
    p.add_argument("--index-outcomes", type=Path, help="annotate this run with the index merge outcomes")
    p.add_argument("--status", type=Path, help="write completion JSON to a new file after successful analysis")
    p.add_argument("--markdown", type=Path, help="also write the report, in Markdown, to this file")
    p.add_argument(
        "--commit", action="store_true", help=f"write the report to the data root's {report.FILE}, and commit it"
    )
    p.add_argument(
        "--acknowledged",
        type=Path,
        default=Path("acknowledged.json"),
        help="the failures known and accepted (default: ./acknowledged.json)",
    )

    p = sub.add_parser("check", help="validate the data root")
    p.add_argument(
        "--storage-only",
        action="store_true",
        help="validate observed JSON objects without interpreting their archive entries",
    )
    p.add_argument(
        "--incremental",
        action="store_true",
        help="only parse changes and dependencies since a trusted --against commit",
    )
    p.add_argument("--against", help="also compare immutable facts with this local data commit")

    args = parser.parse_args(argv)
    root: Path = args.data.resolve()

    if args.command == "check":
        if args.incremental and not args.against:
            parser.error("check --incremental requires --against BASE")
        problems = check.check(
            root, storage_only=args.storage_only, changed_since=args.against if args.incremental else None
        )
        if args.against is not None:
            problems.extend(check.append_only(root, args.against))
        for problem in problems:
            print(problem, file=sys.stderr)
        print(f"check: {len(problems)} problem(s)")
        return 1 if problems else 0

    if args.command == "verify":
        if args.status is not None and (args.status.exists() or args.status.is_symlink()):
            parser.error("--status requires a new path; use a fresh file for each analysis")
        if args.raw and (
            args.index_outcomes or args.status or args.markdown or args.json or args.commit or args.summary
        ):
            parser.error("--raw produces a bundle, not a policy report")

    configured = sources.load(args.sources)

    if args.command == "observe":
        run = observe.observe(root, configured)
        print(run.summary())
        for line in run.notes + run.failures:
            print(line, file=sys.stderr)
        if args.commit:
            _commit(root, f"observe {datetime.now(UTC):%Y-%m-%d %H:%M}Z", run.notes + run.failures)
        return 1 if run.failures else 0

    if args.command == "index":
        if args.built is not None and args.plan is None:
            parser.error("index --from requires the original --plan")
        if args.plan is not None:
            chosen = _PLAN.validate_json(args.plan.read_bytes())
            if len({w.sha256 for w in chosen}) != len(chosen):
                parser.error("duplicate SHA-256 in index plan")
            problems = []
        else:
            candidates, problems = index.wanted(root, [s for s in configured if not args.source or s.id in args.source])
            for problem in problems:
                print(f"not indexed: {problem}", file=sys.stderr)
            chosen = index.missing(root, candidates, args.retry_unavailable)
        if args.built is not None:
            if args.dry_run:
                parser.error("index --from cannot be combined with --dry-run")
            written, problems = index.merge(root, args.built, chosen, outcomes=args.outcomes)
            print(f"index: {len(written)} written, {len(problems)} not")
            for problem in problems:
                print(f"index merge: {problem}", file=sys.stderr)
            if args.commit:
                _commit(root, f"index {len(written)} artifact(s)", problems)
            return 1 if problems else 0
        if args.dry_run:
            if args.json:
                print(_PLAN.dump_json(chosen, indent=2).decode())
            else:
                print(
                    f"index: {len(chosen)} artifact(s), {sum(w.size or 0 for w in chosen) / 2**30:.1f} GiB to download"
                )
                for w in chosen:
                    print(f"{w.sha256} {w.size or '?':>12} {w.url}")
            return 1 if problems else 0
        written, failed = index.build(
            root, chosen, args.jobs, lambda line: print(line, file=sys.stderr, flush=True), outcomes=args.outcomes
        )
        print(f"index: {len(written)} written, {len(failed)} not")
        for line in failed:
            print(line, file=sys.stderr)
        if args.commit:
            _commit(root, f"index {len(written)} artifact(s)", failed)
        return 0 if not failed and not problems else 1

    if args.command == "diff":

        def read(spec: str) -> bytes:
            return Path(spec).read_bytes() if Path(spec).is_file() else git.run(["-C", str(root), "show", spec])

        print(json.dumps(diff.diff(read(args.old), read(args.new), root), indent=2, sort_keys=True))
        return 0

    if args.command == "verify":
        try:
            if args.raw:
                sys.stdout.write(shards.dump(root, configured))
                return 0
            results = shards.load(root, configured, args.results) if args.results else verify.verify(root, configured)
        except ValueError as invalid:
            parser.error(str(invalid))
        unmatched = verify.acknowledge(results, sources.load_acknowledged(args.acknowledged, configured))
        # Never persist run-specific failure information in the data branch. The standalone report must
        # reproduce offline even after the short-lived index receipts are gone.
        recorded = report.markdown(results, configured, unmatched)
        if args.index_outcomes:
            outcomes = index.read_outcomes(args.index_outcomes)
            for _, result in results:
                for gap in result.unindexed:
                    state = outcomes.get(gap.sha256)
                    if state in ("fetch-failed", "index-failed", "missing", "invalid") and gap.state == "pending":
                        gap.state = state
        if args.json:
            sys.stdout.write(verify.to_json(results))
        else:
            for source_id, r in results:
                print(_summary(source_id, r))
        for line in unmatched:
            print(line, file=sys.stderr)
        blocking = report.blockers(results, unmatched)
        if args.summary is not None:
            old = root / report.FILE
            args.summary.write_text(report.summary(old.read_text() if old.is_file() else "", blocking))
        if args.markdown is not None:
            args.markdown.write_text(
                report.markdown(results, configured, unmatched) if args.index_outcomes else recorded
            )
        if args.commit:
            facts.write(root / report.FILE, recorded.encode())
            _commit(root, "provenance", [], [report.FILE], machine=args.json)
        if args.status is not None:
            facts.write(
                args.status,
                facts.dump({"blocking": len(blocking), "findings": blocking, "unmatched": unmatched}).encode(),
            )
        return 1 if blocking else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
