"""Offline protocol checks. A local browser click does not establish native model access."""

import json
import subprocess
from pathlib import Path

import pytest
from analytics import compare
from conftest import REVIEW, cli, response
from control import check_tasks, probe, route
from doctor import diagnose
from handoff import collect, deliver, dispatch
from integrity import audit
from playwright.sync_api import sync_playwright
from runs import begin, checkpoint, finish, running, transition
from storage import atomic, read
from swarm import execute
from test_behavior import task

SETTINGS = {
    "kind": "fixture",
    "target": "pages.example",
    "stop_before": "Start trial",
    "execution": "computer-use",
    "devices": "mobile,desktop",
    "scenario_ids": ["concept-validation"],
}
AID = "a-001"


def reserve(p, **options):
    rid = begin(p, "custom", **{**SETTINGS, "agents": 1, **options})["run_id"]
    packet = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    return rid, packet


def record(packet):
    data = response(packet["brief"])
    t = data["tasks"][0]
    fixture = task()
    t["journey"] = fixture["journey"]
    del t["journey"]["steps"][1]["screenshot"]
    t["evidence"].extend(fixture["evidence"][1:])
    return data


def test_local_screen_probe_and_report(project):
    p = project
    m = cli(
        p,
        "custom",
        "--agents",
        "1",
        "--kind",
        "fixture",
        "--computer-use",
        "--devices",
        "mobile",
        "--target",
        "pages.example",
        "--stop-before",
        "Start trial",
        "--require-direct",
        "--scenario",
        "concept-validation",
    )
    rid = m["run_id"]
    packet = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    challenge = Path(packet["brief"]["challenge"])
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(offline=True, viewport={"width": 390, "height": 844})
        page.goto(challenge.as_uri())
        assert not page.locator("output").inner_text()
        page.screenshot()
        page.get_by_role("button").click()
        code = page.locator("output").inner_text()
        b.close()
    data = record(packet)

    def send():
        deliver(p, rid, AID, 1, json.dumps(data))

    with pytest.raises(ValueError, match="probe"):
        send()
    answer = {
        "status": "available",
        "tool": "offline-fixture",
        "channel": "computer-use",
        "isolated": True,
        "code": code,
    }
    for change in (
        {"code": "WRONG"},
        {"channel": "browser"},
        {"isolated": False},
        {"tool": "file:///private"},
        {"extra": "x"},
    ):
        with pytest.raises(ValueError):
            probe(p, rid, AID, 1, json.dumps({**answer, **change}))
    granted = json.loads(
        subprocess.check_output(packet["probe_argv"], input=json.dumps(answer), text=True)
    )
    assert granted["direct"] and granted["execution"] == "computer-use"
    assert code not in p.run(rid, "control", "a-001-1.json").read_text(encoding="utf8")
    with pytest.raises(ValueError, match="already"):
        probe(p, rid, AID, 1, json.dumps(answer))
    data["tasks"][0]["journey"]["device"] = "desktop"
    with pytest.raises(ValueError, match="device"):
        send()
    data = record(packet)
    send()
    collect(p, rid, [AID])
    finish(p, rid, REVIEW)
    evaluation = read(p.run(rid, "evaluation.json"))
    assert evaluation["behavior"]["execution"][0]["execution"] == "computer-use"
    assert code not in json.dumps(evaluation)
    before = p.run(rid, "DASHBOARD.html").read_bytes()
    assert b"Execution coverage" in before and "วิธีที่ใช้จริง".encode() in before
    execute("report", str(p.root), run=rid)
    assert p.run(rid, "DASHBOARD.html").read_bytes() == before
    with pytest.raises(ValueError, match="execution policy"):
        begin(
            p,
            "retest",
            kind="fixture",
            baseline=rid,
            evidence=["B.md"],
            behavioral=True,
            direct_browser=True,
        )
    other = read(p.run(rid, "evaluation.json"))
    other["manifest"]["assignments"][0]["probe"]["tool"] = "different"
    assert not compare(evaluation, other)["comparable"]
    with pytest.raises(ValueError, match="Behavioral"):
        audit(other)


@pytest.mark.parametrize("status", ["unsafe", "failed", "unknown", "unavailable"])
def test_unavailable_fallback(project, status):
    p = project
    rid, packet = reserve(p, evidence=["A.md"])
    result = probe(p, rid, AID, 1, json.dumps({"status": status}))
    assert result["execution"] == "evidence" and not result["direct"]
    data = record(packet)
    with pytest.raises(ValueError, match="shared"):
        deliver(p, rid, AID, 1, json.dumps(data))
    j = data["tasks"][0]["journey"]
    j.update(source="shared", elapsed_ms=None, outcome="partial", steps=j["steps"][-1:])
    del j["timing_evidence_id"]
    deliver(p, rid, AID, 1, json.dumps(data))
    collect(p, rid, [AID])
    finish(p, rid, REVIEW)
    report = read(p.run(rid, "REPORT.json"))
    assert report["behavior"]["execution"][0]["probe"] == status
    assert report["behavior"]["devices"][1]["clicks"] is None


def test_blocked_retry_and_capacity(project):
    p = project
    rid, packet = reserve(p, require_direct=True, agents=2, capacity=8)
    assert checkpoint(p, rid, "resume", capacity=4)["capacity"] == 1
    assert probe(p, rid, AID, 1, '{"status":"unavailable"}')["execution"] == "blocked"
    with pytest.raises(ValueError, match="probe"):
        deliver(p, rid, AID, 1, json.dumps(record(packet)))
    transition(p, rid, "fail", AID, error="No tool")
    first = running(p, rid)["assignments"][0]["challenge"]
    dispatch(p, rid)
    current = running(p, rid)["assignments"][0]
    assert current["challenge"] != first and "probe" not in current
    receipt = read(p.run(rid, "control", "a-001-1.json"))
    assert receipt["execution"] == "blocked" and receipt["probe"] == {"status": "unavailable"}
    with pytest.raises(ValueError):
        probe(p, rid, AID, 1, '{"status":"failed"}')
    transition(p, rid, "fail", AID, error="No tool", final=True)
    second = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    assert second["brief"]["execution"]["device"] == "desktop"


def test_time_budget_is_per_attempt_across_tasks(project, monkeypatch):
    monkeypatch.setattr("control.secrets.token_hex", lambda _: "1234abcd")
    rid, packet = reserve(project, timeout_seconds=1)
    probe(
        project,
        rid,
        AID,
        1,
        json.dumps(
            {
                "status": "available",
                "tool": "offline-fixture",
                "isolated": True,
                "channel": "computer-use",
                "code": "1234ABCD",
            }
        ),
    )
    m = running(project, rid)
    job = m["assignments"][0]
    tasks = [record(packet)["tasks"][0] for _ in range(2)]
    for t in tasks:
        t["journey"]["elapsed_ms"] = 500
    check_tasks(m, job, tasks)
    tasks[1]["journey"]["elapsed_ms"] = 501
    with pytest.raises(ValueError, match="timeout"):
        check_tasks(m, job, tasks)


@pytest.mark.parametrize(
    "mode,inputs,expected",
    [
        ("auto", [], "simulation"),
        ("auto", ["A.md"], "evidence"),
        ("simulation", [], "simulation"),
        ("evidence", ["A.md"], "evidence"),
    ],
)
def test_noninteractive(project, mode, inputs, expected):
    p = project
    rid = begin(p, "quick", kind="fixture", execution=mode, evidence=inputs)["run_id"]
    packet = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    assert "probe_argv" not in packet and "challenge" not in packet["brief"]
    m = running(p, rid)
    assert route(m, m["assignments"][0]) == expected and "direct_browser" not in m


@pytest.mark.parametrize(
    "opts",
    [
        {"target": "*.example.com"},
        {"target": "https://example.test"},
        {"target": "example.test?key=hi"},
        {"target": None},
        {"stop_before": ""},
        {"stop_before": "contact@example.org"},
        {"control_slots": 0},
        {"devices": "mobile,mobile"},
        {"devices": "phone"},
        {"max_actions": 0},
        {"timeout_seconds": 1801},
        {"kind": "single-agent", "accept_single": True},
        {"direct_browser": True},
        {"execution": "simulation"},
        {"execution": "evidence"},
    ],
)
def test_invalid_scope(project, opts):
    with pytest.raises(ValueError):
        reserve(project, **opts)


def test_host_does_not_grant_control(project):
    state = diagnose(project.root, native="available", slots=3)
    assert state["computer_use"]["candidate_capacity"] == 0
    state = diagnose(
        project.root, native="available", slots=2, screen_control="available", screen_slots=1
    )
    assert state["computer_use"]["candidate_capacity"] == 1
    assert state["computer_use"]["worker_check_required"]
    with pytest.raises(ValueError):
        diagnose(project.root, screen_slots=1)


def test_policy_snapshot(project):
    p = project
    rid, _ = reserve(p)
    m = running(p, rid)
    m["execution"]["max_actions"] += 1
    atomic(p.run(rid, "manifest.json"), m)
    with pytest.raises(ValueError, match="snapshot"):
        running(p, rid)


@pytest.mark.parametrize("mode", ["auto", "browser"])
def test_browser_route_and_ignored_weak_proof(project, mode, monkeypatch):
    monkeypatch.setattr("control.secrets.token_hex", lambda _: "1234abcd")
    p = project
    rid, packet = reserve(p, execution=mode, max_actions=2)
    result = probe(
        p,
        rid,
        AID,
        1,
        json.dumps(
            {
                "status": "available",
                "channel": "browser",
                "isolated": True,
                "tool": "browser-test",
                "code": "1234ABCD",
            }
        ),
    )
    assert result["execution"] == "browser"
    with pytest.raises(ValueError, match="budget"):
        deliver(p, rid, AID, 1, json.dumps(record(packet)))
    data = record(packet)
    j = data["tasks"][0]["journey"]
    j["steps"][0]["action"] = "observe"
    j["steps"][1]["evidence_id"] = "E1"
    with pytest.raises(ValueError, match="distinct"):
        deliver(p, rid, AID, 1, json.dumps(data))
    j["steps"][1]["evidence_id"] = "E2"
    j["elapsed_ms"] = 300001
    with pytest.raises(ValueError, match="timeout"):
        deliver(p, rid, AID, 1, json.dumps(data))
    j["elapsed_ms"] = 230
    deliver(p, rid, AID, 1, json.dumps(data))
    collect(p, rid, [AID])
    finish(p, rid, REVIEW)
    assert read(p.run(rid, "REPORT.json"))["behavior"]["execution"][0]["execution"] == "browser"


def test_unsupported_without_inputs_cannot_rate(project):
    p = project
    rid, packet = reserve(p)
    assert probe(p, rid, AID, 1, '{"status":"unsafe"}')["execution"] == "simulation"
    data = record(packet)
    with pytest.raises(ValueError, match="Simulation"):
        deliver(p, rid, AID, 1, json.dumps(data))
    t = data["tasks"][0]
    t.update(
        evidence=[],
        checks=[],
        findings=[],
        outcome="unknown",
        reasons={},
        scores=dict.fromkeys(t["scores"]),
    )
    j = t["journey"]
    j.update(source="simulated", steps=[], outcome="unknown", elapsed_ms=None)
    del j["timing_evidence_id"]
    deliver(p, rid, AID, 1, json.dumps(data))
    collect(p, rid, [AID])
    finish(p, rid, REVIEW)
    assert read(p.run(rid, "REPORT.json"))["behavior"]["devices"][1]["direct"] == 0


def test_full_cohort_does_not_grant_100_screens(project):
    p = project
    m = cli(
        p,
        "swarm",
        "--agents",
        "100",
        "--approve-estimate",
        "--kind",
        "fixture",
        "--computer-use",
        "--target",
        "pages.example",
        "--stop-before",
        "Save",
        "--capacity",
        "6",
        "--control-slots",
        "2",
        "--devices",
        "mobile,desktop",
        "--require-direct",
    )
    assert m["counts"]["requested"] == 100 and m["capacity"] == 2
    dispatched = dispatch(p, m["run_id"])["dispatch"]
    assert len(dispatched) == 2
    packets = [read(Path(item["packet"])) for item in dispatched]
    assert [k["brief"]["execution"]["device"] for k in packets] == ["mobile", "desktop"]
    assert len({k["brief"]["challenge"] for k in packets}) == 2
    assert all("probe_argv" in k for k in packets)


def test_strict_unavailable_no_successful_journeys(project):
    p = project
    rid, _ = reserve(p, require_direct=True)
    checkpoint(p, rid, "pause", reason="Stop controls")
    with pytest.raises(ValueError, match="No active"):
        probe(p, rid, AID, 1, '{"status":"failed"}')
    checkpoint(p, rid, "resume")
    probe(p, rid, AID, 1, '{"status":"unavailable"}')
    transition(p, rid, "fail", AID, final=True, error="Isolated tool unavailable")
    result = finish(p, rid, REVIEW)
    assert result["status"] == "failed"
    b = read(p.run(rid, "REPORT.json"))["behavior"]
    assert b["reported"] == 0 and b["execution"][0]["execution"] == "failed"
    assert b["execution"][0]["probe"] == "unavailable"
