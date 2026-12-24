"""Offline factorial comparison. Keep worker text inert."""

from html import escape

from render import font_styles
from scenario_audit import suggestion

METRICS = ("offer", "option", "behavior", "choice")

STYLE = """
*{box-sizing:border-box}body{background:#f4f7f4;color:#15392f;margin:auto;padding:clamp(16px,4vw,52px);max-width:1320px;font:16px/1.55 "Google Sans",sans-serif;overflow-wrap:anywhere}
nav,header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
nav{font-weight:700;letter-spacing:.07em;font-size:.86rem}h1{line-height:1.15;font-size:clamp(2rem,4.5vw,3.5rem);margin:24px 0 16px}h2{margin:32px 0 12px}
button,a{color:#006049;font:inherit;font-weight:650}button{appearance:none;cursor:pointer;background:#fff;border:1px solid #aac9bd;border-radius:24px;padding:8px 16px}button[aria-pressed=true]{background:#075948;color:white}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:14px}
article,.table{background:white;border:1px solid #d6e2db;border-radius:16px;padding:20px}article b{font-size:1.25rem}article p{margin:8px 0 16px}dl{margin:0}dt{color:#50655d}dd{margin:0 0 8px;font-weight:600}
.table{overflow-x:auto;padding:0}table{border-collapse:collapse;text-align:left;width:100%;min-width:730px}th,td{padding:13px;border-bottom:1px solid #dce6df;vertical-align:top}th{background:#e4eee8}td strong{display:block}td.shift{background:#dcf6e9}small{display:block;font-size:.86rem;color:#3b5e55}footer{margin-top:28px}a:focus-visible,button:focus-visible{outline:3px solid #b26916}
"""


def page(data, lang):
    def t(en, th):
        return th if lang == "th" else en

    from planning_render import LABELS, TH

    labels = {
        **{k: t(*v) for k, v in LABELS.items()},
        "offer": t("Advertised offer", "แผนตามเงื่อนไขที่ประกาศ"),
        "option": t("Visible option", "ตัวเลือกที่เห็น"),
        "behavior": t("Observed behavior", "การทำงานที่ตรวจได้"),
        "choice": t("Simulated choice", "การตัดสินใจจำลอง"),
        "outcome": t("Task outcome", "ผลภารกิจ"),
    }
    th_labels = {
        **TH,
        "unknown": "ไม่ทราบ",
        "visible": "เห็น",
        "absent": "ไม่พบ",
        "use": "ใช้",
        "defer": "รอ",
        "reject": "ไม่ใช้",
        "verified": "ยืนยัน",
        "contradicted": "ขัดแย้ง",
        "fail": "ไม่ผ่าน",
    }
    th_labels["pass"] = "ผ่าน"

    def value(x):
        return escape(th_labels.get(x, x) if lang == "th" else x)

    spec = data["design"]
    out = [
        f"<h1>{t('Scenario sensitivity', 'ผลของการเปลี่ยนโจทย์')}</h1>",
        escape(" · ".join([data["id"], data["kind"], data["bias"]])),
        "<p>"
        + t(
            "Fixed across variants: evidence, profiles, product version, rubric and review level. Only the stated factors vary. Simulations cannot establish real demand.",
            "ทุกชุดใช้หลักฐาน โปรไฟล์ รุ่นผลิตภัณฑ์ เกณฑ์คะแนน และระดับตรวจอคติเดียวกัน เปลี่ยนเฉพาะปัจจัยที่กำหนด ผลจำลองใช้ยืนยันความต้องการจริงไม่ได้",
        )
        + "</p>",
        "<article><b>"
        + t("Original template", "ต้นฉบับโจทย์")
        + "</b><p>"
        + escape(spec["template"])
        + "</p>"
        + escape(spec["success"])
        + "</article>",
        "<h2>" + t("Variants", "ชุดทดลอง") + '</h2><div class="grid">',
    ]
    for arm in data["arms"]:
        link = (
            f'<a href="../../runs/{arm["run_id"]}/DASHBOARD.html">{t("Run", "รายงาน")} ↗</a>'
            if arm["dashboard"]
            else escape(arm["run_id"])
        )
        out.append(f"<article><header><b>{escape(arm['label'])}</b>{link}</header>")
        out.append(
            "<p>" + " · ".join(escape(k + " = " + v) for k, v in arm["levels"].items()) + "</p><dl>"
        )
        for key, counts in arm["totals"].items():
            out.append(
                f"<dt>{labels[key]}</dt><dd>"
                + " · ".join(f"{value(k)} {v}" for k, v in counts.items())
                + "</dd>"
            )
        out.append("</dl><small>" + escape(arm["verdict"]) + "</small></article>")
    out.append("</div>")
    flags = {}
    for arm in data["arms"]:
        for f in arm["flags"]:
            flags.setdefault((f["code"], f["match"]), set()).add(arm["label"])
    if flags:
        out.append("<h2>" + t("Review before interpreting", "ตรวจโจทย์ก่อนตีความ") + "</h2><article>")
        for (code, match), labels_seen in flags.items():
            out.append(
                "<p><b>"
                + escape(", ".join(sorted(labels_seen)))
                + "</b> · "
                + escape(match)
                + " — "
                + escape(suggestion(code, lang))
                + "</p>"
            )
        out.append("</article>")
    out.append("<h2>" + t("One factor at a time", "เปรียบเทียบทีละปัจจัย") + "</h2>")
    out.append(
        "<p>"
        + t(
            "Changed answers / matched profiles with known values. A dash means no matched evidence. Green marks a change in either direction.",
            "จำนวนคำตอบที่เปลี่ยน / โปรไฟล์ที่มีข้อมูลทั้งคู่ ขีดแสดงว่าไม่มีข้อมูลจับคู่ สีเขียวแสดงการเปลี่ยนทั้งสองทิศทาง",
        )
        + "</p>"
    )
    out.append(
        '<div class="table" tabindex="0"><table><thead><tr><th>'
        + t("Factor", "ปัจจัย")
        + "</th>"
        + "".join("<th>" + labels[k] + "</th>" for k in data.get("metrics", METRICS))
        + "</tr></thead><tbody>"
    )
    for pair in data["pairs"]:
        out.append(
            f"<tr><td><strong>{pair['left']} → {pair['right']}</strong>{escape(pair['factor'])}</td>"
        )
        for metric in pair["metrics"].values():
            n = metric["matched"]
            shifts = metric["shifts"]
            css = "shift" if shifts else ""
            out.append(
                f'<td class="{css}"><strong>' + (f"{len(shifts)} / {n}" if n else "—") + "</strong>"
            )
            for s in shifts:
                out.append(
                    "<small>"
                    + escape(s["persona"])
                    + " · "
                    + value(s["before"])
                    + " → "
                    + value(s["after"])
                    + "</small>"
                )
            out.append("</td>")
        out.append("</tr>")
    out.append(
        "</tbody></table></div><footer>"
        + t(
            "See the individual reports for evidence and limitations.",
            "ดูหลักฐานและข้อจำกัดในรายงานแต่ละชุด",
        )
        + "</footer>"
    )
    return "".join(out)


def dashboard(data):
    lang = data["language"]
    return (
        f"""<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Persona Swarm · {data["id"]}</title><style>{font_styles()}{STYLE}</style>
 <nav>PERSONA SWARM / 04 <div><button lang="en">English</button> <button lang="th">ไทย</button></div></nav>"""
        + "".join(
            f'<main lang="{l}" {"hidden" if l != lang else ""}>{page(data, l)}</main>'
            for l in ("th", "en")
        )
        + """
 <script>
 function show(lang){
 document.documentElement.lang=lang;
 for(const m of document.querySelectorAll("main")) m.hidden=m.lang!==lang;
 for(const b of document.querySelectorAll("button")) b.setAttribute("aria-pressed",String(b.lang===lang));
 }
 for(const b of document.querySelectorAll("button")) b.onclick=()=>show(b.lang);
 show(document.documentElement.lang);
 </script></html>"""
    )
