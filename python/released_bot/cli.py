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

from . import check, diff, facts, git, index, observe, report, sources, verify

_PLAN: TypeAdapter[list[index.Wanted]] = TypeAdapter(list[index.Wanted])


def _commit(root: Path, subject: str, notes: list[str], only: list[str] = git.DATA_PATHS) -> None:
    revision = os.environ.get("RELEASED_BOT_REVISION")
    changed = git.commit(root, subject, notes + ([f"tool: {revision}"] if revision else []), only)
    print(f"committed {len(changed)} changed file(s)" if changed else "nothing to commit")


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
                ("disagree", len(r.disagreements)),
                ("release problem(s)", len(r.problems)),
                ("unshipped (not checked)", sum(len(a.unshipped) for a in r.artifacts)),
            )
            if n
        ]
    )
    if r.verdict == "no-repo" or r.commit is None:
        counts = f"{len(r.artifacts)} artifact(s) agree on {r.shared} shared file(s)" + (
            f", {len(r.problems)} release problem(s)" if r.problems else ""
        )
    note = f" (acknowledged: {r.acknowledged})" if r.acknowledged else ""
    if r.known_behavior and not r.acknowledged:
        note = f" (known behavior: {r.known_behavior})"
    lines = [
        f"{source_id} {r.version} [{r.tag} {r.commit[:10] if r.commit else '-'}]: {r.verdict.upper()} {counts}{note}"
    ]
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
    p.add_argument("--from", dest="built", type=Path, help="write the indexes another data root holds instead")
    p.add_argument("--jobs", type=int, default=4, help="builds at once (default 4)")
    p.add_argument("--commit", action="store_true")

    p = sub.add_parser("diff", help="diff a manifest between two commits of the data, or two manifest files")
    p.add_argument("old", help="<commit>:<path> or a file")
    p.add_argument("new", help="<commit>:<path> or a file")

    p = sub.add_parser("verify", help="check published files against the tags they claim")
    p.add_argument("--json", action="store_true", help="the full report as JSON")
    p.add_argument("--raw", action="store_true", help="the results as JSON, nothing acknowledged, exit 0")
    p.add_argument("--from", dest="results", type=Path, nargs="+", help="results --raw wrote, instead of verifying")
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

    sub.add_parser("check", help="validate the data root")

    args = parser.parse_args(argv)
    root: Path = args.data.resolve()

    if args.command == "check":
        problems = check.check(root)
        for problem in problems:
            print(problem, file=sys.stderr)
        print(f"check: {len(problems)} problem(s)")
        return 1 if problems else 0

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
        if args.built is not None:
            written, problems = index.merge(root, args.built)
            print(f"index: {len(written)} written, {len(problems)} not")
            for problem in problems:
                print(f"not written: {problem}", file=sys.stderr)
            if args.commit:
                _commit(root, f"index {len(written)} artifact(s)", problems)
            return 1 if problems else 0
        if args.plan is not None:
            chosen, problems = _PLAN.validate_json(args.plan.read_bytes()), []
        else:
            candidates, problems = index.wanted(root, [s for s in configured if not args.source or s.id in args.source])
            for problem in problems:  # left out, and the run fails; everything else is still indexed
                print(f"not indexed: {problem}", file=sys.stderr)
            chosen = index.missing(root, candidates, args.retry_unavailable)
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
        written, failed = index.build(root, chosen, args.jobs, lambda line: print(line, file=sys.stderr, flush=True))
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
        if args.raw:
            sys.stdout.write(verify.to_json(verify.verify(root, configured)))
            return 0
        if args.results:
            order = {s.id: n for n, s in enumerate(configured)}
            loaded = [r for path in args.results for r in verify.from_json(path.read_text())]
            results = sorted(loaded, key=lambda r: (order.get(r[0], len(order)), r[0]))
        else:
            results = verify.verify(root, configured)
        unmatched = verify.acknowledge(results, sources.load_acknowledged(args.acknowledged, configured))
        if args.json:
            sys.stdout.write(verify.to_json(results))
        else:
            for source_id, r in results:
                print(_summary(source_id, r))
        for line in unmatched:
            print(line, file=sys.stderr)
        text = report.markdown(results, configured, unmatched)
        if args.markdown is not None:
            args.markdown.write_text(text)
        if args.commit:
            facts.write(root / report.FILE, text.encode())
            _commit(root, "provenance", [], [report.FILE])
        bad = sum(verify.fails(r) for _, r in results)
        return 1 if bad or unmatched else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
