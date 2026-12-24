"""Bind a review to the exact task, statement, observation and optional excerpt."""

import json
import re
from collections import Counter, defaultdict
from copy import deepcopy

from storage import digest, require

QUOTED = re.compile(r'“([^”]+)”|"([^"]+)"')
MONEY = re.compile(r"[$€£฿]\s*\d[\d,]*(?:\.\d+)?")
EXPLICIT = re.compile(r"\[\[([^\[\]\n]+)\]\]")


def statements(task):
    """Field paths are stable in the accepted, immutable worker record."""
    for key in (
        "decision",
        "actions",
        "last_step",
        "helped",
        "blocked",
        "interpretation",
        "unknown",
        "condition",
        "feeling",
    ):
        if key in task:
            yield key, task[key], None
    for key in ("reasons", "bias"):
        for name, text in task.get(key, {}).items():
            yield f"{key}.{name}", text, None
    for i, item in enumerate(task["findings"]):
        yield f"findings.{i}", item["title"] + " — " + item["impact"], item["evidence_id"]
    for i, item in enumerate(task["checks"]):
        yield f"checks.{i}", f"{item['key']} = {item['passed']}", item["evidence_id"]
    for i, item in enumerate(task.get("business", {}).get("signals", [])):
        yield (
            f"signals.{i}",
            f"{item['subject']} ({item['stance']}) — {item['reason']}",
            item["evidence_id"],
        )


def links(task):
    evidence = {x["id"]: x for x in task["evidence"]}
    excerpts = {}
    for x in task.get("citations", []):
        key = x["field"], x["evidence_id"]
        require(key not in excerpts, "Duplicate claim citation")
        require(
            key[1] in evidence and x["quote"] in evidence[key[1]]["observation"],
            "Cited quote must occur verbatim in the referenced observation",
        )
        excerpts[key] = x["quote"]
    pattern = None
    if evidence:
        keys = "|".join(map(re.escape, sorted(evidence, key=len, reverse=True)))
        pattern = re.compile(r"(?<![A-Za-z0-9_-])(?:" + keys + r")(?![A-Za-z0-9_-])")
    for field, text, target in statements(task):
        ids = set(EXPLICIT.findall(text))
        require(ids <= evidence.keys(), "Unknown explicit citation in " + field)
        if pattern:
            ids.update(pattern.findall(text))
        if target:
            ids.add(target)
        inline = set(ids)
        for name, key in list(excerpts):
            if field == name:
                require(
                    not target or key == target, "Citation does not match the field evidence ID"
                )
                require(not inline or key in inline, "Citation disagrees with inline evidence IDs")
                ids.add(key)
        for key in sorted(ids):
            yield field, text, evidence[key], excerpts.pop((field, key), None), len(ids)
    require(not excerpts, "Unknown citation field")


def warnings(claim, observation, count):
    """Only compare literal text when there is one possible source. Never auto-endorse meaning."""
    if count != 1:
        return []
    flags = []
    if any((a or b) not in observation for a, b in QUOTED.findall(claim)):
        flags.append("quotation")

    def amounts(text):
        return {re.sub(r"[\s,]", "", v) for v in MONEY.findall(text)}

    if amounts(claim) - amounts(observation):
        flags.append("amount")
    return flags


def shared_phrases(m, agents):
    """Index unambiguous shared locators only. Hints never substitute a citation."""
    phrases = defaultdict(set)
    if m.get("direct_browser"):
        return phrases
    observations = defaultdict(Counter)
    for a in agents:
        for task in (a["result"] or {}).get("tasks", []):
            for locator, text in {(x["locator"], x["observation"]) for x in task["evidence"]}:
                observations[task["scenario_id"], locator][text] += 1
    for (scenario, loc), counts in observations.items():
        if len(counts) != 1 or max(counts.values()) < 2:
            continue
        text = next(iter(counts)).casefold()
        for end in range(12, len(text) + 1):
            phrases[scenario, text[end - 12 : end]].add(loc)
    return phrases


def alternative_source(index, row, task):
    """A long literal phrase immediately before a citation may identify a swapped source."""
    if not index:
        return None
    pattern = r"(?<![A-Za-z0-9_-])" + re.escape(row["evidence_id"]) + r"(?![A-Za-z0-9_-])"
    for match in re.finditer(pattern, row["claim"]):
        prefix = row["claim"][: match.start()].rstrip(" [(").casefold()[-12:]
        locations = index.get((row["scenario"], prefix), set())
        if (
            len(locations) != 1
            or row["locator"] in locations
            or prefix[-6:] in row["observation"].casefold()
        ):
            continue
        other = next(iter(locations))
        if any(
            ev["locator"] == other
            and re.search(
                r"(?<![A-Za-z0-9_-])" + re.escape(ev["id"]) + r"(?![A-Za-z0-9_-])", row["claim"]
            )
            for ev in task["evidence"]
        ):
            continue
        return other
    return None


def inspect_links(m, agents, review):
    index = shared_phrases(m, agents)
    decisions = {row["id"]: row for row in review.get("citation_checks", [])}
    require(len(decisions) == len(review.get("citation_checks", [])), "Duplicate citation decision")
    for agent in agents:
        for task in (agent["result"] or {}).get("tasks", []):
            for field, text, evidence, quote, count in links(task):
                row = {
                    "assignment": agent["assignment_id"],
                    "scenario": task["scenario_id"],
                    "field": field,
                    "claim": text,
                    "evidence_id": evidence["id"],
                    "locator": evidence["locator"],
                    "observation": evidence["observation"],
                    "excerpt": quote,
                }
                key = digest(json.dumps([m["run_id"], row], sort_keys=True))
                decision = decisions.pop(key, None)
                flags = warnings(text, row["observation"], count)
                alt = alternative_source(index, row, task)
                if alt:
                    row["alternative_locator"] = alt
                    flags.append("other_source")
                if decision:
                    quote = decision.get("quote")
                    require(
                        not quote or quote in row["observation"],
                        "Review quote differs from the cited observation",
                    )
                    require(
                        quote or decision["verdict"] != "supported",
                        "Supported claims require a verbatim quote",
                    )
                status = decision["verdict"] if decision else "flagged" if flags else "unreviewed"
                yield {**row, "id": key, "flags": flags, "status": status, "review": decision}
    require(not decisions, "Unknown or stale citation review ID")


def assess(m, agents, review, *, include_unreviewed=False):
    """Raw decisions remain descriptive. Hold disputed scores and criteria out of conclusions."""
    if not m.get("analysis_revision"):
        require(
            not (review.get("citation_checks") or review.get("business_claims")),
            "Use review-draft for legacy evidence",
        )
        return agents, None
    counts = Counter()
    rows = []
    withheld = set()
    for row in inspect_links(m, agents, review):
        counts[row["status"]] += 1
        if include_unreviewed or row["status"] != "unreviewed":
            rows.append(row)
        if row["status"] not in ("supported", "unreviewed"):
            withheld.add((row["assignment"], row["scenario"], row["field"]))
    result = {"counts": dict(counts), "checks": rows}
    if not withheld:
        return agents, result
    filtered = deepcopy(agents)
    for agent in filtered:
        for task in (agent["result"] or {}).get("tasks", []):
            blocked = {
                field
                for aid, sid, field in withheld
                if aid == agent["assignment_id"] and sid == task["scenario_id"]
            }

            for name in list(task["reasons"]):
                if "reasons." + name in blocked:
                    task["scores"][name] = None
                    del task["reasons"][name]
            for group in ("findings", "checks", "signals"):
                area = task.get("business", {}) if group == "signals" else task
                if group in area:
                    area[group] = [
                        x for i, x in enumerate(area[group]) if f"{group}.{i}" not in blocked
                    ]
    return filtered, result
