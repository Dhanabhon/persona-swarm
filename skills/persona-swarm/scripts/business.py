"""Evidence-linked business hypotheses. No simulated measure represents a purchase."""

from collections import Counter, defaultdict

from signal_rules import Rules
from storage import require

AXES = {
    "comprehension": ("understood", "misunderstood"),
    "usability": ("easy", "difficult", "mixed"),
    "value": ("worthwhile", "insufficient", "mixed"),
    "intent": ("buy", "defer", "decline"),
    "willingness": ("willing", "unwilling", "conditional"),
    "stage": ("offer", "compare", "select", "checkout"),
}
TOPICS = ("competitor", "pricing", "funnel", "feature", "objection", "churn")
PROMPT = (
    " Include business in each customer task. Use independent simulated judgments, never transactions. "
    + " ".join(f"{k}: {'/'.join(v)}/unknown." for k, v in AXES.items())
    + " Stage is the furthest sequential step supported by evidence before submission. "
    "Keep task outcome separate. Cite one task evidence_id for the assessment (null if all unknown). "
    "Include signals, an array (possibly empty) of {topic, key, subject, stance, confidence, "
    "evidence_id, reason}. Topic is competitor/pricing/funnel/feature/objection/churn. "
    "Use a stable lowercase hyphenated key per claim, subject names the alternative, price condition, "
    "stage, feature, objection or risk. Stance is support/counter for that hypothesis. "
    "Confidence high/medium/low applies to the evidence, never to demand. Compare only supplied facts. "
    "Do not infer intent from comprehension, willingness from intent, or a purchase from any answer."
)


TESTS = {
    "competitor": (
        "Compare both options in random order. Count unaided choices and reasons per participant.",
        "สุ่มลำดับตัวเลือกทั้งสอง นับการเลือกโดยไม่ชี้นำและเหตุผลต่อคน",
    ),
    "pricing": (
        "Randomize two price cards. Count correct first-bill explanations and refusals per arm.",
        "สุ่มแสดงราคาสองแบบ นับผู้ที่อธิบายยอดแรกได้ถูกต้องและผู้ปฏิเสธในแต่ละกลุ่ม",
    ),
    "funnel": (
        "Observe a consented walkthrough. Count exits at this step per participant reaching it.",
        "ขอความยินยอมแล้วสังเกตการใช้งาน นับผู้หยุดเทียบกับผู้ที่มาถึงขั้นนี้",
    ),
    "feature": (
        "Offer a prototype and current workflow. Count voluntary feature uses and successful tasks per participant.",
        "ให้ลองต้นแบบและวิธีเดิม นับการเลือกใช้ฟีเจอร์เองและงานสำเร็จต่อคน",
    ),
    "objection": (
        "Test a targeted explanation against the original. Count unprompted objections per group.",
        "เทียบคำอธิบายใหม่กับของเดิม นับข้อคัดค้านที่เกิดเองในแต่ละกลุ่ม",
    ),
    "churn": (
        "Follow consenting users for 30 days. Count cancellations and cited reasons among those enrolled.",
        "ติดตามผู้ยินยอม 30 วัน นับผู้ยกเลิกและเหตุผลเทียบกับผู้เข้าร่วม",
    ),
}


def check(task, enabled):
    require(("business" in task) == enabled, "Supply business only for opted-in customer tasks")
    if not enabled:
        return
    b = task["business"]
    ids = {x["id"] for x in task["evidence"]}
    require(
        b["evidence_id"] in ids
        or (b["evidence_id"] is None and all(b[k] == "unknown" for k in AXES)),
        "Business observations need cited evidence or unknown values",
    )
    seen = set()
    for item in b["signals"]:
        identity = item["topic"], item["key"]
        require(item["evidence_id"] in ids, "Unknown business signal evidence")
        require(identity not in seen, "Duplicate business signal")
        seen.add(identity)


def positions(task, rules):
    seen = {}
    for i, item in enumerate(task.get("business", {}).get("signals", [])):
        if rules is None:
            yield i, (item["topic"], item["key"], None), item
            continue
        topic, key, proposition, direction = rules.position(item)
        identity = (topic, key, proposition)
        require(
            seen.setdefault(identity, direction) == direction,
            "Opposite positions for the same proposition in one task",
        )
        yield i, identity, {**item, "normalized_stance": direction}


def analyze(m, agents, review):
    rules = Rules(m["config"]["evaluation"], review) if m.get("analysis_revision") else None
    subjects = defaultdict(set)
    records, groups = [], defaultdict(list)
    customers = {a["persona_id"] for a in agents if a["type"] != "brand"}
    eligible = sum(
        len(job["scenarios"]) for job in m["assignments"] if job["persona_id"] in customers
    )
    respondents = set()
    for agent in agents:
        for task in (agent["result"] or {}).get("tasks", []):
            if "business" not in task:
                continue
            business = task["business"]
            identity = {"persona": agent["persona_id"], "scenario": task["scenario_id"]}
            if business["evidence_id"] or business["signals"]:
                respondents.add(agent["persona_id"])
            records.append(
                {
                    **identity,
                    **{k: business[k] for k in AXES},
                    "evidence_id": business["evidence_id"],
                    "task": task["outcome"],
                    "journey": task.get("journey", {}).get("outcome", "unknown"),
                }
            )
            for _, group, signal in positions(task, rules):
                groups[group].append({**identity, **signal})
                subjects[group[:2]].add(group[2])
    opportunities = []
    for (topic, key, proposition), citations in groups.items():

        def position(c):
            return c.get("normalized_stance", c["stance"])

        support = {s["persona"] for s in citations if position(s) == "support"}
        counter = {s["persona"] for s in citations if position(s) == "counter"}
        strong = {
            s["persona"] for s in citations if position(s) == "support" and s["confidence"] != "low"
        }
        extra = {}
        if rules:
            target = rules.targets.get((topic, key))
            split = len(subjects[topic, key]) > 1 or target is not None and target != proposition
            alignment = "split" if split else "mapped" if target == proposition else "literal"
            extra = {"proposition": proposition, "alignment": alignment}
        # Rank validation work only. Never promote repeated tasks into extra votes.
        uncertainty = (
            "high" if counter or extra.get("alignment") == "split" or len(strong) < 2 else "medium"
        )
        opportunities.append(
            {
                **extra,
                "topic": topic,
                "test": {"en": TESTS[topic][0], "th": TESTS[topic][1]},
                "respondents": len(respondents),
                "key": key,
                "support": sorted(support),
                "counter": sorted(counter),
                "uncertainty": uncertainty,
                "citations": citations,
            }
        )
    opportunities.sort(
        key=lambda x: (
            not x["support"],
            x["uncertainty"] == "high",
            -len(x["support"]),
            x["topic"],
            x["key"],
            x.get("proposition", ""),
        )
    )
    totals = {k: dict(Counter(x[k] for x in records)) for k in (*AXES, "task", "journey")}
    funnel = {
        stage: sum(totals["stage"].get(s, 0) for s in AXES["stage"][i:])
        for i, stage in enumerate(AXES["stage"])
    }
    return {
        "eligible": eligible,
        "missing": eligible - len(records),
        "records": records,
        "totals": totals,
        "funnel": funnel,
        "opportunities": opportunities,
        "transactions": review.get("transactions"),
    }
