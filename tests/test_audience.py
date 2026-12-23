"""Synthetic tests of descriptive population assumptions and agreement diagnostics."""

from copy import deepcopy

import pytest
from audience import analyze_audience
from storage import validate


def manifest():
    return {
        "config": {
            "segments": [
                {"id": "east", "label": "E", "weight": 0.25, "source": "Example assumption A"},
                {"id": "west", "label": "W", "weight": 0.75, "source": "Example assumption B"},
            ]
        }
    }


def task(choice=None, score=None, decision="Agreed", scenario="concept-validation"):
    row = {
        "scenario_id": scenario,
        "scores": {"pricing": score},
        "decision": decision,
        "condition": "Wait for details",
        "interpretation": "Clear",
    }
    if choice:
        row["choice"] = choice
    return row


def cohort(*rows):
    people, agents = [], []
    for index, (segment, tasks) in enumerate(rows):
        pid = f"user-{index}"
        people.append({"id": pid, "type": "buyer", "segment": segment})
        agents.append(
            {
                "persona_id": pid,
                "result": {"tasks": tasks},
                "status": "complete" if tasks else "failed",
            }
        )
    return people, agents


def get_metric(report, key):
    return next(row for row in report["metrics"] if row["key"] == key)


def test_population_deltas_and_minority_survive_agreement():
    people, agents = cohort(
        ("east", [task("use", 10), task(None, 8, scenario="checkout")]),
        ("east", [task("use", 9)]),
        ("west", [task("reject", 3, "Not for my budget")]),
        ("west", []),
        ("west", [task("reject", 10)]),
    )
    people[-1] = {"id": people[-1]["id"], "type": "brand"}
    saved = deepcopy(agents)
    report = validate("audience", analyze_audience(manifest(), people, agents))
    assert agents == saved
    assert analyze_audience(manifest(), people[::-1], agents[::-1]) == report
    assert report["segments"][1] == {
        "id": "west",
        "label": "W",
        "weight": 0.75,
        "source": "Example assumption B",
        "planned": 2,
        "completed": 1,
    }
    score = get_metric(report, "pricing")
    assert score["unweighted"] == 7 and score["weighted"] == 4.5
    assert score["delta"] == -2.5
    assert sum(row["contribution"] for row in score["segments"]) == pytest.approx(score["delta"])
    share = get_metric(report, "choice.use")
    assert share["weighted"] == 0.25 and share["unweighted"] == pytest.approx(2 / 3)
    assert share["count"] == 3
    assert report["minority"] == [
        {
            "scenario_id": "concept-validation",
            "persona_id": "user-2",
            "decision": "Not for my budget",
            "condition": "Wait for details",
            "choice": "reject",
        }
    ]
    assert report["repeated"] == []


def test_missing_segment_is_not_zero_and_unknown_does_not_outvote_known_choices():
    data = cohort(
        ("east", [task("unknown", 0)]), ("west", [task("use")]), ("west", [task("unknown")])
    )
    report = validate("audience", analyze_audience(manifest(), *data))
    score = get_metric(report, "pricing")
    assert score["unweighted"] == 0
    assert score["count"] == 1
    assert score["weighted"] is score["delta"] is None
    assert all(s["contribution"] is None for s in score["segments"])
    assert get_metric(report, "choice.unknown")["weighted"] == 0.625
    assert not report["minority"]


def test_similarity_pairs_do_not_remove_votes_or_conflate_scenarios():
    thai = "ฉันจะรอจนกว่าจะเห็นรายละเอียดค่าใช้จ่ายทั้งหมดก่อนส่งใบคำขอสมัครสมาชิก"
    people, agents = cohort(
        ("east", [task("defer", 6, thai + " E1"), task(None, 4, thai, scenario="checkout")]),
        ("west", [task("defer", 7, thai + " (E2)")]),
        ("east", [task("defer", 8, thai + "ใหม่")]),
        ("west", [task("defer", 9, "I need to check refund terms with my finance team.")]),
    )
    report = validate("audience", analyze_audience(manifest(), people, agents))
    assert len(report["repeated"]) == 3
    assert report["repeated"][0]["similarity"] == 1
    assert 0.85 <= report["repeated"][1]["similarity"] < 1
    assert get_metric(report, "pricing")["count"] == 4
    assert get_metric(report, "choice.defer")["unweighted"] == 1
    assert all(p["scenario_id"] == "concept-validation" for p in report["repeated"])


def test_unweighted_observations_and_experiment_choices():
    people, agents = cohort(("all", [task("use", 1)]))
    report = validate("audience", analyze_audience({"config": {}}, people, agents))
    assert all(m["weighted"] is None and "choice" not in m["key"] for m in report["metrics"])
    t = agents[0]["result"]["tasks"][0]
    del t["choice"]
    t["measures"] = {"choice": "defer"}
    report = validate("audience", analyze_audience({"config": {}}, people, agents))
    assert get_metric(report, "choice.defer")["unweighted"] == 1
    assert get_metric(report, "choice.use")["unweighted"] == 0
    people[0]["type"] = "brand"
    assert not any(validate("audience", analyze_audience({"config": {}}, people, agents)).values())


def test_strict_output_contract():
    report = analyze_audience(
        manifest(), *cohort(("east", [task("use")]), ("west", [task("reject")]))
    )
    assert not report["minority"]
    broken = deepcopy(report)
    broken["segments"][0]["source"] = None
    with pytest.raises(ValueError):
        validate("audience", broken)
    get_metric(report, "choice.use")["weighted"] = 1.1
    with pytest.raises(ValueError):
        validate("audience", report)


def test_segmented_choices_only_count_explicit_concept_responses():
    rows = cohort(
        ("east", [task("use"), task(scenario="navigation")]),
        ("east", [task(scenario="navigation")]),
        ("west", [task(scenario="pricing")]),
    )
    report = validate("audience", analyze_audience(manifest(), *rows))
    share = get_metric(report, "choice.use")
    assert share["count"] == share["unweighted"] == 1
    assert share["weighted"] is None
    assert share["segments"][1]["value"] is None
    assert get_metric(report, "choice.unknown")["unweighted"] == 0
    assert report["segments"][0]["completed"] == 2


def test_repeated_condition_preserves_conflicting_decisions():
    condition = "E1 I will only proceed once a colleague checks the text."
    first, second = task("defer", 2, "I would wait."), task("use", 10, "I can do that now.")
    first["condition"] = condition
    second["condition"] = condition.replace("E1", "E4").upper()
    report = analyze_audience(manifest(), *cohort(("east", [first]), ("west", [second])))
    assert report["repeated"] == [
        {
            "scenario_id": "concept-validation",
            "left": "user-0",
            "right": "user-1",
            "field": "condition",
            "similarity": 1,
        }
    ]
    assert get_metric(report, "choice.use")["count"] == 2
    assert get_metric(report, "pricing")["weighted"] == 8
