# SPDX-License-Identifier: Apache-2.0
"""Run against the built site with Python Playwright and Chrome installed."""
import hashlib
import json
import re
import zipfile
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.precision import audit  # noqa: E402
from research_audit_kit.paper import compare  # noqa: E402


def check_downloads(site):
    archive = site / "rak-paper.zip"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (site / "rak-paper.sha256").read_text().strip() == digest + "  rak-paper.zip"
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.read("rak-paper/scripts/paper.py") == (site / "paper.py").read_bytes()
    template = (site / "rerunlint.yml").read_text()
    assert re.search(r"RerunLint/paper-action@[a-f0-9]{40}$", template, re.MULTILINE)


def smoke(url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(locale="en-US", viewport={"width": 1200, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        summary = page.locator("#summary")
        expect(summary).to_have_text("4 cells checked · 1 to review", timeout=90000)
        requests = []
        page.on("request", lambda req: requests.append(req.url))
        editors = page.locator("#checker textarea")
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
        page.select_option("#example", "pullm")
        expect(summary).to_have_text("1 cell checked · 1 to review")
        expect(page.locator("#stat")).to_contain_text("0.0175325 → 0.018")
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        assert page.locator("#seeds a").count() == 10
        page.click("#published")
        expect(summary).to_have_text("1 cell checked · 0 to review")
        page.click("#runs")
        expect(summary).to_have_text("1 cell checked · 1 to review")
        first = page.locator("#seeds input").first
        first.fill("1.2")
        page.click("#run")
        expect(summary).to_contain_text("Enter AUC")
        first.fill("0.121")
        page.click("#run")
        expect(page.locator("#stat")).to_contain_text("Edited scenario")
        before = [area.input_value() for area in editors.all()]
        page.click("#lang")
        expect(summary).to_have_text("已核对 1 格 · 1 格待复核")
        expect(page.locator("#stat")).to_contain_text("模拟情景")
        assert [area.input_value() for area in editors.all()] == before
        assert first.input_value() == "0.121"
        expect(page.locator("#run")).to_have_text("▶ 开始核对")
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        page.click("#reset")
        expect(page.locator("#stat")).to_contain_text("0.0175325 → 0.018")
        expect(page.locator("#explain")).to_contain_text("样本标准差")
        editors.last.fill("id,Score,Score")
        page.click("#run")
        expect(summary).to_contain_text("CSV 列名必须唯一")
        page.click("#lang")
        expect(summary).to_contain_text("unique CSV header")
        assert editors.last.input_value() == "id,Score,Score"
        page.click("#labMode")
        verdict = page.locator("#verdict")
        expect(verdict).to_have_text("Rounding is possible")
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        with page.expect_download() as event:
            page.click("#proof")
        scores = page.input_value("#scores").split(", ")
        assert json.loads(event.value.path().read_bytes()) == audit(scores, "0.089", "0.017")
        page.select_option("#preset", "outside")
        expect(verdict).to_have_text("Rounding alone is insufficient")
        page.select_option("#preset", "direct")
        expect(verdict).to_have_text("Direct match")
        page.fill("#scores", "0.1,,0.2")
        expect(page.locator("#proof")).to_be_disabled()
        page.click("#assess")
        expect(verdict).to_have_text("Check inputs")
        page.click("#tablesMode")
        assert editors.last.input_value() == "id,Score,Score"
        page.click("#traceMode")
        totals = page.locator("#totals")
        expect(totals).to_have_text("1182 cells · 1830 checks")
        panel = page.locator("#detail")
        expect(panel).to_contain_text("Rounding can explain")
        expect(panel.locator(".source-list a")).to_have_count(10)
        panel.get_by_text("Same cell", exact=False).click()
        expect(panel.locator(".source-list a")).to_have_count(1)
        expect(panel).to_contain_text("Author summary")
        page.select_option("#project", "crc/seeds")
        expect(totals).to_have_text("42 cells · 42 checks")
        page.select_option("#dataset", "cora")
        expect(totals).to_have_text("7 cells · 7 checks")
        page.click("#next")
        expect(panel).to_contain_text("Max ID gap")
        page.click("#lang")
        expect(panel).to_contain_text("最大绝对偏差")
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        with page.expect_download() as event:
            panel.get_by_text("↓ JSON").click()
        trace = json.loads(event.value.path().read_bytes())
        assert len(trace["inputs"]) == 5 and trace["tex"].endswith("#L11")
        assert trace["inputs"][0]["url"].endswith("main_results.csv#L17")
        assert len(trace["inputs"][0]["sha256"]) == 64
        anchor = page.url
        page.click("#lang")
        page.click("#resetTrace")
        page.fill("#query", "main_results.csv#L17")
        expect(totals).to_have_text("7 cells · 7 checks")
        page.fill("#query", "main_results.csv#L1")
        expect(totals).to_have_text("0 cells · 0 checks")
        page.click("#resetTrace")
        page.select_option("#project", "copula/summary")
        page.select_option("#outcome", "UNRESOLVED")
        expect(totals).to_have_text("12 cells · 12 checks")
        page.click("#resetTrace")
        page.select_option("#project", "world-models/runs")
        expect(panel.locator(".source-list a")).to_have_count(10)
        page.select_option("#project", "embedders-dilemma/tasks")
        page.select_option("#dataset", "Overall")
        expect(panel.locator(".source-list a")).to_have_count(37)
        page.click("#tablesMode")
        assert editors.last.input_value() == "id,Score,Score"
        assert not errors, errors
        assert not [r for r in requests if not r.startswith("blob:")], requests
        page.goto(anchor)
        expect(panel).to_contain_text("最大绝对偏差")
        page.goto(url + "?lang=zh#precision")
        expect(verdict).to_have_text("舍入可以解释差异", timeout=90000)
        page.click("#lang")
        expect(verdict).to_have_text("Rounding is possible")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    site = Path(__file__).resolve().parent / "_site"
    if site.exists():
        check_downloads(site)
    smoke(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8391/")
