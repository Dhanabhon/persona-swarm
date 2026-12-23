"""Fictional goal, real offline surfaces. No model or product network calls."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from conftest import REVIEW, cli
from control import probe
from handoff import collect, deliver, dispatch
from integrity import audit
from playwright.sync_api import sync_playwright
from runs import checkpoint, finish, running, transition
from sessions import ActionBudget, change, isolated_browser
from storage import read
from swarm import execute
from test_control import AID, record, reserve


def start(p, **options):
    return reserve(p, **{"execution": "browser", "autonomous": True, **options})


def open_args(pkt, surface="pocket-01"):
    return {
        "session": pkt["brief"]["session"],
        "surface": surface,
        "prediction": record(pkt)["tasks"][0]["journey"]["prediction"],
    }


def close_args(pkt, reason="verified"):
    return {
        "session": pkt["brief"]["session"],
        "cleaned": True,
        "reason": reason,
        "journey": record(pkt)["tasks"][0]["journey"],
    }


def challenge(p, rid, pkt, page):
    b = pkt["brief"]
    page.goto(Path(b["challenge"]).as_uri())
    page.get_by_role("button").click()
    proof = {
        "session": b["session"],
        "status": "available",
        "tool": "offline-fixture",
        "isolated": True,
        "channel": "browser",
        "code": page.locator("output").inner_text(),
    }
    return probe(p, rid, b["assignment_id"], b["attempt"], json.dumps(proof))


def test_real_offline_contexts_and_reconstruction(project):
    p = project
    rid, a = start(p, agents=2, capacity=2, control_slots=2, devices="mobile")
    b = read(p.run(rid, "dispatch", "a-002-1.json"))
    assert a["brief"]["goal"] == b["brief"]["goal"]
    assert a["brief"]["session"] != b["brief"]["session"]

    def scope(pkt):
        x = pkt["brief"]
        return isolated_browser(
            browser, p, rid, x["assignment_id"], 1, x["session"], open_args(pkt)["prediction"]
        )

    def prepare(pkt, ctx):
        page = ctx.new_page()
        assert challenge(p, rid, pkt, page)["direct"]
        ctx.route(
            "**/*",
            lambda route: route.fulfill(
                content_type="text/html",
                body="""<input><button onclick="localStorage.chosen='preview'">Preview</button><button onclick="localStorage.chosen='plans'">Plans</button>""",
            ),
        )
        page.goto("https://pages.example/")
        assert page.evaluate("localStorage.chosen") is None
        return page

    def decision(pkt, label, reason):
        answer = record(pkt)
        j = answer["tasks"][0]["journey"]
        j["steps"] = [
            j["steps"][0],
            {"action": "click", "target": label, "evidence_id": "E2"},
            {"action": "stop", "target": "Exit", "evidence_id": "E4"},
        ]
        j["outcome"] = "abandoned" if reason == "voluntary" else "safety-stop"
        j["stop"] = reason
        return answer

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        with scope(a) as (first, one):
            x = prepare(a, first)
            x.get_by_text("Preview").click()
            first.add_cookies(
                [{"name": "draft", "value": "private", "url": "https://pages.example/"}]
            )
            with scope(b) as (second, two):
                y = prepare(b, second)
                assert not second.cookies()
                y.get_by_text("Plans").click()
                assert y.evaluate("localStorage.chosen") == "plans"
                other = decision(b, "Plans", "voluntary")
                two.update(reason="voluntary", journey=other["tasks"][0]["journey"])
            assert y.is_closed() and not x.is_closed()
            assert x.evaluate("localStorage.chosen") == "preview"
            main = decision(a, "Preview", "boundary")
            one.update(reason="boundary", journey=main["tasks"][0]["journey"])
        assert not browser.contexts
        browser.close()
    mismatch = deepcopy(main)
    mismatch["tasks"][0]["journey"]["steps"][1]["target"] = "Plans"
    with pytest.raises(ValueError, match="closed"):
        deliver(p, rid, AID, 1, json.dumps(mismatch))
    for data in (other, main):
        deliver(p, rid, data["assignment_id"], 1, json.dumps(data))
    collect(p, rid, [AID, "a-002"])
    finish(p, rid, REVIEW)
    e = read(p.run(rid, "evaluation.json"))
    summary = e["behavior"]["autonomous"]
    assert len(summary["paths"]) == 2 and summary["opened"] == summary["cleaned"] == 2
    assert {s["reason"] for s in summary["paths"]} == {"boundary", "voluntary"}
    before = p.run(rid, "DASHBOARD.html").read_bytes()
    assert b"Autonomous journeys" in before and "เส้นทางที่เลือกเอง".encode() in before
    execute("report", str(p.root), run=rid)
    assert p.run(rid, "DASHBOARD.html").read_bytes() == before
    summary["paths"].clear()
    with pytest.raises(ValueError, match="Behavioral"):
        audit(e)


@pytest.mark.parametrize(
    "options",
    [
        {"execution": "auto"},
        {"execution": "simulation"},
        {"execution": None},
        {"execution": "evidence", "evidence": ["A.md"]},
        {"scenario_ids": ["concept-validation", "onboarding"]},
    ],
)
def test_explicit_goal_required(project, options):
    with pytest.raises(ValueError):
        start(project, **options)


def test_cli_guard_cleanup_and_retry(project):
    p = project
    rid, a = start(p)

    def cmd(action, d):
        return cli(p, action, "--run", rid, "--assignment", AID, "--attempt", "1", body=d)

    with pytest.raises(ValueError):
        probe(p, rid, AID, 1, '{"status":"unavailable"}')
    assert cmd("session-open", open_args(a))["state"] == "open"
    with pytest.raises(ValueError):
        transition(p, rid, "fail", AID, error="still open")
    checkpoint(p, rid, "pause", reason="interrupt")
    close = {"reason": "failed", "session": a["brief"]["session"], "cleaned": True}
    with pytest.raises(ValueError):
        change(p, rid, AID, 1, "session-close", {**close, "cleaned": False})
    assert cmd("session-close", close)["state"] == "closed"
    transition(p, rid, "fail", AID, error="interrupted")
    checkpoint(p, rid, "resume")
    b = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    assert b["brief"]["session"] != a["brief"]["session"]
    for data in [open_args(a), open_args(b), open_args(b, "/private/path")]:
        with pytest.raises(ValueError):
            change(p, rid, AID, 2, "session-open", data)
    transition(p, rid, "fail", AID, error="Unavailable", not_started=True)
    assert running(p, rid)["assignments"][0]["status"] == "failed"
    finish(p, rid, REVIEW)
    result = read(p.run(rid, "evaluation.json"))["behavior"]["autonomous"]
    assert result == {"attempts": 2, "opened": 1, "cleaned": 1, "retries": 1, "paths": []}


@pytest.mark.parametrize("trigger", ["limit", "timeout", "blocked"])
def test_budget_and_stale_guards(project, trigger, monkeypatch):
    p = project
    monkeypatch.setattr("control.secrets.token_hex", lambda n: "ab" * n)
    rid, pkt = start(p, max_actions=1, timeout_seconds=1)
    key = pkt["brief"]["session"]
    change(p, rid, AID, 1, "session-open", open_args(pkt))
    gate = ActionBudget(p, rid, AID, 1, key)
    with pytest.raises(ValueError):
        gate.admit("open")
    proof = {
        "status": "available",
        "tool": "offline",
        "code": "AB" * 4,
        "channel": "browser",
        "isolated": True,
    }
    with pytest.raises(ValueError):
        probe(p, rid, AID, 1, json.dumps({**proof, "session": "other"}))
    probe(p, rid, AID, 1, json.dumps({**proof, "session": key}))
    assert gate.admit("open") is None
    if trigger == "timeout":
        gate.clock = lambda: gate.started + 1
    if trigger == "blocked":
        checkpoint(p, rid, "pause", reason="cancel")
    assert gate.admit("click") == trigger
    with pytest.raises(ValueError):
        gate.admit("observe")
    with pytest.raises(ValueError, match="mismatch"):
        change(p, rid, AID, 1, "session-close", close_args(pkt, "voluntary"))


def test_exception_closes_only_owned_context(project):
    p = project
    rid, pkt = start(p)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        with (
            pytest.raises(RuntimeError),
            isolated_browser(browser, p, rid, AID, 1, pkt["brief"]["session"], "Check privacy"),
        ):
            raise RuntimeError("interrupted")
        assert not browser.contexts
        browser.close()
    row = running(p, rid)["assignments"][0]["sessions"][0]
    assert row["state"] == "closed" and row["reason"] == "failed"


def test_swarm_device_balance(project):
    from collections import Counter

    from control import device
    from runs import begin

    p = project
    rid = begin(
        p,
        "swarm",
        kind="fixture",
        autonomous=True,
        execution="browser",
        target="pages.example",
        stop_before="Start trial",
        devices="desktop,mobile",
        scenario_ids=["concept-validation"],
    )["run_id"]
    m = running(p, rid)
    people = read(p.run(rid, "PERSONAS.json"))
    groups = Counter(
        (person["type"], device(m["execution"], a))
        for person, a in zip(people, m["assignments"], strict=True)
    )
    assert sum(groups.values()) == 100
    for role in {p["type"] for p in people}:
        assert abs(groups[role, "mobile"] - groups[role, "desktop"]) <= 1


@pytest.mark.parametrize(
    "invalid",
    [
        {"device": "desktop"},
        {"elapsed_ms": 310000},
        {"stop": "/Users/example/secret"},
        {"steps": []},
        {"timing_evidence_id": "E44"},
        {"prediction": "I read the outcome already."},
    ],
)
def test_reject_invalid_closure_before_locking_receipt(project, monkeypatch, invalid):
    p = project
    monkeypatch.setattr("control.secrets.token_hex", lambda n: "ab" * n)
    rid, pkt = start(p)
    key = pkt["brief"]["session"]
    change(p, rid, AID, 1, "session-open", open_args(pkt))
    proof = {
        "status": "available",
        "tool": "offline",
        "code": "AB" * 4,
        "channel": "browser",
        "isolated": True,
        "session": key,
    }
    probe(p, rid, AID, 1, json.dumps(proof))
    data = close_args(pkt)
    data["journey"].update(invalid)
    with pytest.raises(ValueError):
        change(p, rid, AID, 1, "session-close", data)
    assert running(p, rid)["assignments"][0]["sessions"][0]["state"] == "open"
    change(p, rid, AID, 1, "session-close", close_args(pkt))
    assert running(p, rid)["assignments"][0]["sessions"][0]["state"] == "closed"
