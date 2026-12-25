"""Pure aggregation and regression analysis of validated, versioned snapshots."""

from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from statistics import fmean

import progressive
from signal_rules import Rules
from video import protocol as video_protocol

DIMENSIONS = (
    "first_impression",
    "ease_of_use",
    "value_proposition",
    "brand_consistency",
    "pricing",
    "privacy_trust",
    "accessibility",
)
BRAND = "brand_consistency"


def _translator(m):
    th = m["config"]["evaluation"]["language"] == "th"
    return lambda english, thai: thai if th else english


def weights(m):
    configured = m["config"]["evaluation"].get("weights", {})
    return {d: configured.get(d, 1) for d in DIMENSIONS}


def _role_can_rate(role, dimension):
    return dimension in DIMENSIONS and (role == "brand") == (dimension == BRAND)


def eligible(m, role, dimension):
    """A Brand review needs a supplied benchmark. Keep it separate from user opinion."""
    return _role_can_rate(role, dimension) and (
        dimension != BRAND or (m["brand_available"] and "progressive" not in m)
    )


def _pairs(m):
    return {(a["persona_id"], s) for a in m["assignments"] for s in a["scenarios"]}


def _rows(agents):
    for agent in agents:
        if agent["status"] == "complete":
            for task in agent["result"]["tasks"]:
                yield agent, task


def _canonical(agents, review, m=None):
    """Map independently named observations at one location without editing raw responses."""
    rules = Rules((m or {}).get("config", {}).get("evaluation", {}), review)
    if not (m or {}).get("analysis_revision"):
        rules.verify_matches(agents)
    if not rules.aliases:
        return agents
    normalized = deepcopy(agents)
    for _, task in _rows(normalized):
        locations = {e["id"]: e["locator"] for e in task["evidence"]}
        for entry in task["findings"] + task["checks"]:
            entry["key"] = rules.key(locations[entry["evidence_id"]], entry["key"])
    return normalized


def _cite(agent, task, entry):
    evidence = next(e for e in task["evidence"] if e["id"] == entry["evidence_id"])
    return {
        "assignment_id": agent["assignment_id"],
        "persona_id": agent["persona_id"],
        "scenario_id": task["scenario_id"],
        **evidence,
    }


def _dimensions(m, roles, rows):
    by_dimension = {}
    pairs = _pairs(m)
    for d, weight in weights(m).items():
        sources = []
        by_person = defaultdict(list)
        planned = sum(_role_can_rate(roles[p], d) for p, _ in pairs)
        for agent, task in rows:
            person = agent["persona_id"]
            value = task["scores"][d]
            if value is None or not eligible(m, roles[person], d):
                continue
            if not task["evidence"] or not task["reasons"].get(d, "").strip():
                raise ValueError(f"{person}.{task['scenario_id']}.{d} needs evidence and a reason")
            by_person[person].append(value)
            sources.append(
                {
                    "persona_id": person,
                    "scenario_id": task["scenario_id"],
                    "score": value,
                    "reason": task["reasons"][d],
                }
            )
        # Each contributing person has one vote, regardless of assignment length.
        by_dimension[d] = {
            "score": fmean(fmean(v) for v in by_person.values()) if by_person else None,
            "weight": weight,
            "sources": sources,
            "count": len(sources),
            "na": planned - len(sources),
        }
    return by_dimension


def _weighted_mean(scored):
    if not scored:
        return None
    # Only seven terms. Exact weight arithmetic keeps even large finite weights
    # from overflowing the numerator or pushing a perfect score above ten.
    total = sum(Fraction(d["weight"]) for d in scored)
    points = sum(Fraction(d["weight"]) * Fraction(d["score"]) for d in scored)
    return float(points / total)


def _merge(rows, roles):
    reports = defaultdict(list)
    counters = defaultdict(list)
    reviewed = defaultdict(set)
    for agent, task in rows:
        if task["evidence"]:
            reviewed[task["scenario_id"]].add(agent["persona_id"])
        for issue in task["findings"]:
            evidence = _cite(agent, task, issue)
            reports[issue["key"], evidence["locator"]].append((issue, evidence))
        for check in task["checks"]:
            if check["passed"]:
                counters[check["key"], check["locator"]].append(_cite(agent, task, check))

    findings = []
    for key, entries in sorted(reports.items()):
        # Keep confidence and certainty attached to the selected severity. A confirmed
        # minor report must never turn a speculative critical report into a hard stop.
        def order(entry):
            issue, evidence = entry
            return (
                issue["severity"],
                issue["certainty"] != "confirmed",
                ("high", "medium", "low").index(issue["confidence"]),
                evidence["persona_id"],
                evidence["scenario_id"],
            )

        entries.sort(key=order)
        primary = entries[0][0]
        evidence = [e for _, e in entries]
        scenarios = sorted({e["scenario_id"] for e in evidence})
        people = {e["persona_id"] for e in evidence}
        # When both Brand and customers flag the same cause, keep all citations
        # while reporting only customer votes. Brand-only issues use Brand peers.
        brand_only = all(roles[p] == "brand" for p in people)
        voters = {p for s in scenarios for p in reviewed[s] if (roles[p] == "brand") == brand_only}
        priority = min(i["priority"] for i, _ in entries)
        if primary["severity"] == "P0":
            priority = "P0"
        findings.append(
            {
                **{k: v for k, v in primary.items() if k != "evidence_id"},
                "locator": key[1],
                "priority": priority,
                "persona_ids": sorted(people),
                "scenario_ids": scenarios,
                "reporters": len(people & voters),
                "eligible": len(voters),
                "evidence": evidence,
                "counterevidence": counters[key],
            }
        )
    findings.sort(key=lambda f: (f["priority"], f["severity"]))
    for n, finding in enumerate(findings, 1):
        finding["id"] = f"PS-{n:03}"
    return findings


def _verdict(m, review, findings, dimensions, coverage, consensus):
    t = _translator(m)
    stops = [f for f in findings if f["severity"] == "P0" and f["certainty"] == "confirmed"]
    if stops:
        reason = t("Confirmed critical issue", "พบปัญหาวิกฤตที่ยืนยันแล้ว")
        return "NO-GO", [f"{reason} {f['id']} — {f['acceptance']}" for f in stops]

    gaps = list(review["missing"])
    if coverage["rated"] == 0:
        gaps.append(t("No supported scores.", "ไม่มีคะแนนที่มีหลักฐานรองรับ"))
    if coverage["completed"] < coverage["planned"]:
        gaps.append(t("Planned assignments are incomplete.", "ภารกิจที่วางแผนไว้ยังไม่ครบ"))
    if m["scope"] == "brand" and dimensions[BRAND]["score"] is None:
        gaps.append(
            t(
                "Brand fit needs a benchmark and observed touchpoints.",
                "ต้องมีเกณฑ์และหลักฐานจากจุดสัมผัสเพื่อประเมินความสอดคล้องกับแบรนด์",
            )
        )
    if m["scope"] == "pricing" and dimensions["pricing"]["score"] is None:
        gaps.append(t("Pricing evidence is insufficient.", "หลักฐานด้านราคาไม่เพียงพอ"))
    if gaps:
        return "INCONCLUSIVE", gaps

    conditions = []
    for f in findings:
        if min(f["severity"], f["priority"]) <= "P1":
            if f["certainty"] != "confirmed":
                action = t("Verify urgently", "ตรวจสอบโดยด่วน")
                conditions.append(f"{action} {f['id']} — {f['retest']}")
            else:
                conditions.append(f"{f['id']} — {f['acceptance']}")
    for item in consensus:
        if item["outcome"] == "fail":
            action = t("Repeat the failed task", "ทดสอบภารกิจที่ไม่ผ่านซ้ำ")
            conditions.append(
                f"{action} {item['persona_id']} / {item['scenario_id']} — {item['condition']}"
            )
    if conditions:
        return "CONDITIONAL GO", conditions
    return "GO", [
        t(
            "Evidence covers the reviewed decision. No major blocker was reported in scope.",
            "มีหลักฐานประกอบการตัดสินใจและไม่พบอุปสรรคสำคัญในขอบเขตที่ตรวจ",
        )
    ]


def analyze(m, personas, scenarios, agents, review):
    """Compute a single JSON-compatible source for all exports, without rounding."""
    roles = {p["id"]: p["type"] for p in personas}
    rows = list(_rows(_canonical(agents, review, m)))
    dimensions = _dimensions(m, roles, rows)
    scored = [d for d in dimensions.values() if d["score"] is not None]
    coverage = {
        "planned": len(_pairs(m)),
        "completed": len(rows),
        "evidence": sum(len(task["evidence"]) for _, task in rows),
        "rated": sum(d["count"] for d in scored),
        "possible": sum(d["count"] + d["na"] for d in dimensions.values()),
    }
    findings = _merge(rows, roles)
    consensus = [
        {
            "persona_id": agent["persona_id"],
            **{
                k: task[k]
                for k in ("scenario_id", "decision", "condition", "outcome", "helped", "blocked")
            },
        }
        for agent, task in rows
    ]
    order = {s["id"]: n for n, s in enumerate(scenarios)}
    consensus.sort(key=lambda c: (order[c["scenario_id"]], c["persona_id"]))
    verdict, reasons = _verdict(m, review, findings, dimensions, coverage, consensus)
    scorecard = {
        "dimensions": dimensions,
        "overall": _weighted_mean(scored),
        "coverage": coverage,
        "verdict": verdict,
        "reasons": reasons,
    }
    return {"findings": findings, "scorecard": scorecard, "consensus": consensus}


def _basis(e):
    """Exclude version, evidence, timestamps, ordering and worker IDs from scope."""
    m = e["manifest"]
    product = m["config"]["product"]
    return {
        "disclosure": progressive.protocol(m.get("progressive")),
        "video": video_protocol(m.get("video")),
        "product": (product["name"], product["type"]),
        "protocol": (
            m.get("business", False),
            m["config"]["evaluation"].get("aliases", []),
            m["config"]["evaluation"].get("business_claims", []),
            m.get("method"),
            m.get("experiment_key"),
            m.get("adaptive", {}).get("increment"),
            m.get("adaptive", {}).get("quiet_waves"),
        ),
        "execution": m.get("execution"),
        "behavior": (bool(m.get("behavioral")), bool(m.get("direct_browser"))),
        "segments": m["config"].get("segments", []),
        "scope": (m["scope"], product.get("audience"), product.get("task"), product.get("success")),
        "kind": m["kind"],
        "bias": m.get("bias"),
        "personas": {p["id"]: p for p in e["personas"]},
        "scenarios": {s["id"]: {**s, "roles": sorted(s["roles"])} for s in e["scenarios"]},
        "assignments": _pairs(m),
        "rubric": (m["rubric_version"], m.get("rubric")),
        "unit": m["unit"],
    }


def compatible(old, new):
    """Check scope and weights before creating a run. Neither snapshot needs results."""
    return _basis(old) == _basis(new) and weights(old["manifest"]) == weights(new["manifest"])


def _source_pairs(dimension):
    return {(s["persona_id"], s["scenario_id"]) for s in dimension["sources"]}


def _score_changes(old, new, aligned, same_weights, differences):
    t = _translator(new["manifest"])
    deltas = {}
    changed = []
    for d in DIMENSIONS:
        a, b = (e["scorecard"]["dimensions"][d] for e in (old, new))
        if _source_pairs(a) != _source_pairs(b):
            changed.append(d)
        deltas[d] = None
        if aligned and d not in changed and a["score"] is not None and b["score"] is not None:
            deltas[d] = b["score"] - a["score"]
    if changed:
        differences.append(
            t("Contributing tasks changed for ", "ภารกิจที่มีคะแนนเปลี่ยนไปในมิติ ") + ", ".join(changed)
        )
    before, after = old["scorecard"]["overall"], new["scorecard"]["overall"]
    deltas["overall"] = None
    if aligned and same_weights and not changed and before is not None and after is not None:
        deltas["overall"] = after - before
    return deltas


def _index(e):
    return {(f["key"], f["locator"]): f for f in e["findings"]}


def _checks(e):
    checks = defaultdict(list)
    from citations import assess

    agents, _ = assess(e.get("manifest", {}), e["agents"], e.get("review", {}))
    for agent, task in _rows(_canonical(agents, e.get("review", {}), e.get("manifest"))):
        for check in task["checks"]:
            checks[check["key"], check["locator"]].append(
                (check["passed"], _cite(agent, task, check))
            )
    return checks


def _observed_pairs(evidence):
    return {(e["persona_id"], e["scenario_id"]) for e in evidence}


def _passed(finding, checks):
    # A disappearing row, a generally successful journey, or a different reviewer
    # cannot prove that the original criterion passed at the affected step.
    if not checks or not all(passed for passed, _ in checks):
        return False
    return _observed_pairs(finding["evidence"]) <= _observed_pairs([e for _, e in checks])


def _lines(run_id, evidence):
    return [
        f"{run_id} / {e['persona_id']} / {e['scenario_id']} / {e['locator']} / {e['id']} — {e['observation']}"
        for e in evidence
    ]


def _verified_fixes(old, history):
    """Carry forward a documented fix even if the baseline skipped that check."""

    def order(run):
        day, counter = run["manifest"]["run_id"].split("_")
        return day, int(counter)

    basis = _basis(old)
    earlier = [run for run in history if order(run) < order(old) and _basis(run) == basis]
    outstanding, fixed = {}, {}
    for run in [*sorted(earlier, key=order), old]:
        rid = run["manifest"]["run_id"]
        issues = _index(run)
        for key, issue in issues.items():
            outstanding[key] = (rid, issue)
            fixed.pop(key, None)
        for key, checks in _checks(run).items():
            if any(not passed for passed, _ in checks):
                fixed.pop(key, None)
            elif key in outstanding and key not in issues and _passed(outstanding[key][1], checks):
                prior_id, prior = outstanding.pop(key)
                fixed[key] = _lines(prior_id, prior["evidence"]) + _lines(
                    rid, [citation for _, citation in checks]
                )
    return fixed


def _issue_changes(old, new, history, aligned):
    before, after = _index(old), _index(new)
    checks_a, checks_b = _checks(old), _checks(new)
    fixed = (
        _verified_fixes(old, history)
        if aligned and history and after.keys() - before.keys()
        else {}
    )
    results = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        evidence = []
        for run, issue, checks in ((old, a, checks_a[key]), (new, b, checks_b[key])):
            citations = (issue["evidence"] if issue else []) + [e for _, e in checks]
            evidence.extend(_lines(run["manifest"]["run_id"], citations))
        if not aligned:
            status = "unverified"
        elif a and b:
            status = "regressed" if b["severity"] < a["severity"] else "persists"
        elif a:
            if _passed(a, checks_b[key]):
                status = "resolved"
            elif any(not passed for passed, _ in checks_b[key]):
                status = "persists"
            else:
                status = "unverified"
        elif key in fixed:
            evidence = fixed[key] + evidence
            status = "regressed"
        else:
            status = "new"
        results.append(
            {
                "key": key[0],
                "locator": key[1],
                "id": (b or a)["id"],
                "status": status,
                "evidence": list(dict.fromkeys(evidence)),
            }
        )
    return results


def compare(old, new, history=()):
    """Compare snapshots. Optional history contains only runs preceding old."""
    a, b = old["manifest"], new["manifest"]
    t = _translator(b)
    names = {
        "disclosure": t("Progressive disclosure protocol", "วิธีเปิดหลักฐานทีละช่วง"),
        "video": t("Video route or available channels", "วิธีอ่านวิดีโอหรือช่องทางที่มี"),
        "product": t("Product", "ผลิตภัณฑ์"),
        "protocol": t(
            "Method, business or adaptive protocol", "วิธีประเมิน การวิเคราะห์ธุรกิจหรือการปรับขนาดกลุ่ม"
        ),
        "execution": t("Execution policy", "นโยบายการควบคุม"),
        "behavior": t("Observation protocol", "วิธีสังเกต"),
        "segments": t("Segment definitions or population weights", "นิยามกลุ่มหรือน้ำหนักประชากร"),
        "scope": t("Decision scope", "ขอบเขตการตัดสินใจ"),
        "bias": t("Anti-bias protocol", "ระดับการตรวจอคติ"),
        "kind": t("Evaluation kind", "ประเภทการประเมิน"),
        "personas": t("Persona cohort or revisions", "กลุ่มผู้ประเมินหรือรุ่นของผู้ประเมิน"),
        "scenarios": t("Tasks or acceptance criteria", "ภารกิจหรือเกณฑ์ผ่าน"),
        "assignments": t("Assigned tasks", "ภารกิจที่มอบหมาย"),
        "rubric": t("Rubric", "เกณฑ์คะแนน"),
        "unit": t("Score unit", "หน่วยคะแนน"),
    }
    left, right = _basis(old), _basis(new)
    differences = [names[k] + t(" changed.", "เปลี่ยนไป") for k in left if left[k] != right[k]]
    if a.get("execution") and a.get("execution") == b.get("execution"):
        from control import coverage

        if coverage(a) != coverage(b):
            differences.append(
                t("Actual tools or execution coverage changed.", "เครื่องมือหรือวิธีที่ใช้จริงเปลี่ยนไป")
            )

    if (
        a.get("progressive")
        and b.get("progressive")
        and progressive.exposure(a) != progressive.exposure(b)
    ):
        differences.append(t("Disclosed checkpoints changed.", "ช่วงหลักฐานที่เปิดให้ประเมินเปลี่ยนไป"))
    if a.get("video") and b.get("video"):

        def citations_by_task(e):
            return {
                (agent["persona_id"], task["scenario_id"]): sorted(task["video_used"])
                for agent, task in _rows(e["agents"])
            }

        if citations_by_task(old) != citations_by_task(new):
            differences.append(t("Cited video channels changed.", "ช่องทางของวิดีโอที่อ้างอิงเปลี่ยนไป"))

    def contributors(e):
        return {
            (a["persona_id"], task["scenario_id"])
            for a, task in _rows(e["agents"])
            if task["evidence"]
        }

    if contributors(old) != contributors(new):
        differences.append(
            t("Contributing personas or tasks changed.", "ผู้ให้ข้อมูลหรือภารกิจที่มีหลักฐานเปลี่ยนไป")
        )
    aligned = not differences
    same_weights = weights(a) == weights(b)
    if not same_weights:
        differences.append(
            t("Weights changed. Deltas withheld.", "น้ำหนักเปลี่ยนไป จึงไม่แสดงผลต่างคะแนน")
        )
    versions = [m["config"]["product"]["version"] for m in (a, b)]
    if versions[0] != versions[1]:
        differences.append(t("Version ", "รุ่น ") + " → ".join(versions))
    if a["fingerprint"] != b["fingerprint"]:
        differences.append(t("Product evidence changed.", "หลักฐานผลิตภัณฑ์เปลี่ยนไป"))
    if a["brand_available"] != b["brand_available"]:
        differences.append(
            t("Brand benchmark availability changed.", "ความพร้อมของเกณฑ์แบรนด์เปลี่ยนไป")
        )
    return {
        "baseline": a["run_id"],
        "current": b["run_id"],
        "comparable": aligned and same_weights,
        "differences": differences,
        "deltas": _score_changes(old, new, aligned and same_weights, same_weights, differences),
        "issues": _issue_changes(old, new, history, aligned and same_weights),
    }
