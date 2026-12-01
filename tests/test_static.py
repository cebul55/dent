"""Static checks – no browser needed. Run: pytest tests/test_static.py"""
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlparse

import pytest

from conftest import PAGES, ROOT

BASE = "https://estetyka-usmiechu.pl/"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []  # (tag, attrs dict)
        self.title = ""
        self._in_title = False
        self.jsonld = []
        self._in_ld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if tag == "title":
            self._in_title = True
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script":
            self._in_ld = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_ld:
            self.jsonld.append(data)

    def find(self, tag, **attrs):
        return [a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in attrs.items())]


def parse(name):
    p = Page()
    p.feed((ROOT / name).read_text(encoding="utf-8"))
    return p


@pytest.fixture(scope="module")
def pages():
    return {n: parse(n) for n in PAGES}


def test_expected_pages_exist():
    assert {"index.html", "about.html", "services.html", "contact.html", "polityka-prywatnosci.html"} <= set(PAGES)


@pytest.mark.parametrize("name", PAGES)
def test_head_basics(name, pages):
    p = pages[name]
    html = p.find("html")[0]
    assert html["lang"] == "pl"
    assert p.title.strip() and "Template" not in p.title
    desc = p.find("meta", name="description")
    assert desc and len(desc[0]["content"]) > 50
    canon = p.find("link", rel="canonical")[0]["href"]
    expected = BASE + ("" if name == "index.html" else name)
    assert canon == expected
    assert p.find("meta", property="og:title") and p.find("meta", property="og:image")


def test_titles_are_unique(pages):
    titles = [p.title.strip() for p in pages.values()]
    assert len(titles) == len(set(titles))


@pytest.mark.parametrize("name", PAGES)
def test_single_h1(name, pages):
    assert len([t for t, _ in pages[name].tags if t == "h1"]) == 1


@pytest.mark.parametrize("name", PAGES)
def test_images_have_alt_and_exist(name, pages):
    for t, a in pages[name].tags:
        if t == "img":
            assert "alt" in a, f"{name}: <img src={a.get('src')}> has no alt"
            assert not urlparse(a["src"]).netloc


@pytest.mark.parametrize("name", PAGES)
def test_local_references_resolve(name, pages):
    for t, a in pages[name].tags:
        for key in ("src", "href"):
            ref = a.get(key)
            if not ref or ref.startswith(("http", "mailto:", "tel:", "#", "data:")):
                continue
            path = ref.split("#")[0].split("?")[0]
            assert (ROOT / path).exists(), f"{name}: {ref} does not exist"


@pytest.mark.parametrize("name", PAGES)
def test_no_third_party_requests_in_markup(name, pages):
    """Third-party loads (fonts, CDNs, analytics) must not be in the HTML:
    analytics is loaded by consent.js only after consent."""
    for t, a in pages[name].tags:
        if t in ("script", "link", "img", "iframe") and (a.get("src") or a.get("href", "")).startswith(("http", "//")):
            if t == "link" and a.get("rel") in ("canonical",):
                continue
            pytest.fail(f"{name}: external resource {a}")


@pytest.mark.parametrize("name", PAGES)
def test_consent_and_legal_links_present(name, pages):
    srcs = [a.get("src", "") for t, a in pages[name].tags if t == "script"]
    assert "assets/js/consent.js" in srcs
    hrefs = [a.get("href") for t, a in pages[name].tags if t == "a"]
    assert "polityka-prywatnosci.html" in hrefs
    assert pages[name].find("button", id="cookie-settings")


def test_forms_have_honeypot_and_email_type():
    for name in PAGES:
        text = (ROOT / name).read_text(encoding="utf-8")
        for form in re.findall(r"<form.*?</form>", text, re.S):
            assert 'name="website"' in form, f"{name}: form without honeypot"
            assert 'type="email"' in form, f"{name}: form without type=email"
            assert "polityka-prywatnosci.html" in form, f"{name}: form without privacy note"


def test_no_removed_leftovers():
    css = (ROOT / "assets/css/main.css").read_text(encoding="utf-8")
    assert "vacation" not in css
    for name in PAGES:
        text = (ROOT / name).read_text(encoding="utf-8")
        for needle in ("vacation", "g-recaptcha", "data-aos", "googletagmanager", "fonts.googleapis", 'id="preloader"'):
            assert needle not in text, f"{name} still contains {needle}"


def test_jsonld_valid():
    data = json.loads("".join(parse("index.html").jsonld))
    assert "Dentist" in data["@type"]
    assert data["address"]["addressLocality"] == "Białystok"
    assert data["telephone"].startswith("+48")


def test_sitemap_matches_pages():
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = {e.text for e in ET.parse(ROOT / "sitemap.xml").getroot().findall("s:url/s:loc", ns)}
    assert locs == {BASE + ("" if n == "index.html" else n) for n in PAGES}


def test_robots():
    txt = (ROOT / "robots.txt").read_text()
    assert "Sitemap: " + BASE + "sitemap.xml" in txt
    assert "Disallow: /" not in txt.replace("Disallow:\n", "")


def test_image_budget():
    for f in (ROOT / "assets/img").rglob("*"):
        if f.is_file():
            assert f.stat().st_size < 150_000, f"{f.name} is {f.stat().st_size // 1024} KB – compress it"
    for f in ROOT.glob("assets/img/**/*.jpg"):
        pytest.fail(f"{f} – use .webp")


def test_no_unused_vendor_dirs():
    vendor = {p.name for p in (ROOT / "assets/vendor").iterdir()}
    assert vendor <= {"bootstrap", "bootstrap-icons", "swiper", "emailjs"}


@pytest.mark.parametrize("name", PAGES)
def test_sticky_call_button(name, pages):
    fab = pages[name].find("a", **{"class": "call-fab"})
    assert fab and fab[0]["href"] == "tel:504069700"
    assert "Zadzwoń" in fab[0]["aria-label"]


def test_404_page():
    """GitHub Pages serves /404.html for unknown URLs (from any path -> assets must be root-absolute)."""
    p = parse("404.html")
    assert p.find("html")[0]["lang"] == "pl"
    assert p.find("meta", name="robots")[0]["content"] == "noindex"
    assert len([t for t, _ in p.tags if t == "h1"]) == 1
    for t, a in p.tags:
        for key in ("src", "href"):
            ref = a.get(key)
            if not ref or ref.startswith(("http", "mailto:", "tel:", "#")):
                continue
            assert ref.startswith("/"), f"404.html: {ref} must be root-absolute"
            assert (ROOT / ref.split("#")[0].lstrip("/")).exists(), ref
