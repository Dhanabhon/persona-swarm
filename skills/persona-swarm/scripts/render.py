"""Offline views of a validated evaluation. No access to project files or live data."""

import base64
import json
import math
import re
from collections import Counter
from html import escape
from itertools import groupby
from pathlib import Path
from string import Template

from audience_render import audience_view, profile_rows
from behavior_render import behavior_view, trace_view
from localize import localized
from planning_render import business_view, planning_view, video_view

TEMPLATES = Path(__file__).resolve().parents[1] / "assets" / "templates"
PRIORITIES = ("P0", "P1", "P2", "P3")
DIMENSIONS = {
    "first_impression": ("First Impression", "ความประทับใจแรก"),
    "ease_of_use": ("Ease of Use", "ความง่ายในการใช้งาน"),
    "value_proposition": ("Value Proposition", "คุณค่าที่เสนอ"),
    "brand_consistency": ("Brand Consistency", "ความสอดคล้องกับแบรนด์"),
    "pricing": ("Pricing", "ราคา"),
    "privacy_trust": ("Privacy & Trust", "ความเป็นส่วนตัวและความไว้วางใจ"),
    "accessibility": ("Accessibility", "การเข้าถึง"),
    "overall": ("Overall", "คะแนนรวม"),
}


def md(value):
    """Keep external text on one line and outside Markdown control syntax."""
    text = escape(" ".join(str(value).splitlines()).strip(), quote=False)
    text = re.sub(r"([\\`*\[\]|~])", r"\\\1", text)
    return re.sub(r"^([#=]|[+\-](?=\s|$))", r"\\\1", text)


def excerpt(text, limit=180):
    """Keep long worker explanations in the report and the executive view compact."""
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def table(headers, rows):
    def row(cells):
        return "| " + " | ".join(md(c) for c in cells) + " |"

    separator = "| " + " | ".join(["---"] * len(headers)) + " |"
    return "\n".join([row(headers), separator, *map(row, rows)])


def score(value, signed=False):
    if value is None:
        return "N/A"
    return format(value, "+.2f" if signed else ".2f")


def template(filename, **values):
    return Template((TEMPLATES / filename).read_text(encoding="utf-8")).substitute(values)


def translator(code):
    return lambda en, th: th if code == "th" else en


def comparison_image(t):
    label = t(
        "Before and after on matched axes only. Gaps indicate unavailable comparisons.",
        "คะแนนก่อนและหลังเฉพาะมิติที่เทียบได้ เว้นช่องว่างเมื่อเปรียบเทียบไม่ได้",
    )
    return f"![{label}](BEFORE-AFTER.svg)"


def comparison_md(comparison, language, chart=False):
    t = translator(language)
    c = comparison
    lines = [
        f"# {t('Comparison', 'ผลเปรียบเทียบ')} · {md(c['baseline'])} → {md(c['current'])}",
        t(
            "Comparable scope. Deltas use matched ratings only.",
            "ขอบเขตเทียบกันได้ คำนวณผลต่างเฉพาะคู่ผู้ประเมินและภารกิจที่ให้คะแนนได้ทั้งสองรอบ",
        )
        if c["comparable"]
        else t("Comparability is limited", "มีข้อจำกัดในการเปรียบเทียบ"),
        "\n".join("- " + md(diff) for diff in c["differences"])
        or t("No recorded differences in setup.", "ไม่พบความต่างของเงื่อนไขที่บันทึกไว้"),
        table(
            [t("Dimension", "มิติ"), t("Change / 10", "ผลต่าง / 10")],
            [(t(*DIMENSIONS[d]), score(n, signed=True)) for d, n in c["deltas"].items()],
        ),
        t(
            "N/A means a direct comparison is unavailable. An overall change requires the same rated dimensions, weights and task coverage.",
            "N/A หมายถึงเปรียบเทียบโดยตรงไม่ได้ ผลต่างคะแนนรวมต้องใช้มิติ น้ำหนัก และชุดภารกิจที่ให้คะแนนตรงกัน",
        ),
        "## " + t("Finding status", "สถานะประเด็น"),
    ]
    if chart:
        lines.insert(3, comparison_image(t))
    if c["issues"]:
        lines.append(
            table(
                [
                    "ID",
                    t("Cause and step", "สาเหตุและขั้นตอน"),
                    t("Location", "ตำแหน่ง"),
                    t("Status", "สถานะ"),
                    t("Evidence items", "จำนวนหลักฐาน"),
                ],
                [
                    (
                        i["id"],
                        i["key"],
                        i["locator"],
                        i["status"],
                        len(i["evidence"]),
                    )
                    for i in c["issues"]
                ],
            )
        )
        lines.append(
            t(
                "IDs are local to each run. Each row uses the current ID if available, otherwise the baseline ID. Match issues by cause, step and location.",
                "รหัสประเด็นใช้เฉพาะในแต่ละรอบ ตารางใช้รหัสรอบล่าสุดของคู่นี้ ถ้าไม่มีจึงใช้รหัสรอบอ้างอิง เทียบประเด็นจากสาเหตุ ขั้นตอน และตำแหน่งเดียวกัน",
            )
        )
        lines.append("## " + t("Evidence by issue", "หลักฐานรายประเด็น"))
        for issue in c["issues"]:
            lines.append(f"### {md(issue['key'])} · {md(issue['locator'])} · {md(issue['status'])}")
            lines.append("\n".join("- " + md(item) for item in issue["evidence"]) or "N/A")
    else:
        lines.append(t("No findings in either run.", "ไม่พบประเด็นในทั้งสองรอบ"))
    return "\n\n".join(lines) + "\n"


def evidence_lines(items):
    return (
        "\n".join(
            "- "
            + " · ".join(
                md(i[k])
                for k in (
                    "assignment_id",
                    "persona_id",
                    "scenario_id",
                    "id",
                    "locator",
                    "observation",
                )
                if k in i
            )
            for i in items
        )
        or "N/A"
    )


def action_items(findings, t, detailed):
    lines = []
    for priority in PRIORITIES:
        group = [f for f in findings if f["priority"] == priority]
        if not group:
            continue
        if detailed:
            lines.append("## " + priority)
        for item in group:
            lines.append(f"### {priority} · {md(item['id'])} · {md(item['title'])}")
            lines.append(" · ".join([md(item["key"]), md(item["locator"]), md(item["certainty"])]))
            if detailed:
                lines.append(
                    " · ".join(
                        [
                            f"{t('Severity', 'ความรุนแรง')} {item['severity']}",
                            f"{t('Confidence', 'ความมั่นใจ')} {item['confidence']}",
                            f"{t('Reporters in eligible group', 'ผู้รายงานในกลุ่มที่ประเมินได้')} {item['reporters']}/{item['eligible']}",
                        ]
                    )
                )
                lines.append(
                    f"**{t('Affected personas', 'ผู้ที่ได้รับผล')}** {' · '.join(map(md, item['persona_ids']))}"
                )
                lines.append(
                    f"**{t('Scenarios', 'สถานการณ์')}** {' · '.join(map(md, item['scenario_ids']))}"
                )
                lines.append(
                    "**" + t("Evidence", "หลักฐาน") + "**\n\n" + evidence_lines(item["evidence"])
                )
                if item["counterevidence"]:
                    lines.append(
                        "**"
                        + t("Counterevidence", "หลักฐานคัดค้าน")
                        + "**\n\n"
                        + evidence_lines(item["counterevidence"])
                    )
                lines.append(f"**{t('Expected impact', 'ผลกระทบที่คาด')}** {md(item['impact'])}")
            if item["severity"] == "P0" and item["certainty"] != "confirmed":
                lines.append(
                    "**"
                    + t(
                        "Verify urgently before treating this risk as confirmed.",
                        "ตรวจยืนยันความเสี่ยงนี้โดยด่วนก่อนสรุปผล",
                    )
                    + "**"
                )
            lines.extend(
                [
                    f"**{t('Suggested solution', 'แนวทางแก้')}** {md(item['solution'])}",
                    f"**{t('Acceptance criteria', 'เกณฑ์ตรวจรับ')}** {md(item['acceptance'])}",
                    f"**{t('Retest', 'วิธีทดสอบซ้ำ')}** {md(item['retest'])}",
                ]
            )
    return "\n\n".join(lines) or t(
        "No findings recorded in the tested scope.", "ไม่มีประเด็นที่บันทึกในขอบเขตที่ทดสอบ"
    )


def individual(agents, t):
    lines = []
    for agent in agents:
        lines.append(
            f"### {md(agent['persona_id'])} · {md(agent['assignment_id'])} · {md(agent['status'])}"
        )
        lines.append(f"{t('Attempts', 'จำนวนครั้ง')} {agent['attempts']}")
        lines.extend(md(msg) for msg in agent["errors"])
        for task in (agent["result"] or {}).get("tasks", []):
            lines.append(f"#### {md(task['scenario_id'])} · {md(task['outcome'])}")
            labels = {
                "decision": t("Simulated AI decision", "คำตัดสินจำลองโดย AI"),
                "actions": t("Actions", "สิ่งที่ทำ"),
                "last_step": t("Last verified step", "ขั้นตอนสุดท้ายที่ตรวจได้"),
                "helped": t("What helped", "สิ่งที่ช่วย"),
                "blocked": t("What blocked progress", "อุปสรรค"),
                "condition": t("Decision condition", "เงื่อนไขที่เปลี่ยนคำตัดสิน"),
                "interpretation": t("Interpretation", "การตีความ"),
                "unknown": t("Unknown", "สิ่งที่ยังไม่ทราบ"),
            }
            if task.get("journey"):
                labels.update(
                    actions=t("Persona account", "คำบอกเล่าของผู้ประเมิน"),
                    last_step=t("Reported last step", "ขั้นตอนสุดท้ายตามรายงาน"),
                    blocked=t("Perceived friction", "อุปสรรคตามมุมมองของผู้ประเมิน"),
                )
            lines.append(
                "\n".join(f"- **{label}** {md(task[key])}" for key, label in labels.items())
            )
            lines.append(
                "**" + t("Evidence", "หลักฐาน") + "**\n\n" + evidence_lines(task["evidence"])
            )
            if task.get("bias"):
                for key, label in [
                    ("counterevidence", t("Counterevidence", "หลักฐานคัดค้าน")),
                    ("alternative", t("Alternative", "ทางเลือก")),
                    ("change", t("What would change the conclusion", "สิ่งที่จะเปลี่ยนข้อสรุป")),
                ]:
                    lines.append(f"- **{label}** {md(task['bias'][key])}")
            for check in task["checks"]:
                status = t("Pass", "ผ่าน") if check["passed"] else t("Fail", "ไม่ผ่าน")
                lines.append(
                    " · ".join(
                        [md(check["key"]), md(check["locator"]), md(check["evidence_id"]), status]
                    )
                )
    return "\n\n".join(lines) or t("No worker feedback.", "ไม่มีผลจากผู้ประเมิน")


def execution_view(e, t):
    """Shared labels for Markdown and HTML. Older runs have no scheduling metadata."""
    m = e["manifest"]
    budget = m.get("budget")
    diversity = m.get("diversity")
    saturation = e.get("insights", {}).get("saturation")
    if not any((budget, diversity, saturation)):
        return None
    mode = m["config"]["evaluation"]["mode"]
    batches = {}
    attempts = {}
    for a in m["assignments"]:
        if a["scenarios"]:
            batch = a.get("batch", 0)
            batches.setdefault(batch, []).append(a)
            charged = a.get("charges", [])
            for charge in charged:
                attempts.setdefault(charge["batch"], []).append(a["id"])
            # A retried assignment has a single outcome but may have occupied
            # slots in several waves. Keep earlier attempts in their own rows.
            for _ in range(a["attempts"] - len(charged)):
                attempts.setdefault(batch, []).append(a["id"])
    numbers = set(batches) | set(attempts)
    dispatched = len(numbers - {0})
    stats = [
        [t("Mode", "โหมด"), mode],
        [t("Concurrency limit", "เพดานงานพร้อมกัน"), m["capacity"]],
        [t("Batches started", "ชุดงานที่เริ่มแล้ว"), dispatched],
    ]
    notes = []
    if diversity:
        stats.append(
            [
                t("Distinct profiles", "โปรไฟล์ที่แตกต่างกัน"),
                f"{diversity['unique']}/{diversity['total']}",
            ]
        )
        notes.append(
            t("Roles", "บทบาท")
            + " · "
            + " · ".join(f"{role} {count}" for role, count in sorted(diversity["roles"].items()))
        )
        for duplicate in diversity["duplicates"]:
            notes.append(t("Matching profiles", "โปรไฟล์ซ้ำ") + " · " + ", ".join(duplicate))
        if similar := diversity.get("similar"):
            notes.append(t("Similar profile pairs", "คู่โปรไฟล์ที่คล้ายกัน") + f" · {len(similar)}")
            notes.extend(" ↔ ".join(pair) for pair in similar[:20])
            if len(similar) > 20:
                notes.append(t("See REPORT.json for every pair.", "ดูทุกคู่ใน REPORT.json"))
    if budget:
        limit = budget["limit"] if budget["limit"] is not None else t("Uncapped", "ไม่จำกัด")
        remaining = budget["remaining"] if budget["remaining"] is not None else "N/A"
        estimated = any(
            c["source"] == "estimated"
            for a in m["assignments"] + m.get("review_jobs", [])
            for c in a["charges"]
        )
        usage = (
            t("Usage incl. estimates", "ยอดใช้รวมค่าประมาณ")
            if estimated
            else t("Reported usage", "ยอดใช้ที่รายงาน")
        )
        stats.extend(
            [
                [t("Token limit", "เพดานโทเคน"), limit],
                [t("Planned", "โทเคนตามแผน"), budget["planned"]],
                [usage, budget["used"]],
                [t("Reserved", "โทเคนที่กันไว้"), budget["reserved"]],
                [t("Remaining", "โทเคนคงเหลือ"), remaining],
                [t("Attempts with metered usage", "ครั้งที่ทราบยอดใช้จริง"), budget["reported"]],
            ]
        )
        notes.append(
            t(
                "When the runtime omits usage, the ledger uses estimates. Provider billing may differ.",
                "ยอดที่นับใช้รวมค่าประมาณจากโทเคนที่กันไว้เมื่อไม่ทราบยอดจริง จึงใช้แทนยอดเรียกเก็บไม่ได้",
            )
        )
    header = [
        t("Batch", "ชุดงาน"),
        t("Final assignments", "งานตามชุดสุดท้าย"),
        t("Completed", "เสร็จ"),
        t("Attempts", "จำนวนครั้ง"),
    ]
    trend = {}
    signal = ""
    if saturation:
        trend = {b["batch"]: b for b in saturation["batches"]}
        header.extend(
            [
                t("Usable", "ใช้วิเคราะห์ได้"),
                t("New findings", "ประเด็นใหม่"),
                t("Cumulative", "สะสม"),
                t("Streak", "ต่อเนื่อง"),
            ]
        )
        state = (
            t("Plateau observed", "พบช่วงที่ไม่เกิดประเด็นใหม่")
            if saturation["plateau"]
            else t("Plateau not established", "ยังไม่ยืนยันว่าถึงจุดอิ่มตัว")
        )
        if "adaptive" in m:
            state = t("Advisory finding streak", "แนวโน้มประเด็นเพื่อประกอบการพิจารณา") + " · " + state
            notes.append(
                t(
                    "For the stopping decision see Adaptive Swarm. This streak excludes business signals.",
                    "ดูเหตุผลที่หยุดในส่วนการปรับขนาดกลุ่ม แนวโน้มนี้ไม่รวมสัญญาณธุรกิจ",
                )
            )
        signal = f"{state} · {t('Streak', 'ต่อเนื่อง')} {saturation['streak']} · {t('Window', 'เกณฑ์')} {saturation['window']}"
        stats.extend(
            [
                [
                    t("Usable assignments", "งานที่ใช้วิเคราะห์ได้"),
                    f"{saturation['usable']}/{saturation['planned']}",
                ],
                [t("Distinct findings", "ประเด็นที่แตกต่างกัน"), saturation["unique"]],
            ]
        )
        notes.append(
            t(
                "Saturation tracks consecutive usable assignments without a new cause at a location, in batch order. A plateau is advisory and does not prove market coverage.",
                "ความอิ่มตัวนับงานที่ใช้วิเคราะห์ได้ต่อเนื่องตามลำดับชุดงานโดยไม่พบคู่สาเหตุและตำแหน่งใหม่ ใช้ประกอบการพิจารณาเท่านั้น ไม่ยืนยันว่าครอบคลุมตลาดแล้ว",
            )
        )
    header.append(t("Assignment IDs", "รหัสงาน"))
    schedule = []
    for batch in sorted(numbers, key=lambda n: (not n, n)):
        group = batches.get(batch, [])
        slots = attempts.get(batch, [])
        row = [
            batch or t("Unscheduled", "ยังไม่เริ่ม"),
            len(group),
            sum(a["status"] == "complete" for a in group),
            len(slots),
        ]
        if saturation:
            row.extend(
                trend.get(batch, {}).get(k, "N/A")
                for k in ("usable", "novel", "cumulative", "streak")
            )
        row.append(", ".join(slots or [a["id"] for a in group]))
        schedule.append(row)
    return {
        "stats": stats,
        "notes": notes,
        "signal": signal,
        "header": header,
        "schedule": schedule,
        "batches": dispatched,
    }


def execution_md(view, t):
    lines = [
        "### "
        + t("Batch schedule, diversity and budget", "กำหนดการแบ่งชุดงาน ความหลากหลาย และงบโทเคน"),
        table([t("Measure", "รายการ"), t("Value", "ค่า")], view["stats"]),
        bullets(view["notes"]),
    ]
    if view["signal"]:
        lines.append("**" + t("Saturation", "ความอิ่มตัว") + "** · " + md(view["signal"]))
    if view["schedule"]:
        lines.append(table(view["header"], view["schedule"]))
    return "\n\n".join(lines)


def outcome_name(outcome, t):
    return {
        "pass": t("Pass", "ผ่าน"),
        "fail": t("Fail", "ไม่ผ่าน"),
        "unknown": t("Unknown", "ยังไม่ทราบ"),
        None: t("No majority", "ไม่มีเสียงข้างมาก"),
    }[outcome]


def evidence_summary(item, t):
    majority = item["majority"]
    dominant = outcome_name(majority, t)
    if majority:
        dominant += f" {len(item[majority])}/{item['eligible']}"
    return dominant


def perspectives_md(insights, lang):
    t = translator(lang)
    sections = [
        "### " + t("Evidence-backed outcomes", "ผลภารกิจที่มีหลักฐาน"),
        t(
            "Only non-brand responses with evidence enter the denominator. Unknowns remain in it. A majority describes task outcomes only. Review individual decisions before interpreting intent.",
            "ตัวหารนับเฉพาะผู้ประเมินที่มีหลักฐานและไม่ใช่บทบาทแบรนด์ รวมผู้ที่ยังสรุปผลไม่ได้ เสียงข้างมากสะท้อนผลภารกิจเท่านั้น โปรดอ่านคำตัดสินรายคนก่อนตีความเจตนา",
        ),
    ]
    if insights["scenarios"]:
        sections.append(
            table(
                [
                    t("Scenario", "สถานการณ์"),
                    t("Eligible", "เข้าเกณฑ์"),
                    t("Pass", "ผ่าน"),
                    t("Fail", "ไม่ผ่าน"),
                    t("Unknown", "ยังไม่ทราบ"),
                    t("Majority", "เสียงข้างมาก"),
                    t("Minority", "เสียงข้างน้อย"),
                    t("Brand", "แบรนด์"),
                ],
                [
                    [
                        item["scenario_id"],
                        item["eligible"],
                        len(item["pass"]),
                        len(item["fail"]),
                        len(item["unknown"]),
                        evidence_summary(item, t),
                        f"{len(item['minority'])}/{item['eligible']}"
                        if item["majority"]
                        else "N/A",
                        len(item["brand"]),
                    ]
                    for item in insights["scenarios"]
                ],
            )
        )
    by_scenario = {s["scenario_id"]: s for s in insights["scenarios"]}
    for item in insights["scenarios"]:
        if item["pass"] and item["fail"]:
            sections.append(
                f"**{md(item['scenario_id'])}** · "
                + t("Opposing task outcomes", "ผลภารกิจต่างกัน")
                + "\n\n"
                + bullets(
                    [
                        outcome_name(status, t) + " · " + ", ".join(item[status])
                        for status in ("pass", "fail")
                    ]
                )
            )
        for response in item["responses"]:
            if response["persona_id"] in item["minority"]:
                sections.append(
                    f"**{t('Minority', 'เสียงข้างน้อย')} · {md(item['scenario_id'])} · {md(response['persona_id'])}** "
                    + " · ".join(
                        md(s)
                        for s in (
                            response["decision"],
                            localized(response["constraints"], lang),
                            response["condition"],
                        )
                    )
                    + "\n\n"
                    + evidence_lines(response["evidence"])
                )
    sections.append("### " + t("Conflicting checks", "ผลตรวจที่ขัดแย้งกัน"))
    if not insights["conflicts"]:
        sections.append(
            t("No conflicting checks at the same location.", "ไม่พบผลตรวจที่ขัดแย้งกันในตำแหน่งเดียวกัน")
        )
    for conflict in insights["conflicts"]:
        item = by_scenario[conflict["scenario_id"]]
        responses = {r["persona_id"]: r for r in item["responses"]}
        sections.append(
            "#### " + " · ".join(md(conflict[k]) for k in ("scenario_id", "key", "locator"))
        )
        for group in ("pass", "fail", "brand_pass", "brand_fail"):
            for pid in conflict[group]:
                response = responses[pid]
                label = outcome_name(group.removeprefix("brand_"), t)
                sections.append(
                    f"**{label} · {md(pid)} · {md(response['role'])}** "
                    + " · ".join(
                        md(s)
                        for s in (localized(response["constraints"], lang), response["condition"])
                    )
                    + "\n\n"
                    + evidence_lines(
                        [i for i in response["evidence"] if i["locator"] == conflict["locator"]]
                    )
                )
    return "\n\n".join(sections)


def consensus(e, people, t):
    """Display differences in outcomes without equating a matching outcome with agreement."""
    rows = e["consensus"]
    lines = [
        t("Brand reviews are separate from customer perspectives.", "แยกผลตรวจแบรนด์ออกจากมุมมองลูกค้า")
    ]
    if e["review"].get("synthesis"):
        lines.append(md(e["review"]["synthesis"]))
    if e.get("insights"):
        lines.append(
            perspectives_md(e["insights"], e["manifest"]["config"]["evaluation"]["language"])
        )
    for issue in e["findings"]:
        if len(issue["persona_ids"]) > 1:
            lines.append(
                t("Shared observation", "ข้อสังเกตร่วม")
                + f" · {issue['id']} · {md(issue['locator'])} · {md(issue['title'])} "
                + "("
                + ", ".join(map(md, issue["persona_ids"]))
                + ")"
            )
        if issue["counterevidence"]:
            lines.append(
                t("Counterevidence", "หลักฐานคัดค้าน")
                + f" · {issue['id']}\n\n"
                + evidence_lines(issue["counterevidence"])
            )
    for scenario, group in groupby(
        sorted(rows, key=lambda r: r["scenario_id"]), key=lambda r: r["scenario_id"]
    ):
        lines.append("### " + md(scenario))
        entries = list(group)
        customer = [i for i in entries if people[i["persona_id"]]["type"] != "brand"]
        if customer and not e.get("insights"):
            tally = Counter(i["outcome"] for i in customer)
            summary = " · ".join(f"{key} {n}/{len(customer)}" for key, n in sorted(tally.items()))
            lines.append(t("Customer task outcomes", "ผลภารกิจของลูกค้า") + " — " + summary)
            if tally["pass"] and tally["fail"]:
                lines.append(
                    t(
                        "Outcomes diverged. Review blockers and decision conditions below.",
                        "ผลภารกิจต่างกัน ตรวจอุปสรรคและเงื่อนไขการตัดสินใจด้านล่าง",
                    )
                )
        lines.append(
            table(
                [
                    t("Persona", "ผู้ประเมิน"),
                    t("Outcome", "ผล"),
                    t("Decision", "การตัดสินใจ"),
                    t("Keep", "ควรเก็บไว้"),
                    t("Friction", "อุปสรรค"),
                    t("What would change the decision", "เงื่อนไขที่เปลี่ยนคำตัดสิน"),
                ],
                [
                    (
                        i["persona_id"] + " · " + people[i["persona_id"]]["type"],
                        i["outcome"],
                        i["decision"],
                        i["helped"],
                        i["blocked"],
                        i["condition"],
                    )
                    for i in entries
                ],
            )
        )
    return (
        "\n\n".join(lines)
        if rows or e.get("insights")
        else t("No perspectives to compare.", "ไม่มีมุมมองให้เปรียบเทียบ")
    )


def radar_svg(sc, lang, comparison=None):
    """Keep axes fixed across runs. A missing score breaks both adjacent edges."""
    t = translator(lang)
    axes = [
        ("first_impression", t("First impression", "ความประทับใจแรก")),
        ("ease_of_use", t("Ease of use", "ใช้งานง่าย")),
        ("value_proposition", t("Value", "คุณค่า")),
        ("brand_consistency", t("Brand fit", "แบรนด์")),
        ("pricing", t("Pricing", "ราคา")),
        ("privacy_trust", t("Privacy & trust", "ความไว้วางใจ")),
        ("accessibility", t("Accessibility", "การเข้าถึง")),
    ]
    values = [sc["dimensions"][key]["score"] for key, _ in axes]
    before = []
    if comparison:
        # Stored deltas use unrounded matched means. This also reads 0.1 snapshots.
        for i, (key, _) in enumerate(axes):
            delta = comparison["deltas"][key]
            if delta is None or values[i] is None:
                before.append(None)
                values[i] = None
            else:
                before.append(max(0, min(10, values[i] - delta)))
    if all(v is None for v in values):
        return ""

    def point(i, value):
        angle = math.tau * i / len(axes)
        return 240 + 11.6 * value * math.sin(angle), 170 - 11.6 * value * math.cos(angle)

    def xy(i, value):
        x, y = point(i, value)
        return f"{x:.2f},{y:.2f}"

    title = t("Radar chart · Scores out of 10", "กราฟเรดาร์ · คะแนนเต็ม 10")

    def pair(i):
        if comparison and values[i] is not None:
            return f"{score(before[i])} → {score(values[i])}"
        return score(values[i])

    height = 380 if comparison else 340
    if comparison:
        title = t("Before → After · Scores out of 10", "ก่อน → หลัง · คะแนนเต็ม 10")
    desc = ", ".join(f"{t(*DIMENSIONS[k])} {pair(i)}" for i, (k, _) in enumerate(axes))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" lang="{lang}" viewBox="0 0 480 {height}" width="480" height="{height}" role="img" aria-label="{escape(title + ". " + desc)}" font-family="Google Sans, sans-serif" font-size="16" fill="#163d36">',
        f"<title>{title}</title><desc>{escape(desc)}</desc>",
        f'<rect width="480" height="{height}" rx="14" fill="#f8fbf9"/>',
    ]
    for level in (10, 8, 6, 4, 2):
        ring = " ".join(xy(i, level) for i in range(len(axes)))
        parts.append(f'<polygon points="{ring}" fill="none" stroke="#b7cec6"/>')
    for i, v in enumerate(values):
        dash = ' stroke-dasharray="4 4"' if v is None else ""
        parts.append(f'<path d="M240,170 L{xy(i, 10)}" stroke="#9db9b2"{dash}/>')
    for i, v in enumerate(values):
        if v is not None and values[i - 1] is not None:
            edge = f"M{xy(i - 1, values[i - 1])} L{xy(i, v)}"
            parts.append(f'<path d="{edge} L240,170 Z" fill="#13a481" fill-opacity=".19"/>')
            parts.append(f'<path d="{edge}" stroke="#00765e" stroke-width="3"/>')
    if comparison:
        parts.append(
            '<path d="M106 354h32" stroke="#984417" stroke-width="3" stroke-dasharray="6 4"/><rect x="118" y="350" width="8" height="8" fill="#984417"/>'
        )
        parts.append(f'<text x="147" y="360">{t("Before", "ก่อน")}</text>')
        parts.append(
            '<path d="M262 354h32" stroke="#00765e" stroke-width="3"/><circle cx="278" cy="354" r="5" fill="#00765e"/>'
        )
        parts.append(f'<text x="303" y="360">{t("After", "หลัง")}</text>')
        for i, v in enumerate(before):
            if v is None:
                continue
            if before[i - 1] is not None:
                parts.append(
                    f'<path d="M{xy(i - 1, before[i - 1])} L{xy(i, v)}" stroke="#984417" stroke-width="2.5" stroke-dasharray="6 4"/>'
                )
            x, y = point(i, v)
            parts.append(
                f'<rect x="{x - 6:.2f}" y="{y - 6:.2f}" width="12" height="12" fill="#984417"/>'
            )
    for level in (0, 5, 10):
        parts.append(
            f'<text x="232" y="{174 - 11.6 * level}" text-anchor="end" font-size="13" fill="#43635c">{level}</text>'
        )
    for i, ((key, label), v) in enumerate(zip(axes, values)):
        if v is not None:
            x, y = point(i, v)
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" stroke="white" stroke-width="2" fill="#00765e"><title>{escape(t(*DIMENSIONS[key]))} · {score(v)}</title></circle>'
            )
        x, y = point(i, 11.1)
        anchor = "middle" if i in (0, 3, 4) else "start" if i < 3 else "end"
        y += -19 if i == 0 else 19 if i in (3, 4) else -4
        parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}">{escape(label)}<tspan x="{x:.2f}" dy="20" font-weight="700" font-size="{14 if comparison else 16}">{pair(i)}</tspan></text>'
        )
    return "".join(parts) + "</svg>"


def scorecard_md(sc, t):
    rows, reasons = [], []
    for key, dimension in sc["dimensions"].items():
        name = t(*DIMENSIONS[key])
        rows.append(
            (
                name,
                score(dimension["score"]),
                dimension["weight"],
                dimension["count"],
                dimension["na"],
            )
        )
        for source in dimension["sources"]:
            reasons.append(
                f"- **{name}** {md(source['persona_id'])} · {md(source['scenario_id'])} · {score(source['score'])} — {md(source['reason'])}"
            )
    return "\n\n".join(
        [
            table(
                [
                    t("Dimension", "มิติ"),
                    t("Score / 10", "คะแนน / 10"),
                    t("Weight", "น้ำหนัก"),
                    t("Ratings", "จำนวนคะแนน"),
                    "N/A",
                ],
                rows,
            ),
            f"**{t('Overall', 'คะแนนรวม')}** {score(sc['overall'])} / 10",
            t(
                "Ratings count individual task scores. Each persona contributes one mean per dimension. The overall score weights the available dimension means and excludes N/A. It does not determine the verdict by itself.",
                "จำนวนคะแนนนับจากภารกิจที่ให้คะแนนได้ คำนวณค่าเฉลี่ยรายคนในแต่ละมิติก่อน แล้วถ่วงน้ำหนักค่าเฉลี่ยของมิติที่มีข้อมูลโดยไม่นับ N/A คะแนนรวมเพียงอย่างเดียวไม่กำหนดคำแนะนำ",
            ),
            "\n".join(reasons),
        ]
    ).strip()


def safe_json(value):
    # Never allow a JSON string to close the inert data element.
    data = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return data.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def font_styles():
    fonts = TEMPLATES.parent / "fonts"
    styles = []
    for subset in ("latin", "thai"):
        payload = base64.b64encode((fonts / f"{subset}.woff2").read_bytes()).decode()
        ranges = (
            "U+0E00-0E7F,U+25CC"
            if subset == "thai"
            else "U+0000-02FF,U+2000-206F,U+20AC,U+2122,U+2190-21FF,U+2212,U+2215"
        )
        styles.append(
            f'@font-face{{font-family:"Google Sans";font-weight:400 700;font-display:swap;src:url(data:font/woff2;base64,{payload}) format("woff2");unicode-range:{ranges}}}'
        )
    return "\n".join(styles)


def audit_view(e, t, *, format_count=str):
    """Describe rating concentration and repeated sources without estimating a bias rate."""
    sc = e["scorecard"]
    cov = sc["coverage"]
    readers = {}
    outcomes = {}
    for agent in e["agents"]:
        for task in (agent["result"] or {}).get("tasks", []):
            for item in task["evidence"]:
                readers.setdefault(item["locator"], set()).add(agent["persona_id"])
            if agent["type"] != "brand":
                outcomes.setdefault(task["scenario_id"], Counter())[task["outcome"]] += 1
    repeated = sum(len(ids) > 1 for ids in readers.values())
    ratings = f"{format_count(cov['rated'])}/{format_count(cov['possible'])}"
    locations = f"{format_count(repeated)}/{format_count(len(readers))}"
    notes = [
        t(
            "A task can pass even when the persona rejects the product. Read decisions, barriers and conditions separately. Purchase intent is simulated. Actual payment is unverified.",
            "ภารกิจอาจผ่านแม้ผู้ประเมินปฏิเสธผลิตภัณฑ์ อ่านคำตัดสิน อุปสรรค และเงื่อนไขแยกกัน ความตั้งใจซื้อเป็นผลจำลอง ยังไม่มีการยืนยันการจ่ายเงินจริง",
        ),
        t(
            f"Supported ratings {ratings}. Evidence locations cited by multiple personas {locations}. Shared input or models can lead to similar answers.",
            f"คะแนนที่มีหลักฐาน {ratings} จุดอ้างอิงที่หลายโปรไฟล์ใช้ร่วมกัน {locations} การใช้ข้อมูลหรือโมเดลร่วมกันอาจทำให้คำตอบคล้ายกัน",
        ),
        t(
            "Read support as coverage of eligible tasks. Counts include repeated ratings across tasks. Concentrated scores and agreement warrant review but cannot establish accuracy or bias.",
            "ความครอบคลุมคิดจากงานที่เข้าเกณฑ์ นับคะแนนแยกตามภารกิจแม้มาจากโปรไฟล์เดียวกัน คะแนนที่กระจุกตัวหรือคำตอบที่ตรงกันควรตรวจสอบ แต่ยังสรุปความถูกต้องหรือความลำเอียงไม่ได้",
        ),
    ]
    bins = ["0–<3", "3–<5", "5–<7", "7–<9", "9–<10", "10"]
    rows = []
    for key, dim in sc["dimensions"].items():
        scores = [s["score"] for s in dim["sources"]]
        buckets = Counter(sum(value >= bound for bound in (3, 5, 7, 9, 10)) for value in scores)
        rows.append(
            [
                t(*DIMENSIONS[key]),
                f"{format_count(len(scores))}/{format_count(len(scores) + dim['na'])}",
                len({s["persona_id"] for s in dim["sources"]}),
                *[buckets[i] for i in range(len(bins))],
            ]
        )
    splits = []
    for scenario, counts in outcomes.items():
        split = [
            scenario,
            *(f"{outcome_name(k, t)} {counts[k]}" for k in ("pass", "fail", "unknown")),
        ]
        if len(counts) == 1 and sum(counts.values()) > 1:
            split.append(t("Uniform outcomes", "ผลเหมือนกันทุกคน"))
        splits.append(" · ".join(split))
    return {
        "title": t("Evaluation integrity", "การตรวจสอบความน่าเชื่อถือ"),
        "level": e["manifest"].get("bias", t("Legacy · unrecorded", "รุ่นก่อน · ไม่บันทึกระดับ")),
        "notes": notes,
        "header": [
            t("Rating distribution", "การกระจายคะแนน"),
            t("Support", "ความครอบคลุม"),
            t("Personas", "โปรไฟล์"),
            *bins,
        ],
        "rows": rows,
        "split": t("Task outcomes excluding Brand", "ผลภารกิจแยกจากแบรนด์"),
        "outcomes": splits,
        "roles": {
            "evidence": t("Evidence auditor", "ผู้ตรวจหลักฐาน"),
            "bias": t("Bias auditor", "ผู้ตรวจความลำเอียง"),
            "devil": t("Devil’s advocate", "ผู้ท้าทายข้อสรุป"),
            "statistics": t("Statistical reviewer", "ผู้ตรวจสถิติ"),
            "business": t("Business reviewer", "ผู้ตรวจด้านธุรกิจ"),
        },
        "review_title": t(
            "Reviewer assessments · excluded from votes", "ความเห็นผู้ตรวจสอบ · ไม่นับเป็นคะแนนเสียง"
        ),
    }


def audit_md(e, t):
    view = audit_view(e, t)
    lines = [
        f"### {view['title']} · {md(view['level'])}",
        *view["notes"],
        table(view["header"], view["rows"]),
    ]
    if view["outcomes"]:
        lines.extend([f"**{view['split']}**", bullets(view["outcomes"])])
    if e["review"].get("reviewers"):
        lines.append(f"**{view['review_title']}**")
        for r in e["review"]["reviewers"]:
            lines.append(
                f"- **{md(view['roles'][r['role']])}** · {md(r['id'])} · {md(r['assessment'])}"
            )
    return "\n\n".join(lines)


def dashboard(e, visuals=None):
    text = (TEMPLATES / "dashboard.html").read_text(encoding="utf-8")
    # Counts embedded in labels need grouping before they become plain text.
    grouped = "{:,}".format
    display = {
        "video": {lang: video_view(e, translator(lang)) for lang in ("en", "th")},
        "planning": {lang: planning_view(e, translator(lang)) for lang in ("en", "th")},
        "business": {lang: business_view(e, translator(lang)) for lang in ("en", "th")},
        "behavior": {
            lang: behavior_view(e, translator(lang), format_count=grouped) for lang in ("en", "th")
        },
        "traces": {
            code: {
                agent["assignment_id"]: {
                    task["scenario_id"]: trace_view(
                        task["journey"], translator(code), format_count=grouped
                    )
                    for task in (agent["result"] or {}).get("tasks", [])
                    if "journey" in task
                }
                for agent in e["agents"]
                if e.get("behavior")
            }
            for code in ("en", "th")
        },
        "audience": {lang: audience_view(e, translator(lang), DIMENSIONS) for lang in ("en", "th")},
        "traits": {
            lang: {
                p["id"]: list(profile_rows(p, translator(lang)))
                for p in e["personas"]
                if "attributes" in p
            }
            for lang in ("en", "th")
        },
        "tasks": {s["id"]: localized(s["task"], "th") for s in e["scenarios"]},
        "reasons": decision_reasons(e)[1],
        "audit": {
            lang: audit_view(e, translator(lang), format_count=grouped) for lang in ("en", "th")
        },
        "execution": {lang: execution_view(e, translator(lang)) for lang in ("en", "th")},
        "constraints": {p["id"]: localized(p["constraints"], "th") for p in e["personas"]},
    }
    if visuals is not None:
        display["visuals"] = visuals
        text = text.replace("font-src data:", "img-src data:; font-src data:")
        for marker, filename in (
            ("/*REPLAY_CSS*/", "replay.css"),
            ("/*REPLAY_JS*/", "replay.js"),
            ("<!--REPLAY-->", "replay.html"),
        ):
            text = text.replace(marker, (TEMPLATES / filename).read_text(encoding="utf-8"))
    charts = "".join(radar_svg(e["scorecard"], lang) for lang in ("en", "th"))
    overlay = (
        "".join(radar_svg(e["scorecard"], lang, e["comparison"]) for lang in ("en", "th"))
        if e["comparison"]
        else ""
    )
    text = text.replace("{{RADAR}}", charts).replace("{{OVERLAY}}", overlay)
    text = text.replace("{{FONTS}}", font_styles()).replace(
        "{{LICENSE}}", escape((TEMPLATES.parent / "fonts/OFL.txt").read_text(encoding="utf-8"))
    )
    values = {"EVALUATION": e, "DISPLAY": display}
    return re.sub(r"\{\{(EVALUATION|DISPLAY)\}\}", lambda m: safe_json(values[m[1]]), text)


def decision_reasons(e):
    """Pair a finding's acceptance condition with the actual problem and location."""
    findings = {f["id"]: f for f in e["findings"]}
    overview, conditions = [], []
    for reason in e["scorecard"]["reasons"]:
        prefix, _, criterion = reason.partition(" — ")
        finding = findings.get(prefix.split(" ")[-1])
        if finding and criterion in (finding["acceptance"], finding["retest"]):
            issue = f"{prefix} · {finding['locator']} — {finding['title']}"
            overview.append(issue)
            solution = finding["solution"] if criterion == finding["acceptance"] else ""
            conditions.append(" → ".join(dict.fromkeys(filter(None, (issue, solution, criterion)))))
        else:
            overview.append(reason)
            conditions.append(reason)
    return overview, conditions


def bullets(lines, compact=False):
    if compact:
        lines = [excerpt(line, 160) for line in lines[:2]]
    return "\n".join("- " + md(line) for line in lines)


def unknowns(agents, gaps):
    questions = {}
    for agent in agents:
        for task in (agent["result"] or {}).get("tasks", []):
            text = task["unknown"].strip()
            if text.lower() not in ("", "n/a", "none", "ไม่มี", "—", "-"):
                questions.setdefault(text, agent["persona_id"])
    return [f"{person} · {text}" for text, person in questions.items()] or gaps


def brief_metrics(e, execution, t):
    if not execution:
        return ""
    m = e["manifest"]
    values = []
    if m.get("diversity"):
        d = m["diversity"]
        values.append(t("Distinct profiles", "โปรไฟล์ที่แตกต่างกัน") + f" {d['unique']}/{d['total']}")
    count = execution["batches"]
    values.append(f"{t('Batches', 'ชุดงาน')} {count}")
    if m.get("budget"):
        b = m["budget"]
        cap = "" if b["limit"] is None else f"/{b['limit']}"
        values.append(
            f"{t('Token usage incl. estimates', 'โทเคนที่นับใช้รวมค่าประมาณ')} {b['used']}{cap}"
        )
    lines = [" · ".join(values)]
    if e.get("insights"):
        data = e["insights"]
        if data["scenarios"]:
            item = next(
                (s for s in data["scenarios"] if s["pass"] and s["fail"]), data["scenarios"][0]
            )
            if not item["eligible"]:
                minority = t("No eligible responses", "ไม่มีคำตอบที่เข้าเกณฑ์")
            elif item["majority"]:
                minority = (
                    f"{t('Minority', 'เสียงข้างน้อย')} {len(item['minority'])}/{item['eligible']}"
                )
            else:
                minority = " · ".join(
                    f"{outcome_name(key, t)} {len(item[key])}"
                    for key in ("pass", "fail", "unknown")
                )
            lines.append(
                " · ".join(
                    [
                        md(item["scenario_id"]),
                        f"{t('Majority', 'เสียงข้างมาก')} {evidence_summary(item, t)}"
                        if item["majority"]
                        else evidence_summary(item, t),
                        minority,
                    ]
                )
            )
        lines.append(
            f"{t('Conflicting checks', 'ผลตรวจที่ขัดแย้งกัน')} {len(data['conflicts'])} · {execution['signal']}"
        )
    return "\n\n" + "\n\n".join(lines)


def render(e):
    m, sc = e["manifest"], e["scorecard"]
    c, cov = m["counts"], sc["coverage"]
    product = m["config"]["product"]
    lang = m["config"]["evaluation"]["language"]
    t = translator(lang)
    people = {p["id"]: p for p in e["personas"]}
    scenarios = {s["id"]: s for s in e["scenarios"]}
    findings = sorted(e["findings"], key=lambda f: (f["priority"], f["id"]))

    def breakdown(field, title):
        totals = Counter(f[field] for f in findings)
        return title + " · " + " · ".join(f"{p} {totals[p]}" for p in PRIORITIES)

    levels = breakdown("priority", t("Priorities", "ลำดับความสำคัญ"))
    severities = breakdown("severity", t("Severity", "ความรุนแรง"))
    outcomes = Counter(row["outcome"] for row in e["consensus"])
    coverage = " · ".join(
        [
            f"{t('Tasks reviewed', 'ภารกิจที่ประเมินแล้ว')} {cov['completed']}/{cov['planned']}",
            f"{t('Ratings supported', 'คะแนนที่มีหลักฐานรองรับ')} {cov['rated']}/{cov['possible']}",
            f"{t('Evidence items', 'หลักฐาน')} {cov['evidence']}",
            f"{t('Native workers', 'จำนวน Agent จริง')} {c['workers']}",
        ]
    )
    outcomes_text = " · ".join(
        [
            t("All tasks including Brand", "ผลทุกภารกิจรวมบทบาทแบรนด์"),
            f"{t('Passed', 'ผ่าน')} {outcomes['pass']}",
            f"{t('Failed', 'ไม่ผ่าน')} {outcomes['fail']}",
            f"{t('Unknown outcome', 'ยังสรุปผลไม่ได้')} {outcomes['unknown']}",
        ]
    )
    verdict = f"{sc['verdict']} · {score(sc['overall'])} / 10"
    reasons, conditions = decision_reasons(e)
    execution = execution_view(e, t)
    fields = {
        "product": md(product["name"]),
        "version": md(product["version"]),
        "stamp": " · ".join(
            [
                "Persona Swarm",
                md(m["run_id"]),
                md(m["scope"]),
                *(
                    [t("Mode ", "โหมด ") + md(m["config"]["evaluation"]["mode"])]
                    if execution and m["scope"] != m["config"]["evaluation"]["mode"]
                    else []
                ),
                m["kind"],
                m["status"],
                t("AI simulation only. No market forecast.", "ผลจำลองโดย AI เท่านั้น ไม่ใช้พยากรณ์ตลาด"),
            ]
        ),
    }
    gaps = m["limitations"] + e["review"]["missing"]
    if not m["brand_available"]:
        gaps = [*gaps, t("No brand promise to assess.", "ไม่มีเกณฑ์คำสัญญาของแบรนด์ให้ประเมิน")]
    if not gaps:
        gaps = [t("Behavior with real users remains unverified.", "ยังไม่ได้ตรวจพฤติกรรมกับผู้ใช้จริง")]
    limitations = "\n".join("- " + md(g) for g in gaps)
    if m["skipped"]:
        limitations += "\n\n" + table(
            [t("Persona", "ผู้ประเมิน"), t("Skipped task", "ภารกิจที่ข้าม"), t("Reason", "เหตุผล")],
            [(s["persona_id"], s["scenario_id"], s["reason"]) for s in m["skipped"]],
        )
    overview = [
        f"**{verdict}**",
        bullets(reasons),
        md(m["method"]),
        severities,
        levels,
        "**"
        + t("Assignments", "งานที่มอบหมาย")
        + "** · "
        + " · ".join(
            f"{name} {c[k]}"
            for k, name in [
                ("requested", t("Requested", "ร้องขอ")),
                ("started", t("Started", "เริ่ม")),
                ("completed", t("Completed", "สำเร็จ")),
                ("failed", t("Failed", "ล้มเหลว")),
                ("skipped", t("Skipped", "ข้าม")),
            ]
        ),
        outcomes_text,
    ]
    if e["comparison"]:
        overview.append(
            t("Baseline", "รอบอ้างอิง")
            + " · "
            + md(e["comparison"]["baseline"])
            + " · [COMPARISON.md](COMPARISON.md)"
        )
    if execution:
        limitations += "\n\n" + execution_md(execution, t)

    for section in audience_view(e, t, DIMENSIONS):
        limitations += "\n\n### " + md(section["title"]) + "\n\n" + md(section["note"])
        if section["rows"]:
            limitations += "\n\n" + table(section["header"], section["rows"])

    def profile(text):
        return md(localized(text, lang))

    profiles = []
    for p in people.values():
        profiles.extend(
            [
                f"### {md(p['id'])} · {md(p['type'])} · r{p['revision']}",
                f"{profile(p['background'])} {profile(p['context'])}".strip(),
                f"**{t('Goals', 'เป้าหมาย')}** {profile(p['goals'])}",
                f"**{t('Constraints', 'ข้อจำกัด')}** {profile(p['constraints'])}",
                f"**{t('Decision criteria', 'เกณฑ์ตัดสินใจ')}** {profile(p['decision_criteria'])}",
                f"**{t('Source', 'แหล่งที่มา')}** {profile(p['source'])}",
            ]
        )
        if p.get("attributes"):
            profiles.append(f"**{t('Segment', 'กลุ่ม')}** {md(p['segment'])}")
            profiles.append(
                table(
                    [t("Attribute", "คุณลักษณะ"), t("Value", "ค่า"), t("Source", "ที่มา")],
                    profile_rows(p, t),
                )
            )
    traces = []
    for section in behavior_view(e, t):
        traces.extend(
            [
                "### " + md(section["title"]),
                md(section["note"]),
                table(section["header"], section["rows"]),
            ]
        )
    journey = []
    for a in e["agents"]:
        for task in (a["result"] or {}).get("tasks", []):
            if "journey" in task:
                trace = trace_view(task["journey"], t)
                traces.append(
                    "### "
                    + md(
                        " · ".join(
                            [
                                a["persona_id"],
                                a["assignment_id"],
                                task["scenario_id"],
                                trace["title"],
                            ]
                        )
                    )
                )
                traces.append(
                    "\n".join(f"- **{label}** {md(value)}" for label, value in trace["facts"])
                )
                if trace["rows"]:
                    traces.append(table(trace["header"], trace["rows"]))
            elif task["evidence"]:
                s = scenarios[task["scenario_id"]]
                journey.append(
                    (
                        a["persona_id"],
                        s["id"],
                        localized(s["task"], lang),
                        task["last_step"],
                        task["outcome"],
                        task["feeling"],
                        task["blocked"],
                        task["condition"],
                    )
                )
    headers = [
        t("Persona", "ผู้ประเมิน"),
        t("Stage", "ช่วง"),
        t("Task", "ภารกิจ"),
        t("Last verified step", "ขั้นตอนที่ตรวจได้"),
        t("Outcome", "ผล"),
        t("Simulated feeling", "ความรู้สึกจำลอง"),
        t("Friction", "อุปสรรค"),
        t("Possible exit or return condition", "เงื่อนไขที่อาจหยุดหรือกลับมา"),
    ]
    if findings:
        first = next(
            (f for f in findings if f["severity"] == "P0" and f["certainty"] == "confirmed"),
            findings[0],
        )
        issue = f"**{md(first['id'])} · {md(first['locator'])}** {md(first['title'])}"
        if sc["verdict"] == "INCONCLUSIVE":
            priority = f"{t('Gather missing evidence and retest.', 'เก็บหลักฐานที่ขาดแล้วตรวจซ้ำ')} {issue} — {md(first['retest'])}"
            change = (
                t(
                    "Document the missing steps, then verify this criterion.",
                    "บันทึกหลักฐานในขั้นตอนที่ขาดแล้วตรวจเกณฑ์นี้อีกครั้ง",
                )
                + " "
                + md(first["acceptance"])
            )
        elif first["certainty"] != "confirmed":
            priority = f"{issue} — {t('Verify first.', 'ตรวจยืนยันก่อน')} {md(first['retest'])}"
            change = md(first["acceptance"])
        else:
            priority = f"{issue} — {md(first['solution'])}"
            change = md(first["acceptance"])
    elif sc["verdict"] == "INCONCLUSIVE":
        priority = t(
            "Gather missing evidence and repeat the affected tasks.",
            "เก็บหลักฐานที่ขาดแล้วทดสอบภารกิจที่เกี่ยวข้องอีกครั้ง",
        )
        change = bullets(conditions)
    elif sc["verdict"] == "CONDITIONAL GO":
        priority = md(conditions[0])
        change = bullets(conditions)
    else:
        priority = t("Test with real users.", "ทดสอบกับผู้ใช้จริง")
        change = " ".join(map(md, e["review"]["missing"])) or t(
            "Reassess if real users cannot complete the task.", "ประเมินใหม่หากผู้ใช้จริงทำภารกิจไม่สำเร็จ"
        )
    if sc["verdict"] in ("NO-GO", "CONDITIONAL GO"):
        change = bullets(conditions)
    validation = "\n\n".join(
        [
            f"**{t('Riskiest assumption', 'สมมติฐานที่เสี่ยงที่สุด')}** {md(e['review']['risk'])}",
            f"**{t('Real-user validation plan', 'แผนทดสอบกับผู้ใช้จริง')}** {md(e['review']['experiment'])}",
        ]
    )
    first_label = t("First action", "สิ่งที่ควรทำก่อน")
    actions = action_items(findings, t, False)
    output = m["config"]["output"]
    if output["generate_backlog"] and findings:
        actions = "[BACKLOG.md](BACKLOG.md)\n\n" + actions
    radar = radar_svg(sc, lang)
    caption = t(
        "Radar chart of dimension scores out of 10. Gaps indicate N/A.",
        "กราฟเรดาร์คะแนนรายมิติเต็ม 10 เว้นช่องว่างเมื่อไม่มีข้อมูล",
    )
    chart = f"![{caption}](RADAR.svg)\n\n" if radar else ""
    overlay = radar_svg(sc, lang, e["comparison"]) if e["comparison"] else ""

    def sections_md(sections):
        parts = []
        for part in sections:
            parts.extend(["### " + md(part["title"]), md(part["note"])])
            if part["rows"]:
                parts.append(table(part["header"], part["rows"]))
        return "\n\n".join(parts)

    business = business_view(e, t)
    video = video_view(e, t)
    planning = planning_view(e, t)
    files = {
        "REPORT.md": template(
            "report.md",
            **fields,
            executive=t("Executive Summary", "บทสรุปผู้บริหาร"),
            overview="\n\n".join(overview),
            coverage=coverage + "\n\n" + audit_md(e, t),
            limits=limitations,
            planning=sections_md(video + planning),
            business=sections_md(business),
            profiles=t("Persona Profiles", "ข้อมูลผู้ประเมินจำลอง"),
            people="\n\n".join(profiles) or "N/A",
            feedback=t("Individual Agent Feedback", "ผลรายบุคคล"),
            agents=individual(e["agents"], t),
            score_title=t("Evaluation Scorecard", "ตารางคะแนน"),
            scores=chart + (comparison_image(t) + "\n\n" if overlay else "") + scorecard_md(sc, t),
            journey_title=t("Customer Journey Analysis", "เส้นทางของลูกค้า"),
            journey="\n\n".join(traces)
            if traces
            else table(headers, journey)
            if journey
            else t("No verified journey steps.", "ไม่มีขั้นตอนที่ตรวจได้"),
            consensus_title=t("Persona Consensus & Conflict", "ความเห็นร่วมและความเห็นต่าง"),
            consensus=consensus(e, people, t),
            actions_title=t("Prioritized Action Items", "งานตามลำดับความสำคัญ"),
            actions=actions,
            recommendation=t("Final Recommendation", "ข้อเสนอแนะสุดท้าย"),
            verdict=f"**{verdict}**",
            next=f"**{first_label}** {priority}\n\n**{t('Evidence to revisit this decision', 'หลักฐานที่จะเปลี่ยนคำแนะนำ')}**\n\n{change}",
            validation=validation,
        ),
        "BACKLOG.md": template(
            "backlog.md",
            **fields,
            title=t("Action backlog", "รายการงาน"),
            overview=f"**{verdict}** · {levels}",
            items=action_items(findings, t, True),
            opportunities=sections_md(business[3:]),
        ),
        "SUMMARY.md": template(
            "summary.md",
            **fields,
            verdict=verdict,
            reasons=bullets(reasons, compact=True),
            metrics=coverage
            + "\n\n"
            + outcomes_text
            + "\n\n"
            + t(
                "Task success can include rejection. Payment is unverified.",
                "ภารกิจที่ผ่านอาจรวมการปฏิเสธผลิตภัณฑ์ ยังไม่ยืนยันการจ่ายเงินจริง",
            )
            + (f" · Anti-Bias {m['bias']}" if "bias" in m else "")
            + "\n\n"
            + levels
            + brief_metrics(e, execution, t)
            + ("\n\n" + md(video[0]["note"]) if video else ""),
            highlights="\n\n".join(md(section["note"]) for section in planning + business[:1]),
            first=first_label,
            priority=excerpt(priority, 260),
            unknown=t("What's still unknown", "สิ่งที่ยังไม่ทราบ"),
            gaps=bullets(unknowns(e["agents"], gaps), compact=True),
            validation="\n\n".join(excerpt(line, 420) for line in validation.split("\n\n"))
            + "\n\n["
            + t("Full report", "รายงานฉบับเต็ม")
            + "](REPORT.md)",
        ),
        "DASHBOARD.html": dashboard(e),
    }
    if radar:
        files["RADAR.svg"] = radar
    if overlay:
        files["BEFORE-AFTER.svg"] = overlay
    if e["comparison"]:
        files["COMPARISON.md"] = comparison_md(e["comparison"], lang, bool(overlay))
    return files
