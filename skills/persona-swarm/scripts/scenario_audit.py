"""Local preflight. Rules propose changes without rewriting the brief."""

import re

from storage import clean

RULES = [
    (
        "leading",
        r"\b(?:obviously|surely|clearly superior|don't you agree|why (?:is|do you love)|how much do you love|best ever)\b|ดีที่สุด|เห็นด้วยใช่ไหม|ดีกว่าแน่นอน|ใช่หรือไม่ว่า",
        "Ask which option fits, if any, and why.",
        "ถามว่าทางเลือกใดเหมาะ เพราะอะไร และอนุญาตให้ไม่เลือก",
    ),
    (
        "forced",
        r"\b(?:must|only|have to) (?:choose|buy|subscribe|upgrade|recommend)|\bchoose between\b|ต้อง(?:เลือก|ซื้อ|สมัคร|อัปเกรด)|เลือกได้เฉพาะ",
        "Allow declining, waiting or keeping the current solution.",
        "เพิ่มทางเลือกปฏิเสธ รอ หรือใช้วิธีเดิม",
    ),
    (
        "assumption",
        r"\b(?:assum(?:e|ing)|everyone|all (?:users|customers)|always|never|already knows?|guaranteed)\b|สมมติ|ทุกคน|เสมอ|แน่นอน",
        "Identify the evidence for this premise and test a variant without it.",
        "ตรวจหลักฐานของสมมติฐานและลองตัดเงื่อนไขนี้ออก",
    ),
    (
        "constraint",
        r"\b(?:exact(?:ly)?|instantly|zero (?:delay|tolerance)|without (?:any )?(?:delay|error)|no (?:delay|tolerance)|100%)|ตรงเวลา|ห้าม(?:ช้า|เร็ว|คลาด|หมด)|พอดี|ทันที|เท่านั้น|ไม่(?:ยอมให้|ให้)?คลาด",
        "Check feasibility. Compare the hard limit with a stated tolerance while holding other inputs fixed.",
        "ตรวจว่าทำได้จริง แล้วเทียบข้อจำกัดตายตัวกับกรณียอมให้คลาดเคลื่อนโดยคงปัจจัยอื่น",
    ),
    (
        "threshold",
        r"\d+\s*(?:days?|hours?|minutes?|seconds?|วัน|ชั่วโมง|นาที|วินาที)|[$฿€]\s*\d+",
        "Check for a nearby plan or policy boundary. Vary only this threshold below, at and above it.",
        "ตรวจเพดานแผน แล้วเปรียบเทียบค่าต่ำกว่า เท่ากับ และสูงกว่าโดยคงปัจจัยอื่น",
    ),
]


def suggestion(code, lang):
    return next((th if lang == "th" else en for key, _, en, th in RULES if key == code), code)


def inspect_brief(fields, language):
    originals = clean(fields)
    flags = []
    for key, text in originals.items():
        for code, pattern, en, th in RULES:
            if match := re.search(pattern, text or "", re.IGNORECASE):
                flags.append(
                    {
                        "field": key,
                        "code": code,
                        "match": match.group(),
                        "suggestion": th if language == "th" else en,
                    }
                )
    return {"original": originals, "flags": flags, "language": language}
