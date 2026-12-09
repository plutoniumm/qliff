"""
python tools/browser_wheel.py <wheel> <out>: the docs' smaller copy of a Pyodide wheel, without docstrings, comments,
JSON whitespace or a long description. The wheel for PyPI is the input, untouched.
"""

import ast
import base64
import hashlib
import json
import sys
import zipfile


def strip(source: str, name: str) -> str:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                node.body = node.body[1:] or [ast.Pass()]
    out = ast.unparse(tree) + "\n"
    compile(out, name, "exec")
    return out


def main(src: str, dst: str) -> None:
    record, rows = None, []
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for info in zin.infolist():
            name, data = info.filename, zin.read(info)
            if name.endswith(".dist-info/RECORD"):
                record = name
                continue
            if name.endswith(".py"):
                data = strip(data.decode(), name).encode()
            elif name.endswith(".json"):
                data = json.dumps(json.loads(data), separators=(",", ":")).encode()
            elif name.endswith(".dist-info/METADATA"):
                data = data.split(b"\n\n", 1)[0] + b"\n"
            zout.writestr(name, data)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            rows.append(f"{name},sha256={digest},{len(data)}")
        zout.writestr(record, "\n".join([*rows, f"{record},,"]) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
