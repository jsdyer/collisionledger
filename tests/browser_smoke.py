"""Exercise filters and result pages at a project subpath at desktop and phone sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import threading

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    root = Path(__file__).resolve().parents[1]
    slug = json.loads((root / "tool.json").read_text())["id"]
    screenshots = root / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        shutil.copytree(root / "dist", Path(temp) / slug)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=temp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/{slug}/"
        try:
            with sync_playwright() as tool:
                browser = tool.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                for name, width in [("desktop", 1200), ("mobile", 390)]:
                    page.set_viewport_size(dict(width=width, height=850))
                    page.goto(url)
                    exercise(page, url)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.screenshot(path=screenshots / f"{name}.png")
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print(f"Desktop and phone checks passed for {slug}")


def exercise(page, url):
    assert page.get_by_role("heading", name="Road casualties across Canada").is_visible()
    page.get_by_label("Province or territory").select_option(value="new-brunswick")
    reports = json.loads(page.locator("#reports").text_content())
    edition = reports[-1]
    page.get_by_label("Year", exact=True).select_option(value=edition["year"])
    amount = edition["rates"]["New Brunswick"][0]
    assert page.locator("#amount").inner_text() == ("Unavailable" if amount is None else f"{amount:,.1f}")
    assert page.locator("#qualifier").inner_text() == edition["notes"].get("New Brunswick", "")
    page.get_by_label("Compare by").select_option(value="injuries-distance")
    assert page.locator("#national").is_visible()
    assert page.locator("#unit").inner_text() == "Injuries per billion vehicle-kilometres"
    bars = page.locator("#years button")
    assert bars.count() == len(reports)
    assert page.locator("#years [aria-pressed=true]").inner_text().endswith(edition["year"])
    bars.last.focus()
    bars.last.press("Enter")
    latest = reports[0]
    assert page.locator("#year").input_value() == latest["year"]
    assert page.locator("#official").get_attribute("href") == latest["url"]
    assert page.locator("#qualifier").inner_text() == latest["notes"].get("New Brunswick", "")
    assert page.locator("#place-rows .current a").inner_text() == "New Brunswick"
    assert bars.last.evaluate("button => document.activeElement === button")
    assert "measure=injuries-distance" in page.url and f'year={latest["year"]}' in page.url
    page.reload()
    assert bars.last.get_attribute("aria-pressed") == "true"
    assert page.locator("#measure").input_value() == "injuries-distance"
    page.get_by_role("link",name="All measures for this place").click()
    assert page.url.endswith("/places/new-brunswick/")
    page.locator('.measures a[href="#injuries-distance"]').click()
    assert page.url.endswith("#injuries-distance")
    assert page.locator("#injuries-distance").inner_text() == "Injuries per billion vehicle-kilometres"
    page.get_by_role("link",name="Compare New Brunswick with other places").click()
    assert page.locator("#place").input_value() == "new-brunswick"


if __name__ == "__main__":
    main()
