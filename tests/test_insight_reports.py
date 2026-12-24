"""Exercise the bilingual views of verified offline fixtures, without calling a model."""

import json
import re

import pytest
from conftest import REVIEW, choose, response, run_fixture
from playwright.sync_api import Error, sync_playwright
from render import render
from runs import begin, finish, queue, running, transition
from storage import read


@pytest.mark.parametrize("language", ["en", "th"])
def test_perspectives_and_token_ledger(project, language):
    p = project
    rid = begin(
        p,
        "custom",
        kind="fixture",
        agents=5,
        language=language,
        capacity=2,
        evidence=["A.md"],
        token_budget=250000,
    )["run_id"]
    while pending := queue(running(p, rid))["queue"]:
        jobs = [transition(p, rid, "start", aid) for aid in pending]
        for job in jobs:
            dissents = job["persona"]["id"] == "customer-001"
            worker = response(job, version="A" if dissents else "B")
            if dissents:
                worker["tasks"][0].update(outcome="fail", condition="I need the exact charge.")
            transition(
                p, rid, "submit", job["assignment_id"], body=json.dumps(worker), tokens_used=725
            )
    finish(p, rid, REVIEW)
    evaluation = read(p.run(rid, "evaluation.json"))
    original = json.dumps(evaluation)
    files = render(evaluation)
    assert json.dumps(evaluation) == original
    report, summary = files["REPORT.md"], files["SUMMARY.md"]
    assert re.findall(r"^## (\d+)\.", report, re.MULTILINE) == list("12345678")
    for text in (report, summary):
        assert "custom" in text and "3625" in text and "250000" in text
        assert ("5/5" in text) and ("1/4" in text)
        assert "3/4" in text
        assert ("Minority" if language == "en" else "เสียงข้างน้อย") in text
        assert ("Conflicting checks" if language == "en" else "ผลตรวจที่ขัดแย้งกัน") in text
    assert "246375" in report and "5/5" in report
    assert ("Saturation" if language == "en" else "ความอิ่มตัว") in report
    section = report.split("## 6.")[1].split("## 7.")[0]
    assert "customer-001" in section and "I need the exact charge." in section
    assert "plans-terms" in section and "Plus ฿99/month" in section


def test_legacy_run_has_no_manufactured_metadata(project):
    evaluation = run_fixture(project, language="en")
    evaluation.pop("insights")
    for key in ("budget", "diversity"):
        del evaluation["manifest"][key]
    for assignment in evaluation["manifest"]["assignments"]:
        assignment.pop("batch")
        assignment.pop("charges")
    files = render(evaluation)
    assert "Batch schedule" not in files["REPORT.md"]
    assert "Token limit" not in files["SUMMARY.md"]
    assert "PS-001" in files["REPORT.md"]


def test_swarm_dashboard_has_bounded_initial_render_and_keyboard_access(project):
    e = run_fixture(project, "swarm", capacity=6, language="en", token_budget=5_000_000)
    rid = e["manifest"]["run_id"]
    page_file = project.run(rid, "DASHBOARD.html")
    assert len(e["agents"]) == 100
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 760})
        page.set_default_timeout(4500)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(page_file.as_uri())

        def check_numbers():
            budget = e["manifest"]["budget"]
            stats = page.locator("#execution-stats dd").all_text_contents()
            for key in ("limit", "planned", "used", "reserved", "remaining"):
                assert f"{budget[key]:,}" in stats
            assert "100/100" in stats and "0" in stats
            assert page.locator("#run").text_content() == rid
            assert page.locator("#overall").text_content() == f"{e['scorecard']['overall']:.2f}"
            assert (
                json.loads(page.locator("#evaluation").text_content())["manifest"]["budget"]
                == budget
            )

        check_numbers()
        assert "swarm" in page.locator("#execution").inner_text()
        assert "Plateau observed" in page.locator("#saturation").inner_text()
        assert "100 / 100" in page.locator("#voices-count").inner_text()
        assert page.locator("#voices article").count() == 12
        page.locator("#voices .more").press("Enter")
        assert page.locator("#voices article").count() == 24
        choose(page, "#perspective", "minority")
        assert page.locator("#voices article").count() == 0
        choose(page, "#perspective", "brand")
        assert "brand-" in page.locator("#voices article").first.inner_text()
        page.locator("#execution summary").press("Enter")
        assert page.locator("#schedule table").is_visible()
        assert page.locator("#schedule tbody tr").count() == len(
            e["insights"]["saturation"]["batches"]
        )
        choose(page, "#language", "th")
        check_numbers()
        assert "เสียงข้างมาก" in page.locator("#split").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator("#journey article").count() == 12
        choose(page, "#persona", e["personas"][-1]["id"])
        assert page.locator("#journey article").count() == 1
        assert not errors
        browser.close()
