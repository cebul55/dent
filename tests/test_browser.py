"""Browser tests (Playwright/Chromium). Run: pytest tests/test_browser.py
Setup once: pip install -r requirements-dev.txt && playwright install chromium
"""
import json
import re
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright

from conftest import PAGES, ROOT

GA = re.compile(r"googletagmanager\.com")
EMAILJS = "**/api.emailjs.com/**"


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def ctx(browser):
    c = browser.new_context(viewport={"width": 1280, "height": 800})
    yield c
    c.close()


@pytest.fixture
def page(ctx):
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and pg.errors.append(m.text))
    return pg


@pytest.mark.parametrize("name", PAGES)
def test_page_loads_cleanly_and_stays_first_party(site, page, name):
    hosts = set()
    page.on("request", lambda r: hosts.add(urlparse(r.url).netloc))
    failed = []
    page.on("requestfailed", lambda r: failed.append(r.url))
    page.goto(f"{site}/{name}", wait_until="networkidle")
    assert page.errors == []
    assert failed == []
    assert hosts == {urlparse(site).netloc}, f"third-party requests before consent: {hosts}"


@pytest.mark.parametrize("name", PAGES)
def test_images_render(site, page, name):
    page.goto(f"{site}/{name}", wait_until="networkidle")
    broken = page.evaluate("[...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)")
    assert broken == []


@pytest.mark.parametrize("name", PAGES)
def test_no_horizontal_scroll_on_mobile(site, browser, name):
    c = browser.new_context(viewport={"width": 375, "height": 800})
    pg = c.new_page()
    pg.goto(f"{site}/{name}", wait_until="networkidle")
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    c.close()


def test_polish_fonts_are_self_hosted(site, page):
    page.goto(f"{site}/index.html", wait_until="networkidle")
    assert page.evaluate("document.fonts.check('16px Roboto', 'zażółć gęślą jaźń')")


def test_swiper_initialises(site, page):
    page.goto(f"{site}/index.html", wait_until="networkidle")
    assert page.locator(".swiper.swiper-initialized").count() == 1


def test_mobile_menu_toggles(site, browser):
    c = browser.new_context(viewport={"width": 375, "height": 800})
    pg = c.new_page()
    pg.goto(f"{site}/index.html", wait_until="networkidle")
    toggle = pg.locator(".mobile-nav-toggle")
    toggle.click()
    assert "mobile-nav-active" in pg.locator("body").get_attribute("class")
    assert toggle.get_attribute("aria-expanded") == "true"
    toggle.press("Enter")
    assert "mobile-nav-active" not in (pg.locator("body").get_attribute("class") or "")
    c.close()


# ---- cookie consent -------------------------------------------------------

def _track_ga(ctx):
    hits = []
    def handler(route):
        hits.append(route.request.url)
        route.fulfill(status=200, content_type="application/javascript", body="")
    ctx.route(GA, handler)
    return hits


def test_banner_shown_and_no_ga_without_consent(site, ctx, page):
    ga = _track_ga(ctx)
    page.goto(f"{site}/index.html", wait_until="networkidle")
    assert page.locator("#cookie-banner").is_visible()
    assert ga == []


def test_reject_persists_and_never_loads_ga(site, ctx, page):
    ga = _track_ga(ctx)
    page.goto(f"{site}/index.html", wait_until="networkidle")
    page.get_by_role("button", name="Odrzucam").click()
    assert page.locator("#cookie-banner").count() == 0
    page.goto(f"{site}/contact.html", wait_until="networkidle")
    assert page.locator("#cookie-banner").count() == 0
    assert ga == []
    assert json.loads(page.evaluate("localStorage.getItem('consent-v1')"))["analytics"] is False


def test_accept_loads_ga_and_persists(site, ctx, page):
    ga = _track_ga(ctx)
    page.goto(f"{site}/index.html", wait_until="networkidle")
    page.get_by_role("button", name="Akceptuję").click()
    page.wait_for_timeout(300)
    assert any("G-6F8DD53RV5" in u for u in ga)
    ga.clear()
    page.goto(f"{site}/about.html", wait_until="networkidle")
    assert page.locator("#cookie-banner").count() == 0
    assert any("G-6F8DD53RV5" in u for u in ga)


def test_settings_button_reopens_banner(site, ctx, page):
    _track_ga(ctx)
    page.goto(f"{site}/index.html", wait_until="networkidle")
    page.get_by_role("button", name="Akceptuję").click()
    page.locator("#cookie-settings").click()
    assert page.locator("#cookie-banner").is_visible()


# ---- contact form ---------------------------------------------------------

@pytest.fixture
def mail(ctx, page):
    sent = []
    def handler(route):
        sent.append(route.request.post_data)
        route.fulfill(status=200, body="OK", headers={"access-control-allow-origin": "*"})
    ctx.route(EMAILJS, handler)
    page.add_init_script("localStorage.setItem('consent-v1', JSON.stringify({analytics:false}))")
    return sent


def _fill(page, form, name="Jan", email="jan@example.com", msg="Czy mogę umówić wizytę?"):
    page.locator(f"{form} [name=from_name]").fill(name)
    page.locator(f"{form} [name=reply_to]").fill(email)
    page.locator(f"{form} [name=message]").fill(msg)


def test_footer_form_sends(site, page, mail):
    page.goto(f"{site}/index.html", wait_until="networkidle")
    _fill(page, "#contact-form")
    page.locator("#contact-form [type=submit]").click()
    page.locator(".popup-container").wait_for()
    assert "została wysłana" in page.locator(".popup-container").inner_text()
    assert len(mail) == 1 and "jan@example.com" in mail[0]


def test_contact_page_big_form_sends(site, page, mail):
    page.goto(f"{site}/contact.html", wait_until="networkidle")
    _fill(page, "#contact-form-big")
    page.locator("#contact-form-big [name=subject]").fill("Wizyta")
    page.locator("#contact-form-big [type=submit]").click()
    page.locator(".popup-container").wait_for()
    assert "została wysłana" in page.locator(".popup-container").inner_text()
    assert len(mail) == 1


def test_invalid_email_is_rejected(site, page, mail):
    page.goto(f"{site}/contact.html", wait_until="networkidle")
    page.locator("#contact-form-big").evaluate("f => f.noValidate = true")  # exercise JS validation
    _fill(page, "#contact-form-big", email="not-an-email")
    page.locator("#contact-form-big [name=subject]").fill("x")
    page.locator("#contact-form-big [type=submit]").click()
    assert "poprawny adres email" in page.locator(".popup-container").inner_text()
    assert mail == []


def test_honeypot_blocks_bots(site, page, mail):
    page.goto(f"{site}/index.html", wait_until="networkidle")
    _fill(page, "#contact-form")
    page.locator("#contact-form [name=website]").evaluate("e => e.value = 'http://spam.example'")
    page.locator("#contact-form [type=submit]").click()
    page.locator(".popup-container").wait_for()
    assert mail == []


def test_send_failure_shows_error(site, ctx, page):
    ctx.route(EMAILJS, lambda r: r.fulfill(status=500, body="boom", headers={"access-control-allow-origin": "*"}))
    page.add_init_script("localStorage.setItem('consent-v1', JSON.stringify({analytics:false}))")
    page.goto(f"{site}/index.html", wait_until="networkidle")
    _fill(page, "#contact-form")
    page.locator("#contact-form [type=submit]").click()
    page.locator(".popup-container").wait_for()
    assert "Nie udało się" in page.locator(".popup-container").inner_text()


# ---- sticky call button ---------------------------------------------------

def test_orthodontics_call_button_available_during_consent(site, page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{site}/ortodoncja.html")
    banner = page.locator("#cookie-banner").bounding_box()
    call = page.locator(".call-fab")
    assert banner["y"] + banner["height"] <= call.bounding_box()["y"]
    call.click(trial=True)
    page.get_by_role("button", name="Odrzucam").click()
    call.click(trial=True)


def test_call_button_on_mobile_appears_after_consent_choice(site, browser):
    c = browser.new_context(viewport={"width": 390, "height": 800})
    pg = c.new_page()
    pg.goto(f"{site}/index.html", wait_until="networkidle")
    fab = pg.locator(".call-fab")
    assert not fab.is_visible()  # cookie banner is up, don't stack on top of it
    pg.get_by_role("button", name="Odrzucam").click()
    assert fab.is_visible()
    assert fab.get_attribute("href") == "tel:504069700"
    box, vp = fab.bounding_box(), pg.viewport_size
    assert box["y"] + box["height"] <= vp["height"] and box["x"] >= 0
    c.close()


def test_call_button_hidden_on_desktop(site, page):
    page.add_init_script("localStorage.setItem('consent-v1', JSON.stringify({analytics:false}))")
    page.goto(f"{site}/index.html", wait_until="networkidle")
    assert not page.locator(".call-fab").is_visible()


def test_call_click_is_not_reported_without_consent(site, browser):
    c = browser.new_context(viewport={"width": 390, "height": 800})
    pg = c.new_page()
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url))
    pg.add_init_script("localStorage.setItem('consent-v1', JSON.stringify({analytics:false}))")
    pg.goto(f"{site}/index.html", wait_until="networkidle")
    pg.evaluate("document.querySelector('.call-fab').addEventListener('click', e => e.preventDefault())")
    pg.locator(".call-fab").click()
    pg.wait_for_timeout(200)
    assert pg.evaluate("window.dataLayer.some(e => e[0] === 'event' && e[1] === 'phone_click')")
    assert not any("google" in u for u in reqs)
    c.close()


def test_404_page_renders_from_a_nested_path(site, page):
    """Simulate GitHub Pages: unknown URL -> 404.html content, styles and scripts still load."""
    body = (ROOT / "404.html").read_text(encoding="utf-8")
    page.route("**/no/such/page.html", lambda r: r.fulfill(status=404, content_type="text/html", body=body))
    page.goto(f"{site}/no/such/page.html", wait_until="networkidle")
    assert "Nie znaleziono strony" in page.locator("h1").inner_text()
    assert page.evaluate("getComputedStyle(document.querySelector('h1')).fontFamily").startswith("Roboto")
    page.locator("a", has_text="Wróć na stronę główną").click()
    page.wait_for_url("**/index.html")
