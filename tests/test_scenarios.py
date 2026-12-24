"""Synthetic controls for scenario comparisons. No provider or product calls."""

import json

import pytest
from conftest import REVIEW, cli, response
from experiments import expand, report
from runs import finish, transition
from scenario_audit import inspect_brief
from storage import atomic, read

SPEC = {
    "template": "Consider {period} with {deadline}.",
    "success": "Explain the offer and next step.",
    "roles": ["buyer", "customer"],
    "factors": {
        "period": ["short", "medium", "long"],
        "deadline": ["exactly on time", "within a minute"],
    },
}


def test_audit_preserves_source_and_redacts(project):
    s = "Obviously everyone must buy within exactly 2 days. token=secret"
    atomic(project.path("product.md"), s)
    a = cli(project, "scenario-audit", "--language", "en")
    assert {f["code"] for f in a["flags"]} >= {
        "leading",
        "forced",
        "assumption",
        "threshold",
        "constraint",
    }
    assert "secret" not in str(a)
    assert project.path("product.md").read_text() == s
    assert inspect_brief({"task": "ต้องเลือกให้ตรงเวลา 2 วัน"}, "th")["flags"]
    assert not inspect_brief({"task": "Describe the next step."}, "en")["flags"]


@pytest.mark.parametrize(
    "change",
    [
        {"template": "{unknown}"},
        {"roles": ["brand"]},
        {"roles": []},
        {"factors": {"period": ["A", "a"]}},
        {"template": "{period}", "factors": {"period": list(map(str, range(27)))}},
    ],
)
def test_invalid_design(change):
    with pytest.raises(ValueError):
        expand({**SPEC, **change}, "th")


def test_factorial(project):
    p = project
    atomic(p.root / "design.json", SPEC)
    args = ["--design", "design.json", "--language", "en"]
    preview = cli(p, "scenario-audit", *args)
    assert preview["assignments"] == 12 and not list(p.path("runs").glob("*/manifest.json"))
    plan = cli(p, "experiment", *args, "--kind", "fixture", "--evidence", "A.md")
    first = plan["variants"][0]["run_id"]
    assert read(p.run(first, "SCENARIO-AUDIT.json"))["flags"]
    with pytest.raises(ValueError):
        report(p, plan["id"])
    for v in plan["variants"]:
        rid = v["run_id"]
        for i in (1, 2):
            aid = f"a-00{i}"
            req = transition(p, rid, "start", aid)
            assert req["product"] == v["task"] and "variants" not in req
            res = response(req)
            res["tasks"][0]["measures"] = {
                "offer": "Free",
                "option": "absent",
                "behavior": "unknown",
                "choice": "use" if i == 1 and v["label"] == "B" else "defer",
            }
            transition(p, rid, "submit", aid, body=json.dumps(res))
        finish(p, rid, REVIEW)
    output = cli(p, "experiment-report", "--id", plan["id"])
    assert output["contrasts"] == 9
    directory = p.path("experiments", plan["id"])
    comparison = read(directory / "COMPARISON.json")
    assert comparison["pairs"][0]["metrics"]["behavior"] == {
        "matched": 0,
        "unknown": 2,
        "shifts": [],
    }
    assert comparison["pairs"][0]["metrics"]["choice"]["shifts"] == [
        {"persona": "buyer-001", "before": "defer", "after": "use"}
    ]
    page = (directory / "DASHBOARD.html").read_text()
    assert "Scenario sensitivity" in page and "ผลของการเปลี่ยนโจทย์" in page
    plan["variants"][1]["run_id"] = first
    atomic(directory / "PLAN.json", plan)
    with pytest.raises(ValueError, match="Mismatched variant"):
        report(p, plan["id"])


@pytest.mark.parametrize("bias", ["standard", "strict", "adversarial"])
def test_blind_ab_and_missing_observation(project, bias):
    from handoff import deliver, dispatch
    from test_bias_engine import CHALLENGE, PANEL

    p = project
    spec = {
        **SPEC,
        "template": "Decide {time} <img src=x>.",
        "roles": ["buyer"],
        "factors": {"time": ["now", "tomorrow"]},
    }
    atomic(p.root / "ab.json", spec)
    args = ["--design", "ab.json", "--bias", bias]
    preview = cli(p, "scenario-audit", *args)
    assert preview["reviewers"] == (10 if bias == "adversarial" else 0)
    plan = cli(p, "experiment", *args, "--kind", "fixture", "--evidence", "A.md")
    for arm in plan["variants"]:
        rid = arm["run_id"]
        dispatch(p, rid)
        packet = read(p.run(rid, "dispatch", "a-001-1.json"))
        assert "tomorrow" not in str(packet) if arm["label"] == "A" else "tomorrow" in str(packet)
        assert "measures" in packet["contract"]
        r = response(packet["brief"], empty=True)
        t = r["tasks"][0]
        if bias != "standard":
            t["bias"] = CHALLENGE
        with pytest.raises(ValueError, match="measures"):
            deliver(p, rid, "a-001", 1, json.dumps(r))
        t["measures"] = dict.fromkeys(["offer", "option", "behavior", "choice"], "unknown")
        t["measures"]["behavior"] = "verified"
        with pytest.raises(ValueError, match="Unsupported"):
            deliver(p, rid, "a-001", 1, json.dumps(r))
        t["measures"]["behavior"] = "unknown"
        transition(p, rid, "submit", "a-001", body=json.dumps(r))
        if bias == "adversarial":
            from test_bias_engine import review_panel

            review_panel(p, rid)
        finish(p, rid, {**REVIEW, "reviewers": PANEL} if bias == "adversarial" else REVIEW)
    assert report(p, plan["id"])["contrasts"] == 1
    page = p.path("experiments", plan["id"], "DASHBOARD.html").read_text()
    assert "<img" not in page and "&lt;img" in page
