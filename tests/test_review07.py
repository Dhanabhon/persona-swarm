"""Fictional Pocket Pages. These tests do not dispatch evaluators."""

import json
from copy import deepcopy

import pytest
import yaml
from business import analyze as business_report
from citations import inspect_links
from conftest import REVIEW, cli, response
from integrity import audit, check_worker, load_run
from runs import begin, finish, review_draft, running, transition
from signal_rules import Rules
from storage import atomic, validate
from test_business07 import decision, signal

ALIAS = {"locator": "Plans", "from_key": "charge-timing", "to_key": "plans-terms"}
PROPOSITION = {
    "topic": "pricing",
    "key": "fee",
    "subject": "Plus fits the monthly budget.",
    "variants": [
        {"key": "fee", "subject": "Plus exceeds the monthly budget.", "orientation": "opposite"},
        {"key": "cost", "subject": "Plus is within budget.", "orientation": "same"},
    ],
}


def configure(p, **options):
    f = p.path("config.yaml")
    cfg = yaml.safe_load(f.read_text())
    cfg["evaluation"].update(options)
    atomic(f, yaml.safe_dump(cfg))


def start(p, **opts):
    rid = begin(p, "custom", kind="fixture", agents=1, language="en", **opts)["run_id"]
    req = transition(p, rid, "start", "a-001")
    return rid, response(req)


def submit(p, rid, w):
    result = transition(p, rid, "submit", w["assignment_id"], body=json.dumps(w))
    assert "error" not in result, result


@pytest.mark.parametrize("frozen", [True, False])
def test_wave_recount_preserves_decision_and_raw_input(project, frozen):
    p = project
    configure(p, aliases=[ALIAS] if frozen else [], wave_size=1, quiet_waves=1)
    plan = begin(p, "custom", kind="fixture", agents=14, adaptive=True)
    rid = plan["run_id"]
    for i in range(1, 12 if frozen else 13):
        packet = transition(p, rid, "start", f"a-{i:03}")
        w = response(packet)
        if i == 11:
            t = w["tasks"][0]
            t["findings"][0]["key"] = t["checks"][0]["key"] = "charge-timing"
        submit(p, rid, w)
    summary = running(p, rid)["adaptive"]["summary"]
    assert summary["reason"] == "saturation"
    assert summary["waves"][1]["novel"] == (0 if frozen else 2)
    proposed = {**REVIEW, "aliases": [] if frozen else [ALIAS]}
    before = p.run(rid, "manifest.json").read_bytes()
    draft = review_draft(p, rid, json.dumps(proposed))
    assert p.run(rid, "manifest.json").read_bytes() == before
    assert draft["waves"][1] == {"wave": 2, "literal": 2, "live": 0 if frozen else 2, "reviewed": 0}
    finish(p, rid, proposed)
    data = load_run(p, rid)
    assert data["review_audit"]["waves"] == draft["waves"]
    assert data["manifest"]["adaptive"]["summary"] == summary
    assert len(data["findings"]) == 1
    assert data["agents"][10]["result"]["tasks"][0]["checks"][0]["key"] == "charge-timing"
    data["review_audit"]["waves"][0]["live"] += 1
    with pytest.raises(ValueError, match="Citation audit"):
        audit(data)


def test_rules_reject_loops_ambiguity_and_wrong_locations(project):
    with pytest.raises(ValueError, match="single-step"):
        Rules({"aliases": [ALIAS, dict(ALIAS, from_key="plans-terms", to_key="charge-timing")]})
    with pytest.raises(ValueError, match="Duplicate"):
        Rules({"business_claims": [PROPOSITION, PROPOSITION]})
    with pytest.raises(ValueError, match="canonical"):
        Rules(
            {
                "business_claims": [
                    PROPOSITION,
                    dict(PROPOSITION, subject="Something else", variants=[]),
                ]
            }
        )
    bad = deepcopy(PROPOSITION)
    bad["variants"][0]["orientation"] = "guess"
    with pytest.raises(ValueError, match="orientation"):
        validate("review", {**REVIEW, "business_claims": [bad]})
    rid, w = start(project)
    submit(project, rid, w)
    with pytest.raises(ValueError, match="exact locator"):
        finish(project, rid, {**REVIEW, "aliases": [dict(ALIAS, locator="Settings")]})
    with pytest.raises(ValueError, match="returned subject"):
        finish(project, rid, {**REVIEW, "business_claims": [PROPOSITION]})


def test_literal_split_explicit_direction_and_real_dissent(project):
    p = project
    rid = begin(p, "custom", kind="fixture", agents=6, adaptive=True, business=True, language="en")[
        "run_id"
    ]
    index = 0
    for i in range(1, 7):
        req = transition(p, rid, "start", f"a-{i:03}")
        w = response(req)
        if req["persona"]["type"] != "brand":
            x = [PROPOSITION, *PROPOSITION["variants"], PROPOSITION][index]
            item = dict(signal("pricing"), key=x["key"], subject=x["subject"])
            if index == 1 or index == 3:
                item["stance"] = "counter"
            w["tasks"][0]["business"] = decision([item])
            index += 1
        submit(p, rid, w)
    raw = cli(p, "review-draft", "--run", rid)
    assert len(raw["opportunities"]) == 3
    assert sum(x["alignment"] == "split" for x in raw["opportunities"]) == 2
    review = {**REVIEW, "business_claims": [PROPOSITION]}
    preview = cli(p, "review-draft", "--run", rid, "--preview-review", body=review)
    assert len(preview["opportunities"]) == 1
    finish(p, rid, review)
    data = load_run(p, rid)
    assert preview["opportunities"] == data["business"]["opportunities"]
    item = data["business"]["opportunities"][0]
    assert len(item["support"]) == 3 and len(item["counter"]) == 1
    assert item["uncertainty"] == "high"
    assert item["citations"][1]["stance"] == "counter"
    assert item["citations"][1]["normalized_stance"] == "support"
    assert preview["waves"][0]["live"] > preview["waves"][0]["reviewed"]
    assert "Position on proposition" in p.run(rid, "REPORT.md").read_text()
    assert "Reverse" in p.run(rid, "REPORT.md").read_text()
    assert "ตรวจการอ้างหลักฐาน" in p.run(rid, "DASHBOARD.html").read_text()
    data["business"]["opportunities"][0]["citations"][1]["normalized_stance"] = "counter"
    with pytest.raises(ValueError, match="Business report"):
        audit(data)


def test_opposite_positions_from_one_person_cannot_vote_twice(project):
    configure(project, business_claims=[PROPOSITION])
    rid, w = start(project, business=True)
    m = running(project, rid)
    items = [
        dict(signal("pricing"), key=i["key"], subject=i["subject"])
        for i in [PROPOSITION, PROPOSITION["variants"][1]]
    ]
    w["tasks"][0]["business"] = decision(items)
    items[1]["stance"] = "counter"
    with pytest.raises(ValueError, match="Opposite"):
        check_worker(m, m["assignments"][0], "customer", w)
    items[1]["stance"] = "support"
    submit(project, rid, w)
    finish(project, rid, REVIEW)
    e = load_run(project, rid)
    b = e["business"]["opportunities"][0]
    assert len(b["support"]) == 1 and len(b["citations"]) == 2
    assert (
        len(business_report({**m, "analysis_revision": None}, e["agents"], REVIEW)["opportunities"])
        == 2
    )


@pytest.mark.parametrize(
    "field,source,quote,match",
    [
        ("decision", "E2", "Other", "verbatim"),
        ("decision", "E1", "Other", "verbatim"),
        ("reasons.fake", "E1", "Trial", "field"),
        ("decision", "E2", "Backup", "inline"),
        ("findings.0", "E2", "Backup", "field evidence"),
    ],
)
def test_bad_citation_contract(project, field, source, quote, match):
    rid, w = start(project)
    t = w["tasks"][0]
    t["evidence"].append({"id": "E2", "locator": "Storage", "observation": "Backup is off."})
    t.update(
        decision="I see a trial [[E1]].",
        citations=[{"field": field, "evidence_id": source, "quote": quote}],
    )
    m = running(project, rid)
    with pytest.raises(ValueError, match=match):
        check_worker(m, m["assignments"][0], "buyer", w)


def test_explicit_id_boundaries_and_stale_decisions(project):
    rid, w = start(project)
    t = w["tasks"][0]
    t["decision"] = "Trial [[E10]]"
    m = running(project, rid)
    with pytest.raises(ValueError, match="Unknown explicit"):
        check_worker(m, m["assignments"][0], "buyer", w)
    t.update(
        decision="Trial [[E1]]",
        citations=[{"field": "decision", "evidence_id": "E1", "quote": "Trial for 7 days."}],
    )
    submit(project, rid, w)
    d = cli(project, "review-draft", "--run", rid)
    item = next(i for i in d["citations"] if i["field"] == "decision")
    assert item["status"] == "unreviewed" and item["excerpt"] == "Trial for 7 days."
    verdict = {"id": item["id"], "verdict": "supported", "note": "Matches the stated trial length."}
    for bad, match in [
        ([verdict], "verbatim"),
        ([dict(verdict, quote="wrong")], "differs"),
        ([dict(verdict, id="0" * 64)], "stale"),
        ([verdict, dict(verdict, note="again")], "Duplicate"),
    ]:
        with pytest.raises(ValueError, match=match):
            finish(project, rid, {**REVIEW, "citation_checks": bad})
    verdict["quote"] = "Trial for 7 days"
    finish(project, rid, {**REVIEW, "citation_checks": [verdict]})
    e = load_run(project, rid)
    e["agents"][0]["result"]["tasks"][0]["decision"] = "New statement [[E1]]"
    with pytest.raises(ValueError, match="stale"):
        audit(e)


def test_disputed_claims_are_not_promoted(project):
    rid, w = start(project, business=True)
    t = w["tasks"][0]
    t["business"] = decision([signal("pricing")])
    t["reasons"]["pricing"] = "E1 charges ฿250. It says “No refunds”."
    t["findings"][0]["severity"] = "P0"
    submit(project, rid, w)
    d = review_draft(project, rid)
    rows = {row["field"]: row for row in d["citations"]}
    assert set(rows["reasons.pricing"]["flags"]) == {"quotation", "amount"}
    checks = [
        {"id": rows[k]["id"], "verdict": "unsupported", "note": "The cited plan does not say that."}
        for k in ("signals.0", "findings.0", "checks.0")
    ]
    finish(project, rid, {**REVIEW, "citation_checks": checks})
    e = load_run(project, rid)
    assert e["agents"][0]["result"] == w
    assert e["review_audit"]["counts"] == {"flagged": 1, "unsupported": 3}
    assert not e["findings"] and not e["business"]["opportunities"]
    assert e["scorecard"]["verdict"] == "INCONCLUSIVE"
    assert e["scorecard"]["dimensions"]["pricing"]["count"] == 0
    assert next(x for x in e["audience"]["metrics"] if x["key"] == "pricing")["count"] == 0
    assert "No refunds" in project.run(rid, "REPORT.md").read_text()
    assert "Unsupported 3" in project.run(rid, "SUMMARY.md").read_text()
    assert cli(project, "review-draft", "--run", rid)["counts"] == e["review_audit"]["counts"]


def test_swapped_source_hint_respects_scope_and_grouped_links():
    def task(i, loc, obs):
        return {
            "assignment_id": f"a-{i:03}",
            "result": {
                "tasks": [
                    {
                        "scenario_id": "read",
                        "decision": "I read the renewal date is visible E1",
                        "findings": [],
                        "checks": [],
                        "evidence": [{"id": "E1", "locator": loc, "observation": obs}],
                    }
                ]
            },
        }

    a = task(1, "Welcome", "Start a journal.")
    b = task(2, "Plans", "The renewal date is visible before paying.")
    c = task(3, "Plans", "The renewal date is visible before paying.")

    def first(m, items):
        return next(iter(inspect_links({"run_id": "demo", **m}, items, {})))

    assert first({}, [a, b])["status"] == "unreviewed"
    row = first({}, [a, b, c])
    assert row["alternative_locator"] == "Plans" and row["status"] == "flagged"
    assert first({"direct_browser": True}, [a, b, c])["status"] == "unreviewed"
    changed = deepcopy(c)
    changed["result"]["tasks"][0]["scenario_id"] = "choose"
    assert first({}, [a, b, changed])["status"] == "unreviewed"
    t = a["result"]["tasks"][0]
    t["decision"] += " E2"
    t["evidence"].append(
        {
            "id": "E2",
            "locator": "Plans",
            "observation": "The renewal date is visible before paying.",
        }
    )
    assert first({}, [a, b, c])["status"] == "unreviewed"


def test_same_page_different_criteria_are_never_merged_implicitly(project):
    rid, w = start(project)
    task = w["tasks"][0]
    task["checks"].append(dict(task["checks"][0], key="charge-timing", passed=True))
    submit(project, rid, w)
    preview = review_draft(project, rid)
    assert preview["candidates"]["same_locator"] == [
        {"locator": "Plans", "keys": ["charge-timing", "plans-terms"]}
    ]
    review = {**REVIEW, "aliases": [ALIAS]}
    with pytest.raises(ValueError, match="after aliasing"):
        review_draft(project, rid, json.dumps(review))
    with pytest.raises(ValueError, match="after aliasing"):
        finish(project, rid, review)
    finish(project, rid, REVIEW)
    assert not load_run(project, rid)["findings"][0]["counterevidence"]


@pytest.mark.parametrize("direction,quiet", [("support", False), ("counter", True)])
def test_frozen_business_variants_in_live_waves(project, direction, quiet):
    p = project
    configure(p, business_claims=[PROPOSITION], wave_size=1, quiet_waves=1)
    rid = begin(p, "custom", agents=14, kind="fixture", adaptive=True, business=True)["run_id"]
    for i in range(1, 12):
        packet = transition(p, rid, "start", f"a-{i:03}")
        assert "business_claims" not in json.dumps(packet)
        w = response(packet)
        if packet["persona"]["type"] != "brand":
            label = PROPOSITION if i != 11 else PROPOSITION["variants"][0]
            item = dict(
                signal("pricing", "support" if i != 11 else direction),
                key=label["key"],
                subject=label["subject"],
            )
            w["tasks"][0]["business"] = decision([item])
        submit(p, rid, w)
    summary = running(p, rid)["adaptive"]["summary"]
    assert summary["waves"][1]["novel"] == int(not quiet)
    assert (summary["reason"] == "saturation") == quiet


def test_review_tables_are_private_safe_and_bilingual(project):
    from conftest import choose
    from playwright.sync_api import Error, sync_playwright
    from runs import export

    configure(project, business_claims=[PROPOSITION])
    rid, w = start(project, adaptive=True, business=True)
    t = w["tasks"][0]
    t["business"] = decision([{**signal("pricing"), **PROPOSITION["variants"][0]}])
    del t["business"]["signals"][0]["orientation"]
    t["decision"] = "I read a price of ฿75 [[E1]]."
    submit(project, rid, w)
    d = review_draft(project, rid)
    link = next(r for r in d["citations"] if r["field"] == "decision")
    note = "Confirm <em>terms</em> independently."
    review = {
        **REVIEW,
        "citation_checks": [{"id": link["id"], "note": note, "verdict": "uncertain"}],
    }
    finish(project, rid, review)
    e = load_run(project, rid)
    files = [
        project.run(rid, f)
        for f in [
            "evaluation.json",
            "REPORT.json",
            "REPORT.md",
            "SUMMARY.md",
            "BACKLOG.md",
            "DASHBOARD.html",
        ]
    ]
    before = [f.read_bytes() for f in files]
    export(project, e)
    assert before == [f.read_bytes() for f in files]
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 780})
        page.set_default_timeout(3500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(files[-1].as_uri())
        for lang, title, stance, expected in [
            ("en", "Citation review", "Business evidence", "counter"),
            ("th", "ตรวจการอ้างหลักฐาน", "หลักฐานด้านธุรกิจ", "คัดค้าน"),
        ]:
            if lang == "th":
                page.set_viewport_size({"width": 1280, "height": 900})
                choose(page, "#language", lang)
            for panel, heading, content in [
                ("planning", title, note),
                ("business", stance, expected),
            ]:
                box = page.locator(f"#{panel} details").filter(has_text=heading)
                box.locator("summary").press("Enter")
                box.locator("table").wait_for()
                assert content in box.inner_text()
                assert box.locator("em").count() == 0
                assert box.locator("table").count() == 1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors
        browser.close()
