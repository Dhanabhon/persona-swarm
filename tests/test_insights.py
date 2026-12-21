"""Offline, focused projections of already validated run records."""

from copy import deepcopy

import pytest
from insights import analyze_insights, saturation
from storage import validate


def task(outcome="pass", *, sid="pricing", finding=None, locator="plans", check=None):
    return {
        "scenario_id": sid,
        "outcome": outcome,
        "decision": "I would wait" if outcome == "fail" else "I would continue",
        "condition": "Once I know the full cost",
        "evidence": [{"id": "e", "locator": locator, "observation": f"Read {locator}"}],
        "findings": [{"key": finding, "certainty": "confirmed", "evidence_id": "e"}]
        if finding
        else [],
        "checks": []
        if not check
        else [{"key": check[0], "passed": check[1], "locator": locator, "evidence_id": "e"}],
    }


def run(*tasks, brands=(), window=10):
    jobs, people, agents = [], [], []
    for index, item in enumerate(tasks, start=1):
        pid = f"p-{index}"
        role = "brand" if index in brands else "buyer"
        people.append({"id": pid, "type": role, "constraints": f"Budget {index}"})
        job = {
            "id": f"a-{index}",
            "persona_id": pid,
            "scenarios": [item["scenario_id"]],
            "status": "complete",
            "attempts": 1,
        }
        jobs.append(job)
        agents.append(
            {
                "assignment_id": job["id"],
                "persona_id": pid,
                "status": "complete",
                "result": {"tasks": [item]},
            }
        )
    m = {
        "config": {
            "evaluation": {"saturation_window": window},
            "scenarios": ["pricing", "checkout"],
        },
        "assignments": jobs,
    }
    return m, people, agents


def test_majority_counts_observed_customers_and_keeps_individual_evidence():
    unobserved = task("unknown")
    unobserved["evidence"] = []
    m, people, agents = run(
        task(), task(), task("fail"), task("fail"), unobserved, task(), brands=(4,)
    )
    agents[-1].update(status="failed", result=None)
    m["assignments"][-1]["status"] = "failed"
    result = validate("insights", analyze_insights(m, people, agents, {}))
    pricing, checkout = result["scenarios"]
    assert pricing["eligible"] == 3
    assert pricing["majority"] == "pass" and pricing["pass"] == ["p-1", "p-2"]
    assert pricing["minority"] == ["p-3"] and pricing["brand"] == ["p-4"]
    dissenter = pricing["responses"][2]
    assert dissenter["condition"] == "Once I know the full cost"
    assert dissenter["constraints"] == "Budget 3"
    assert dissenter["decision"] == "I would wait"
    assert dissenter["evidence"][0]["locator"] == "plans"
    assert checkout["eligible"] == 0 and checkout["majority"] is None
    result["scenarios"][0]["majority"] = "unknown"
    with pytest.raises(ValueError, match="majority"):
        validate("insights", result)


def test_unknown_evidence_is_never_agreement_and_brand_does_not_break_a_tie():
    m, people, agents = run(task(), task("unknown"), task(), brands=(3,))
    pricing = analyze_insights(m, people, agents, {})["scenarios"][0]
    assert pricing["eligible"] == 2
    assert pricing["majority"] is None and pricing["minority"] == []
    assert pricing["unknown"] == ["p-2"]
    assert pricing["brand"] == ["p-3"]


def test_conflicts_require_matching_scenario_cause_and_locator():
    m, people, agents = run(
        task(check=("terms", True)),
        task("fail", finding="trial", check=("trial", False)),
        task(check=("terms", True), locator="help"),
        task("fail", finding="terms", sid="checkout"),
        task("fail", check=("terms", False)),
        brands=(5,),
    )
    review = {"aliases": [{"from_key": "trial", "to_key": "terms", "locator": "plans"}]}
    before = deepcopy(agents)
    result = validate("insights", analyze_insights(m, people, agents, review))
    assert agents == before
    assert result["conflicts"] == [
        {
            "scenario_id": "pricing",
            "key": "terms",
            "locator": "plans",
            "pass": ["p-1"],
            "fail": ["p-2"],
            "brand_pass": [],
            "brand_fail": ["p-5"],
        }
    ]
    assert result["saturation"]["unique"] == 1
    assert result["saturation"]["batches"][0]["batch"] == 0


def test_alias_must_not_make_one_person_their_own_counterexample():
    m, people, agents = run(task(finding="trial", check=("terms", True)))
    with pytest.raises(ValueError, match="after aliasing"):
        analyze_insights(
            m,
            people,
            agents,
            {"aliases": [{"from_key": "trial", "to_key": "terms", "locator": "plans"}]},
        )


def test_untested_hypothesis_cannot_contradict_an_observed_pass():
    risk = task(finding="trial")
    risk["findings"][0]["certainty"] = "hypothesis"
    m, people, agents = run(risk, task(check=("trial", True)))
    assert analyze_insights(m, people, agents, {})["conflicts"] == []


def test_hundred_people_uneven_batches_retries_and_late_novel_issue():
    m, people, agents = run(*(task(finding="cost") for _ in range(100)))
    del m["config"]["evaluation"]["saturation_window"]
    for i, a in enumerate(m["assignments"]):
        a["batch"] = 1 if i < 6 else 2 if i < 20 else 3
    m["assignments"][1].update(attempts=2, errors=["Invalid first response"])
    agents[1].update(attempts=2)
    agents[20]["result"]["tasks"][0]["findings"][0]["key"] = "fees"
    review = {"aliases": [{"from_key": "fees", "to_key": "cost", "locator": "plans"}]}
    first = saturation(m, list(reversed(agents)), review)
    assert [b["planned"] for b in first["batches"]] == [6, 14, 80]
    assert [b["novel"] for b in first["batches"]] == [1, 0, 0]
    assert first["streak"] == 99 and first["plateau"] and first["window"] == 10
    assert first["usable"] == first["completed"] == first["planned"] == 100
    assert validate("insights", analyze_insights(m, people, agents, review))["saturation"] == first
    agents[-1]["result"]["tasks"][0]["evidence"][0]["locator"] = "new-step"
    updated = saturation(m, agents, review)
    assert updated["streak"] == 0 and updated["unique"] == 2 and not updated["plateau"]


def test_live_checkpoint_ignores_future_unstarted_work_and_nonapplicable_roles():
    m, _, agents = run(task(), task(), task(), task(), window=2)
    pending, skipped = m["assignments"][-2:]
    pending.update(status="pending", attempts=0)
    skipped.update(status="skipped", scenarios=[], attempts=0)
    m["assignments"][0]["batch"] = 2
    m["assignments"][1]["batch"] = 1
    stats = saturation(m, agents[:2], {})
    assert stats["planned"] == 3 and stats["pending"] == 1
    assert [b["batch"] for b in stats["batches"]] == [1, 2, 0]
    assert stats["plateau"] and stats["streak"] == 2
    assert not saturation(m, agents[:2], {"missing": ["No full price"]})["plateau"]
    pending.update(attempts=1)
    assert not saturation(m, agents[:2], {})["plateau"]


@pytest.mark.parametrize("gap", ["failed", "active", "unknown", "empty", "missing-task", "skipped"])
def test_unusable_observations_cannot_create_plateau(gap):
    m, _, agents = run(task(), task(), task(), window=2)
    first = m["assignments"][0]
    if gap in {"failed", "active", "skipped"}:
        first["status"] = gap
        agents[0].update(status=gap, result=None)
    elif gap == "missing-task":
        first["scenarios"].append("checkout")
    elif gap == "empty":
        agents[0]["result"]["tasks"][0]["evidence"] = []
    else:
        agents[0]["result"]["tasks"][0]["outcome"] = "unknown"
    result = saturation(m, agents, {})
    assert result["usable"] == 2 and result["streak"] == 2
    assert not result["plateau"]


def test_alias_matches_retest_evidence_without_exposing_prior_answers():
    from analytics import compare
    from test_scoring import evaluate, issue
    from test_scoring import task as scored_task

    before = evaluate({"buyer": [scored_task(pricing=3, findings=[issue("renewal")])]})
    after = evaluate(
        {"buyer": [scored_task(pricing=8, checks=[("trial-terms", True)])]}, version="2"
    )
    assert compare(before, after)["issues"][0]["status"] == "unverified"
    after["review"]["aliases"] = [
        {"from_key": "trial-terms", "to_key": "renewal", "locator": "plans"}
    ]
    assert compare(before, after)["issues"][0]["status"] == "resolved"
    assert after["agents"][0]["result"]["tasks"][0]["checks"][0]["key"] == "trial-terms"


def test_majority_can_fail_and_pass_checks_do_not_prove_purchase_intent():
    m, people, agents = run(task("fail"), task("fail"), task(), task(), brands=(4,))
    agents[2]["result"]["tasks"][0]["decision"] = "I can finish but would not buy this plan"
    section = analyze_insights(m, people, agents, {})["scenarios"][0]
    assert section["majority"] == "fail"
    assert section["minority"] == ["p-3"]
    assert section["responses"][2]["decision"].endswith("would not buy this plan")
