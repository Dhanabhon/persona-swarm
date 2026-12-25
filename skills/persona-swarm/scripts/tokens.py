"""Admission estimates and usage accounting, separate from provider billing."""

from collections import Counter
from math import ceil

from adaptive import roster
from storage import require

CHECKPOINT_ALLOWANCE = 400
ROLES = ("evidence", "bias", "devil", "statistics", "business")


def risk(units, config):
    moderate, high, maximum = (
        config[k] for k in ("moderate_tokens", "high_tokens", "very_high_tokens")
    )
    require(moderate < high < maximum, "Token thresholds must increase")
    if units < moderate:
        return "low"
    if units < high:
        return "moderate"
    return "high" if units <= maximum else "very_high"


def checkpoint_allowance(m):
    return CHECKPOINT_ALLOWANCE * len(m.get("progressive", {}).get("steps", []))


def initialize(m, evidence_bytes, approved):
    config = m["config"]["evaluation"]
    jobs = roster(m)
    allowance = config["response_tokens"]
    # Each independent auditor reviews the shared evidence and one copy of the planned replies.
    review_cost = (
        1100
        + ceil(evidence_bytes / 3)
        + sum(a["response_allowance"] + checkpoint_allowance(m) for a in jobs)
        + allowance
    )
    m["review_jobs"] = [
        {
            "role": r,
            "status": "pending",
            "estimate": review_cost,
            "response_allowance": allowance,
            "attempts": 0,
            "unstarted": 0,
            "charges": [],
            "batch": 0,
            "errors": [],
        }
        for r in ROLES
        if m["bias"] == "adversarial"
    ]
    m["admission"] = {
        "initial_budget": config.get("token_budget"),
        "initial_approval": approved,
        "approved": approved,
        "events": [],
    }


def pending(m):
    jobs = roster(m)
    if "adaptive" in m:
        jobs = jobs[: m["adaptive"]["summary"]["released"]]
    return [a for a in jobs if a["status"] == "pending"]


def stop_reason(m):
    """Reconstruct the last admission decision even after finish marks pending work skipped."""
    policy = m.get("adaptive", {}).get("summary", {})
    jobs = roster(m)[: policy.get("released")]
    if any(a["status"] in ("pending", "skipped") for a in jobs):
        if m["paused"]:
            return "manual_pause"
        restored = {
            **m,
            "assignments": [
                {**a, "status": "pending"} if a["status"] == "skipped" and a["scenarios"] else a
                for a in m["assignments"]
            ],
        }
        return "token_budget" if gate(restored) == "token_budget" else "manual_stop"
    if any(a["status"] == "failed" for a in jobs):
        return "failures"
    return policy.get("reason", "complete")


def pending_cost(m):
    return sum(a["estimate"] for a in pending(m) + m["review_jobs"] if a["status"] == "pending")


def gate(m):
    if "admission" not in m:
        return None
    budget = m["budget"]
    # Before the first reservation the entire authorized plan must fit. Later recheck
    # outstanding fixed work, or the released wave, including the complete audit panel.
    initial = not any(a["attempts"] for a in m["assignments"])
    due = budget["planned"] if initial else pending_cost(m)
    if (
        budget["remaining"] is not None
        and due
        and due + m["admission"].get("peer_pressure", 0) > budget["remaining"]
    ):
        return "token_budget"
    if (
        risk(budget["planned"], m["config"]["evaluation"]) == "very_high"
        and not m["admission"]["approved"]
    ):
        return "approval_required"
    return None


def notice(level, approved, blocked, language):
    def t(en, thai):
        return thai if language == "th" else en

    return (
        {
            "low": t("Low estimate. Proceed within budget.", "ประมาณการต่ำ ทำต่อได้ภายในงบ"),
            "moderate": t("Moderate estimate. Monitor usage.", "ประมาณการปานกลาง ติดตามการใช้โทเคน"),
            "high": t("High estimate. Consider a smaller scope.", "ประมาณการสูง พิจารณาลดขอบเขต"),
            "very_high": t("Very high estimate approved.", "ยืนยันประมาณการสูงมากแล้ว")
            if approved
            else t(
                "Very high estimate. Explicit approval required once.",
                "ประมาณการสูงมาก ต้องยืนยันครั้งเดียวก่อนเริ่ม",
            ),
        }[level]
        if blocked != "token_budget"
        else t(
            "Blocked. Reduce scope or explicitly change the budget.",
            "เกินงบ ลดขอบเขตหรือระบุงบใหม่อย่างชัดเจน",
        )
    )


def preflight(m):
    config = m["config"]["evaluation"]
    jobs = roster(m)
    reviewers = m["review_jobs"]
    budget = m["budget"]
    total = budget["planned"]
    limit = budget["limit"]
    th = config["language"] == "th"

    def t(en, thai):
        return thai if th else en

    level = risk(total, config)
    step = m.get("adaptive")
    first = jobs[:10] if step else jobs
    next_jobs = []
    if step:
        summary = step["summary"]
        n = summary["released"]
        if summary["reason"] == "in_progress":
            next_jobs = jobs[n : n + step["increment"]]

    def part(group):
        return {
            "personas": len(group),
            "assignments": sum(len(j["scenarios"]) for j in group),
            "tokens": sum(a["estimate"] for a in group),
        }

    return {
        "blocked": gate(m),
        "eligible": len(jobs),
        "assignments": sum(len(j["scenarios"]) for j in jobs),
        "scenarios": dict(Counter(s for j in jobs for s in j["scenarios"])),
        "reviewers": len(reviewers),
        "reviewer_tokens": sum(r["estimate"] for r in reviewers),
        "initial": part(first),
        "next_increment": part(next_jobs),
        "maximum_tokens": total,
        "budget": limit,
        "other_arm_overrun": m["admission"].get("peer_pressure", 0),
        "percentage": round(100 * total / limit, 2) if limit else None,
        "risk": level,
        "approved": m["admission"]["approved"],
        "message": notice(level, m["admission"]["approved"], gate(m), config["language"]),
        "limitations": t(
            "Admission estimates cannot guarantee provider billing or remaining subscription quota. Tools, media, browser, autonomous work and retries add uncertain overhead.",
            "การประมาณก่อนเริ่มไม่รับประกันค่าใช้จ่ายหรือโควตาคงเหลือ เครื่องมือ สื่อ เบราว์เซอร์ การทำงานอัตโนมัติและการลองใหม่อาจเพิ่มการใช้โทเคน",
        ),
        "alternatives": t(
            "Use quick, fewer personas or scenarios, smaller evidence, or a shorter response allowance.",
            "เลือก quick ลดจำนวนผู้ประเมินหรือภารกิจ ย่อหลักฐานหรือลดความยาวคำตอบ",
        ),
    }


def usage(m):
    rows = []
    for job in roster(m) + m["review_jobs"]:
        charges = job["charges"]
        measured = [c["tokens"] for c in charges if c["source"] == "reported"]
        estimates = [c["tokens"] for c in charges if c["source"] == "estimated"]
        rows.append(
            {
                "id": job.get("persona_id", job.get("role")),
                "reviewer_id": job.get("result", {}).get("id"),
                "reviewer": "role" in job,
                "planned": job["estimate"],
                "status": job["status"],
                "retries": max(0, job["attempts"] - 1),
                "unstarted": job["unstarted"],
                "measured": sum(measured) if measured else None,
                "estimated": sum(estimates),
                "unknown_attempts": len(estimates),
            }
        )
    return {
        "rows": rows,
        "measured": sum(x["measured"] or 0 for x in rows) if m["budget"]["reported"] else None,
        **{
            k: sum(x[k] for x in rows)
            for k in ("estimated", "unknown_attempts", "retries", "unstarted")
        },
    }
