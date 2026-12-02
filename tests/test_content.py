"""Offline checks for metadata and build-log consistency."""

import json
import re
import unittest
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin

from test_site import ROOT, SITE, PAGES, expected_canonical, resolve


HOME = ROOT / "index.html"
COLLECTION = ROOT / "projects/index.html"
PROJECTS = {f: p for f, p in PAGES.items() if f not in (HOME, COLLECTION)}
MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()
MONTH_PATTERN = "|".join(MONTHS + [m[:3] for m in MONTHS])
VISIBLE_DATE = re.compile(
    rf"\b(?:(\d{{1,2}})\s+)?({MONTH_PATTERN})\s+(\d{{4}})\b"
)


class Content(HTMLParser):
    """Collect readable text and link labels without reading scripts or code."""

    def __init__(self, path):
        super().__init__()
        self.text = []
        self.links = []
        self.link = None
        self.ignored = []
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "code", "pre"}:
            self.ignored.append(tag)
        if tag == "a":
            self.link = (dict(attrs), [])

    def handle_endtag(self, tag):
        if self.ignored and tag == self.ignored[-1]:
            self.ignored.pop()
        if tag == "a" and self.link is not None:
            attrs, parts = self.link
            self.links.append((attrs, " ".join(" ".join(parts).split())))
            self.link = None

    def handle_data(self, data):
        if not self.ignored:
            self.text.append(data)
            if self.link is not None:
                self.link[1].append(data)

    def prose(self):
        return " ".join(" ".join(self.text).split())


def graph(page):
    return [node for block in page.jsonld for node in json.loads(block)["@graph"]]


def article(page):
    return next(node for node in graph(page) if node["@type"] == "TechArticle")


def objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from objects(child)


def dates_in(text):
    for day, month, year in VISIBLE_DATE.findall(text):
        number = next(i for i, m in enumerate(MONTHS, 1) if m.startswith(month))
        parsed = date(int(year), number, int(day or 1))
        yield parsed.isoformat() if day else parsed.isoformat()[:7]


def log_entries():
    return [
        (urljoin(expected_canonical(HOME), attrs["href"]), label)
        for attrs, label in Content(HOME).links
        if "entry" in attrs.get("class", "").split()
    ]


class TestContent(unittest.TestCase):
    def test_unique_titles_and_description_lengths(self):
        for key in ("title", "description", "og:description", "twitter:description"):
            seen = set()
            for path, page in PAGES.items():
                with self.subTest(page=path.name, field=key):
                    value = page.title if key == "title" else page.meta[key]
                    self.assertTrue(value.strip())
                    # Editorial range, not a search-engine requirement.
                    if key == "description":
                        self.assertTrue(100 <= len(value) <= 160, len(value))
                    normalised = " ".join(value.split()).casefold()
                    self.assertNotIn(normalised, seen)
                    seen.add(normalised)

    def test_canonical_and_social_tags(self):
        for path, page in PAGES.items():
            with self.subTest(page=path.name):
                meta = page.meta
                canonical = expected_canonical(path)
                self.assertEqual(
                    [link["href"] for link in page.links if link.get("rel") == "canonical"],
                    [canonical],
                )
                self.assertEqual(meta["og:url"], canonical)
                self.assertEqual(meta["og:title"], page.title)
                self.assertEqual(meta["og:type"], "website" if path not in PROJECTS else "article")
                self.assertEqual(meta["og:locale"], "en_SG")
                if path not in PROJECTS:
                    self.assertTrue(meta["og:image:alt"].strip())
                self.assertTrue(meta["og:site_name"].strip())
                self.assertEqual(meta["twitter:card"], "summary_large_image")
                self.assertIn(meta["twitter:title"], (page.title, page.title.split(" — ")[0]))
                self.assertEqual(meta["twitter:image"], meta["og:image"])
                self.assertTrue(meta["og:image"].startswith(SITE + "/"))
                self.assertTrue(resolve(path, meta["og:image"])[0].is_file())
                for dimension in ("width", "height"):
                    self.assertGreater(int(meta[f"og:image:{dimension}"]), 0)
                if path in PROJECTS:
                    self.assertEqual(meta["og:description"], meta["description"])
                    self.assertEqual(meta["twitter:description"], meta["description"])

    def test_open_graph_image_alt(self):
        for path, page in PROJECTS.items():
            self.assertTrue(page.meta.get("og:image:alt", "").strip(), path.name)

    def test_jsonld_ids_resolve(self):
        # Fragment identifiers can denote JSON-LD entities rather than HTML anchors.
        all_nodes = [node for page in PAGES.values() for node in objects(graph(page))]
        defined_ids = {
            node["@id"] for node in all_nodes
            if "@id" in node and len(node) > 1
        }
        for path, page in PAGES.items():
            for node in objects(graph(page)):
                if "@id" not in node:
                    continue
                identifier = node["@id"]
                with self.subTest(page=path.name, identifier=identifier):
                    self.assertTrue(identifier.startswith(SITE + "/"))
                    target, fragment = resolve(path, identifier)
                    self.assertTrue(target.is_file(), identifier)
                    if fragment:
                        self.assertTrue(
                            identifier in defined_ids or fragment in PAGES[target].ids,
                            identifier,
                        )

    def test_article_metadata_and_dates(self):
        for path, page in PROJECTS.items():
            with self.subTest(page=path.name):
                data = article(page)
                self.assertEqual(data["headline"], page.meta["twitter:title"])
                self.assertEqual(data["description"], page.meta["description"])
                published = data["datePublished"]
                self.assertRegex(published, r"^\d{4}-\d{2}(?:-\d{2})?$")
                date.fromisoformat(published if len(published) == 10 else published + "-01")
                visible = re.search(
                    r"\b(?:Published|Built)\s+(.+?)\s+By\b", Content(path).prose()
                )
                self.assertIsNotNone(visible, "missing visible date")
                self.assertIn(published, list(dates_in(visible.group(1))))

    def test_home_log_matches_files_and_jsonld_order(self):
        entries = log_entries()
        urls = [url for url, _ in entries]
        self.assertRegex(Content(HOME).prose(), rf"\b{len(urls):02d} entries\b")
        self.assertCountEqual(urls, [expected_canonical(path) for path in PROJECTS])
        items = next(node for node in graph(PAGES[HOME]) if node["@type"] == "ItemList")
        listed = items["itemListElement"]
        self.assertEqual([item["url"] for item in listed], urls)
        self.assertEqual([item["position"] for item in listed], list(range(1, len(urls) + 1)))
        paths = {expected_canonical(path): path for path in PROJECTS}
        for number, ((url, label), item) in enumerate(zip(entries, listed), 1):
            with self.subTest(url=url):
                self.assertTrue(label.startswith(f"{number:02d} "))
                data = article(PROJECTS[paths[url]])
                self.assertEqual(item["name"], data["headline"])
                self.assertIn(data["datePublished"][:7], list(dates_in(label[3:])))
        months = [article(PROJECTS[paths[url]])["datePublished"] for url in urls]
        self.assertEqual(months, sorted(months, reverse=True))

    def test_archive_entries_match_home(self):
        entries = [(urljoin(expected_canonical(COLLECTION), a["href"]), label)
                   for a, label in Content(COLLECTION).links
                   if "entry" in a.get("class", "").split()]
        self.assertEqual([url for url, _ in entries], [url for url, _ in log_entries()])
        for number, (_, label) in enumerate(entries, 1):
            self.assertTrue(label.startswith(f"{number:02d} "))

    def test_archive_metadata_matches_home(self):
        def metadata(path):
            return re.findall(r'<p class="yr">(.*?)</p>', path.read_text(encoding="utf-8"))
        self.assertEqual(len(metadata(HOME)), 7)
        self.assertEqual(metadata(COLLECTION), metadata(HOME))

    def test_next_in_log_targets_and_numbers(self):
        urls = [url for url, _ in log_entries()]
        titles = [title for level, title in PAGES[HOME].headings if level == 3]
        self.assertEqual(len(titles), len(urls))
        for number, url in enumerate(urls, 1):
            path = resolve(HOME, url)[0]
            with self.subTest(page=path.name):
                links = Content(path).links
                crumbs = [(a, t) for a, t in links if "crumb" in a.get("class", "").split()]
                self.assertEqual(len(crumbs), 1)
                self.assertTrue(crumbs[0][1].endswith(f"· {number:02d}"))
                self.assertEqual(resolve(path, crumbs[0][0]["href"]), (HOME, "projects"))
                previous = [(a, t) for a, t in links if "previous-link" in a.get("class", "").split()]
                self.assertEqual(len(previous), 1 if number > 1 else 0)
                if previous:
                    self.assertEqual(urljoin(url, previous[0][0]["href"]), urls[number - 2])
                next_links = [(a, t) for a, t in links if "next-link" in a.get("class", "").split()
                              and "previous-link" not in a.get("class", "").split()]
                self.assertEqual(len(next_links), 1)
                attrs, label = next_links[0]
                target = urljoin(url, attrs["href"])
                if number < len(urls):
                    self.assertEqual(target, urls[number])
                    self.assertTrue(label.startswith(
                        f"Next in the log · {number + 1:02d} {titles[number]}"
                    ))
                else:
                    self.assertEqual(resolve(path, attrs["href"]), (HOME, "projects"))
                    self.assertTrue(label.startswith("Back to the top"))

    def test_british_spelling(self):
        # A narrow list avoids flagging code, names and valid British variants.
        american = re.compile(
            r"\b(?:containeriz(?:e|ed|es|ing|ation)|summariz(?:e|ed|es|ing)|"
            r"customiz(?:e|ed|es|ing|able)|optimiz(?:e|ed|es|ing|ation)|"
            r"behavior(?:s)?|color(?:s|ed|ing)?|aluminum|fiber(?:s)?)\b",
            re.IGNORECASE,
        )
        findings = [
            (path.name, match.group())
            for path in PAGES
            for match in american.finditer(Content(path).prose())
        ]
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
