"""
`python tools/lint.py [--fix]` (`./do lint`): the house style black does not check, in qliff's and the tests' Python.
"""

import ast
import io
import re
import sys
import tokenize
import unittest
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

# (line, message, fix): fix maps the offending line to its replacement lines, or None.
Fix = Callable[[str], list[str]]
Finding = tuple[int, str, Fix | None]

_ASSERT_ATTRS = {"stateEqual", "matEqual"}
_DIVIDER_RE = re.compile(r"(.)\1{4,}")
# framework names (unittest, ast.NodeVisitor) and overrides of unittest's own methods skip the name-length rule
_HOOKS = ("test_", "visit_", "setUp", "tearDown")
_UNITTEST = {
    n for c in (unittest.TestCase, unittest.TestResult, unittest.TestSuite, unittest.TestLoader) for n in dir(c)
}
# an inline dict (of two keys or more) longer than this, braces included, goes one key per line
_INLINE = 40
_ESCAPE_RE = re.compile(r"(?<!\\)\\([nrtbfva])(?!\\)")
_IGNORE_RE = re.compile(r"\s*#\s*type:\s*ignore[^\n]*")
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)


def check_py(path: Path, fixes: bool = False) -> tuple[list[str], list[str]]:
    """
    (errors, messages) for one file. With `fixes`, fixable findings are applied (one
    edit per line per pass, reparsing between passes) and only the rest is reported.
    """
    src = path.read_text()
    fixed = 0
    msgs = []

    for _ in range(8 if fixes else 0):
        edits: dict[int, Fix] = {}
        for line, _msg, fix in findings(src):
            if fix is not None:
                edits.setdefault(line, fix)

        if not edits:
            break

        out = []
        for i, text in enumerate(src.splitlines(), 1):
            out.extend(edits[i](text) if i in edits else [text])

        src = "\n".join(out) + "\n"
        fixed += len(edits)

    if fixed:
        path.write_text(src)
        msgs.append(f"fixed  {path} ({fixed} line(s))")

    errs = sorted({f"{path}:{line}: {msg}" for line, msg, _fix in findings(src)})

    return errs, msgs


def findings(src: str) -> list[Finding]:
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return [(exc.lineno or 0, f"SyntaxError: {exc.msg}", None)]

    lines = src.splitlines()
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except tokenize.TokenError:
        toks = []

    return [
        *docstrings(tree, lines),
        *blank_lines(tree, lines),
        *assert_messages(tree),
        *dicts(tree, toks, lines),
        *comments(toks),
        *variable_names(tree),
    ]


def is_docstring(node) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def is_assert_call(node) -> bool:
    if isinstance(node, ast.Assert):
        return True

    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)):
        return False

    func = node.value.func
    attr = getattr(func, "attr", getattr(func, "id", None))
    if attr is None:
        return False

    camel = attr.startswith("assert") and (len(attr) <= 6 or attr[6].isupper())

    return camel or attr in _ASSERT_ATTRS


def _blank_before(text: str) -> list[str]:
    return ["", text]


def _insert(col: int, s: str) -> Fix:
    def fix(text: str) -> list[str]:
        return [text[:col] + s + text[col:]]

    return fix


def _split_docstring(q: str) -> Fix:
    def fix(text: str) -> list[str]:
        pad = text[: len(text) - len(text.lstrip())]
        inner = text.strip()[len(q) :]
        if inner.endswith(q):
            return [pad + q, pad + inner[: -len(q)].strip(), pad + q]

        return [pad + q, pad + inner.strip()]

    return fix


def _escape(text: str) -> list[str]:
    return [_ESCAPE_RE.sub(r"\\\\\1", text)]


def docstrings(tree, lines: list[str]):
    for node in ast.walk(tree):
        if not isinstance(node, _SCOPES) or not node.body:
            continue

        ds = node.body[0]
        if not is_docstring(ds):
            continue

        stripped = lines[ds.lineno - 1].lstrip()
        for q in ('"""', "'''"):
            if stripped.startswith(q):
                after = stripped[len(q) :].strip()
                if after and not after.startswith(q):
                    msg = f"Docstring text on same line as opening {q}"
                    yield ds.lineno, msg, _split_docstring(q)

                break

        for i in range(ds.lineno, ds.end_lineno + 1):
            for m in _ESCAPE_RE.finditer(lines[i - 1]):
                c = m.group(1)
                yield i, f"Docstring contains \\{c}; use \\\\{c} for literal", _escape


def _code(line: str) -> bool:
    s = line.strip()

    return bool(s) and not s.startswith("#")


def returns(tree, lines: list[str]):
    # a return after two or more lines of code in its block needs a blank line above it and its comments
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if not isinstance(block, list) or not block or not isinstance(block[0], ast.stmt):
                continue

            for k, stmt in enumerate(block):
                before = block[:k]
                if before and isinstance(node, _SCOPES) and is_docstring(before[0]):
                    before = before[1:]
                if not isinstance(stmt, ast.Return) or not before:
                    continue

                first = min([before[0].lineno] + [d.lineno for d in getattr(before[0], "decorator_list", [])])
                if sum(_code(lines[i - 1]) for i in range(first, stmt.lineno)) < 2:
                    continue

                top = stmt.lineno
                while top > 1 and lines[top - 2].strip().startswith("#"):
                    top -= 1
                if top > 1 and lines[top - 2].strip():
                    yield top, "Missing blank line before return", _blank_before


def blank_lines(tree, lines: list[str]):
    yield from returns(tree, lines)
    for node in ast.walk(tree):
        if is_assert_call(node):
            prev = lines[node.lineno - 2].strip() if node.lineno > 1 else ""
            exempt = prev.endswith((":", '"""', "'''")) or prev.startswith("#")
            if prev and not exempt:
                yield node.lineno, "Missing blank line before assert", _blank_before

        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        rets = sorted(
            (n for n in ast.walk(node) if isinstance(n, ast.Return)),
            key=lambda r: r.end_lineno,
        )
        for ret in rets[:-1]:
            end = ret.end_lineno
            nxt = lines[end].strip() if end < len(lines) else ""
            if nxt and not nxt.startswith(("else", "elif", "except", "finally")):
                msg = "Missing blank line after return in multi-return function"
                yield end + 1, msg, _blank_before


def assert_messages(tree):
    for node in ast.walk(tree):
        if not is_assert_call(node):
            continue

        if isinstance(node, ast.Assert):
            if node.msg is None:
                yield node.lineno, "assert missing failure message", None

            continue

        call = node.value
        last = call.args[-1] if call.args else None
        has_msg = (
            any(kw.arg == "msg" for kw in call.keywords)
            or isinstance(last, ast.JoinedStr)
            or (isinstance(last, ast.Constant) and isinstance(last.value, str))
        )
        if not has_msg:
            yield node.lineno, "assert missing msg= argument", None


def _col(lines: list[str], line: int, offset: int) -> int:
    # ast's column (UTF-8 bytes) as tokenize's (characters)
    return len(lines[line - 1].encode()[:offset].decode(errors="ignore"))


def dicts(tree, toks: list, lines: list[str]):
    skip = {
        tokenize.NEWLINE,
        tokenize.NL,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.COMMENT,
    }
    braces = {t.start: i for i, t in enumerate(toks) if t.type == tokenize.OP and t.string == "}"}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict) or not node.keys:
            continue

        end = _col(lines, node.end_lineno, node.end_col_offset)
        j = braces.get((node.end_lineno, end - 1), 0) - 1
        while j >= 0 and toks[j].type in skip:
            j -= 1

        if node.lineno == node.end_lineno:
            # past _INLINE characters a trailing comma makes black put one key a line
            size = end - _col(lines, node.lineno, node.col_offset)
            if len(node.keys) > 1 and size > _INLINE and None not in node.keys and j >= 0 and toks[j].string != ",":
                msg = f"Inline dict of {size} characters; one key per line"
                yield node.lineno, msg, _insert(toks[j].end[1], ",")

            continue

        if j >= 0 and toks[j].string != ",":
            msg = "Multi-line dict missing trailing comma after last entry"
            yield toks[j].end[0], msg, _insert(toks[j].end[1], ",")


def _cut_comment(col: int) -> Fix:
    def fix(text: str) -> list[str]:
        code = text[:col].rstrip()

        return [code] if code else []

    return fix


def _drop_ignore(text: str) -> list[str]:
    return [_IGNORE_RE.sub("", text).rstrip()]


def comments(toks: list):
    for tok in toks:
        line = tok.start[0]
        if tok.type == tokenize.OP and tok.string == ";":
            yield line, "Semicolon joining statements; split them", None

        if tok.type != tokenize.COMMENT:
            continue

        if _DIVIDER_RE.search(tok.string[1:]):
            yield line, "Divider comment; remove it", _cut_comment(tok.start[1])

        if "type: ignore" in tok.string:
            yield line, "type: ignore comment; fix the type error", _drop_ignore


def _word_count(name: str) -> int:
    core = name.strip("_")
    if not core:
        return 1

    expanded = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", core)

    return len([p for p in expanded.split("_") if p])


def variable_names(tree) -> list[Finding]:
    found: list[Finding] = []

    def long(name: str, line: int) -> None:
        if _word_count(name) > 2:
            found.append((line, f"'{name}' has more than 2 name components", None))

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.scopes: list[set[str]] = []

        def visit_FunctionDef(self, node):
            args = node.args
            params = {a.arg for a in args.args + args.posonlyargs + args.kwonlyargs}
            params |= {a.arg for a in (args.vararg, args.kwarg) if a}
            self.scopes.append(params)
            self.generic_visit(node)
            self.scopes.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, node):
            for child in node.body:
                method = isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                if method and not child.name.startswith(_HOOKS) and child.name not in _UNITTEST:
                    long(child.name, child.lineno)

            self.generic_visit(node)

        def visit_Name(self, node):
            stored = self.scopes and isinstance(node.ctx, ast.Store)
            fresh = node.id not in set().union(*self.scopes)
            if stored and fresh and not node.id.startswith(_HOOKS):
                long(node.id, node.lineno)

    Visitor().visit(tree)

    return found


ROOT = Path(__file__).parent.parent
# tests/harness.py is skipped: its docstrings feed the report tables
PY_FILES = [
    path
    for pattern in ("qliff/**/*.py", "tests/*.py", "tools/lint.py")
    for path in sorted(ROOT.glob(pattern))
    if path != ROOT / "tests" / "harness.py"
]

if __name__ == "__main__":
    with ProcessPoolExecutor() as ex:
        results = list(ex.map(check_py, PY_FILES, repeat("--fix" in sys.argv)))

    errors = sorted(e for errs, _msgs in results for e in errs)
    for _errs, msgs in results:
        for m in msgs:
            print(m)

    for e in errors:
        print(e)

    if errors:
        sys.exit(1)

    print(f"ok  {len(PY_FILES)} py")
