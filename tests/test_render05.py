"""Bilingual audience presentation on offline synthetic inputs only."""

import json

import pytest
import yaml
from conftest import REVIEW, choose, response
from playwright.sync_api import Error, expect, sync_playwright
from render import render
from runs import begin, finish, queue, running, transition
from storage import read


@pytest.fixture
def cohort(project):
    config = project.path("config.yaml")
    cfg = yaml.safe_load(config.read_text(encoding="utf8"))
    cfg["personas"] = [{"type": "customer", "count": 4}]
    cfg["segments"] = [
        {
            "id": "a",
            "label": "A",
            "weight": 0.8,
            "source": "Sensitivity assumption A",
            "attributes": {"behavior": {"value": "Ask for help", "source": "Interview fixture"}},
        },
        {"id": "b", "label": "B", "weight": 0.2, "source": "Sensitivity assumption B"},
    ]
    config.write_text(yaml.safe_dump(cfg), encoding="utf8")
    rid = begin(project, "full", kind="fixture", evidence=["A.md"], language="en")["run_id"]
    while pending := queue(running(project, rid))["queue"]:
        for aid in pending:
            job = transition(project, rid, "start", aid)
            worker = response(job)
            t = worker["tasks"][0]
            t["choice"] = "use" if aid == "a-001" else "defer"
            t["decision"] = (
                "I will use the trial today."
                if t["choice"] == "use"
                else "I need a recovery test before I start any trial."
            )
            transition(project, rid, "submit", aid, body=json.dumps(worker))
    finish(project, rid, REVIEW)
    return read(project.run(rid, "evaluation.json"))


def test_report_diversity(cohort):
    e = cohort
    e["manifest"]["diversity"]["similar"] = [["customer-001", "customer-004"]]
    report = render(e)["REPORT.md"]
    assert "customer-001 ↔ customer-004" in report
    assert "Minority choices · 1" in report and "Similar reasoning · 3" in report
    assert "25.00% | 40.00% | +15.00 pp" in report
    assert "Sensitivity assumption A" in report
    assert "Interview fixture" in report and "Simulated" in report
    assert "N/A" in report
    e["manifest"]["config"]["evaluation"]["language"] = "th"
    thai = render(e)["REPORT.md"]
    assert "ที่มาของน้ำหนัก" in thai and "สมมติขึ้น" in thai and "กำลังซื้อ" in thai
    e.pop("audience")
    assert "เปรียบเทียบกลุ่มผู้ใช้" not in render(e)["REPORT.md"]


def test_offline_audience(cohort, tmp_path):
    payload = "</script><img src=x> | [x](bad)"
    cohort["audience"]["segments"][0]["source"] = payload
    files = render(cohort)
    assert "&lt;/script&gt;" in files["REPORT.md"]
    path = tmp_path / "study.html"
    path.write_text(files["DASHBOARD.html"], encoding="utf8")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        p = browser.new_page(offline=True, viewport={"width": 320, "height": 790})
        p.set_default_timeout(3500)
        p.goto(path.as_uri())
        panel = p.locator("#audience")
        assert payload in panel.inner_text() and panel.locator("img").count() == 0
        assert "+15.00 pp" in panel.inner_text()
        panel.locator("summary").first.press("Enter")
        expect(panel).to_contain_text("Contribution")
        choose(p, "#language", "th")
        assert "เปรียบเทียบกลุ่มผู้ใช้" in panel.inner_text()
        panel.locator("summary").last.press("Enter")
        expect(panel).to_contain_text("ความคล้ายของข้อความ")
        profile = p.locator("#journey .profile-attributes").first
        profile.locator("summary").press("Enter")
        expect(profile).to_contain_text("Interview fixture")
        expect(profile).to_contain_text("สมมติขึ้น")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        browser.close()
