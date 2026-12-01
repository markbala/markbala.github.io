"""Offline accessibility checks for published HTML.

These checks cover markup, not the browser accessibility tree or layout.
"""
import re
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {"proto", "jobs", "docs", ".git"}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Element:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag = tag
        self.attrs = dict(attrs)
        self.parent = parent
        self.children = []

    def text(self):
        if "hidden" in self.attrs or self.attrs.get("aria-hidden") == "true":
            return ""
        if self.tag in {"script", "style", "template"}:
            return ""
        if self.tag == "img":
            return self.attrs.get("alt") or ""
        return " ".join(
            child.text() if isinstance(child, Element) else child
            for child in self.children
        )

    def ancestors(self):
        node = self.parent
        while node:
            yield node
            node = node.parent


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path.relative_to(ROOT).as_posix()
        self.nodes = []
        self.current = Element("document")
        self.feed(path.read_text(encoding="utf-8"))
        self.close()
        self.ids = {n.attrs["id"]: n for n in self.nodes if n.attrs.get("id")}

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs, self.current)
        self.current.children.append(node)
        self.nodes.append(node)
        if tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        node = self.current
        while node.parent:
            if node.tag == tag:
                self.current = node.parent
                return
            node = node.parent

    def handle_data(self, data):
        self.current.children.append(data)

    def tags(self, *tags):
        return [n for n in self.nodes if n.tag in tags]

    def name(self, node):
        refs = (node.attrs.get("aria-labelledby") or "").split()
        if refs:
            return " ".join(self.ids[r].text() for r in refs if r in self.ids).strip()
        return (node.attrs.get("aria-label") or node.text()).strip()

    def links(self):
        return [n for n in self.tags("a") if "href" in n.attrs]


PAGES = [
    Page(path) for path in sorted(ROOT.rglob("*.html"))
    if not EXCLUDED.intersection(path.relative_to(ROOT).parts[:-1])
]
REDIRECTS = {
    "RPi-Midi-Controller.html", "RSS-reader.html", "assembling-a-3d-printer.html",
    "home-assistant-nanoclaw.html", "plotclock.html",
}

GENERIC_LINK_PAGES = {
    "index.html", "projects/pico-gate-controller.html",
    "projects/rpi-midi-controller.html", "projects/rss-reader.html",
    "projects/telegram-ethereum-bot.html",
}
MISSING_SKIP_PAGES = {
    "index.html", "projects/assembling-a-3d-printer.html",
    "projects/home-assistant-nanoclaw.html", "projects/pico-gate-controller.html",
    "projects/plotclock.html", "projects/rpi-midi-controller.html",
    "projects/rss-reader.html", "projects/telegram-ethereum-bot.html",
}


class TestAccessibility(unittest.TestCase):
    def check_pages(self, rule, paths=None):
        failures = []
        for page in PAGES:
            if paths is None or page.path in paths:
                failures.extend(f"{page.path}: {problem}" for problem in rule(page))
        self.assertEqual(failures, [])

    def landmarks(self, page):
        mains = [n for n in page.nodes if n.tag == "main" or n.attrs.get("role") == "main"]
        if len(mains) != 1:
            yield "expected one main landmark"
        for nav in page.tags("nav"):
            if not page.name(nav) or not (nav.attrs.get("aria-label") or nav.attrs.get("aria-labelledby")):
                yield "navigation needs a label"
        if len(page.tags("nav")) > 1:
            names = [page.name(n) for n in page.tags("nav")]
            if len(set(names)) != len(names):
                yield "navigation labels must distinguish landmarks"

    def headings(self, page):
        headings = page.tags("h1", "h2", "h3", "h4", "h5", "h6")
        levels = [int(n.tag[1]) for n in headings]
        if not levels or levels[0] != 1 or levels.count(1) != 1:
            yield "expected exactly one h1, first in heading order"
        if any(b > a + 1 for a, b in zip(levels, levels[1:])):
            yield f"skipped heading level: {levels}"
        if any(not page.name(n) for n in headings):
            yield "empty heading"

    def test_content_landmarks(self):
        self.check_pages(self.landmarks, {p.path for p in PAGES} - REDIRECTS)

    def test_content_headings(self):
        self.check_pages(self.headings, {p.path for p in PAGES} - REDIRECTS)

    @unittest.expectedFailure  # Page edit 1
    def test_redirect_landmarks(self):
        self.check_pages(self.landmarks, REDIRECTS)

    @unittest.expectedFailure  # Page edit 1
    def test_redirect_headings(self):
        self.check_pages(self.headings, REDIRECTS)

    def test_lang(self):
        for page in PAGES:
            with self.subTest(page=page.path):
                self.assertEqual(len(page.tags("html")), 1)
                self.assertRegex(page.tags("html")[0].attrs.get("lang") or "",
                                 r"^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*$")

    def test_image_alt(self):
        for page in PAGES:
            for image in page.tags("img"):
                with self.subTest(page=page.path, src=image.attrs.get("src")):
                    self.assertIsNotNone(image.attrs.get("alt"))

    def test_links_have_names(self):
        for page in PAGES:
            for link in page.links():
                with self.subTest(page=page.path, href=link.attrs.get("href")):
                    self.assertTrue(page.name(link))

    def specific_link_names(self, paths):
        generic = {"click here", "here", "read more", "more", "learn more",
                   "source on github", "work"}
        self.check_pages(lambda p: [
            f"generic link: {p.name(n)!r} ({n.attrs['href']})"
            for n in p.links()
            if re.sub(r"[^\w\s]", "", p.name(n)).strip().lower() in generic
        ], paths)

    def test_specific_link_names(self):
        self.specific_link_names({p.path for p in PAGES} - GENERIC_LINK_PAGES)

    @unittest.expectedFailure  # Page edit 2
    def test_known_generic_link_names(self):
        self.specific_link_names(GENERIC_LINK_PAGES)

    def test_form_control_labels(self):
        for page in PAGES:
            for control in page.tags("input", "select", "textarea", "button"):
                a = control.attrs
                kind = (a.get("type") or "").lower()
                if control.tag == "input" and kind == "hidden":
                    continue
                labels = [n for n in page.tags("label") if
                          (a.get("id") and n.attrs.get("for") == a["id"])
                          or n in control.ancestors()]
                name = a.get("aria-label") or (
                    page.name(control) if a.get("aria-labelledby") else ""
                ) or " ".join(n.text() for n in labels)
                if control.tag == "button":
                    name = name or control.text()
                if control.tag == "input" and kind in {"submit", "reset", "button", "image"}:
                    name = name or a.get("value") or a.get("alt") or (
                        kind if kind in {"submit", "reset"} else ""
                    )
                with self.subTest(page=page.path, control=a):
                    self.assertTrue(name.strip(), "unlabelled control")

    def skip_link(self, paths):
        def rule(page):
            links = page.links()
            if len(links) <= 1 and page.path in REDIRECTS:
                return
            target = page.ids.get(links[0].attrs["href"][1:]) if (
                links and links[0].attrs["href"].startswith("#")
            ) else None
            if not (target and (target.tag == "main" or target.attrs.get("role") == "main")
                    and "skip" in page.name(links[0]).lower()):
                yield "first link must skip to the main landmark"
        self.check_pages(rule, paths)

    def test_skip_link(self):
        self.skip_link({p.path for p in PAGES} - MISSING_SKIP_PAGES)

    @unittest.expectedFailure  # Page edit 3
    def test_known_missing_skip_link(self):
        self.skip_link(MISSING_SKIP_PAGES)

    def test_aria(self):
        references = {"aria-labelledby", "aria-describedby", "aria-controls",
                      "aria-owns", "aria-activedescendant", "aria-details", "aria-errormessage"}
        for page in PAGES:
            for node in page.nodes:
                with self.subTest(page=page.path, tag=node.tag, attrs=node.attrs):
                    for attr in references & node.attrs.keys():
                        refs = (node.attrs[attr] or "").split()
                        self.assertTrue(refs)
                        self.assertTrue(all(ref in page.ids for ref in refs))
                    if "aria-label" in node.attrs:
                        self.assertTrue((node.attrs["aria-label"] or "").strip())
                    if "aria-hidden" in node.attrs:
                        self.assertIn(node.attrs["aria-hidden"], {"true", "false"})
                    focusable = node.tag in {"button", "input", "select", "textarea"} or (
                        node.tag == "a" and "href" in node.attrs
                    ) or "tabindex" in node.attrs
                    if focusable and not (node.tag == "input" and node.attrs.get("type") == "hidden"):
                        self.assertFalse(any(n.attrs.get("aria-hidden") == "true"
                                             for n in [node, *node.ancestors()]))

    def test_unique_ids(self):
        for page in PAGES:
            ids = Counter(n.attrs["id"] for n in page.nodes if "id" in n.attrs)
            with self.subTest(page=page.path):
                self.assertTrue(all(value and count == 1 for value, count in ids.items()))


if __name__ == "__main__":
    unittest.main()
