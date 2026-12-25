"""Shared, localized tables for Markdown and the offline dashboard."""

LABELS = {
    "comprehension": ("Offer comprehension", "ความเข้าใจข้อเสนอ"),
    "task": ("Task outcome", "ผลภารกิจ"),
    "journey": ("Observed journey", "เส้นทางที่สังเกตได้"),
    "usability": ("Usability", "ความง่ายในการใช้"),
    "value": ("Perceived value", "คุณค่าที่รับรู้"),
    "intent": ("Purchase intent", "ความตั้งใจซื้อ"),
    "willingness": ("Willingness to pay", "ความเต็มใจจ่าย"),
    "stage": ("Furthest stage", "ขั้นที่ไปถึง"),
}
TH = {
    "understood": "เข้าใจ",
    "misunderstood": "เข้าใจผิด",
    "easy": "ง่าย",
    "difficult": "ยาก",
    "mixed": "ผสมกัน",
    "worthwhile": "คุ้มค่า",
    "insufficient": "ไม่คุ้มค่า",
    "buy": "ซื้อ",
    "defer": "รอ",
    "decline": "ปฏิเสธ",
    "willing": "ยินดีจ่าย",
    "unwilling": "ไม่ยินดีจ่าย",
    "conditional": "ขึ้นกับเงื่อนไข",
    "unknown": "ไม่ทราบ",
    "offer": "เห็นข้อเสนอ",
    "compare": "เปรียบเทียบ",
    "select": "เลือก",
    "checkout": "ถึงหน้าชำระเงิน",
    "pass": "ผ่าน",
    "fail": "ไม่ผ่าน",
    "completed": "ทำสำเร็จ",
    "partial": "บางส่วน",
    "safety-stop": "หยุดตามข้อกำหนด",
    "blocked": "ติดขัด",
    "abandoned": "เลิกทำ",
    "pending": "รอ",
    "skipped": "ข้าม",
    "failed": "ล้มเหลว",
    "complete": "เสร็จ",
    "cohort_limit": "ครบเพดานกลุ่ม",
    "coverage_gap": "ครอบคลุมไม่ครบ",
    "manual_pause": "พักด้วยตนเอง",
    "manual_stop": "หยุดด้วยตนเอง",
    "saturation": "อิ่มตัวตามเกณฑ์",
    "failures": "มีงานล้มเหลวหรือใช้ไม่ได้",
    "token_budget": "งบไม่พอ",
    "expand": "ขยายกลุ่ม",
    "in_progress": "ยังไม่จบรอบ",
    "competitor": "คู่แข่ง",
    "pricing": "ราคา",
    "funnel": "ลำดับการตัดสินใจ",
    "feature": "ฟีเจอร์",
    "objection": "ข้อคัดค้าน",
    "churn": "ความเสี่ยงเลิกใช้",
    "support": "สนับสนุน",
    "counter": "คัดค้าน",
    "high": "สูง",
    "medium": "ปานกลาง",
    "low": "ต่ำ",
}


def section(title, note, header, rows, expanded=False):
    return {"title": title, "note": note, "header": header, "rows": rows, "expanded": expanded}


def planning_view(e, t):
    m = e["manifest"]
    if not m.get("budget") or "usage" not in e:
        return []
    usage = e["usage"]

    def label(x):
        return t(x.replace("_", " "), TH.get(x, x))

    def n(x):
        return f"{x:,}" if x is not None else t("Unknown", "ไม่ทราบ")

    measured = t("Reported tokens", "โทเคนที่วัดได้")
    estimated = t("Estimated only", "โทเคนที่ประมาณเท่านั้น")
    unknown = t("Unmetered attempts", "ครั้งที่ไม่ทราบยอดจริง")
    retry = t("Retries", "ลองใหม่")
    planned = t("Planned", "ตามแผน")
    stop = t("Stop reason", "เหตุผลที่หยุด")
    reason = label(m["admission"]["stop"])
    totals = " · ".join(
        f"{l} {n(usage[k])}"
        for l, k in [
            (measured, "measured"),
            (estimated, "estimated"),
            (unknown, "unknown_attempts"),
            (retry, "retries"),
        ]
    )
    sections = [
        section(
            t("Token accounting", "บัญชีการใช้โทเคน"),
            totals
            + " · "
            + stop
            + " "
            + reason
            + ". "
            + t(
                "Tool, browser, media and autonomous overhead can vary. Billing and subscription balances are unknown. Reduce tasks, evidence size or response allowance.",
                "ค่าใช้จ่ายจากเครื่องมือ เบราว์เซอร์ สื่อและงานอัตโนมัติอาจต่างกัน ไม่ทราบยอดเรียกเก็บหรือโควตาคงเหลือ ลดจำนวนภารกิจ ขนาดหลักฐานหรือความยาวคำตอบได้",
            ),
            [
                t("Group", "กลุ่ม"),
                "ID",
                t("Status", "สถานะ"),
                planned,
                measured,
                estimated,
                unknown,
                retry,
                t("Failed launches", "เริ่มไม่ได้"),
            ],
            [
                [
                    t("Reviewer", "ผู้ตรวจ") if row["reviewer"] else t("Persona", "ผู้ประเมิน"),
                    row["id"] + (" · " + row["reviewer_id"] if row["reviewer_id"] else ""),
                    label(row["status"]),
                    *[
                        n(row[k])
                        for k in (
                            "planned",
                            "measured",
                            "estimated",
                            "unknown_attempts",
                            "retries",
                            "unstarted",
                        )
                    ],
                ]
                for row in usage["rows"]
            ],
        )
    ]
    if "adaptive" in m:
        plan = m["adaptive"]
        note = t(
            "Coverage counts segment and task pairs. Waves are unweighted. Early stopping limits representativeness. ",
            "ความครอบคลุมนับคู่กลุ่มและภารกิจโดยไม่ถ่วงน้ำหนัก การหยุดก่อนอาจทำให้กลุ่มไม่เป็นตัวแทนทั้งหมด ",
        )
        if plan["locked"]:
            note += t("Locked cohort ", "ล็อกกลุ่ม ") + n(plan["locked"]) + " · "
        waves = plan["summary"]["waves"]
        wave = t("Wave", "รอบ")
        sections.insert(
            0,
            section(
                t("Adaptive Swarm", "การปรับขนาดกลุ่ม"),
                note + stop + " · " + reason,
                [
                    wave,
                    t("Started / planned", "เริ่ม / ตามแผน"),
                    t("Completed", "เสร็จ"),
                    t("Usable", "ใช้ได้"),
                    t("New signals", "สัญญาณใหม่"),
                    t("Coverage", "ครอบคลุม"),
                    t("Decision", "การตัดสินใจ"),
                ],
                [
                    [
                        w["number"],
                        f"{w['started']}/{w['planned']}",
                        w["completed"],
                        w["usable"],
                        n(w["novel"]),
                        f"{w['covered']}/{w['required']}",
                        label(w["reason"]),
                    ]
                    for w in waves
                ],
                True,
            ),
        )
        sections.insert(
            1,
            section(
                t("Wave costs and coverage gaps", "โทเคนและข้อมูลที่ขาดในแต่ละรอบ"),
                t(
                    "Reviewer costs appear separately in token accounting. A dash means no measured total.",
                    "ค่าใช้จ่ายของผู้ตรวจแสดงแยกในบัญชีโทเคน ขีดหมายถึงไม่มียอดที่วัดได้",
                ),
                [
                    wave,
                    t("Planned tokens", "โทเคนตามแผน"),
                    measured,
                    estimated,
                    t("Missing segments / tasks", "กลุ่มหรือภารกิจที่ขาด"),
                ],
                [
                    [
                        w["number"],
                        n(w["planned_tokens"]),
                        n(w["reported"]) if w["reported"] else "—",
                        n(w["estimated"]),
                        ", ".join(
                            w["missing_segments"]
                            + w["missing_scenarios"]
                            + [" / ".join(pair) for pair in w["missing_pairs"]]
                        )
                        or "—",
                    ]
                    for w in waves
                ],
            ),
        )
        sections.append(
            section(
                t("First evidence by wave", "หลักฐานแรกในแต่ละรอบ"),
                t(
                    "One row per distinct signal. See the cited task for context.",
                    "หนึ่งแถวต่อสัญญาณที่ต่างกัน ดูรายละเอียดในภารกิจที่ระบุ",
                ),
                [t("Wave", "รอบ"), "ID", t("Scenario", "สถานการณ์"), t("Signal", "สัญญาณ")],
                [
                    [w["number"], pid, sid, " · ".join(rest)]
                    for w in plan["summary"]["waves"]
                    for pid, sid, *rest in w["signals"]
                ],
            )
        )
    return progressive_view(e, t) + sections + review_sections(e, t)


def business_view(e, t):
    b = e.get("business")
    if not b:
        return []

    def label(x):
        return t(x, TH[x])

    records = b["records"]
    tx = b["transactions"]
    observed = (
        t("Unknown", "ไม่ทราบ")
        if tx is None
        else f"{tx['observed']:,}/{tx['eligible']:,} · {tx['source_id']} · {tx['window']}"
    )
    note = (
        t(
            "Unweighted customer tasks. Simulated decisions cannot forecast conversion or sales. Returned / eligible ",
            "นับภารกิจลูกค้าโดยไม่ถ่วงน้ำหนัก ผลจำลองใช้ทำนายการซื้อหรือยอดขายไม่ได้ ได้รับคำตอบ ",
        )
        + f"{len(records)}/{b['eligible']} · "
        + t("Missing or unsampled ", "ไม่มีคำตอบหรืออยู่นอกกลุ่มที่ทดสอบ ")
        + str(b["missing"])
        + " · "
        + t(
            "Observed transactions (separate operator sample)",
            "ธุรกรรมที่สังเกตได้ (ตัวอย่างแยกจากผู้ดำเนินงาน)",
        )
        + " "
        + observed
    )
    header = [
        t("Measure", "ตัวชี้วัด"),
        t("Known / returned", "ทราบผล / ตอบกลับ"),
        t("Outcomes", "ผลลัพธ์"),
    ]
    totals = []
    for k, names in LABELS.items():
        counts = b["totals"][k]
        totals.append(
            [
                t(*names),
                f"{len(records) - counts.get('unknown', 0)}/{len(records)}" if records else "N/A",
                " · ".join(f"{label(v)} {count}" for v, count in sorted(counts.items())) or "—",
            ]
        )
    sections = [section(t("Business intelligence", "การวิเคราะห์ธุรกิจ"), note, header, totals, True)]
    known = len(records) - b["totals"]["stage"].get("unknown", 0)
    sections.append(
        section(
            t("Pre-submit funnel", "ลำดับขั้นก่อนส่งข้อมูล"),
            t(
                "Cumulative simulated stages among known tasks only. No payment step.",
                "นับขั้นจำลองสะสมเฉพาะภารกิจที่ทราบผล ไม่รวมการจ่ายเงิน",
            ),
            [t("Stage", "ขั้น"), t("Reached / known", "ถึงขั้น / ทราบผล")],
            [[label(k), f"{v}/{known}" if known else "N/A"] for k, v in b["funnel"].items()],
        )
    )
    sections.append(
        section(
            t("Independent decisions", "การตัดสินใจรายบุคคล"),
            t(
                "Task success can include a refusal. Only a direct journey can establish observed completion.",
                "ผ่านภารกิจพร้อมปฏิเสธซื้อได้ การทำสำเร็จที่สังเกตได้ต้องมาจากการลงมือเอง",
            ),
            ["ID", t("Task", "ภารกิจ"), *[t(*v) for v in LABELS.values()], t("Evidence", "หลักฐาน")],
            [
                [
                    row["persona"],
                    row["scenario"],
                    *[label(row[k]) for k in LABELS],
                    row["evidence_id"] or "—",
                ]
                for row in records
            ],
        )
    )
    rows, details = [], []
    for i, item in enumerate(b["opportunities"], 1):
        topic = item["topic"]
        subjects = " / ".join(dict.fromkeys(c["subject"] for c in item["citations"]))
        if "proposition" in item:
            qualifier = {
                "mapped": t("Mapped", "จับคู่แล้ว"),
                "literal": t("Literal", "ตามข้อความ"),
                "split": t("Separate wording · review direction", "แยกข้อความ · ตรวจทิศทาง"),
            }[item["alignment"]]
            subjects = item["proposition"] + " · " + qualifier
        rows.append(
            [
                i,
                label(topic),
                item["key"],
                subjects,
                f"{len(item['support'])}/{item['respondents']}",
                f"{len(item['counter'])}/{item['respondents']}",
                label(item["uncertainty"]),
                t(item["test"]["en"], item["test"]["th"]),
            ]
        )
        for c in item["citations"]:
            details.append(
                [
                    i,
                    c["persona"],
                    c["scenario"],
                    c["evidence_id"],
                    c["key"] + " · " + c["subject"],
                    label(c["stance"]),
                    label(c.get("normalized_stance", c["stance"])),
                    label(c["confidence"]),
                    c["reason"],
                ]
            )
    sections.append(
        section(
            t("Research priorities", "ลำดับการตรวจสอบกับผู้ใช้จริง"),
            t(
                "Distinct supporters or opponents / responding customers. Rank reflects support and uncertainty. Test with consenting participants.",
                "แสดงจำนวนผู้สนับสนุนหรือคัดค้านต่อผู้ตอบที่ไม่ซ้ำ จัดตามหลักฐานและความไม่แน่นอน ทดสอบกับผู้ที่ยินยอม",
            ),
            [
                "#",
                t("Topic", "หัวข้อ"),
                t("Claim", "ประเด็น"),
                t("Proposition", "ข้อความที่ประเมิน"),
                t("Support", "สนับสนุน"),
                t("Counter", "คัดค้าน"),
                t("Uncertainty", "ความไม่แน่นอน"),
                t("Real-world test", "วิธีทดสอบจริง"),
            ],
            rows,
        )
    )
    sections.append(
        section(
            t("Business evidence", "หลักฐานด้านธุรกิจ"),
            "",
            [
                "#",
                "ID",
                t("Scenario", "สถานการณ์"),
                t("Evidence", "หลักฐาน"),
                t("Original subject", "ข้อความเดิม"),
                t("Original position", "ท่าทีเดิม"),
                t("Position on proposition", "ท่าทีต่อข้อความกลาง"),
                t("Confidence", "ความมั่นใจ"),
                t("Reason", "เหตุผล"),
            ],
            details,
        )
    )
    return sections


def review_sections(e, t):
    audit = e.get("review_audit")
    if audit is None:
        return []
    labels = {
        "supported": t("Supported", "รองรับ"),
        "unsupported": t("Unsupported", "ไม่รองรับ"),
        "uncertain": t("Uncertain", "ยังไม่แน่ชัด"),
        "flagged": t("Needs review", "ต้องตรวจ"),
        "unreviewed": t("Unreviewed", "ยังไม่ได้ตรวจ"),
        "quotation": t("Quote mismatch", "คำอ้างไม่ตรง"),
        "other_source": t("Check another locator", "ตรวจตำแหน่งอ้างอิงอื่น"),
        "amount": t("Amount mismatch", "ยอดเงินไม่ตรง"),
    }
    totals = audit["counts"]
    note = " · ".join(f"{labels[k]} {totals.get(k, 0):,}" for k in list(labels)[:5])
    note += t(
        ". Counts refer to claim–source links. Matching text alone cannot establish support. Raw answers remain unchanged.",
        " นับคู่ข้อความกับแหล่งอ้างอิง ข้อความตรงกันอย่างเดียวไม่ยืนยันข้อสรุป เก็บคำตอบเดิมไว้",
    )
    rows = []
    for item in audit["checks"]:
        review = item["review"] or {}
        rows.append(
            [
                item["assignment"],
                item["scenario"],
                item["field"],
                item["claim"],
                item["evidence_id"] + " · " + item["locator"],
                item["observation"],
                labels[item["status"]],
                " · ".join(
                    [labels[k] for k in item["flags"]]
                    + ([item["alternative_locator"]] if item.get("alternative_locator") else [])
                )
                or "—",
                review.get("quote") or item["excerpt"] or "—",
                review.get("note", "—"),
            ]
        )
    sections = [
        section(
            t("Citation review", "ตรวจการอ้างหลักฐาน"),
            note,
            [
                "ID",
                t("Task", "ภารกิจ"),
                t("Field", "ช่อง"),
                t("Claim", "ข้อความ"),
                t("Source", "แหล่งอ้างอิง"),
                t("Observation", "สิ่งที่พบ"),
                t("Status", "สถานะ"),
                t("Automatic checks", "ผลตรวจอัตโนมัติ"),
                t("Quote", "ข้อความอ้างอิง"),
                t("Review note", "หมายเหตุผู้ตรวจ"),
            ],
            rows,
        )
    ]
    if audit["waves"]:
        sections.append(
            section(
                t("Signal recount", "ตรวจนับสัญญาณซ้ำ"),
                t(
                    "Literal keys, frozen rules used for dispatch, then reviewed rules on the same waves. Counts are signals, not unique defects. Review never changes a stop.",
                    "เปรียบเทียบชื่อเดิม กฎที่ใช้เปิดงาน และกฎหลังตรวจในรอบเดิม สัญญาณอาจกล่าวถึงปัญหาเดียวกัน การนับซ้ำไม่เปลี่ยนการหยุด",
                ),
                [
                    t("Wave", "รอบ"),
                    t("Literal", "ชื่อเดิม"),
                    t("Live", "ตอนเปิดงาน"),
                    t("Reviewed", "หลังตรวจ"),
                ],
                [[r[k] for k in ("wave", "literal", "live", "reviewed")] for r in audit["waves"]],
            )
        )
    rule_rows = []
    for source, rules in [
        (t("Frozen", "ก่อนเริ่ม"), e["manifest"]["config"]["evaluation"]),
        (t("Review", "หลังตรวจ"), e["review"]),
    ]:
        for a in rules.get("aliases", []):
            rule_rows.append([source, a["locator"], a["from_key"], a["to_key"], t("Same", "ตรงกัน")])
        for claim in rules.get("business_claims", []):
            for v in claim["variants"]:
                rule_rows.append(
                    [
                        source,
                        claim["topic"],
                        v["key"] + " · " + v["subject"],
                        claim["key"] + " · " + claim["subject"],
                        t("Reverse", "กลับทิศ")
                        if v["orientation"] == "opposite"
                        else t("Same", "ตรงกัน"),
                    ]
                )
    if rule_rows:
        sections.append(
            section(
                t("Applied mappings", "กฎที่ใช้"),
                "",
                [
                    t("Phase", "ช่วง"),
                    t("Locator or topic", "ตำแหน่งหรือหัวข้อ"),
                    t("Original", "เดิม"),
                    t("Canonical", "ชื่อกลาง"),
                    t("Direction", "ทิศทาง"),
                ],
                rule_rows,
            )
        )
    return sections


def video_view(e, t):
    """Project the frozen inventory and worker citations without reading media."""
    from video import channels, locator

    plan = e["manifest"].get("video")
    if not plan:
        return []
    labels = {
        "frame": t("Sampled frames", "เฟรมตัวอย่าง"),
        "transcript": t("Transcript", "คำบรรยาย"),
        "native": t("Native video", "วิดีโอโดยตรง"),
        "audio": t("Audio", "เสียง"),
    }
    routes = {**labels, "frames": labels["frame"], "audio": t("Frames and audio", "ภาพและเสียง")}
    available = channels(plan)
    agents = [a for a in e["agents"] if a["result"]]
    cited = [{ch for task in a["result"]["tasks"] for ch in task["video_used"]} for a in agents]
    n = len(agents)
    missing = sum(not item for item in cited)
    reason = {
        None: "",
        "missing-tools": t("Local media tools unavailable.", "ไม่มีเครื่องมือสื่อที่จำเป็นในเครื่อง"),
        "no-clip": t("No clip provided.", "ไม่ได้แนบคลิป"),
        "no-audio": t("No audio track found.", "ไม่พบแทร็กเสียง"),
    }[plan["fallback"]]
    duration = (
        t("Last cue end", "คำบรรยายสุดท้ายจบ")
        if plan["duration_source"] == "last-cue"
        else t("Clip duration", "ความยาวคลิป")
    )
    note = " · ".join(
        filter(
            None,
            [
                t("One shared source", "หลักฐานร่วมหนึ่งแหล่ง"),
                t("Host setting", "ช่องทางที่กำหนดให้โฮสต์") + " " + routes[plan["host"]],
                t("Prepared", "เตรียมแล้ว") + " " + routes[plan["level"]],
                reason,
                f"{duration} {plan['duration_ms']:,} ms",
                t(
                    f"{n - missing}/{n} respondents cited evidence.",
                    f"ผู้ส่งผลที่อ้างหลักฐาน {n - missing}/{n} ราย",
                )
                if n
                else t("No responses.", "ยังไม่มีผู้ส่งผล"),
                t("Timestamps do not measure task time.", "เวลาในคลิปไม่ใช่เวลาทำภารกิจ"),
            ],
        )
    )
    rows = [
        [
            label,
            t("Available", "มี") if ch in available else "N/A",
            f"{sum(ch in item for item in cited)}/{n}" if n and ch in available else "N/A",
        ]
        for ch, label in labels.items()
    ]
    return [
        section(
            t("Shared video evidence", "หลักฐานวิดีโอร่วม"),
            note,
            [
                t("Channel", "ช่องทาง"),
                t("Prepared", "เตรียมแล้ว"),
                t("Respondents citing / returned", "ผู้อ้างอิง / ผู้ส่งผล"),
            ],
            rows,
            True,
        ),
        section(
            t("Evidence timeline", "ลำดับเวลาหลักฐาน"),
            t(
                "Offsets in milliseconds. Samples do not cover the gaps between frames.",
                "เวลาเป็นมิลลิวินาที ภาพตัวอย่างไม่ครอบคลุมช่วงระหว่างเฟรม",
            ),
            [t("Channel", "ช่องทาง"), t("Locator", "ตำแหน่ง"), t("Asset", "ไฟล์")],
            [
                [labels[r["channel"]], locator(r), plan["assets"][r["asset"]]["name"]]
                for r in plan["timeline"]
            ],
        ),
    ]


def progressive_view(e, t):
    """Count one latest attempt per scheduled persona, even on partial runs."""
    from collections import Counter

    from progressive import key, next_index

    m = e["manifest"]
    plan = m.get("progressive")
    if not plan:
        return []
    forced = plan["mode"] == "forced"
    mode = t("Forced completion", "เปิดจนครบ") if forced else t("Natural exits", "เลือกหยุดได้")
    medium = t("Document", "เอกสาร") if plan["source"] == "document" else t("Video", "วิดีโอ")
    jobs = [job for job in m["assignments"] if job["scenarios"]]
    counts = [Counter() for _ in plan["steps"]]
    counts[0]["eligible"] = len(jobs)
    trace = []
    labels = {
        "continue": t("Continue", "ต่อ"),
        "skip": t("Would skip", "อยากข้าม") if forced else t("Skip next", "ข้ามช่วงถัดไป"),
        "stop": t("Would stop", "อยากหยุด") if forced else t("Stop", "หยุด"),
        "complete": t("End", "จบ"),
        "neutral": t("Neutral", "เฉย ๆ"),
        "interested": t("Interested", "สนใจ"),
        "uninterested": t("Uninterested", "ไม่สนใจ"),
        "unknown": t("Unknown", "ไม่ทราบ"),
    }
    for job in jobs:
        for record in plan["records"].get(key(job), []):
            d = record["decision"]
            i = d["index"]
            c = counts[i - 1]
            c["decisions"] += 1
            c[d["action"]] += 1
            c["unknown"] += int(d["locator"] is None)
            c["interested"] += int(d["hook"] == "interested")
            if nxt := next_index(plan, d):
                counts[nxt - 1]["eligible"] += 1
            trace.append(
                [
                    job["persona_id"],
                    job["attempts"],
                    i,
                    d["locator"] or "—",
                    labels[d["action"]],
                    labels[d["hook"]],
                    d["understanding"] or labels["unknown"],
                    d["reason"],
                ]
            )
    rows = []
    for i, (step, c) in enumerate(zip(plan["steps"], counts, strict=True), 1):
        label = (
            step["locators"][0]
            if "sha256" in step
            else f"{step['start_ms']:,}–{step['end_ms']:,} ms"
        )
        rows.append(
            [
                i,
                label,
                c["eligible"],
                c["decisions"],
                c["eligible"] - c["decisions"],
                c["unknown"],
                c["interested"],
                c["skip"],
                c["stop"],
                c["complete"],
            ]
        )
    return [
        section(
            t("Progressive disclosure", "การเปิดหลักฐานทีละช่วง") + " · " + medium + " · " + mode,
            t(
                "Simulated decisions, not human retention. Latest attempt per assigned persona. First eligible count includes unstarted assignments. Later eligibility follows frozen decisions. Missing means no decision. Unknown means no accessible item.",
                "การตัดสินใจจำลอง ไม่ใช่อัตราการอ่านหรือรับชมของคนจริง นับครั้งล่าสุดต่อคน ช่วงแรกนับงานที่ยังไม่เริ่มด้วย ช่วงถัดไปนับตามคำตอบที่บันทึกแล้ว ขาดคือไม่มีคำตอบ ไม่ทราบคือเข้าถึงหลักฐานไม่ได้",
            ),
            [
                t("Step", "ช่วง"),
                t("Position", "ตำแหน่ง"),
                t("Eligible", "มีสิทธิ์"),
                t("Decisions", "ตอบแล้ว"),
                t("Missing", "ขาด"),
                labels["unknown"],
                labels["interested"],
                labels["skip"],
                labels["stop"],
                labels["complete"],
            ],
            rows,
            True,
        ),
        section(
            t("Frozen decisions", "คำตอบที่บันทึกก่อนเปิดช่วงถัดไป"),
            t(
                "Recorded before later evidence. An intention in forced mode does not change exposure.",
                "บันทึกก่อนเปิดหลักฐานช่วงต่อไป เมื่อกำหนดให้เปิดจนครบ ความตั้งใจจะไม่เปลี่ยนลำดับ",
            ),
            [
                t("Persona", "บุคลิก"),
                t("Attempt", "ครั้ง"),
                t("Step", "ช่วง"),
                t("Locator", "ตำแหน่ง"),
                t("Choice", "ทางเลือก"),
                t("Hook", "ความสนใจ"),
                t("Understanding", "ความเข้าใจ"),
                t("Reason", "เหตุผล"),
            ],
            trace,
        ),
    ]
