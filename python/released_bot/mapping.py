"""Learn directory relocation rules from suffixes and content, without using project policy."""

import collections
import re
from dataclasses import dataclass

from . import indexer

LICENSES = re.compile(rb"^[^/]+\.dist-info/licenses/(.+)$")


def match_content(entry: indexer.Entry, theirs: indexer.Entry, patchable: bool = False) -> str | None:
    """How an artifact's file equals the tag's, if it does: as it is, with CRLF made LF, or (where delvewheel patches)
    without delvewheel's patch; or, for a tag's followed symlink, as the link itself."""
    if theirs.blob == entry.blob or entry.blob in theirs.alt:
        return "same"
    if theirs.blob == entry.lf:
        return "crlf"
    if patchable and theirs.blob in entry.alt:
        return "delvewheel"
    return None


Rule = tuple[int, bytes]  # drop this many leading components, then prefix this


@dataclass
class Rules:
    by_path: dict[bytes, Rule]  # each artifact path that has a rule
    shown: dict[bytes, Rule]  # for the report: the outermost directory each rule applies to ("" for files at the top)
    by_suffix: dict[bytes, list[bytes]]  # every path of the tree, by each of its suffixes


def mapped_path(path: bytes, rule: Rule) -> bytes:
    k, prefix = rule
    return prefix + b"/".join(path.split(b"/")[k:])


def parents(path: bytes) -> list[bytes]:
    """The directories a path is under, outermost first, each ending in "/"; a file at the top is in the group ""."""
    parts = path.split(b"/")[:-1]
    return [b"/".join(parts[: i + 1]) + b"/" for i in range(len(parts))] or [b""]


def _parent(group: bytes) -> bytes | None:
    return group[: group.rstrip(b"/").rfind(b"/") + 1] if group.count(b"/") > 1 else None


def learn_rules(files: dict[bytes, indexer.Entry], tree: dict[bytes, indexer.Entry]) -> Rules:
    by_suffix: dict[bytes, list[bytes]] = collections.defaultdict(list)
    for t in tree:
        parts = t.split(b"/")
        for i in range(len(parts)):
            by_suffix[b"/".join(parts[i:])].append(t)
    # A license copied in says nothing about where the package's files come from.
    paths = [p for p in files if not LICENSES.match(p)]
    # A vote weighs as many path components as it matched, so one file matched by its full path outweighs several
    # matched only by their name (__init__.py); and twice that for a candidate with the very same content, so a name
    # two places have (setup.py at the root and in a subproject) goes where the file is.
    below: dict[bytes, collections.Counter[Rule]] = collections.defaultdict(collections.Counter)  # every file under
    direct: dict[bytes, collections.Counter[Rule]] = collections.defaultdict(collections.Counter)  # files right in it
    for path in paths:
        groups, parts = parents(path), path.split(b"/")
        for k in range(len(parts)):
            suffix = b"/".join(parts[k:])
            if suffix in by_suffix:  # the longest suffix the tree has: the most specific evidence
                candidates = by_suffix[suffix]
                if k > 1 and len(parts) - k <= 2 and parts[-1] in (b"__init__.py", b"__init__.pyi", b"py.typed"):
                    # A package marker under a common directory name cannot establish a relocation on its own.
                    candidates = []
                elif k > 1 and k == len(parts) - 1:
                    # A shared basename alone cannot relocate a nested file to an unrelated directory.
                    matches = [t for t in candidates if match_content(files[path], tree[t])]
                    candidates = matches if len(matches) == 1 else []
                for candidate in candidates:
                    weight = (len(parts) - k) * (2 if match_content(files[path], tree[candidate]) else 1)
                    rule = (k, candidate[: len(candidate) - len(suffix)])
                    direct[groups[-1]][rule] += weight
                    for group in groups:
                        below[group][rule] += weight
                break

    def order(r: Rule) -> tuple[int, int, bytes]:
        return (r[0], len(r[1]), r[1])  # on a tie: fewest components dropped, then the shortest prefix

    # Top down, each directory's context is the rule most files under it vote for, unless its parent's explains as many.
    # The files right in a directory take the rule most of them vote for; on a tie, the context's, if it is among those.
    context: dict[bytes, Rule | None] = {}
    here: dict[bytes, Rule | None] = {}
    ordered = sorted({g for p in paths for g in parents(p)}, key=lambda g: (g.count(b"/"), g))
    for group in ordered:
        parent = _parent(group)
        inherited = context.get(parent) if parent is not None else None
        votes, mine = below[group], direct[group]
        own = min(votes, key=lambda r: (-votes[r], *order(r)), default=None)
        better = own is not None and (inherited is None or votes[own] > votes[inherited])
        context[group] = own if better else inherited
        here[group] = min(mine, key=lambda r: (-mine[r], r != context[group], *order(r)), default=context[group])
    by_path = {p: rule for p in paths if (rule := here[parents(p)[-1]]) is not None}
    # Each rule in use, shown at the outermost directory it covers: up while the parent's context is the same rule and
    # the parent's own files (if any) use it too.
    shown: dict[bytes, Rule] = {}
    for group in ordered:
        rule = here[group]
        if rule is None or not direct[group]:
            continue
        top = group
        while (up := _parent(top)) is not None and context[up] == rule and (not direct[up] or here[up] == rule):
            top = up
        shown.setdefault(top, rule)
    return Rules(by_path, shown, by_suffix)


def describe(group: bytes, rule: Rule) -> str:
    """Where a directory's files go, for the report."""
    k, prefix = rule
    if k <= group.count(b"/"):  # the directory itself maps somewhere (for the top level, k = 0: the prefix)
        return mapped_path(group + b"_", rule)[:-1].decode(errors="replace")
    return f"{prefix.decode(errors='replace')} (in place of its first {k} path components)"
