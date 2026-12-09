"""Write docs/api/<module>.md and docs/api/sidebar.json from qliff's docstrings, statically with griffe (nothing is imported)."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import griffe

DOCS = Path(__file__).resolve().parents[1]
ROOT = DOCS.parent
OUT = DOCS / "api"
DEAD = {"qec"}  # the 0.5 package, removed in 1.0
REF = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
BLOB = f"https://github.com/plutoniumm/qliff/blob/{REF or 'main'}/"


def public(name):
    return not name.startswith("_")


def names(mod):
    """The module's `__all__`, else its public names defined in it or below it."""
    if mod.exports is not None:
        return [str(n) for n in mod.exports]
    return [
        n for n, m in mod.members.items() if public(n) and (not m.is_alias or m.target_path.startswith(mod.path + "."))
    ]


def escape(text):
    # a bare `<` opens a tag in the Vue template; code spans keep theirs (`{{` is covered by the page's v-pre)
    parts = re.split(r"(```[\s\S]*?```|`[^`\n]*`)", text)
    return "".join(p if i % 2 else p.replace("<", "\\<") for i, p in enumerate(parts))


def doc(obj):
    return escape(obj.docstring.value) if obj.docstring else ""


def source(obj):
    path = Path(obj.filepath).resolve().relative_to(ROOT)
    lines = f"#L{obj.lineno}-L{obj.endlineno}" if obj.lineno and not obj.is_module else ""
    return f"[source]({BLOB}{path}{lines})"


def signature(obj, name):
    if obj.is_class:
        return "class " + obj.signature(name=name)
    if obj.is_function and "property" not in obj.labels:
        return "def " + obj.signature(name=name)
    ann = obj.returns if obj.is_function else obj.annotation
    value = "" if obj.is_function or obj.value is None else f" = {obj.value}"
    return f"{name}{f': {ann}' if ann else ''}{value[:100]}"


def render(obj, level, name):
    out = [
        f"{'#' * level} {name} {{#{name.replace('.', '-')}}}",
        "",
        "```python",
        signature(obj, name),
        "```",
        "",
    ]
    if obj.is_class and obj.bases:
        out += ["Bases: " + ", ".join(f"`{b}`" for b in obj.bases), ""]
    out += [doc(obj), "", source(obj), ""]
    if obj.is_class:
        for n, m in obj.members.items():
            if public(n) and not m.is_alias and not m.is_module:
                out += render(m, min(level + 1, 6), f"{name}.{n}")
    return out


def target(mod, name):
    try:
        t = mod[name].final_target if mod[name].is_alias else mod[name]
        # `from .surface import surface`: at run time the name is the function, not its submodule
        if t.is_module and t.path.startswith(mod.path + ".") and name in t.members:
            t = t[name].final_target if t[name].is_alias else t[name]
        return t
    except (KeyError, griffe.AliasResolutionError, griffe.CyclicAliasError) as e:
        print(f"api: skipped {mod.path}.{name} ({type(e).__name__})", file=sys.stderr)


def page(mod, pages):
    """One module's markdown: its exports, linking those another page owns."""
    out = [
        "---",
        "outline: [2, 3]",
        "---",
        "",
        f"# {mod.path}",
        "",
        "<div v-pre>",
        "",
        doc(mod),
        "",
        source(mod),
        "",
    ]
    for n in names(mod):
        t = target(mod, n)
        if t is None:
            continue
        where = (t.path if t.is_module else t.module.path) + "."
        home = max((p for p in pages if where.startswith(p + ".")), key=len, default=None)
        if home is not None and home != mod.path:
            first = doc(t).split("\n\n")[0].replace("\n", " ")
            out += [
                f"- [`{n}`](./{pages[home]}{'' if t.is_module else '#' + n}){': ' + first if first else ''}",
                "",
            ]
        elif not t.is_module:
            out += render(t, 2, n)
    return "\n".join(out + ["</div>", ""])


def main():
    pkg = griffe.load("qliff", search_paths=[ROOT], allow_inspection=False)
    mods = [pkg] + [m for n, m in pkg.modules.items() if public(n) and n not in DEAD]
    # a module a page exports (codes.surgery, ...) or a public subpackage (forensics.rewrite) gets a page
    for m in mods:
        subs = [target(m, n) for n in names(m)]
        subs += [
            c for n, c in m.modules.items() if public(n) and n not in DEAD and Path(c.filepath).name == "__init__.py"
        ]
        for t in subs:
            if t is not None and t.is_module and t.path.startswith(m.path + ".") and t not in mods:
                mods.append(t)
    # a package's base module holds what you subclass to write your own (noise.base, codes.base, decoders.base)
    mods += [m.modules["base"] for m in list(mods) if "base" in m.modules and m.modules["base"].exports is not None]
    pages = {m.path: m.path.removeprefix("qliff.") for m in mods}
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for m in mods:
        (OUT / f"{pages[m.path]}.md").write_text(page(m, pages))
    items = [{"text": m.path, "link": f"/api/{pages[m.path]}"} for m in mods]
    (OUT / "sidebar.json").write_text(json.dumps([{"text": "API reference", "items": items}], indent=1))
    print(f"api: {len(mods)} pages")


if __name__ == "__main__":
    main()
