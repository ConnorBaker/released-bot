"""released-bot <command>: observe upstream into a data root (a checkout of the data branch), index artifacts, diff
manifests, verify provenance, check the data. Commands that change data take --commit, which commits the change as one
commit whose body names each changed file."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from . import check, diff, git, index, observe, sources, verify


def _commit(root: Path, subject: str, notes: list[str]) -> None:
    revision = os.environ.get("RELEASED_BOT_REVISION")
    changed = git.commit(root, subject, notes + ([f"tool: {revision}"] if revision else []))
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
    p.add_argument("--since", help="only artifacts first named after this commit of the data (first sight)")
    p.add_argument("--source", action="append", default=[], help="only this source (repeatable)")
    p.add_argument("--max-bytes", type=int, help="stop once the artifacts chosen would download this much")
    p.add_argument(
        "--batch-bytes", type=int, default=8 << 30, help="build at most this much download at once (default 8 GiB)"
    )
    p.add_argument("--dry-run", action="store_true", help="list what would be indexed")
    p.add_argument("--commit", action="store_true")

    p = sub.add_parser("diff", help="diff a manifest between two commits of the data, or two manifest files")
    p.add_argument("old", help="<commit>:<path> or a file")
    p.add_argument("new", help="<commit>:<path> or a file")

    p = sub.add_parser("verify", help="check published files against the tags they claim")
    p.add_argument("--json", action="store_true", help="the full report as JSON")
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
        candidates, problems = index.wanted(root, [s for s in configured if not args.source or s.id in args.source])
        for problem in problems:  # left out, and the run fails; everything else is still indexed
            print(f"not indexed: {problem}", file=sys.stderr)
        if args.since is not None:
            candidates = index.introduced_since(root, args.since, candidates)
        chosen = index.budget(index.missing(root, candidates), args.max_bytes)
        total = sum(w.size or 0 for w in chosen)
        print(f"index: {len(chosen)} artifact(s), {total / 2**30:.1f} GiB to download")
        if args.dry_run:
            for w in chosen:
                print(f"{w.sha256} {w.size or '?':>12} {w.url}")
            return 1 if problems else 0
        # In batches of bounded size, each written (and, with --commit, committed) before the next is built: a
        # builder's store then holds one batch's archives at a time, and what a batch built is kept whatever a later
        # batch does.
        written: list[str] = []
        for batch in index.batches(chosen, args.batch_bytes):
            try:
                done, errors = index.build(root, batch)
            except Exception as error:  # noqa: BLE001  # isolation: a batch that cannot even be evaluated is its own
                done, errors = [], f"{type(error).__name__}: {error}"
            written += done
            print(f"index: batch of {len(batch)}: {len(done)} written")
            if errors:
                print(errors, file=sys.stderr)
            if args.commit and done:
                missed = len(batch) - len(done)
                _commit(root, f"index {len(done)} artifact(s)", [f"failed: {missed} artifact(s)"] if missed else [])
        failed = len(chosen) - len(written)
        print(f"index: {len(written)} written, {failed} failed")
        return 0 if failed == 0 and not problems else 1

    if args.command == "diff":

        def read(spec: str) -> bytes:
            return Path(spec).read_bytes() if Path(spec).is_file() else git.run(["-C", str(root), "show", spec])

        print(json.dumps(diff.diff(read(args.old), read(args.new), root), indent=2, sort_keys=True))
        return 0

    if args.command == "verify":
        results = verify.verify(root, configured)
        unmatched = verify.acknowledge(results, sources.load_acknowledged(args.acknowledged, configured))
        if args.json:
            print(json.dumps([{"source": s, **asdict(r)} for s, r in results], indent=2, sort_keys=True))
        else:
            for source_id, r in results:
                print(_summary(source_id, r))
        for line in unmatched:
            print(line, file=sys.stderr)
        bad = sum(
            (r.verdict not in verify.GOOD and r.acknowledged is None) or r.stale_acknowledgment is not None
            for _, r in results
        )
        return 1 if bad or unmatched else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
