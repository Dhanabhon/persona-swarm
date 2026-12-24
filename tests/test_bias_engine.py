"""Offline protocol checks. Synthetic responses never represent user research."""

import json
from pathlib import Path

import pytest
from analytics import compare
from conftest import REVIEW, response
from handoff import deliver, dispatch
from integrity import audit, load_run
from runs import begin, finish, queue, running, transition
from storage import read

LEVELS = ("standard", "strict", "adversarial")
CHALLENGE = {
    "counterevidence": "E1 does give the price.",
    "alternative": "Keep a paper diary.",
    "change": "Show the renewal date before signup.",
}
PANEL = [
    {"role": role, "id": f"observer-{role}", "assessment": f"Fixture review for {role}"}
    for role in ("evidence", "bias", "devil", "statistics", "business")
]


@pytest.mark.parametrize("level", LEVELS)
def test_bias_packet(project, level):
    rid = begin(project, "quick", kind="fixture", bias=level)["run_id"]
    (job,) = dispatch(project, rid)["dispatch"]
    doc = read(Path(job["packet"]))
    assert doc["brief"]["bias"] == level
    assert "Accuracy over approval" in doc["contract"]
    assert ("counterevidence" in doc["brief"]["anti_bias"]) == (level != "standard")
    if level != "standard":
        body = response(doc["brief"])
        with pytest.raises(ValueError, match="task bias"):
            deliver(project, rid, job["assignment"], 1, json.dumps(body))
        for task in body["tasks"]:
            task["bias"] = dict(CHALLENGE, change=" ")
        with pytest.raises(ValueError):
            deliver(project, rid, job["assignment"], 1, json.dumps(body))


def review_panel(project, rid, panel=PANEL):
    from runs import review_transition

    for result in panel:
        role = result["role"]
        review_transition(project, rid, "review-start", role)
        review_transition(project, rid, "review-submit", role, body=json.dumps(result))


def complete(project, level=None):
    rid = begin(project, "quick", kind="fixture", bias=level, evidence=["A.md"])["run_id"]
    while ids := queue(running(project, rid))["queue"]:
        for aid in ids:
            task = transition(project, rid, "start", aid)
            result = response(task)
            if level in ("strict", "adversarial"):
                for item in result["tasks"]:
                    item["bias"] = CHALLENGE
            status = transition(project, rid, "submit", aid, body=json.dumps(result))
            assert "error" not in status, status
    panel = dict(REVIEW, reviewers=PANEL)
    if level == "adversarial":
        with pytest.raises(ValueError, match="five reviewers"):
            finish(project, rid, REVIEW)
        review_panel(project, rid)
        finish(project, rid, panel)
    else:
        with pytest.raises(ValueError, match="only for adversarial"):
            finish(project, rid, panel)
        finish(project, rid, REVIEW)
    return load_run(project, rid)


@pytest.mark.parametrize("level", LEVELS)
def test_bias_lifecycle(project, level):
    data = complete(project, level)
    rid = data["manifest"]["run_id"]
    assert len(data["agents"]) == 3
    assert data["manifest"]["counts"]["workers"] == 0
    opts = {"kind": "fixture", "evidence": ["B.md"], "baseline": rid}
    other = LEVELS[(LEVELS.index(level) + 1) % 3]
    with pytest.raises(ValueError, match="same --bias"):
        begin(project, "retest", bias=other, **opts)
    retest = begin(project, "retest", **opts)
    assert running(project, retest["run_id"])["bias"] == level
    if level == "adversarial":
        first, second, *_ = data["review"]["reviewers"]
        for key, value in [*second.items(), ("id", "buyer-001")]:
            previous = first[key]
            first[key] = value
            with pytest.raises(ValueError):
                audit(data)
            first[key] = previous


def test_bias_comparison(project):
    standard = complete(project)
    assert standard["manifest"]["bias"] == "standard"
    comparison = compare(standard, complete(project, "strict"))
    assert not comparison["comparable"]
    assert comparison["deltas"]["overall"] is None
    with pytest.raises(ValueError, match="independent"):
        begin(project, "quick", kind="single-agent", accept_single=True, bias="adversarial")
