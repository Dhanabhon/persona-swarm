"""Shared display data for the journey audit. No file or network reads."""

DEVICES = {
    "desktop": ("Desktop", "เดสก์ท็อป"),
    "mobile": ("Mobile", "มือถือ"),
    "unknown": ("Unknown device", "ไม่ทราบอุปกรณ์"),
}
SOURCES = {
    "direct": ("Direct interaction", "โต้ตอบเอง"),
    "shared": ("Shared observation", "หลักฐานที่ใช้ร่วมกัน"),
    "simulated": ("Simulated intention", "ความตั้งใจจำลอง"),
    "unknown": ("Unknown source", "ไม่ทราบแหล่งที่มา"),
}
OUTCOMES = {
    "completed": ("Completed", "ทำสำเร็จจริง"),
    "abandoned": ("Abandoned", "เลิกทำ"),
    "blocked": ("Blocked", "ติดขัด"),
    "safety-stop": ("Safety stop", "หยุดเพื่อความปลอดภัย"),
    "partial": ("Partial", "ทำบางส่วน"),
    "unknown": ("Untested or unknown", "ไม่ได้ทดสอบหรือไม่ทราบ"),
}
ACTIONS = {
    "open": ("Open", "เปิด"),
    "click": ("Click", "คลิก"),
    "type": ("Type", "กรอก"),
    "scroll": ("Scroll", "เลื่อนหน้า"),
    "key": ("Key", "กดแป้น"),
    "observe": ("Observe", "สังเกต"),
    "edit": ("Edit", "แก้ไข"),
    "stop": ("Stop", "หยุด"),
}
CONFIDENCE = {"high": ("High", "สูง"), "medium": ("Medium", "ปานกลาง"), "low": ("Low", "ต่ำ")}


def behavior_view(e, t, *, format_count=str):
    data = e.get("behavior")
    if not data:
        return []
    devices = data["devices"]
    title = t("Behavioral evaluation", "การประเมินพฤติกรรม")
    counts = (
        f"{format_count(data['reported'])}/{format_count(data['planned'])} "
        + t("journeys reported", "เส้นทางที่รายงาน")
        + " · "
        + t("Missing", "ขาดข้อมูล")
        + f" {format_count(data['missing'])}"
    )
    rows = []

    def row(label, key, denominator=None):
        def value(device):
            amount = device[key]
            if denominator:
                total = device[denominator]
                return f"{format_count(amount)}/{format_count(total)}" if total else "N/A"
            return amount if amount is not None else "N/A"

        rows.append([label, *map(value, devices)])

    row(t("Reported", "รายงานแล้ว"), "reported")
    for key, label in SOURCES.items():
        row(t(*label), key)
    for key, label in OUTCOMES.items():
        if key in ("completed", "abandoned"):
            row(t(*label) + t(" / direct", " / โต้ตอบเอง"), key, "direct")
        else:
            row(t(*label), {"safety-stop": "safety_stops", "unknown": "untested"}.get(key, key))
    header = [t("Measure", "ตัวชี้วัด"), *[t(*DEVICES[d["device"]]) for d in devices]]
    sections = [
        {
            "title": title,
            "note": counts
            + " · "
            + t(
                "Each report covers one assigned task. Only a direct interaction can count as a completed journey. A passed evaluation task can still end at a safety stop.",
                "แต่ละรายงานครอบคลุมหนึ่งภารกิจ การทำสำเร็จจริงนับเฉพาะการโต้ตอบเอง แม้ผ่านเกณฑ์การประเมินก็อาจหยุดเพื่อความปลอดภัย",
            ),
            "header": header,
            "rows": rows,
            "expanded": True,
        }
    ]
    rows = []
    row(t("Direct interactions", "โต้ตอบเอง"), "direct")
    row(t("Recorded clicks", "คลิกที่บันทึก"), "clicks")
    row(t("Timed / direct", "จับเวลา / โต้ตอบเอง"), "timed", "direct")
    row(t("Total measured time (ms)", "เวลาที่วัดได้รวม (มิลลิวินาที)"), "elapsed_ms")
    row(
        t("Timed completions / completed", "สำเร็จพร้อมจับเวลา / สำเร็จ"),
        "completed_timed",
        "completed",
    )
    row(t("Total completion time (ms)", "เวลารวมเฉพาะที่ทำสำเร็จ (มิลลิวินาที)"), "completed_elapsed_ms")
    row(t("Journeys with friction", "เส้นทางที่พบอุปสรรค"), "friction")
    row(t("Journeys with errors", "เส้นทางที่พบข้อผิดพลาด"), "errors")
    row(t("Journeys with recovery", "เส้นทางที่มีการแก้ไขข้อผิดพลาด"), "recoveries")
    sections.append(
        {
            "title": t("Timing, clicks and friction", "เวลา คลิก และอุปสรรค"),
            "note": t(
                "Clicks and measured time cover direct interactions only. N/A means no measurement. Friction, errors and recovery count reports from direct and shared observations. Multiple reports may cite the same event.",
                "คลิกและเวลาที่วัดได้มาจากการโต้ตอบเองเท่านั้น N/A หมายถึงไม่มีการวัด อุปสรรค ข้อผิดพลาด และการแก้ไขนับรายงานจากการโต้ตอบเองและหลักฐานร่วม หลายรายงานอาจอ้างเหตุการณ์เดียวกัน",
            ),
            "header": header,
            "rows": rows,
            "expanded": False,
        }
    )
    if data["contrasts"]:
        sections.append(
            {
                "title": t("Conflicting journey outcomes", "ผลการใช้งานที่ต่างกัน"),
                "note": t(
                    "Compare the same scenario, device and source. Inspect the steps for each persona before inferring a cause.",
                    "เทียบเฉพาะโจทย์ อุปกรณ์ และแหล่งข้อมูลประเภทเดียวกัน ตรวจขั้นตอนของแต่ละคนก่อนสรุปสาเหตุ",
                ),
                "header": [
                    t("Scenario", "โจทย์"),
                    t("Device", "อุปกรณ์"),
                    t("Source", "แหล่งที่มา"),
                    t("Outcome", "ผล"),
                    t("Count", "จำนวน"),
                    t("Personas", "ผู้ประเมิน"),
                ],
                "rows": [
                    [
                        c["scenario_id"],
                        t(*DEVICES[c["device"]]),
                        t(*SOURCES[c["source"]]),
                        t(*OUTCOMES[c["outcome"]])
                        + (t(" · Minority", " · เสียงข้างน้อย") if c["minority"] else ""),
                        len(c["persona_ids"]),
                        ", ".join(c["persona_ids"]),
                    ]
                    for c in data["contrasts"]
                ],
                "expanded": False,
            }
        )
    if "execution" in data:
        from collections import Counter

        policy = e["manifest"]["execution"]
        results = data["execution"]
        totals = Counter(r["execution"] for r in results)
        probes = {
            "not-run": t("Not tested", "ไม่ได้ตรวจ"),
            "available": t("Available", "ใช้ได้"),
            "unavailable": t("Unavailable", "ใช้ไม่ได้"),
            "unsafe": t("Unsafe", "ไม่ปลอดภัย"),
            "unknown": t("Unknown", "ไม่ทราบ"),
            "failed": t("Failed", "ตรวจไม่ผ่าน"),
        }
        modes = {
            "computer-use": "Computer Use",
            "browser": t("Browser automation", "เบราว์เซอร์อัตโนมัติ"),
            "evidence": t("Evidence only", "หลักฐานเท่านั้น"),
            "simulation": t("Simulation only", "จำลองเท่านั้น"),
            "skipped": t("Skipped", "ข้าม"),
            "failed": t("Failed", "ล้มเหลว"),
        }
        sections.append(
            {
                "title": t("Execution coverage", "วิธีที่ใช้จริง"),
                "note": t("Requested", "วิธีที่ขอ")
                + " · "
                + (t("Automatic", "อัตโนมัติ") if policy["mode"] == "auto" else modes[policy["mode"]])
                + " · "
                + t(
                    "Assignments by actual method, including missing results. A probe alone earns no interaction credit.",
                    "นับงานตามวิธีที่ใช้จริงรวมงานที่ขาดผล การผ่านด่านตรวจอย่างเดียวไม่นับเป็นการโต้ตอบ",
                ),
                "header": [t("Method", "วิธี"), t("Assignments", "จำนวนงาน")],
                "rows": [[name, f"{totals[mode]}/{len(results)}"] for mode, name in modes.items()],
                "expanded": True,
            }
        )
        sections.append(
            {
                "title": t("Worker capability checks", "การตรวจเครื่องมือรายผู้ประเมิน"),
                "note": t(
                    "Tool labels are operator-reviewed. No model identity is inferred.",
                    "ผู้ควบคุมตรวจชื่อเครื่องมือ ไม่มีการเดารุ่นโมเดล",
                ),
                "header": [
                    t("Assignment", "งาน"),
                    t("Device", "อุปกรณ์"),
                    t("Probe", "ผลตรวจ"),
                    t("Tool", "เครื่องมือ"),
                    t("Method", "วิธี"),
                ],
                "rows": [
                    [
                        r["assignment"],
                        t(*DEVICES[r["device"]]),
                        probes[r["probe"]],
                        r["tool"] or "—",
                        modes[r["execution"]],
                    ]
                    for r in results
                ],
                "expanded": False,
            }
        )
    if "autonomous" in data:
        a = data["autonomous"]
        endings = {
            "voluntary": t("Voluntary exit", "เลิกเอง"),
            "verified": t("Verified completion", "ทำสำเร็จและตรวจแล้ว"),
            "boundary": t("Required stop", "หยุดตามข้อกำหนด"),
            "blocked": t("Blocked", "ติดขัด"),
            "timeout": t("Time limit", "หมดเวลา"),
            "limit": t("Action limit", "ครบจำนวนการกระทำ"),
        }
        sections.append(
            {
                "title": t("Autonomous journeys", "เส้นทางที่เลือกเอง"),
                "note": e["manifest"]["config"]["product"]["task"]
                + " · "
                + t("Sessions closed / opened", "ปิดเซสชันแล้ว / เปิดทั้งหมด")
                + f" {a['cleaned']}/{a['opened']} · "
                + t("Attempts", "ครั้งที่ลอง")
                + f" {a['attempts']} · "
                + t("Retries", "ลองใหม่")
                + f" {a['retries']}",
                "header": [
                    t("Device", "อุปกรณ์"),
                    t("Actions in order", "ลำดับการกระทำ"),
                    t("End", "เหตุผลที่จบ"),
                    t("Reported", "รายงานแล้ว"),
                    t("Personas", "ผู้ประเมิน"),
                ],
                "rows": [
                    [
                        t(*DEVICES[g["device"]]),
                        " → ".join(t(*ACTIONS[x]) + " " + y for x, y in g["actions"])
                        or t("Open only", "เปิดเท่านั้น"),
                        endings[g["reason"]],
                        f"{len(g['personas'])}/{data['reported']}",
                        ", ".join(g["personas"]),
                    ]
                    for g in a["paths"]
                ],
                "expanded": True,
            }
        )
    return sections


def trace_view(j, t, *, format_count=str):
    """Use evidence references, never active links or local file URLs."""
    direct = j["source"] == "direct"
    clicks = [s["target"] for s in j["steps"] if s["action"] == "click"]
    elapsed = j["elapsed_ms"]
    duration = (
        "N/A" if elapsed is None else f"{format_count(elapsed)} ms · {j['timing_evidence_id']}"
    )
    facts = [
        [t("Journey outcome", "ผลการใช้งาน"), t(*OUTCOMES[j["outcome"]])],
        [t("Stop point", "จุดหยุด"), j["stop"]],
        [t("Measured time", "เวลาที่วัดได้"), duration],
        [
            t("Click path", "ลำดับการคลิก"),
            (" → ".join(clicks) or t("No recorded clicks", "ไม่ได้บันทึกการคลิก")) if direct else "N/A",
        ],
        [t("Simulated prediction", "การคาดการณ์จำลอง"), j["prediction"]],
    ]
    rows = []
    for i, s in enumerate(j["steps"], 1):
        details = []
        for key, label in [
            ("friction", t("Observed friction", "อุปสรรคที่พบ")),
            ("error", t("Error", "ข้อผิดพลาด")),
            ("recovery", t("Recovery", "การแก้ไขข้อผิดพลาด")),
            ("confidence", t("Confidence", "ความมั่นใจ")),
            ("screenshot", t("Redacted screenshot", "ภาพที่ปกปิดข้อมูลแล้ว")),
        ]:
            if s.get(key):
                value = t(*CONFIDENCE[s[key]]) if key == "confidence" else s[key]
                details.append(f"{label} · {value}")
        rows.append(
            [
                str(i),
                t(*ACTIONS[s["action"]]),
                s["target"],
                s["evidence_id"],
                " · ".join(details) or "—",
            ]
        )
    return {
        "title": t(*DEVICES[j["device"]]) + " · " + t(*SOURCES[j["source"]]),
        "facts": facts,
        "header": [
            "#",
            t("Action", "การกระทำ"),
            t("Target", "เป้าหมาย"),
            t("Evidence ID", "รหัสหลักฐาน"),
            t("Details", "รายละเอียด"),
        ],
        "rows": rows,
    }
