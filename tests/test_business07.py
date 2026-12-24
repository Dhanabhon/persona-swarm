"""Fictional decisions. No live workers, human users or transactions."""

import json

import pytest
from business import AXES, TOPICS
from conftest import REVIEW, choose, cli, response
from experiments import report
from integrity import audit, check_worker, load_run
from playwright.sync_api import Error, sync_playwright
from runs import begin, finish, running, transition
from storage import atomic, read
from swarm import execute


def signal(topic, stance="support"):
    return {
        "topic": topic,
        "key": topic + "-terms",
        "subject": "Plus / Paper <Plan>",
        "stance": stance,
        "confidence": "medium",
        "evidence_id": "E1",
        "reason": "Review the first charge on Plans.",
    }


def decision(signals):
    return {
        "comprehension": "understood",
        "usability": "easy",
        "value": "insufficient",
        "intent": "decline",
        "willingness": "unwilling",
        "stage": "compare",
        "evidence_id": "E1",
        "signals": signals,
    }


def test_business_acceptance_and_dashboard(project):
    p = project
    q = begin(
        p,
        "custom",
        kind="fixture",
        agents=1,
        business=True,
        behavioral=True,
        direct_browser=True,
        language="en",
        evidence=["A.md"],
    )
    rid = q["run_id"]
    req = transition(p, rid, "start", "a-001")
    worker = response(req)
    task = worker["tasks"][0]
    task.update(
        decision="Plus is clear. I decline.",
        business=decision([signal(topic) for topic in TOPICS]),
        journey={
            "source": "direct",
            "device": "desktop",
            "outcome": "completed",
            "elapsed_ms": None,
            "stop": "Plans",
            "prediction": "Compare plans",
            "steps": [
                {"action": a, "target": "Plans", "evidence_id": "E1"} for a in ["open", "observe"]
            ],
        },
    )
    check = transition(p, rid, "submit", "a-001", body=json.dumps(worker))
    assert "error" not in check
    finish(p, rid, REVIEW)
    e = load_run(p, rid)
    b = e["business"]
    assert b["transactions"] is None and b["missing"] == 0
    assert b["funnel"] == {"offer": 1, "compare": 1, "select": 0, "checkout": 0}
    rec = b["records"][0]
    assert [rec[k] for k in ("comprehension", "task", "journey", "intent", "willingness")] == [
        "understood",
        "pass",
        "completed",
        "decline",
        "unwilling",
    ]
    assert len(b["opportunities"]) == 6
    assert e["usage"]["measured"] is None
    before = {
        name: p.run(rid, name).read_bytes()
        for name in ["evaluation.json", "REPORT.md", "DASHBOARD.html", "BACKLOG.md"]
    }
    execute("report", str(p.root), run=rid)
    assert all(p.run(rid, name).read_bytes() == data for name, data in before.items())
    assert b"understood" in before["REPORT.md"] and b"decline" in before["REPORT.md"]
    assert b"30 days" in before["BACKLOG.md"] and b"<Plan>" not in before["BACKLOG.md"]
    b["records"][0]["intent"] = "buy"
    with pytest.raises(ValueError, match="Business report"):
        audit(e)
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 780})
        page.set_default_timeout(3500)
        errors = []
        page.on("pageerror", lambda x: errors.append(str(x)))
        page.goto(p.run(rid, "DASHBOARD.html").as_uri())
        assert "decline" in page.locator("#business").inner_text()
        page.locator("#planning summary").filter(has_text="Token accounting").focus()
        page.keyboard.press("Enter")
        page.locator("#planning table").wait_for()
        assert "Unknown" in page.locator("#planning").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.set_viewport_size({"width": 1200, "height": 860})
        choose(page, "#language", "th")
        assert "ปฏิเสธ" in page.locator("#business").inner_text()
        assert not errors
        browser.close()


def test_unobserved_and_untrusted_business_fields(project):
    p = project
    rid = begin(p, "custom", kind="fixture", agents=1, business=True)["run_id"]
    req = transition(p, rid, "start", "a-001")
    m = running(p, rid)
    worker = response(req, empty=True)
    t = worker["tasks"][0]

    def validate():
        check_worker(m, m["assignments"][0], req["persona"]["type"], worker)

    with pytest.raises(ValueError, match="business"):
        validate()
    t["business"] = decision([])
    with pytest.raises(ValueError, match="cited"):
        validate()
    b = t["business"] = {**dict.fromkeys(AXES, "unknown"), "evidence_id": None, "signals": []}
    validate()
    b["transactions"] = 1
    with pytest.raises(ValueError, match="transactions"):
        validate()
    del b["transactions"]
    b["signals"] = [signal("pricing")]
    with pytest.raises(ValueError, match="signal evidence"):
        validate()
    b["signals"] = []
    transition(p, rid, "submit", "a-001", body=json.dumps(worker))
    obs = {
        "source_id": "fictional",
        "window": "sample",
        "eligible": 18,
        "observed": 19,
        "operator_verified": True,
    }
    with pytest.raises(ValueError, match="transaction"):
        finish(p, rid, {**REVIEW, "transactions": obs})
    obs["observed"] = 0
    finish(p, rid, {**REVIEW, "transactions": obs})
    data = load_run(p, rid)["business"]
    assert data["transactions"]["observed"] == 0 and data["totals"]["intent"] == {"unknown": 1}


def test_study_budget_and_matched_business_contrasts(project):
    p = project
    spec = {
        "template": "Consider {price}.",
        "success": "Explain the full bill.",
        "roles": ["customer"] * 12,
        "factors": {"price": ["10", "20"]},
    }
    atomic(p.root / "price.json", spec)
    args = [
        "experiment",
        "--kind",
        "fixture",
        "--adaptive",
        "--business",
        "--design",
        "price.json",
        "--evidence",
        "A.md",
    ]
    plan = cli(p, *args, "--preview")
    assert "id" not in plan and len(plan["variants"]) == 2
    total = plan["maximum_tokens"]
    assert cli(p, *args, "--token-budget", str(total - 1))["blocked"] == "token_budget"
    assert not list(p.path("runs").glob("*/manifest.json"))
    plan = cli(p, *args, "--token-budget", str(total + 5))
    assert sum(v["preflight"]["budget"] for v in plan["variants"]) == total + 5
    for v in plan["variants"]:
        rid = v["run_id"]
        assert running(p, rid)["adaptive"]["locked"] == 12
        for i in range(1, 13):
            aid = f"a-{i:03}"
            req = transition(p, rid, "start", aid)
            w = response(req)
            task = w["tasks"][0]
            task["measures"] = {
                "choice": "reject",
                "offer": "Plus",
                "behavior": "unknown",
                "option": "visible",
            }
            task["business"] = decision([signal("pricing", "counter" if i == 2 else "support")])
            if v["label"] == "B":
                task["business"]["intent"] = "unknown" if i == 1 else "defer"
            assert "error" not in transition(p, rid, "submit", aid, body=json.dumps(w))
        finish(p, rid, REVIEW)
        item = load_run(p, rid)["business"]["opportunities"][0]
        assert (
            len(item["support"]) == 11
            and len(item["counter"]) == 1
            and item["uncertainty"] == "high"
        )
    report(p, plan["id"])
    metrics = read(p.path("experiments", plan["id"], "COMPARISON.json"))["pairs"][0]["metrics"]
    assert metrics["intent"]["matched"] == 11 and len(metrics["intent"]["shifts"]) == 11
    assert not metrics["comprehension"]["shifts"]
