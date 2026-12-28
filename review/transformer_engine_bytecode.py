"""One-off offline evidence check for the Transformer Engine 2.22.0 sdists, not a verification exception.

Use CPython 3.10.20 -I -S, passing a data checkout and a directory holding the two original archives.
Compile only source that matches the tagged tree. Never import, unmarshal or execute the distributed code.
"""

import hashlib
import importlib.util
import json
import marshal
import sys
import tarfile
import types
from pathlib import Path

COMMIT = "25c42352271bbd5e5d9751ff0b7ff4a14cd109cc"


def strings(obj):
    if isinstance(obj, types.CodeType):
        for field in (
            obj.co_consts,
            obj.co_names,
            obj.co_varnames,
            obj.co_freevars,
            obj.co_cellvars,
            obj.co_name,
            obj.co_filename,
        ):
            yield from strings(field)
    elif isinstance(obj, (tuple, frozenset)):
        for item in obj:
            yield from strings(item)
    elif isinstance(obj, str):
        yield obj


def has_ref(s, data):
    # CPython 3.10 marshal: TYPE_SHORT_ASCII_INTERNED with FLAG_REF and a one-byte length.
    return s.isascii() and len(s) < 256 and b"\xda" + bytes([len(s)]) + s.encode() in data


def compare(data, source, filename, mtime):
    code = compile(source, filename, "exec", dont_inherit=True, optimize=0)
    header = importlib.util.MAGIC_NUMBER + bytes(4) + mtime.to_bytes(4, "little") + len(source).to_bytes(4, "little")
    original = header + marshal.dumps(code)
    if original == data:
        return True, 0
    # CPython consults reference counts when serializing strings. Use the shipped bytes only to select
    # names to retain; do not patch, discard or normalize any byte of the final comparison.
    keep = [s for s in strings(code) if has_ref(s, data) and not has_ref(s, original)]
    return header + marshal.dumps(code) == data, len(keep)


def review(root, archives):
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 10) or not __debug__:
        raise SystemExit("Use CPython 3.10 without -O")
    tree = root / "github/NVIDIA/TransformerEngine/trees" / COMMIT
    tagged = {line.split("\t")[1]: line.split("\t")[0].split()[2] for line in tree.read_text().splitlines()}
    for kind, framework in [("torch", "pytorch"), ("jax", "jax")]:
        path = archives / f"transformer_engine_{kind}-2.22.0.tar.gz"
        record = json.loads((root / f"pypi/transformer-engine-{kind}.json").read_bytes())[path.name]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        with tarfile.open(path, "r:gz") as archive:
            files = [m for m in archive if m.name.endswith(".pyc")]
            assert len(files) == 5
            for member in files:
                source = archive.getmember(member.name.replace("/__pycache__/", "/").replace(".cpython-310.pyc", ".py"))
                assert member.isfile() and source.isfile()
                data = archive.extractfile(member).read()
                content = archive.extractfile(source).read()
                rel = source.name.split("/", 1)[1]
                assert hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest() == tagged[rel]
                prefix = f"transformer_engine/{framework}/" if rel == f"build_tools/{framework}.py" else ""
                filename = "/TransformerEngine/" + prefix + rel
                mtime = int(source.mtime)
                match, held = compare(data, content, filename, mtime)
                assert match, member.name
                assert not compare(data, content + b"\nx = 1\n", filename, mtime)[0]
                assert not compare(data, content, filename + ".other", mtime)[0]
                changed = bytearray(data)
                changed[45] ^= 1
                assert not compare(bytes(changed), content, filename, mtime)[0]
                print(kind, rel, "matched; additional string references:", held)


if __name__ == "__main__":
    review(Path(sys.argv[1]), Path(sys.argv[2]))
