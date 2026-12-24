"""Plan blinded, crossed experiments and compare matched observations offline."""

import itertools
import json
import re
from collections import Counter
from math import prod

from business import AXES
from profiles import brief, config, role_data, scenario
from scenario_audit import inspect_brief
from scenario_report import METRICS, dashboard
from storage import atomic, clean, confined, digest, read, require, slug
from tokens import notice, risk


def fingerprint(obj):
    return digest(json.dumps(obj, sort_keys=True))


def valid(value):
    return isinstance(value, str) and bool(value.strip())


def expand(spec, lang):
    require(
        isinstance(spec, dict) and set(spec) == {"template", "factors", "success", "roles"},
        "Expected template, factors, success and roles",
    )
    template, factors, roles = spec["template"], spec["factors"], spec["roles"]
    require(valid(template) and valid(spec["success"]), "Supply template and success criterion")
    require(
        isinstance(roles, list)
        and 1 <= len(roles) <= 100
        and all(valid(r) and slug(r) != "brand" for r in roles),
        "Use 1–100 customer roles",
    )
    require(isinstance(factors, dict) and factors, "Supply factors")
    for name, values in factors.items():
        slug(name)
        require(
            isinstance(values, list)
            and len(values) >= 2
            and all(valid(v) and not re.search(r"[{}]", v) for v in values)
            and len({v.strip().casefold() for v in values}) == len(values),
            "Use distinct nonempty factor levels",
        )
    require(prod(map(len, factors.values())) <= 26, "At most 26 variants")
    keys = re.findall(r"{([a-z][a-z0-9-]*)}", template)
    require(
        set(keys) == set(factors)
        and not re.search(r"[{}]", re.sub(r"{[a-z][a-z0-9-]*}", "", template)),
        "Match every {factor} to a declared name",
    )
    variants = []
    for i, levels in enumerate(itertools.product(*factors.values())):
        cells = dict(zip(factors, levels, strict=True))
        task = re.sub(r"{([a-z][a-z0-9-]*)}", lambda m, cells=cells: cells[m[1]], template)
        audit = inspect_brief({"task": task, "success": spec["success"]}, lang)
        variants.append(
            {"label": chr(65 + i), "levels": cells, "task": task, "flags": audit["flags"]}
        )
    require(
        len({v["task"] for v in variants}) == len(variants), "Variants must produce distinct briefs"
    )
    return variants


def handle(p, command, **args):
    if command == "experiment-report":
        return report(p, slug(args["id"]))
    cfg = config(p, language=args["language"], scenarios=args.get("scenario_ids"))
    lang = cfg["evaluation"]["language"]
    if args["design"] is None:
        fields = {
            "product": brief(p, "product"),
            "task": cfg["product"]["task"],
            "success": cfg["product"]["success"],
        }
        for name in cfg["scenarios"]:
            sc = scenario(p, name)
            fields.update({name + "." + k: sc[k] for k in ("start", "task", "success")})
        return inspect_brief(fields, lang)
    require(not args.get("scenario_ids"), "Use either --design or --scenario")
    spec = clean(read(confined(p.root, args.pop("design"))))
    variants = expand(spec, lang)
    require(
        len(spec["roles"]) <= cfg["evaluation"]["max_agents"],
        "Reduce roles to the configured max_agents",
    )
    for role in set(spec["roles"]):
        role_data(p, role)
    plan = {
        "design": spec,
        "variants": variants,
        "language": lang,
        "assignments": len(spec["roles"]) * len(variants),
        "reviewers": 5 * len(variants) if args.get("bias") == "adversarial" else 0,
    }
    if command == "scenario-audit":
        return plan
    from runs import begin, reserve

    personas = [{"type": k, "count": v} for k, v in Counter(spec["roles"]).items()]
    preview = args.pop("preview", False)
    explicit = args.pop("token_budget", None)
    limit = explicit if explicit is not None else cfg["evaluation"].get("token_budget")

    def arm(v, **options):
        key = fingerprint([spec, v["label"]])
        return begin(
            p,
            "custom",
            agents=len(spec["roles"]),
            scenario_ids=["concept-validation"],
            variant={
                "task": v["task"],
                "success": spec["success"],
                "personas": personas,
                "key": key,
                "run_id": v.get("run_id"),
                "study_runs": [x["run_id"] for x in variants if "run_id" in x],
            },
            **args,
            **options,
        )

    for v in variants:
        v["preflight"] = arm(v, preview=True, token_budget=explicit)
    total = sum(v["preflight"]["maximum_tokens"] for v in variants)
    level = risk(total, cfg["evaluation"])
    approved = explicit is not None or args.get("approve_estimate", False)
    require(limit is None or limit > 0, "Supply a positive study budget")
    blocked = None
    if limit is not None and total > limit:
        blocked = "token_budget"
    elif level == "very_high" and not approved:
        blocked = "approval_required"
    plan.update(
        eligible=len(spec["roles"]),
        scenarios={"concept-validation": plan["assignments"]},
        maximum_tokens=total,
        reviewer_tokens=sum(v["preflight"]["reviewer_tokens"] for v in variants),
        message=notice(level, approved, blocked, lang),
        limitations=variants[0]["preflight"]["limitations"],
        alternatives=variants[0]["preflight"]["alternatives"],
        budget=limit,
        risk=level,
        blocked=blocked,
        percentage=round(100 * total / limit, 2) if limit else None,
    )
    if blocked or preview:
        return plan
    # Allocate the study cap once. No arm may spend another arm's unused share.
    for v in variants:
        v["run_id"] = reserve(p)
    for i, v in enumerate(variants):
        share = None
        if limit is not None:
            spare, extra = divmod(limit - total, len(variants))
            share = v["preflight"]["maximum_tokens"] + spare + int(i < extra)
        result = arm(v, token_budget=share)
        v.update(run_id=result["run_id"], preflight=result["preflight"])
    plan["id"] = "study-" + variants[0]["run_id"].replace("_", "-")
    atomic(p.path("experiments", plan["id"], "PLAN.json"), plan)
    return plan


def report(p, study):
    from integrity import load_run

    root = p.path("experiments", study)
    plan = read(p.path("experiments", study, "PLAN.json"))
    spec = plan["design"]
    variants = expand(spec, plan["language"])
    require(
        plan["id"] == study and len(variants) == len(plan["variants"]), "Changed experiment plan"
    )
    controls = None
    arms = []
    for expected, v in zip(variants, plan["variants"], strict=True):
        require(
            all(expected[k] == v.get(k) for k in ("label", "task", "levels")), "Changed variant"
        )
        rid = v["run_id"]
        e = load_run(p, rid)
        m = e["manifest"]
        ctx = read(p.run(rid, "context.json"))
        require(
            m.get("experiment_key") == fingerprint([spec, v["label"]])
            and ctx["product"] == m["config"]["product"]["task"] == v["task"],
            "Mismatched variant",
        )
        require(
            m["status"] == "complete" and m["config"]["evaluation"]["language"] == plan["language"],
            "Finish every arm with the same language",
        )
        settings = {k: v for k, v in m["config"]["evaluation"].items() if k != "token_budget"}
        fixed = {
            "business": m.get("business", False),
            "study_runs": m.get("study_runs"),
            "adaptive": m.get("adaptive", {}).get("locked"),
            "config": {
                **m["config"],
                "evaluation": settings,
                "product": {**m["config"]["product"], "task": None},
            },
            "kind": m["kind"],
            "bias": m["bias"],
            "version": m["version"],
            "inputs": m["inputs"],
            "profiles": e["personas"],
            "rubric": m["rubric_version"],
            "guides": ctx["guides"],
            "method": m["method"],
            "scenarios": e["scenarios"],
            "brand": ctx["brand"],
        }
        if "study_runs" in m:
            require(
                m["study_runs"] == [row["run_id"] for row in plan["variants"]],
                "Mismatched variant cohort",
            )
        if controls is None:
            controls = fixed
        require(fixed == controls, "Mismatched controls across variants")
        metrics_to_compare = (*METRICS, *AXES) if m.get("business") else METRICS
        answers = {}
        for a in e["agents"]:
            task = a["result"]["tasks"][0]
            answers[a["persona_id"]] = {
                **task["measures"],
                **{key: task["business"][key] for key in AXES if "business" in task},
                "decision": task["decision"],
                "outcome": task["outcome"],
            }
        require(len(answers) == len(spec["roles"]), "Incomplete matched cohort")
        arms.append(
            {
                **expected,
                "run_id": rid,
                "dashboard": p.run(rid, "DASHBOARD.html").is_file(),
                "answers": answers,
                "verdict": e["scorecard"]["verdict"],
                "totals": {
                    k: dict(Counter(r[k] for r in answers.values()))
                    for k in (*metrics_to_compare, "outcome")
                },
            }
        )
    pairs = []
    for a, b in itertools.combinations(arms, 2):
        changes = [k for k, val in a["levels"].items() if b["levels"][k] != val]
        if len(changes) != 1:
            continue
        metrics = {}
        for k in metrics_to_compare:
            x, y = a["answers"], b["answers"]
            matched = [i for i in x if "unknown" not in (x[i][k], y[i][k])]
            metrics[k] = {
                "matched": len(matched),
                "unknown": len(x) - len(matched),
                "shifts": [
                    {"persona": i, "before": x[i][k], "after": y[i][k]}
                    for i in matched
                    if x[i][k] != y[i][k]
                ],
            }
        pairs.append(
            {"left": a["label"], "right": b["label"], "factor": changes[0], "metrics": metrics}
        )
    result = {
        "id": study,
        "design": spec,
        "arms": arms,
        "pairs": pairs,
        "metrics": list(metrics_to_compare),
        "kind": controls["kind"],
        "bias": controls["bias"],
        "inputs": controls["inputs"],
        "controls_digest": fingerprint(controls),
        "language": plan["language"],
    }

    html = dashboard(result)
    atomic(p.path("experiments", study, "COMPARISON.json"), result)
    atomic(p.path("experiments", study, "DASHBOARD.html"), html)
    return {"path": str(root), "variants": len(arms), "contrasts": len(pairs)}
