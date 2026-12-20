# SPDX-License-Identifier: Apache-2.0
"""Run against the built site with Python Playwright and Chrome installed."""
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.paper import compare  # noqa: E402


def smoke(url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        summary = page.locator("#summary")
        expect(summary).to_have_text("4 cells checked · 1 to review", timeout=90000)
        requests = []
        page.on("request", lambda req: requests.append(req.url))
        editors = page.locator("textarea")
        for example, count in [("basic", 1), ("group", 1), ("missing", 2)]:
            page.select_option("#example", example)
            expect(summary).to_have_text(f"4 cells checked · {count} to review")
            values = [area.input_value() for area in editors.all()]
            with page.expect_download() as event:
                page.click("#save")
            assert json.loads(event.value.path().read_bytes()) == compare(*values)
            page.click("#issues")
            expect(page.locator(".grid:not(.head)")).to_have_count(count)
            if example == "basic":
                page.click(".pair > button:last-child")
                assert "81.0" in page.evaluate("window.getSelection().toString()")
                page.click(".grid:not(.head)")
                assert "83.0" in page.evaluate("window.getSelection().toString()")
                editors.first.fill(values[0].replace("83.0", "81.0"))
                expect(page.locator("#save")).to_be_disabled()
                page.click("#run")
                expect(summary).to_have_text("4 cells checked · 0 to review")
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        editors.last.fill("id,Score,Score")
        page.click("#run")
        expect(summary).to_contain_text("unique CSV header")
        assert not errors, errors
        assert not [r for r in requests if not r.startswith("blob:")], requests
        browser.close()


if __name__ == "__main__":
    smoke(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8391/")
