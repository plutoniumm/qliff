"""The docs links that end qliff's messages (`qliff._util.see`): each names a page of docs/ and a heading on it, read offline."""

import json
import re
import unicodedata
import unittest
from pathlib import Path

from qliff import __version__
from qliff._util import DOCS, see
from qliff.codes import surface
from qliff.decoders import tesseract
from qliff.noise import Depolarize

from ..harness import Case

ROOT = Path(__file__).parents[2]
CALL = re.compile(r"""\bsee\(\s*(["'])([^"']*)\1\s*\)""")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")


def slug(text: str) -> str:
    """A heading's anchor, by VitePress 1.6's slugify (its rControl, rSpecial and rCombining)."""
    s = re.sub(r"[̀-ͯ]", "", unicodedata.normalize("NFKD", text))
    s = re.sub(r"[\u0000-\u001f]", "", s)
    s = re.sub(r"""[\s~`!@#$%^&*()\-_+=\[\]{}|\\;:"'“”‘’<>,.?/]+""", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")

    return re.sub(r"^(\d)", r"_\1", s).lower()


def anchors(page: Path) -> set:
    """The anchors of a page's headings outside code fences, a repeated one numbered as markdown-it-anchor does."""
    out, fence = set(), None
    for line in page.read_text().splitlines():
        m = FENCE.match(line)
        if m:
            fence = None if fence and m.group(1).startswith(fence) else fence or m.group(1)
            continue
        h = None if fence else HEADING.match(line)
        if h is None:
            continue
        text = h.group(1)
        own = re.search(r"\{#([^}]+)\}$", text)
        if own:
            out.add(own.group(1))
            continue
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text.replace("`", ""))
        s, i = slug(text), 1
        while s in out:
            s, i = f"{slug(text)}-{i}", i + 1
        out.add(s)

    return out


def calls() -> list:
    """Every see("page#anchor") in qliff/, as (file:line, page#anchor)."""
    out = []
    for f in sorted((ROOT / "qliff").rglob("*.py")):
        for n, line in enumerate(f.read_text().splitlines(), 1):
            out += [(f"{f.relative_to(ROOT)}:{n}", m.group(2)) for m in CALL.finditer(line)]

    return out


class Links(Case):
    def test_pages_and_anchors(self):
        """Every see() names a page of docs/ and an anchor of one of its headings."""
        found = calls()
        self.assertGreater(len(found), 50)
        for where, page in found:
            with self.subTest(where=where, page=page):
                path, _, anchor = page.partition("#")
                md = ROOT / "docs" / f"{path}.md"
                self.assertTrue(md.is_file(), f"{where}: docs/{path}.md is not a page")
                self.assertIn(
                    anchor,
                    anchors(md),
                    f"{where}: docs/{path}.md has no heading #{anchor}",
                )

    def test_one_place(self):
        """Each see() takes one literal page#anchor, and only qliff/_util.py names the site."""
        site = json.loads((ROOT / "docs" / "versions.json").read_text())["site"]
        for f in sorted((ROOT / "qliff").rglob("*.py")):
            text = f.read_text()
            with self.subTest(file=str(f.relative_to(ROOT))):
                if f.name != "_util.py":
                    self.assertNotIn(site.rstrip("/"), text)
                    self.assertEqual(len(re.findall(r"\bsee\(", text)), len(CALL.findall(text)))

    def test_link_form(self):
        """see() gives " See <site><major.minor>/<page>.html#<anchor>", the path the built site serves."""
        site = json.loads((ROOT / "docs" / "versions.json").read_text())["site"]
        version = ".".join(__version__.split(".")[:2])
        self.assertEqual(DOCS, f"{site}{version}/")
        self.assertEqual(see("devices#place-a-circuit"), f" See {site}{version}/devices.html#place-a-circuit")

    def test_refused_map(self):
        """A built-in decoder that refuses a map ends its error with the decoder limits link."""
        shots = surface(3).memory(2).noise(Depolarize(0.01)).sample(10, seed=1)

        def check(basis):
            with self.assertRaises(ValueError) as got:
                tesseract(shots[basis], prior=shots[basis].dem.graphlike())
            self.assertTrue(
                str(got.exception).endswith(see("decoders#know-each-decoder-s-limits")),
                str(got.exception),
            )

        self.both(check)


if __name__ == "__main__":
    unittest.main()
