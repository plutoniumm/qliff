"""
python tools/browser_stdlib.py <Pyodide's python_stdlib.zip> <out>: the docs' copy of Pyodide's standard library,
only the modules in KEEP, to hold the browser's download under 10 MB. Its `_qliff_stdlib` makes a left-out module fail
by name.
"""

import ast
import sys
import zipfile
from pathlib import Path

# what the wasm tests and numpy import, and what Python 3.13's opcode, pathlib, pydoc and traceback need
KEEP = {
    "__future__", "_collections_abc", "_colorize", "_compat_pickle", "_compression", "_opcode_metadata", "_pyodide",
    "_pyrepl", "_sitebuiltins", "_sysconfigdata__emscripten_wasm32-emscripten", "_weakrefset", "abc", "argparse",
    "ast", "asyncio", "base64", "bisect", "bz2", "calendar", "codecs", "collections", "concurrent", "contextlib",
    "contextvars", "copy", "copyreg", "csv", "ctypes", "dataclasses", "datetime", "decimal", "difflib", "dis",
    "doctest", "email", "enum", "fileinput", "fnmatch", "fractions", "functools", "genericpath", "gettext", "glob",
    "gzip", "hashlib", "heapq", "hmac", "importlib", "inspect", "io", "ipaddress", "json", "keyword", "linecache",
    "locale", "logging", "multiprocessing", "ntpath", "numbers", "opcode", "operator", "os", "pathlib", "pickle",
    "pkgutil", "platform", "posixpath", "pprint", "pydoc", "pyodide", "queue", "quopri", "random", "re", "reprlib",
    "secrets", "selectors", "shutil", "signal", "site", "socket", "stat", "statistics", "string", "struct",
    "subprocess", "sysconfig", "tarfile", "tempfile", "textwrap", "threading", "timeit", "token", "tokenize",
    "traceback", "types", "typing", "unittest", "urllib", "warnings", "weakref", "xml", "zipfile", "zipimport",
}
# packages kept in part, by submodule: the encodings json and pickle read
PART = {
    "encodings": {
        "aliases", "ascii", "charmap", "cp437", "latin_1", "raw_unicode_escape", "unicode_escape", "utf_16",
        "utf_16_be", "utf_16_le", "utf_32", "utf_32_be", "utf_32_le", "utf_8", "utf_8_sig",
    }
}

STUB = '''"""The docs' Python leaves standard-library modules out (tools/browser_stdlib.py): importing one fails by name."""
import sys

LEFT_OUT = frozenset({names!r})


class LeftOut:
    @staticmethod
    def find_spec(name, path=None, target=None):
        top = name.partition(".")[0]
        if name in LEFT_OUT or top in LEFT_OUT:
            what = top if top in LEFT_OUT else name
            msg = (f"import {{name}}: the docs' browser Python leaves out the standard-library module {{what!r}} to stay "
                   f"under 10 MB; add it to KEEP (or PART) in tools/browser_stdlib.py and run ./do pyodide")
            if top not in LEFT_OUT:
                # a submodule of a package kept in part (an encoding): its importer swallows the error, so say it here
                print(msg, file=sys.stderr)
            raise ModuleNotFoundError(msg, name=name)


sys.meta_path.append(LeftOut)
'''


def module(path: str) -> str:
    # "json/decoder.py" -> "json.decoder", "json/__init__.py" -> "json"
    parts = path.removesuffix(".py").split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def kept(name: str) -> bool:
    top, _, sub = name.partition(".")
    if top in PART:
        return not sub or sub.partition(".")[0] in PART[top]
    return top in KEEP


def imports(root: Path) -> set[str]:
    out = set()
    for f in root.rglob("*.py"):
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node, ast.Import):
                out |= {a.name.partition(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                out.add(node.module.partition(".")[0])
    return out


def main(src: str, dst: str) -> None:
    zin = zipfile.ZipFile(src)
    names = {module(i.filename) for i in zin.infolist() if i.filename.endswith(".py")}
    tops = {n.partition(".")[0] for n in names}
    lacking = sorted((imports(Path(__file__).parent.parent / "qliff") & tops) - KEEP - set(PART))
    if lacking:
        sys.exit(f"tools/browser_stdlib.py: qliff imports {', '.join(lacking)}, which KEEP leaves out; add them to KEEP")
    out = sorted({n for n in names if not kept(n)})
    saved = 0
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for info in zin.infolist():
            if info.is_dir() or (info.filename.endswith(".py") and not kept(module(info.filename))):
                saved += info.compress_size
                continue
            zout.writestr(info.filename, zin.read(info))
        # a package left out whole by its top name, one kept in part by each submodule it lacks
        left = sorted({n.partition(".")[0] for n in out} - set(PART)) + [n for n in out if n.partition(".")[0] in PART]
        zout.writestr("_qliff_stdlib.py", STUB.format(names=left))
    print(f"{dst}: {len(out)} of {len(names)} modules left out, {saved} of {sum(i.compress_size for i in zin.infolist())} bytes")


if __name__ == "__main__":
    main(*sys.argv[1:3])
