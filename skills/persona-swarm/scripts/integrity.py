"""Relational constraints that cannot be expressed by individual JSON schemas."""

import json
import re

import control
from analytics import analyze, eligible
from insights import analyze_insights
from profiles import diversity
from scheduler import segment_choice, verify_schedule
from storage import digest, read, require, validate


def snapshot_digest(m, people, ctx):
    """Bind the worker inputs and plan. Capacity and token limit can change on resume."""
    config = m["config"]
    evaluation = {k: v for k, v in config["evaluation"].items() if k != "token_budget"}
    plan = [
        (a["id"], a["persona_id"], a["scenarios"], a["estimate"], a.get("response_allowance"))
        for a in m["assignments"]
    ]
    bound = [
        m["run_id"],
        m["kind"],
        m["inputs"],
        m["rubric"],
        {**config, "evaluation": evaluation},
        people,
        ctx,
        plan,
    ]
    if "bias" in m:
        bound.append(m["bias"])
    if "execution" in m:
        bound.append(["execution", m["execution"]])
    if m.get("behavioral") or m.get("direct_browser"):
        bound.append(["behavioral", bool(m.get("behavioral")), bool(m.get("direct_browser"))])
    if "experiment_key" in m:
        bound.append(m["experiment_key"])
    return digest(json.dumps(bound, sort_keys=True))


def verify_snapshot(m, people, ctx):
    if "snapshot_digest" in m:
        require(
            snapshot_digest(m, people, ctx) == m["snapshot_digest"],
            "Changed run snapshot fingerprint",
        )


def unique(items, field):
    result = {x[field]: x for x in items}
    require(len(result) == len(items), f"Duplicate {field}. Use each ID once")
    return result


def check_worker(m, a, role, worker):
    validate("worker", worker)
    require(
        worker["assignment_id"] == a["id"] and worker["persona_id"] == a["persona_id"],
        "Use the assigned persona_id and assignment_id",
    )
    tasks = unique(worker["tasks"], "scenario_id")
    require(
        set(tasks) == set(a["scenarios"]),
        "Return one task per assigned scenario, including unknowns",
    )
    if "execution" in m:
        control.check_tasks(m, a, tasks.values())
    for sid, t in tasks.items():
        require(
            ("journey" in t) == bool(m.get("behavioral")),
            "Supply journey only for behavioral tasks",
        )
        if m.get("behavioral"):
            from behavior import validate_journey

            require(
                t["journey"]["source"] != "direct" or m.get("direct_browser"),
                "Direct journeys need explicit --direct-browser authorization",
            )
            validate_journey(m, t)
        require(
            ("measures" in t) == ("experiment_key" in m),
            "Supply measures only for experiment tasks",
        )
        require(
            ("choice" in t) == segment_choice(m, role, sid),
            "Supply choice only for segmented customer concept-validation tasks outside experiments",
        )
        require(
            t["evidence"] or t.get("choice", "unknown") == "unknown",
            "Unsupported choice must be unknown",
        )
        if "measures" in t and not t["evidence"]:
            require(
                all(v == "unknown" for v in t["measures"].values()),
                "Unsupported measures must be unknown",
            )
        strict = m.get("bias") in ("strict", "adversarial")
        require(
            ("bias" in t) == strict,
            f"{sid}: task bias required only in strict and adversarial runs",
        )
        evidence = unique(t["evidence"], "id")
        rated = {k for k, v in t["scores"].items() if v is not None}
        require(
            rated == set(t["reasons"]), f"{sid}: supply exactly one reason for each numeric score"
        )
        require(
            evidence or (not rated and t["outcome"] == "unknown"),
            f"{sid}: cite observed evidence or use unknown with null scores",
        )
        for key in rated:
            require(eligible(m, role, key), f"{sid}: {role} cannot rate {key} here. Use null")
            require(
                any(
                    re.search(
                        r"(?<![A-Za-z0-9_-])" + re.escape(eid) + r"(?![A-Za-z0-9_-])",
                        t["reasons"][key],
                    )
                    for eid in evidence
                ),
                f"{sid}: cite a task evidence ID in the reason for {key}",
            )
        seen = set()
        for issue in t["findings"]:
            ev = evidence.get(issue["evidence_id"])
            require(ev, f"{sid}: unknown finding evidence_id")
            identity = (issue["key"], ev["locator"])
            require(identity not in seen, f"{sid}: merge duplicate findings at this locator")
            seen.add(identity)
        checks = set()
        for check in t["checks"]:
            ev = evidence.get(check["evidence_id"])
            require(
                ev and ev["locator"] == check["locator"],
                f"{sid}: check must cite evidence at the same locator",
            )
            identity = (check["key"], check["locator"])
            require(
                identity not in checks and not (identity in seen and check["passed"]),
                f"{sid}: conflicting checks",
            )
            checks.add(identity)


def counts(m):
    assignments = m["assignments"]
    # A reservation alone is not proof the native runtime launched a worker.
    starts = [a["attempts"] - a["unstarted"] - int(a["status"] == "active") for a in assignments]
    require(min(starts) >= 0, "Invalid attempt counts")
    return {
        "requested": len(assignments),
        "started": sum(x > 0 for x in starts),
        "completed": sum(a["status"] == "complete" for a in assignments),
        "failed": sum(a["status"] == "failed" for a in assignments),
        "skipped": sum(a["status"] == "skipped" for a in assignments),
        "workers": sum(starts) if m["kind"] == "native" else 0,
    }


def final_status(m):
    c = counts(m)
    if not c["completed"]:
        return "failed"
    return (
        "partial"
        if c["failed"] or any(a["status"] == "skipped" and a["scenarios"] for a in m["assignments"])
        else "complete"
    )


def check_review(m, review):
    if m.get("bias") != "adversarial":
        require("reviewers" not in review, "Separate reviewers are only for adversarial runs")
        return
    require(m["kind"] != "single-agent", "Independent reviewers required")
    reviewers = review.get("reviewers", [])
    require(len(reviewers) == 5, "Adversarial review requires five reviewers")
    unique(reviewers, "role")
    ids = {r["id"].strip().casefold() for r in reviewers}
    reserved = {a[key] for a in m["assignments"] for key in ("id", "persona_id")}
    require(
        len(ids) == 5 and ids.isdisjoint(reserved), "Use five distinct non-persona reviewer IDs"
    )
    require(
        len({r["assessment"].strip().casefold() for r in reviewers}) == 5,
        "Use distinct reviewer assessments",
    )


def audit(e):
    validate("evaluation", e)
    m = e["manifest"]
    control.verify(m)
    check_review(m, e["review"])
    require(
        m["counts"] == counts(m) and m["status"] == final_status(m) and m["finished_at"],
        "Manifest counts or status disagree",
    )
    require(m["rubric_version"] == digest(m["rubric"]), "Rubric differs from snapshot version")
    people = unique(e["personas"], "id")
    scenarios = unique(e["scenarios"], "id")
    assignments = unique(m["assignments"], "id")
    agents = unique(e["agents"], "assignment_id")
    require(set(scenarios) == set(m["config"]["scenarios"]), "Unknown scenario reference")
    require(
        set(people) == set(unique(m["assignments"], "persona_id"))
        and agents.keys() == assignments.keys(),
        "Missing or extra assignment reference",
    )
    planned = {(a["persona_id"], s) for a in assignments.values() for s in a["scenarios"]}
    skipped = {(x["persona_id"], x["scenario_id"]) for x in m["skipped"]}
    require(
        not planned & skipped
        and len(skipped) == len(m["skipped"])
        and planned | skipped == {(p, s) for p in people for s in scenarios},
        "Scenario coverage disagrees",
    )
    for key, a in assignments.items():
        result = agents[key]
        person = people[a["persona_id"]]
        require(
            all(result[k] == a[k] for k in ("persona_id", "status", "attempts", "errors"))
            and all(result[k] == person[k] for k in ("type", "revision")),
            "Agent identity, revision or status disagrees",
        )
        if a["status"] == "complete":
            require(a["attempts"] > a["unstarted"], "No worker started for completed assignment")
            check_worker(m, a, person["type"], result["result"])
        else:
            require(result["result"] is None, "Incomplete jobs cannot contribute votes")
    for name, value in analyze(m, e["personas"], e["scenarios"], e["agents"], e["review"]).items():
        require(value == e[name], f"{name} does not match validated raw results")
    verify_schedule(m)
    if "budget" in m:
        require(diversity(e["personas"]) == m["diversity"], "Diversity counts disagree")
        require(
            analyze_insights(m, e["personas"], e["agents"], e["review"]) == e.get("insights"),
            "Insights disagree with raw responses",
        )
    require(
        not m.get("direct_browser") or (m.get("behavioral") and m["kind"] != "single-agent"),
        "Invalid direct observation mode",
    )
    if m.get("behavioral"):
        from behavior import analyze_behavior

        require(
            m["version"] in ("0.6.0", "0.6.1", "0.6.2", "0.6.3")
            and e.get("behavior") == analyze_behavior(m, e["agents"]),
            "Behavioral summary differs from journeys",
        )
    else:
        require("behavior" not in e, "Unexpected behavioral summary")
    if m["version"] in ("0.5.0", "0.6.0", "0.6.1", "0.6.2", "0.6.3"):
        from audience import analyze_audience

        require(
            e.get("audience") == analyze_audience(m, e["personas"], e["agents"]),
            "Audience analysis disagrees with raw responses",
        )
    else:
        require("audience" not in e, "Unexpected audience analysis in legacy run")
    comparison = e["comparison"]
    require((comparison is not None) == bool(m["baseline"]), "Missing comparison or baseline")
    if comparison:
        require(
            comparison["baseline"] == m["baseline"] and comparison["current"] == m["run_id"],
            "Incorrect comparison IDs",
        )
    return e


def load_run(p, rid):
    path = p.run(rid, "evaluation.json")
    require(
        path.is_file(), f"{rid}: no finalized evaluation. Choose an existing run or finish it first"
    )
    data = audit(read(path))
    require(data["manifest"]["run_id"] == rid, "Incorrect run ID")
    ctx = read(p.run(rid, "context.json"))
    m = data["manifest"]
    verify_snapshot(m, data["personas"], ctx)
    fingerprint = digest(json.dumps([ctx["product"], ctx["brand"], m["inputs"]], sort_keys=True))
    require(
        fingerprint == m["fingerprint"]
        and bool(ctx["brand"]) == m["brand_available"]
        and ctx["scenarios"] == data["scenarios"],
        "Context or evidence fingerprint mismatch",
    )
    for person in data["personas"]:
        guide = ctx["guides"][person["type"]]
        require(person["source"].endswith(digest(guide)[:12]), "Role guide changed since dispatch")
    files = {
        "manifest.json": "manifest",
        "PERSONAS.json": "personas",
        "FINDINGS.json": "findings",
        "SCORECARD.json": "scorecard",
    }
    for file, key in files.items():
        require(read(p.run(rid, file)) == data[key], f"{file} disagrees with evaluation.json")
    for agent in data["agents"]:
        require(
            read(p.run(rid, "agents", agent["assignment_id"] + ".json")) == agent,
            "Agent file disagrees with snapshot",
        )
    return data
