"""Evidence-backed task votes, conflicting observations and advisory batch trends."""

from collections import defaultdict

from analytics import _canonical, _rows
from storage import require


def _criterion_votes(task):
    """Only explicit checks and confirmed defects constitute criterion outcomes."""
    locations = {e["id"]: e["locator"] for e in task["evidence"]}
    for finding in task["findings"]:
        if finding["certainty"] == "confirmed":
            yield finding["key"], locations[finding["evidence_id"]], "fail"
    for check in task["checks"]:
        yield check["key"], check["locator"], "pass" if check["passed"] else "fail"


def check_aliases(task, rules):
    """One task cannot both affirm and deny the same criterion after mapping."""
    votes = {}
    for key, loc, outcome in _criterion_votes(task):
        require(
            votes.setdefault((loc, rules.key(loc, key)), outcome) == outcome,
            "Conflicting checks after aliasing",
        )


def _conflicts(votes):
    for (scenario, key, locator), groups in sorted(votes.items()):
        passing = groups["pass"] | groups["brand_pass"]
        failing = groups["fail"] | groups["brand_fail"]
        if passing & failing:
            raise ValueError(f"{scenario}/{key} at {locator}: conflicting checks after aliasing")
        if passing and failing:
            yield {
                "scenario_id": scenario,
                "key": key,
                "locator": locator,
                **{name: sorted(ids) for name, ids in groups.items()},
            }


def _scenario(scenario_id, responses):
    # Count only task outcomes. Competing purchase decisions are free text and
    # remain attached to the individual evidence and conditions, never inferred.
    groups = {"pass": [], "fail": [], "unknown": [], "brand": []}
    ordered = sorted(responses, key=lambda r: r["persona_id"])
    for response in ordered:
        group = "brand" if response["role"] == "brand" else response["outcome"]
        groups[group].append(response["persona_id"])
    eligible = len(ordered) - len(groups["brand"])
    majority = next((side for side in ("pass", "fail") if 2 * len(groups[side]) > eligible), None)
    opposite = {"pass": "fail", "fail": "pass"}
    return {
        "scenario_id": scenario_id,
        "eligible": eligible,
        **groups,
        "majority": majority,
        "minority": groups[opposite[majority]] if majority else [],
        "responses": ordered,
    }


def _batch_stats(assignments, records, seen, streak):
    """Within a batch use manifest order, independent of worker return times."""
    start = len(seen)
    completed = usable = pending = 0
    for a in assignments:
        record = records.get(a["id"])
        if a.get("status") == "pending" and not a.get("attempts") and not record:
            pending += 1
            continue
        if (
            not record
            or record["status"] != "complete"
            or a.get("status", "complete") != "complete"
        ):
            streak = 0
            continue
        completed += 1
        tasks = record["result"]["tasks"]
        covered = {t["scenario_id"] for t in tasks if t["evidence"] and t["outcome"] != "unknown"}
        adequate = covered == set(a["scenarios"])
        usable += int(adequate)
        previous = len(seen)
        for task in tasks:
            locations = {e["id"]: e["locator"] for e in task["evidence"]}
            seen.update((f["key"], locations[f["evidence_id"]]) for f in task["findings"])
        streak = streak + 1 if adequate and len(seen) == previous else 0
    return {
        "planned": len(assignments),
        "completed": completed,
        "usable": usable,
        "pending": pending,
        "novel": len(seen) - start,
        "cumulative": len(seen),
        "streak": streak,
    }


def _trend(m, agents, review):
    window = m["config"]["evaluation"].get("saturation_window", 10)
    records = {agent["assignment_id"]: agent for agent in agents}
    batches = defaultdict(list)
    for assignment in m["assignments"]:
        if assignment["scenarios"]:
            batches[assignment.get("batch") or 0].append(assignment)

    seen, summaries = set(), []
    streak = 0
    # Batch zero collects unallocated work. An unstarted future assignment adds
    # no observation. A retry counts once, according to its final result.
    for number in sorted(batches, key=lambda n: (n == 0, n)):
        stats = _batch_stats(batches[number], records, seen, streak)
        summaries.append({"batch": number, **stats})
        streak = stats["streak"]
    totals = {
        name: sum(batch[name] for batch in summaries)
        for name in ("planned", "completed", "usable", "pending")
    }
    adequate = totals["usable"] + totals["pending"] == totals["planned"]
    return {
        "window": window,
        **totals,
        "unique": len(seen),
        "streak": streak,
        "plateau": adequate and streak >= window and not review.get("missing"),
        "batches": summaries,
    }


def saturation(m, agents, review):
    """A checkpoint signal only. Never advance, skip or stop the scheduler."""
    return _trend(m, _canonical(agents, review, m), review)


def analyze_insights(m, people, agents, review):
    """Summarize one verified response per assigned persona and scenario."""
    profiles = {p["id"]: p for p in people}
    normalized = _canonical(agents, review, m)
    responses = {scenario: [] for scenario in m["config"]["scenarios"]}
    votes = defaultdict(lambda: defaultdict(set))
    for agent, task in _rows(normalized):
        if not task["evidence"]:
            continue
        pid = agent["persona_id"]
        person = profiles[pid]
        sid = task["scenario_id"]
        responses[sid].append(
            {
                "persona_id": pid,
                "role": person["type"],
                "outcome": task["outcome"],
                "decision": task["decision"],
                "condition": task["condition"],
                "constraints": person["constraints"],
                "evidence": task["evidence"],
            }
        )
        prefix = "brand_" if person["type"] == "brand" else ""
        for key, locator, outcome in _criterion_votes(task):
            votes[sid, key, locator][prefix + outcome].add(pid)

    return {
        "scenarios": [_scenario(sid, items) for sid, items in responses.items()],
        "conflicts": list(_conflicts(votes)),
        "saturation": _trend(m, normalized, review),
    }
