import json
import re
import xml.etree.ElementTree as ET

import pytest
from conftest import REVIEW, choose, response, run_fixture
from integrity import load_run
from playwright.sync_api import Error, sync_playwright
from render import DIMENSIONS, radar_svg
from runs import begin, finish, transition
from storage import atomic, read
from test_bias_engine import complete as complete_review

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
    svg = (folder / "RADAR.svg").read_text().strip()
    assert "](RADAR.svg)" in report and svg in html
    assert ET.fromstring(svg).attrib["lang"] == language


def test_radar_preserves_zero_and_breaks_missing_axes():
    dims = {k: {"score": None} for k in DIMENSIONS if k != "overall"}
    sc = {"dimensions": dims}
    assert not radar_svg(sc, "en")
    dims["first_impression"]["score"] = 0
    dims["value_proposition"]["score"] = 10
    root = ET.fromstring(radar_svg(sc, "en"))
    assert len(root.findall("{*}circle")) == 2
    assert root.find("{*}circle").get("cx") == "240.00"
    assert not root.findall("{*}path[@stroke-width='3']")
    assert root.get("aria-label").count("N/A") == 5
    for dim in dims.values():
        dim["score"] = 10
    root = ET.fromstring(radar_svg(sc, "th"))
    assert len(root.findall("{*}path[@stroke-width='3']")) == 7


def test_overlay_only_uses_matched_pairs():
    sc = {"dimensions": {k: {"score": 7.5} for k in DIMENSIONS if k != "overall"}}
    comparison = {"deltas": dict.fromkeys(DIMENSIONS)}
    assert not radar_svg(sc, "th", comparison)
    comparison["deltas"].update(pricing=-2.5, privacy_trust=7.5, first_impression=0)
    root = ET.fromstring(radar_svg(sc, "en", comparison))
    label = root.get("aria-label")
    assert "Pricing 10.00 → 7.50" in label
    assert "Privacy & Trust 0.00 → 7.50" in label
    assert "First Impression 7.50 → 7.50" in label
    assert label.count("N/A") == 4
    assert len(root.findall("{*}path[@stroke-width='2.5']")) == 1


def test_offline_browser(project):
    p = project
    a = run_fixture(p, language="th")["manifest"]["run_id"]
    b = run_fixture(p, "retest", version="B", baseline=a)["manifest"]["run_id"]
    reviewed = complete_review(p, "adversarial")["manifest"]["run_id"]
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

        show(reviewed)
        assert page.locator("#bias-level").inner_text() == "adversarial"
        assert page.locator("#bias-reviews .note").count() == 5
        assert page.locator("#bias-body tbody tr").count() == 7
        assert "Keep a paper diary." in page.locator("#journey").text_content()
        choose(page, "#language", "en")
        assert "Evaluation integrity" in page.locator("#bias-audit").inner_text()
        choose(page, "#language", "th")
        assert "การตรวจสอบความน่าเชื่อถือ" in page.locator("#bias-audit").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        show(rid)
        assert page.locator("#bias-level").inner_text() == "standard"
        assert page.locator("#bias-reviews .note").count() == 0
        page.evaluate("document.fonts.ready")
        assert (
            page.evaluate(
                "[...document.fonts].filter(f=>f.family.includes('Google Sans') && f.status==='loaded').length"
            )
            == 2
        )
        assert page.locator("select").count() == 0
        page.locator("#language").press("Enter")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Escape")
        assert page.locator("#language").evaluate("e=>document.activeElement===e && e.value==='en'")
        assert page.locator(".radar svg:visible").get_attribute("lang") == "en"
        assert page.locator("#findings article").count() == 1
        assert page.locator("img").count() == 0 and "<img" in page.locator("#findings").inner_text()
        assert page.locator("#journey article").count() == 3
        choose(page, "#persona", "buyer-001")
        choose(page, "#scenario", "concept-validation")
        assert page.locator("#journey article").count() == 1
        choose(page, "#priority", "P0")
        assert not page.locator("#findings article").count()
        choose(page, "#priority", "P1")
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
        choose(page, "#language", "th")
        assert page.locator("html").get_attribute("lang") == "th"
        assert page.locator(".radar svg:visible").get_attribute("lang") == "th"
        assert "คะแนน" in page.locator("#scorecard").inner_text()
        show(b)
        assert page.locator("#before-after svg:visible").count() == 1
        assert "BEFORE-AFTER.svg" in p.run(b, "REPORT.md").read_text()
        assert "BEFORE-AFTER.svg" in p.run(b, "COMPARISON.md").read_text()
        assert (
            p.run(b, "BEFORE-AFTER.svg").read_text().strip()
            in p.run(b, "DASHBOARD.html").read_text()
        )
        assert (
            page.locator("#comparison").is_visible()
            and a in page.locator("#comparison").inner_text()
        )
        assert "resolved" in page.locator("#comparison").inner_text()
        show(empty)
        assert not page.locator(".radar svg").count()
        assert not p.run(empty, "RADAR.svg").exists()
        assert "N/A" in page.locator("#overall").inner_text()
        assert (
            not page.locator("#journey article").count()
            and not page.locator("#findings article").count()
        )
        assert not errors, errors
        browser.close()
