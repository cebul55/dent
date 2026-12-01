# estetyka-usmiechu.pl

Static site (GitHub Pages, custom domain via `CNAME`). No build step.

## Tests

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
playwright install chromium
pytest            # static checks + browser tests (~30 s)
```

- `tests/test_static.py` – SEO basics, alt texts, broken local links, no third-party requests in markup, sitemap/robots, image budget, forms.
- `tests/test_browser.py` – pages load without console errors or third-party requests *before consent*, cookie banner / Google Analytics behaviour, contact forms (EmailJS is mocked), mobile menu, slider, fonts.

CI runs the same on every push (`.github/workflows/test.yml`).

## Notes

- Images: WebP, max 1600 px wide. Convert new ones with Pillow (`Image.save(..., "WEBP", quality=76)`).
- Analytics (GA4) loads only after the visitor accepts cookies (`assets/js/consent.js`).
- `polityka-prywatnosci.html` is a draft – have it reviewed before relying on it.
