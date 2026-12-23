"""Offline protocol fixtures. Never imported by the distributed Skill."""

import json
import shutil
import subprocess
import sys

import pytest
from analytics import DIMENSIONS
from profiles import initialize
from runs import begin, finish, queue, running, transition
from storage import ROOT, Project, read

REPO = ROOT.parents[1]
MOBILE = REPO / "examples/mobile-app"
TEN = REPO / "tests/fixtures/ten.yaml"
REVIEW = {
    "risk": "People may assume backup is automatic.",
    "experiment": "Check whether four of five participants explain the first bill without hints.",
    "missing": [],
}


@pytest.fixture
def project(tmp_path):
    target = tmp_path / "ทดสอบ พื้นที่"
    target.mkdir()
    p = Project(target)
    initialize(p, "mobile-app", "Pocket Pages")
    for name in ("product.md", "brand.md", "config.yaml"):
        shutil.copy(MOBILE / name, p.path(name))
    for name in ("A.md", "B.md"):
        shutil.copy(MOBILE / name, p.root / name)
    return p


def cli(p, *args, skill=ROOT, script="swarm", body=None, ok=True):
    proc = subprocess.run(
        [
            sys.executable,
            str(skill / "scripts" / (script + ".py")),
            *args,
            "--project",
            str(p.root),
        ],
        cwd=p.root.parent,
        input=json.dumps(body) if body is not None else "",
        text=True,
        check=False,
        capture_output=True,
        timeout=30,
    )
    if ok:
        assert proc.returncode == 0, (args, proc.stdout, proc.stderr)
        return json.loads(proc.stdout)
    assert proc.returncode != 0
    return proc.stderr + proc.stdout


def issue(key="plans-terms"):
    return {
        "key": key,
        "title": "First charge unclear",
        "evidence_id": "E1",
        "severity": "P1",
        "priority": "P1",
        "confidence": "high",
        "certainty": "confirmed",
        "impact": "The first charge is hard to predict.",
        "solution": "Disclose renewal date.",
        "acceptance": "First charge and cancellation path visible.",
        "retest": "Read Plans before starting a trial.",
    }


def response(assignment, version="A", empty=False):
    """Construct test data for a reserved assignment, with no model or browser."""
    person = assignment["persona"]
    brand = person["type"] == "brand"
    tasks = []
    for s in assignment["scenarios"]:
        dim = "brand_consistency" if brand else "pricing"
        score = 5 if version == "A" else 9
        rated = not empty and (not brand or assignment.get("brand"))
        scores = dict.fromkeys(DIMENSIONS)
        if rated:
            scores[dim] = score
        tasks.append(
            {
                "scenario_id": s["id"],
                "outcome": "unknown" if empty else "pass",
                "decision": "I would check terms first.",
                "actions": "Read the transcript only.",
                "last_step": "Plans",
                "helped": "Prices are labeled.",
                "blocked": "No verified recovery.",
                "interpretation": "Plus offers recovery.",
                "unknown": "Actual storage location.",
                "feeling": "Curious",
                "condition": "I need a recovery test.",
                "scores": scores,
                "reasons": {dim: "E1 shows the subscription offer."} if rated else {},
                "evidence": []
                if empty
                else [
                    {
                        "id": "E1",
                        "locator": "Plans",
                        "observation": "Plus ฿99/month. Trial for 7 days."
                        if version == "A"
                        else "Automatic renewal and cancellation disclosed.",
                    }
                ],
                "findings": [issue()] if version == "A" and not empty else [],
                "checks": []
                if empty
                else [
                    {
                        "key": "plans-terms",
                        "locator": "Plans",
                        "evidence_id": "E1",
                        "passed": version == "B",
                    }
                ],
            }
        )
    return {
        "schema_version": 1,
        "assignment_id": assignment["assignment_id"],
        "persona_id": person["id"],
        "simulated": True,
        "tasks": tasks,
    }


def run_fixture(p, cmd="full", version="A", empty=False, **opts):
    rid = begin(
        p, cmd, kind="fixture", evidence=[version + ".md"], product_version=version, **opts
    )["run_id"]
    while pending := queue(running(p, rid))["queue"]:
        for aid in pending:
            request = transition(p, rid, "start", aid)
            result = response(request, version, empty)
            status = transition(p, rid, "submit", aid, body=json.dumps(result))
            assert "error" not in status, status
    finish(p, rid, REVIEW)
    return read(p.run(rid, "evaluation.json"))


def choose(page, selector, value):
    page.locator(selector).click()
    page.locator(f'#choices [role="option"][data-value="{value}"]').click()


def pytest_addoption(parser):
    parser.addoption("--ci-order", action="store_true", help="Schedule costly offline cases first")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--ci-order"):
        return

    def priority(item):
        # Give the scheduler the 100-persona routes and the CLI pipeline first.
        name = item.name
        if name.endswith("-swarm]") or name.startswith(
            ("test_swarm_dashboard", "test_cli_pipeline")
        ):
            return 0
        if "deep" in name or name.startswith("test_cli_"):
            return 1
        return 2

    items.sort(key=priority)
