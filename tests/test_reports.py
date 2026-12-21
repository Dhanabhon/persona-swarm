import json
import re

import pytest
from conftest import REVIEW, response, run_fixture
from integrity import load_run
from playwright.sync_api import Error, sync_playwright
from runs import begin, finish, transition
from storage import atomic, read

POISON = "</script><img src=x onerror=alert(1)>[bad](https://example.invalid)" + "ยาว" * 400


@pytest.mark.parametrize("language", ["en", "th"])
def test_output_consistency(project, language):
    e = run_fixture(project, language=language)
    folder = project.run(e["manifest"]["run_id"])
    assert read(folder / "REPORT.json") == read(folder / "evaluation.json") == e
    report = (folder / "REPORT.md").read_text()
    assert re.findall(r"^## (\d+)\.", report, flags=re.MULTILINE) == list("12345678")
    assert "| --- |" in report and r"\---" not in report
    assert ("Executive Summary" if language == "en" else "บทสรุปผู้บริหาร") in report
    assert ("Select an option" in report) == (language == "en")
    for name in ("REPORT.md", "BACKLOG.md", "SUMMARY.md"):
        text = (folder / name).read_text()
        assert "CONDITIONAL GO" in text and "5.00" in text and "PS-001" in text
    html = (folder / "DASHBOARD.html").read_text()
    assert (
        json.loads(
            re.search(r'<script [^>]*id="evaluation"[^>]*>(.*?)</script>', html, flags=re.DOTALL)[1]
        )
        == e
    )
    assert len(e["findings"]) == 1 and e["findings"][0]["reporters"] == 2
    assert e["scorecard"]["coverage"]["completed"] == 3
    assert "3/3" in report


def test_offline_browser(project):
    p = project
    a = run_fixture(p, language="th")["manifest"]["run_id"]
    b = run_fixture(p, "retest", version="B", baseline=a)["manifest"]["run_id"]
    atomic(p.path("product.md"), POISON)
    rid = begin(p, "quick", kind="fixture", language="en")["run_id"]
    for i in range(1, 4):
        aid = f"a-{i:03}"
        worker = response(transition(p, rid, "start", aid))
        worker["tasks"][0]["evidence"][0]["observation"] = POISON
        worker["tasks"][0]["findings"][0]["title"] = POISON
        if i == 2:
            worker["tasks"][0]["findings"][0]["key"] = "renewal-charge"
        transition(p, rid, "submit", aid, body=json.dumps(worker))
    finish(
        p,
        rid,
        {
            **REVIEW,
            "aliases": [
                {"locator": "Plans", "from_key": "renewal-charge", "to_key": "plans-terms"}
            ],
        },
    )
    merged = load_run(p, rid)
    assert (
        len(merged["findings"]) == 1
        and merged["agents"][1]["result"]["tasks"][0]["findings"][0]["key"] == "renewal-charge"
    )
    for name in ("REPORT.md", "DASHBOARD.html", "BACKLOG.md"):
        assert "<img src=x" not in p.run(rid, name).read_text()
    empty = run_fixture(p, empty=True)["manifest"]["run_id"]
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 360, "height": 820})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request",
            lambda req: errors.append(req.url) if not req.url.startswith("file:") else None,
        )
        page.on("dialog", lambda d: (errors.append(d.message), d.dismiss()))
        page.set_default_timeout(4500)

        def show(run):
            page.goto(p.run(run, "DASHBOARD.html").as_uri())
            assert (
                page.locator("#verdict").inner_text()
                == read(p.run(run, "SCORECARD.json"))["verdict"]
            )

        show(rid)
        assert page.locator("#findings article").count() == 1
        assert page.locator("img").count() == 0 and "<img" in page.locator("#findings").inner_text()
        assert page.locator("#journey article").count() == 3
        page.locator("#persona").select_option("buyer-001")
        page.locator("#scenario").select_option("concept-validation")
        assert page.locator("#journey article").count() == 1
        page.locator("#priority").select_option("P0")
        assert not page.locator("#findings article").count()
        page.locator("#priority").select_option("P1")
        page.locator("#search").fill("absent-zzyy")
        assert not page.locator("#findings article").count()
        page.locator("#search").fill("ยาว")
        assert page.locator("#findings article").count() == 1
        page.locator("#reset").press("Enter")
        assert page.locator("#search").evaluate("el=>document.activeElement===el")
        assert page.locator("#journey article").count() == 3
        page.locator("#findings summary").first.press("Enter")
        assert page.locator("#findings details[open]").count()
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 820})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator("#language").select_option("th")
        assert page.locator("html").get_attribute("lang") == "th"
        assert "คะแนน" in page.locator("#scorecard").inner_text()
        show(b)
        assert (
            page.locator("#comparison").is_visible()
            and a in page.locator("#comparison").inner_text()
        )
        assert "resolved" in page.locator("#comparison").inner_text()
        show(empty)
        assert "N/A" in page.locator("#overall").inner_text()
        assert (
            not page.locator("#journey article").count()
            and not page.locator("#findings article").count()
        )
        assert not errors, errors
        browser.close()
