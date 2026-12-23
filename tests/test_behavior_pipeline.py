"""Fictional end-to-end workflow and archived record checks."""

import json

import pytest
from conftest import REVIEW, response
from handoff import collect, deliver, dispatch
from integrity import audit
from runs import begin, finish, running
from storage import read
from swarm import execute
from test_behavior import SHOT, image


def test_journey_roundtrip(project):
    p = project
    path = p.root / SHOT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image())
    opts = {
        "kind": "fixture",
        "agents": 1,
        "scenario_ids": ["concept-validation"],
        "evidence": ["A.md", SHOT],
        "behavioral": True,
    }
    rid = begin(p, "custom", **opts)["run_id"]
    job = dispatch(p, rid)["dispatch"][0]
    packet = read(p.run(rid, "dispatch", "a-001-1.json"))
    assert not packet["brief"]["direct_browser"] and "journey" in packet["contract"]
    result = response(packet["brief"])

    def send():
        deliver(p, rid, job["assignment"], 1, json.dumps(result))

    with pytest.raises(ValueError, match="journey"):
        send()
    task = result["tasks"][0]
    step = {"action": "observe", "target": "Plans", "evidence_id": "E1", "screenshot": SHOT}
    j = task["journey"] = {
        "source": "direct",
        "device": "desktop",
        "outcome": "partial",
        "stop": "Plans",
        "prediction": "May need help",
        "elapsed_ms": None,
        "steps": [step],
    }
    with pytest.raises(ValueError, match="Direct"):
        send()
    j["source"] = "shared"
    send()
    collect(p, rid, [job["assignment"]])
    finish(p, rid, REVIEW)
    f = p.run(rid, "evaluation.json")
    saved = f.read_bytes()
    e = read(f)
    assert e["behavior"]["devices"][0]["elapsed_ms"] is None
    e["behavior"]["reported"] = 0
    with pytest.raises(ValueError, match="Behavioral"):
        audit(e)
    execute("report", str(p.root), run=rid)
    assert saved == f.read_bytes()
    assert SHOT in p.run(rid, "REPORT.md").read_text(encoding="utf8")
    with pytest.raises(ValueError, match="baseline behavioral"):
        begin(p, "retest", kind="fixture", evidence=["B.md"], baseline=rid)


def test_no_silent_browser_upgrade(project):
    with pytest.raises(ValueError, match="Direct browser"):
        begin(project, "quick", direct_browser=True)
    rid = begin(
        project, "quick", behavioral=True, direct_browser=True, kind="fixture", evidence=["A.md"]
    )["run_id"]
    m = running(project, rid)
    assert m["direct_browser"]
    dispatch(project, rid)
    packet = read(project.run(rid, "dispatch", "a-001-1.json"))
    assert packet["brief"]["direct_browser"] and "read-only" in packet["protocol"]
    from storage import atomic

    m = running(project, rid)
    del m["direct_browser"]
    atomic(project.run(rid, "manifest.json"), m)
    with pytest.raises(ValueError, match="snapshot"):
        running(project, rid)
