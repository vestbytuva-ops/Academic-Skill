"""Check the actual HTML navigation, image descriptions and local section links on both front pages."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("README.md", "README.nb.md")


class Navigation(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.targets = re.findall(r"\]\(([^)\s]+)\)", source)
        self.images = [(file, alt) for alt, file in re.findall(r"!\[([^]]*)\]\(([^)\s]+)\)", source)]
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a" and "href" in values:
            self.targets.append(values["href"])
        if tag == "img":
            self.targets.append(values["src"])
            self.images.append((values["src"], values.get("alt", "")))


def heading_ids(path):
    # The linked sections here use plain, unique ATX headings. Preserve non-English letters.
    for title in re.findall(r"^#{1,6} +(.+)$", path.read_text(encoding="utf-8"), re.M):
        yield re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


class Readmes(unittest.TestCase):
    def test_local_navigation_and_cross_document_anchors(self):
        for file in PAGES:
            page = ROOT / file
            for link in Navigation(page.read_text(encoding="utf-8")).targets:
                with self.subTest(page=file, link=link):
                    url = urlsplit(link)
                    if url.scheme or url.netloc:
                        continue
                    target = (ROOT / unquote(url.path)).resolve() if url.path else page
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists())
                    if url.fragment and target.suffix == ".md":
                        self.assertIn(unquote(url.fragment), set(heading_ids(target)))

    def test_both_languages_show_the_same_local_evidence_with_descriptions(self):
        images = []
        for file in PAGES:
            page = Navigation((ROOT / file).read_text(encoding="utf-8"))
            self.assertTrue(page.images)
            for name, alt in page.images:
                with self.subTest(page=file, image=name):
                    self.assertTrue(alt.strip())
                    self.assertTrue((ROOT / name).is_file())
                    self.assertGreater((ROOT / name).stat().st_size, 0)
            images.append({name for name, _ in page.images})
        self.assertEqual(*images)
