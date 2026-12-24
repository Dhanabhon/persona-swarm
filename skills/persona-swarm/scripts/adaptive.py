"""Deterministic wave decisions from the frozen roster and accepted responses."""

from business import AXES
from insights import _criterion_votes
from signal_rules import Rules
from storage import require


def diversify(people, scenarios):
    """Greedy coverage first, preserving the existing interleaving for ties."""

    def features(p):
        return {
            (s["id"], p.get("segment", "brand"), p["type"])
            for s in scenarios
            if "*" in s["roles"] or p["type"] in s["roles"]
        }

    pool = [(p, features(p)) for p in people]
    seen, ordered = set(), []
    while pool:

        def gain(item):
            cells = item[1]
            return (len({c[:2] for c in cells} - {c[:2] for c in seen}), len(cells - seen))

        index = max(range(len(pool)), key=lambda i: gain(pool[i]))
        person, cells = pool.pop(index)
        ordered.append(person)
        seen.update(cells)
    return ordered


def eligible(m):
    return [job for job in m["assignments"] if job["scenarios"]]


def roster(m):
    return eligible(m)[: m.get("adaptive", {}).get("locked")]


def signals(task, rules=None):
    sid = task["scenario_id"]
    locations = {x["id"]: x["locator"] for x in task["evidence"]}
    for item in task["findings"]:
        loc = locations[item["evidence_id"]]
        yield (sid, "finding", rules.key(loc, item["key"]) if rules else item["key"], loc)
    for key, location, outcome in _criterion_votes(task):
        yield (sid, "check", rules.key(location, key) if rules else key, location, outcome)
    if task["evidence"] and task["outcome"] != "unknown":
        yield (sid, "outcome", task["outcome"])
    for key, value in task.get("measures", {}).items():
        if value != "unknown":
            yield (sid, key, value)
    if task.get("choice", "unknown") != "unknown":
        yield (sid, "choice", task["choice"])
    for key, value in task.get("business", {}).items():
        if key == "signals":
            for x in value:
                yield (
                    (sid, *rules.position(x)) if rules else (sid, x["topic"], x["key"], x["stance"])
                )
        elif key != "evidence_id" and value != "unknown":
            yield (sid, key, value)


def evaluate(m, people, agents):
    rules = Rules(m["config"]["evaluation"]) if m.get("analysis_revision") else None
    policy = m["adaptive"]
    roster_jobs = roster(m)
    segments = {p["id"]: p.get("segment", "brand") for p in people}
    required = {(segments[a["persona_id"]], sid) for a in roster_jobs for sid in a["scenarios"]}
    configured = {s["id"] for s in m["config"].get("segments", [])}
    records = {a["assignment_id"]: a for a in agents}
    seen, covered, waves = set(), set(), []
    streak = start = 0
    inadequate = False
    while start < len(roster_jobs):
        jobs = roster_jobs[start : start + (policy["increment"] if start else 10)]
        incremental = []
        usable = completed = 0
        for job in jobs:
            if job["status"] != "complete":
                continue
            record = records[job["id"]]
            tasks = record["result"]["tasks"]
            completed += 1
            good = {
                t["scenario_id"]
                for t in tasks
                if t["evidence"]
                and t["outcome"] != "unknown"
                and (
                    "business" not in t
                    or t["business"]["signals"]
                    or any(t["business"][k] != "unknown" for k in AXES)
                )
            }
            usable += int(good == set(job["scenarios"]))
            covered.update((segments[job["persona_id"]], sid) for sid in good)
            for task in tasks:
                for signal in signals(task, rules):
                    if signal not in seen:
                        incremental.append([job["persona_id"], *signal])
                        seen.add(signal)
        new = len(incremental)
        start += len(jobs)
        missing_segments = configured - {x[0] for x in covered}
        missing_tasks = set(m["config"]["scenarios"]) - {x[1] for x in covered}
        enough = covered == required and not missing_segments and not missing_tasks
        charges = [c for j in jobs for c in j["charges"]]
        wave = {
            "number": len(waves) + 1,
            "planned": len(jobs),
            "started": sum(any(c["source"] != "unstarted" for c in j["charges"]) for j in jobs),
            "completed": completed,
            "usable": usable,
            "novel": new,
            "signals": incremental,
            "covered": len(covered),
            "required": len(required),
            "missing_segments": sorted(missing_segments),
            "missing_scenarios": sorted(missing_tasks),
            "missing_pairs": sorted([list(pair) for pair in required - covered]),
            "planned_tokens": sum(j["estimate"] for j in jobs),
            "reported": sum(c["tokens"] for c in charges if c["source"] == "reported"),
            "estimated": sum(c["tokens"] for c in charges if c["source"] == "estimated"),
        }
        waves.append(wave)
        if any(a["status"] in ("pending", "active", "skipped") for a in jobs):
            wave["reason"] = m["admission"].get("stop", "in_progress")
            break
        inadequate |= usable != len(jobs)
        streak = streak + 1 if enough and not inadequate and not new else 0
        if start == len(roster_jobs):
            wave["reason"] = (
                "failures" if inadequate else "cohort_limit" if enough else "coverage_gap"
            )
            break
        if not policy["locked"] and streak >= policy["quiet_waves"]:
            wave["reason"] = "saturation"
            break
        wave["reason"] = "expand"
    require(not any(a["attempts"] for a in eligible(m)[start:]), "Worker outside adaptive wave")
    return {"released": start, "waves": waves, "reason": waves[-1]["reason"]}


def refresh(m, people, agents, *, verify=False):
    if "adaptive" not in m:
        return
    policy = m["adaptive"]
    cfg = m["config"]["evaluation"]
    require(
        policy["increment"] == cfg["wave_size"]
        and policy["quiet_waves"] == cfg["quiet_waves"]
        and (not policy["locked"] or policy["locked"] <= len(eligible(m))),
        "Invalid wave policy",
    )
    summary = evaluate(m, people, agents)
    if verify:
        require(summary == policy["summary"], "Adaptive decisions disagree with worker results")
    else:
        policy["summary"] = summary


def recount(m, agents, rules):
    """Replay actual wave boundaries only. Never change the release or stopping decision."""
    records = {x["assignment_id"]: x for x in agents}
    seen = [set(), set()]
    literal = Rules({})
    result = []
    jobs = iter(roster(m))
    for wave in m.get("adaptive", {}).get("summary", {}).get("waves", []):
        before = [len(s) for s in seen]
        for _ in range(wave["planned"]):
            record = records.get(next(jobs)["id"])
            if not record or not record["result"]:
                continue
            for task in record["result"]["tasks"]:
                for pool, rule in zip(seen, (literal, rules), strict=True):
                    pool.update(signals(task, rule))
        result.append(
            {
                "wave": wave["number"],
                "literal": len(seen[0]) - before[0],
                "live": wave["novel"],
                "reviewed": len(seen[1]) - before[1],
            }
        )
    return result
