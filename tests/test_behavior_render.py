"""Offline presentation tests using fictional browser events."""

import json

import pytest
from behavior import analyze_behavior
from conftest import choose, run_fixture
from playwright.sync_api import Error, expect, sync_playwright
from render import render

SHOT = ".persona-swarm/evidence/demo/preview.redacted.png"
UNTRUSTED = "</script><img src=x> | [audit](javascript:bad)"


@pytest.fixture
def study(project):
    e = run_fixture(project, cmd="custom", agents=5, language="en")
    e["manifest"]["behavioral"] = True
    e["manifest"]["direct_browser"] = True
    for i, agent in enumerate(e["agents"]):
        t = agent["result"]["tasks"][0]
        stop = i == 2
        steps = [
            {
                "action": "click",
                "target": "Plans",
                "evidence_id": "E1",
                "screenshot": SHOT,
                "error": "Retry",
                "confidence": "high",
            },
            {
                "action": "click",
                "target": "Try again",
                "evidence_id": "E1",
                "recovery": UNTRUSTED,
                "confidence": "medium",
            },
            {"action": "stop" if stop else "observe", "target": "Preview", "evidence_id": "E1"},
        ]
        journey = {
            "source": "direct",
            "device": "desktop",
            "steps": steps,
            "outcome": "safety-stop" if stop else "completed",
            "elapsed_ms": 0 if stop else 400,
            "timing_evidence_id": "E1",
            "prediction": "I might stop at the preview.",
            "stop": "Before purchase.",
        }
        if i >= 3:
            journey.pop("timing_evidence_id")
            journey.update(device="mobile", elapsed_ms=None)
            if i == 3:
                journey.update(source="shared", steps=[steps[-1]], outcome="partial")
            else:
                t["evidence"] = []
                journey.update(source="simulated", steps=[], outcome="unknown")
        t["journey"] = journey
    e["behavior"] = analyze_behavior(e["manifest"], e["agents"])
    return e


def test_step_audit_and_translation(study):
    saved = json.dumps(study)
    text = render(study)["REPORT.md"]
    assert saved == json.dumps(study)
    assert text == render(study)["REPORT.md"]
    assert "5/5 journeys reported" in text
    assert "Completed / direct | 2/3 | N/A | N/A" in text
    assert "Timed completions / completed | 2/2 | N/A | N/A" in text
    assert "Total completion time (ms) | 800 | N/A" in text
    assert "Direct interaction" in text and "Shared observation" in text
    assert "Safety stop · Minority" in text
    assert "Measured time** 0 ms · E1" in text
    assert "Click path** Plans → Try again" in text
    assert "Measured time** N/A" in text and "Click path** N/A" in text
    assert SHOT in text and "Recovery · &lt;/script&gt;" in text
    assert UNTRUSTED not in text
    study["manifest"]["config"]["evaluation"]["language"] = "th"
    thai = render(study)["REPORT.md"]
    assert "การประเมินพฤติกรรม" in thai and "หยุดเพื่อความปลอดภัย" in thai
    assert "หลักฐานที่ใช้ร่วมกัน" in thai and "ความตั้งใจจำลอง" in thai


def test_keyboard_behavior(study, tmp_path):
    study["agents"][0]["result"]["tasks"][0]["journey"]["elapsed_ms"] = 1_234
    study["behavior"] = analyze_behavior(study["manifest"], study["agents"])
    out = tmp_path / "index.html"
    out.write_text(render(study)["DASHBOARD.html"], encoding="utf8")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        p = browser.new_page(offline=True)
        p.set_default_timeout(3500)
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.goto(out.as_uri())
        panel = p.locator("#behavior")
        cards = p.locator("#journey article")
        expect(cards).to_have_count(5)
        expect(cards.last).to_contain_text("Simulated intention")
        expect(cards.nth(3)).to_contain_text("Shared observation")
        assert "400 ms" not in cards.nth(3).inner_text()
        for lang in ("en", "th"):
            if lang == "th":
                choose(p, "#language", "th")
            expect(panel).to_contain_text("5/5")
            expect(cards.first).to_contain_text("1,234 ms · E1")
            expect(cards.nth(2)).to_contain_text("0 ms · E1")
            expect(p.locator("#execution-stats")).to_contain_text("N/A")
            for summary in panel.locator("summary").all():
                summary.press("Enter")
                expect(summary.locator("..").locator("tbody")).to_be_visible()
            expect(panel).to_contain_text("Minority" if lang == "en" else "เสียงข้างน้อย")
            expect(panel).to_contain_text("1,634")
            trace = cards.first.locator(".trace")
            trace.locator("summary").press("Enter")
            expect(trace).to_contain_text(SHOT)
            expect(trace).to_contain_text(UNTRUSTED)
            expect(trace.locator("img,a")).to_have_count(0)
            trace.locator("summary").press("Tab")
            expect(trace.get_by_role("region")).to_be_focused()
            for width in (320, 390, 1280):
                p.set_viewport_size({"width": width, "height": 800})
                assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        p.locator("#search").fill("preview.redacted.png")
        expect(cards).to_have_count(3)
        assert not errors
        browser.close()
