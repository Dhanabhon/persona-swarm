"""Plain-text audience tables for both Markdown and the offline dashboard."""

AXES = {
    "behavior": ("Behavior", "พฤติกรรม"),
    "purchasing_power": ("Purchasing power", "กำลังซื้อ"),
    "cultural_context": ("Cultural context", "บริบททางวัฒนธรรม"),
    "digital_literacy": ("Digital literacy", "ทักษะดิจิทัล"),
    "risk_tolerance": ("Risk tolerance", "การยอมรับความเสี่ยง"),
    "technology_adoption": ("Technology adoption", "การเปิดรับเทคโนโลยี"),
}
CHOICES = {
    "use": ("Use", "เลือกใช้"),
    "defer": ("Defer", "ชะลอ"),
    "reject": ("Reject", "ปฏิเสธ"),
    "unknown": ("Unknown", "ยังไม่ทราบ"),
}
FIELDS = {
    "decision": ("Decision", "การตัดสินใจ"),
    "condition": ("Condition", "เงื่อนไข"),
    "interpretation": ("Interpretation", "การตีความ"),
}


def profile_rows(person, t):
    for key, item in person.get("attributes", {}).items():
        source = item.get("source")
        origin = (
            t("Research source", "แหล่งงานวิจัย") + " · " + source
            if source
            else t("Simulated", "สมมติขึ้น")
        )
        yield (t(*AXES.get(key, (key, key))), item["value"], origin)


def number(value, share=False, change=False):
    if value is None:
        return "N/A"
    if share:
        return f"{value * 100:+.2f} pp" if change else f"{value:.2%}"
    return format(value, "+.2f" if change else ".2f")


def audience_view(e, t, dimensions):
    """Build report tables without mutating scores or excluding minority responses."""
    data = e.get("audience")
    if not data or not data["segments"]:
        return []
    sections = []

    def section(title, note, header, rows, expanded=False):
        sections.append(
            {"title": title, "note": note, "header": header, "rows": rows, "expanded": expanded}
        )

    weighted = any(s["weight"] is not None for s in data["segments"])
    segment = t("Segment", "กลุ่ม")
    metric = t("Measure", "ตัวชี้วัด")
    count = t("Contributors", "จำนวนผู้ให้ข้อมูล")
    scenario = t("Scenario", "โจทย์")
    persona = t("Persona", "ผู้ประเมิน")
    summary = []
    details = []
    for m in data["metrics"]:
        key = m["key"]
        share = key.startswith("choice.")
        label = t(*CHOICES[key[7:]]) if share else t(*dimensions.get(key, (key, key)))
        values = [label, m["count"], number(m["unweighted"], share)]
        if weighted:
            values.extend([number(m["weighted"], share), number(m["delta"], share, True)])
        summary.append(values)
        for s in m["segments"]:
            observed = s["count"] / m["count"] if m["count"] else None
            row = [label, s["id"], s["count"], number(observed, True), number(s["value"], share)]
            if weighted:
                row.append(number(s["contribution"], share, True))
            details.append(row)
    headline = t(
        "Customer simulations only. Scores use a 0–10 scale. Choice shares describe recorded decisions.",
        "เฉพาะลูกค้าจำลอง คะแนนเต็ม 10 สัดส่วนการเลือกคำนวณจากคำตอบที่บันทึกไว้",
    )
    if weighted:
        headline += " " + t(
            "The weighted estimate uses the target shares below and needs data from every segment. Changes in shares use percentage points (pp). The verdict stays unchanged.",
            "ค่าถ่วงน้ำหนักใช้สัดส่วนเป้าหมายด้านล่างและต้องมีข้อมูลครบทุกกลุ่ม ส่วนต่างของสัดส่วนใช้หน่วยจุดเปอร์เซ็นต์ (pp) ผลตัดสินเดิมยังคงเดิม",
        )
    else:
        headline += " " + t("No population weights were supplied.", "ไม่ได้กำหนดน้ำหนักประชากร")
    section(
        t("Audience comparison", "เปรียบเทียบกลุ่มผู้ใช้"),
        headline,
        [metric, count, t("Unweighted", "ไม่ถ่วงน้ำหนัก")]
        + ([t("Weighted", "ถ่วงน้ำหนัก"), t("Change", "ส่วนต่าง")] if weighted else []),
        summary,
        True,
    )
    section(
        t("Segment coverage", "ความครอบคลุมรายกลุ่ม"),
        t("Completed profiles / planned profiles", "โปรไฟล์ที่เสร็จแล้ว / โปรไฟล์ตามแผน"),
        [segment, t("Label", "ชื่อกลุ่ม"), t("Coverage", "ความครอบคลุม")]
        + (
            [t("Target share", "สัดส่วนเป้าหมาย"), t("Weight source", "ที่มาของน้ำหนัก")]
            if weighted
            else []
        ),
        [
            [s["id"], s["label"], f"{s['completed']}/{s['planned']}"]
            + ([number(s["weight"], True), s["source"]] if weighted else [])
            for s in data["segments"]
        ],
        True,
    )
    section(
        t("Segment results", "ผลรายกลุ่ม"),
        t(
            "Each contribution equals the change in segment share times the gap between its value and the unweighted result. Contributions sum to the change before rounding.",
            "ผลต่อส่วนต่างคำนวณจากสัดส่วนที่เปลี่ยนไปคูณผลต่างระหว่างค่าของกลุ่มกับค่าไม่ถ่วงน้ำหนัก ผลรวมก่อนปัดเศษเท่ากับส่วนต่างทั้งหมด",
        )
        if weighted
        else t("Shares use the contributors to each measure.", "สัดส่วนคิดจากผู้ให้ข้อมูลของแต่ละตัวชี้วัด"),
        [metric, segment, count, t("Observed share", "สัดส่วนที่พบ"), t("Value", "ค่า")]
        + ([t("Contribution", "ผลต่อส่วนต่าง")] if weighted else []),
        details,
    )
    minority = data["minority"]
    if minority:
        section(
            t("Minority choices", "การตัดสินใจของเสียงข้างน้อย") + f" · {len(minority)}",
            t("Less frequent choices within each scenario.", "ตัวเลือกที่พบน้อยกว่าในแต่ละโจทย์"),
            [
                scenario,
                persona,
                t("Choice", "ทางเลือก"),
                t("Decision", "การตัดสินใจ"),
                t("Condition", "เงื่อนไข"),
            ],
            [
                [
                    v["scenario_id"],
                    v["persona_id"],
                    t(*CHOICES[v["choice"]]),
                    v["decision"],
                    v["condition"],
                ]
                for v in minority
            ],
        )
    repeated = data["repeated"]
    section(
        t("Similar reasoning", "เหตุผลที่คล้ายกัน") + f" · {len(repeated)}",
        t(
            "Similar wording can reflect shared evidence. All responses remain included.",
            "ถ้อยคำที่คล้ายกันอาจเกิดจากหลักฐานชุดเดียวกัน ยังคงนับทุกคำตอบ",
        )
        + (
            " "
            + t(
                "First 20 matches shown. See REPORT.json for all matches.",
                "แสดง 20 รายการแรก ดูทั้งหมดได้ใน REPORT.json",
            )
            if len(repeated) > 20
            else ""
        ),
        [
            scenario,
            t("Field", "หัวข้อ"),
            t("First profile", "โปรไฟล์แรก"),
            t("Second profile", "โปรไฟล์ที่สอง"),
            t("Text similarity", "ความคล้ายของข้อความ"),
        ],
        [
            [
                v["scenario_id"],
                t(*FIELDS.get(v["field"], (v["field"], v["field"]))),
                v["left"],
                v["right"],
                number(v["similarity"], True),
            ]
            for v in repeated[:20]
        ],
    )
    return sections
