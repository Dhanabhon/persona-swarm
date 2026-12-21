"""Exercise the pure analytics layer on focused projections of validated snapshots."""

from copy import deepcopy

import pytest
from analytics import DIMENSIONS, analyze, compare, compatible


def task(name="signup", *, findings=(), checks=(), outcome="pass", locator="plans", **scores):
    return {
        "scenario_id": name,
        "scores": dict.fromkeys(DIMENSIONS) | scores,
        "reasons": {d: f"Observed {d}" for d in scores},
        "decision": "I can proceed." if outcome == "pass" else "I would wait.",
        "condition": "I need to see the cost.",
        "outcome": outcome,
        "helped": "Clear terms",
        "blocked": "Low contrast",
        "evidence": [{"id": "e", "locator": locator, "observation": f"Viewed {locator}"}],
        "findings": list(findings),
        "checks": [
            {"key": k, "locator": locator, "evidence_id": "e", "passed": passed}
            for k, passed in checks
        ],
    }


def issue(key="renewal", severity="P2", certainty="confirmed", priority="P2"):
    return {
        "key": key,
        "title": key,
        "severity": severity,
        "priority": priority,
        "confidence": "high" if certainty == "confirmed" else "low",
        "certainty": certainty,
        "impact": "Unknown cost",
        "solution": "Disclose terms",
        "acceptance": "Cost visible before confirmation",
        "retest": "Inspect the total before payment",
        "evidence_id": "e",
    }


def evaluate(
    workers, *, version="1", scope="full", brief=True, missing=(), weights=None, language="en"
):
    """Map persona IDs to ordered tasks. A None simulates a worker that never answered."""
    personas, agents, assignments, scenarios = [], [], [], {}
    for pid, tasks in workers.items():
        personas.append({"id": pid, "type": pid.split("-")[0], "revision": 1})
        agents.append(
            {
                "assignment_id": "job-" + pid,
                "persona_id": pid,
                "status": "complete" if tasks else "failed",
                "result": {"tasks": tasks} if tasks else None,
            }
        )
        names = [t["scenario_id"] for t in tasks] if tasks else ["signup"]
        assignments.append({"persona_id": pid, "scenarios": names})
        for name in names:
            scenarios[name] = {"id": name, "roles": ["*"], "success": "See total"}
    manifest = {
        "config": {
            "product": {"name": "Journal", "type": "mobile-app", "version": version},
            "evaluation": {"language": language, "weights": weights or {}},
        },
        "brand_available": brief,
        "run_id": f"2026-12-21_{int(version):03d}",
        "kind": "fixture",
        "fingerprint": version * 64,
        "rubric_version": "1",
        "unit": "0-10",
        "assignments": assignments,
        "scope": scope,
    }
    snapshot = {
        "personas": personas,
        "scenarios": list(scenarios.values()),
        "agents": agents,
        "review": {"missing": list(missing)},
    }
    return {"manifest": manifest, **snapshot, **analyze(manifest, **snapshot)}


def test_average_by_person_before_combining_dimensions_and_exclude_nulls():
    workers = {
        "buyer": [task(pricing=0, ease_of_use=8), task("upgrade", pricing=4)],
        "customer": [task(pricing=10)],
    }
    original = deepcopy(workers)
    result = evaluate(workers)["scorecard"]
    assert workers == original
    pricing = result["dimensions"]["pricing"]
    assert pricing["score"] == 6  # ((0+4)/2+10)/2
    assert pricing["count"] == 3 and pricing["na"] == 0
    assert [s["score"] for s in pricing["sources"]] == [0, 4, 10]
    assert result["dimensions"]["ease_of_use"]["na"] == 2
    assert result["dimensions"]["privacy_trust"]["score"] is None
    assert result["coverage"] == {
        "planned": 3,
        "completed": 3,
        "evidence": 3,
        "rated": 4,
        "possible": 18,
    }
    assert result["overall"] == 7
    assert result["verdict"] == "GO"
    weighted = evaluate(workers, weights={"pricing": 2, "privacy_trust": 9})["scorecard"]
    assert weighted["overall"] == 20 / 3


def test_all_null_and_zero_are_distinct():
    zero = evaluate({"buyer": [task(pricing=0)]})["scorecard"]
    assert zero["overall"] == 0
    empty = evaluate({"buyer": [task()]})["scorecard"]
    assert empty["overall"] is None
    assert empty["verdict"] == "INCONCLUSIVE" and empty["reasons"]


def test_large_finite_weights_stay_inside_the_scale():
    perfect = evaluate(
        {"customer": [task(ease_of_use=10, pricing=10)]},
        weights={"pricing": 1e308, "ease_of_use": 1e308},
    )
    assert perfect["scorecard"]["overall"] == 10


def test_brand_needs_a_benchmark_and_never_rates_as_customer():
    workers = {
        "customer": [task(pricing=2, brand_consistency=9)],
        "brand": [task(brand_consistency=6, pricing=8)],
    }
    result = evaluate(workers, scope="brand")["scorecard"]
    assert result["overall"] == 4
    assert result["coverage"]["possible"] == 7
    assert result["dimensions"]["brand_consistency"]["score"] == 6
    no_brief = evaluate(workers, scope="brand", brief=False)["scorecard"]
    assert no_brief["dimensions"]["brand_consistency"]["score"] is None
    assert no_brief["overall"] == 2
    assert no_brief["verdict"] == "INCONCLUSIVE"


@pytest.mark.parametrize("field", ["evidence", "reasons"])
def test_unsupported_rating_rejected(field):
    item = task(pricing=9)
    item[field].clear()
    with pytest.raises(ValueError, match="buyer.signup.pricing"):
        evaluate({"buyer": [item]})


def test_critical_blocker_overrides_high_score_and_gaps():
    verdict = evaluate(
        {
            "buyer": [task(pricing=10, findings=[issue(severity="P0")])],
            "customer": None,
        }
    )["scorecard"]
    assert verdict["overall"] == 10
    assert verdict["verdict"] == "NO-GO"
    assert "PS-001" in verdict["reasons"][0]


def test_provisional_p0_not_promoted_by_minor_confirmation():
    e = evaluate(
        {
            "buyer": [task(pricing=8, findings=[issue(severity="P0", certainty="hypothesis")])],
            "customer": [task(pricing=8, findings=[issue()])],
        }
    )
    assert e["scorecard"]["verdict"] == "CONDITIONAL GO"
    assert "Verify urgently" in e["scorecard"]["reasons"][0]
    (f,) = e["findings"]
    assert (f["severity"], f["priority"], f["confidence"]) == ("P0", "P0", "low")
    assert f["certainty"] == "hypothesis"


def test_merge_by_cause_and_step_preserves_conflict_and_denominator():
    workers = {
        "buyer": [task(pricing=4, findings=[issue()], outcome="fail")],
        "customer": [task(pricing=6, findings=[issue()]), task("upgrade", findings=[issue()])],
        "brand": [task(brand_consistency=5, findings=[issue()])],
        "buyer-2": [task(pricing=8, checks=[("renewal", True)])],
        "buyer-3": [task("checkout", locator="cart", pricing=1, findings=[issue()])],
        "buyer-4": None,
    }
    e = evaluate(workers)
    assert e["scorecard"]["verdict"] == "INCONCLUSIVE"
    assert e["scorecard"]["coverage"]["completed"] == 6
    assert e["scorecard"]["coverage"]["planned"] == 7
    assert len(e["findings"]) == 2
    merged = next(f for f in e["findings"] if f["locator"] == "plans")
    assert merged["reporters"] == 2 and merged["eligible"] == 3
    assert merged["persona_ids"] == ["brand", "buyer", "customer"]
    assert len(merged["evidence"]) == 4
    assert merged["counterevidence"][0]["persona_id"] == "buyer-2"
    decisions = {v["decision"] for v in e["consensus"] if v["scenario_id"] == "signup"}
    assert decisions == {"I can proceed.", "I would wait."}
    assert all(v["persona_id"] != "buyer-4" for v in e["consensus"])


def test_conditional_acceptance_and_critical_evidence_gaps():
    anchor = {"buyer": [task(pricing=10, findings=[issue(severity="P1")])]}
    card = evaluate(anchor)["scorecard"]
    assert card["verdict"] == "CONDITIONAL GO"
    assert issue()["acceptance"] in card["reasons"][0]
    assert evaluate(anchor, missing=["Cannot verify tax"])["scorecard"]["verdict"] == "INCONCLUSIVE"
    failed = evaluate({"buyer": [task(pricing=8, outcome="fail")]})["scorecard"]
    assert failed["verdict"] == "CONDITIONAL GO" and "signup" in failed["reasons"][0]
    pricing = evaluate({"buyer": [task(ease_of_use=9)]}, scope="pricing", language="th")
    assert pricing["scorecard"]["verdict"] == "INCONCLUSIVE"
    assert "ราคา" in pricing["scorecard"]["reasons"][0]


def test_regression_statuses_use_location_and_stable_key_not_row_number():
    a = evaluate(
        {
            "buyer": [
                task(
                    pricing=0,
                    findings=[issue("fix"), issue("ongoing"), issue("untested"), issue("worse")],
                )
            ]
        }
    )
    b = evaluate(
        {
            "buyer": [
                task(
                    pricing=7,
                    checks=[("fix", True)],
                    findings=[issue("worse", severity="P1"), issue("ongoing"), issue("introduced")],
                )
            ]
        },
        version="2",
    )
    b["findings"].reverse()
    snapshots = deepcopy((a, b))
    result = compare(a, b)
    assert (a, b) == snapshots
    assert result["comparable"] and result["deltas"]["overall"] == 7
    assert result["deltas"]["privacy_trust"] is None
    assert {f["key"]: f["status"] for f in result["issues"]} == {
        "fix": "resolved",
        "ongoing": "persists",
        "untested": "unverified",
        "worse": "regressed",
        "introduced": "new",
    }
    fixed = next(f for f in result["issues"] if f["key"] == "fix")
    assert len(fixed["evidence"]) == 2
    assert a["manifest"]["run_id"] in fixed["evidence"][0]
    assert b["manifest"]["run_id"] in fixed["evidence"][1]


def test_recurrence_needs_a_verified_fix_and_prior_occurrence():
    a = evaluate({"buyer": [task(pricing=5, findings=[issue()])]})
    b = evaluate({"buyer": [task(pricing=9, checks=[("renewal", True)])]}, version="2")
    c = evaluate({"buyer": [task(pricing=5, findings=[issue()])]}, version="3")
    assert compare(b, c)["issues"][0]["status"] == "new"
    recurrence = compare(b, c, [a])["issues"][0]
    assert recurrence["status"] == "regressed" and len(recurrence["evidence"]) == 3
    b["agents"][0]["result"]["tasks"][0]["checks"] = []
    assert compare(b, c, [a])["issues"][0]["status"] == "new"


def test_documented_fix_survives_an_intermediate_untested_run():
    a = evaluate({"buyer": [task(pricing=5, findings=[issue()])]})
    b = evaluate({"buyer": [task(pricing=9, checks=[("renewal", True)])]}, version="2")
    c = evaluate({"buyer": [task(pricing=8)]}, version="3")
    d = evaluate({"buyer": [task(pricing=4, findings=[issue()])]}, version="4")
    result = compare(c, d, [b, a, d])
    assert result["issues"][0]["status"] == "regressed"
    assert b["manifest"]["run_id"] in result["issues"][0]["evidence"][1]


def test_preflight_comparability_does_not_require_new_results():
    old = evaluate({"buyer": [task(pricing=5)]})
    plan = {key: deepcopy(old[key]) for key in ("manifest", "personas", "scenarios")}
    plan["manifest"]["config"]["product"]["version"] = "2"
    assert compatible(old, plan)
    plan["manifest"]["config"]["evaluation"]["weights"]["pricing"] = 2
    assert not compatible(old, plan)


def test_same_key_at_different_location_and_wrong_reviewer_cannot_close_issue():
    a = evaluate({"buyer": [task(findings=[issue()])], "customer": [task()]})
    b = evaluate(
        {
            "customer": [task(checks=[("renewal", True)])],
            "buyer": [task(locator="cart", findings=[issue()])],
        },
        version="2",
    )
    result = compare(a, b)
    assert result["comparable"]  # The order of the cohort is irrelevant.
    assert {f["locator"]: f["status"] for f in result["issues"]} == {
        "plans": "unverified",
        "cart": "new",
    }


@pytest.mark.parametrize(
    "change", ["product", "scope", "kind", "revision", "scenario", "assignments", "rubric", "unit"]
)
def test_incompatible_scope_blocks_deltas_and_resolution(change):
    a = evaluate({"buyer": [task(pricing=0, findings=[issue()])]})
    b = evaluate({"buyer": [task(pricing=8, checks=[("renewal", True)])]}, version="2")
    m = b["manifest"]
    match change:
        case "product":
            m["config"]["product"]["name"] = "Another journal"
        case "scope":
            m["scope"] = "quick"
        case "kind":
            m["kind"] = "native"
        case "revision":
            b["personas"][0]["revision"] = 2
        case "scenario":
            b["scenarios"][0]["success"] = "See tax"
        case "assignments":
            m["assignments"][0]["scenarios"] = ["checkout"]
        case "rubric":
            m["rubric_version"] = "2"
        case "unit":
            m["unit"] = "0-100"
    result = compare(a, b)
    assert not result["comparable"]
    assert not compatible(a, b)
    assert all(v is None for v in result["deltas"].values())
    assert result["issues"][0]["status"] == "unverified"


def test_changed_weights_and_missing_cells_never_inflate_overall():
    a = evaluate({"buyer": [task(pricing=0, ease_of_use=5)]})
    b = evaluate({"buyer": [task(pricing=2, ease_of_use=5)]}, version="2", weights={"pricing": 2})
    result = compare(a, b)
    assert result["deltas"]["pricing"] == 2 and result["deltas"]["overall"] is None
    assert not result["comparable"]
    c = evaluate({"buyer": [task(ease_of_use=8)]}, version="3", language="th")
    result = compare(a, c)
    assert result["deltas"]["pricing"] is None
    assert result["deltas"]["overall"] is None
    assert result["deltas"]["ease_of_use"] == 3
    assert any("ภารกิจ" in line for line in result["differences"])
