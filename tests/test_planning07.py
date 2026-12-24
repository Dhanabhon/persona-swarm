"""Offline v0.7 admission, accounting and adaptive decision checks."""

import json
from copy import deepcopy

import pytest
import yaml
from analytics import compare
from conftest import REVIEW, cli, response
from handoff import dispatch
from integrity import audit, load_run
from profiles import DEFAULTS
from runs import begin, checkpoint, finish, queue, review_transition, running, transition
from storage import atomic, read
from test_bias_engine import CHALLENGE, PANEL
from tokens import risk


@pytest.mark.parametrize(
    ("amount", "level"),
    [
        (49999, "low"),
        (50000, "moderate"),
        (149999, "moderate"),
        (150000, "high"),
        (300000, "high"),
        (300001, "very_high"),
    ],
)
def test_thresholds(amount, level):
    assert risk(amount, DEFAULTS["evaluation"]) == level


def configure(p, **settings):
    cfg = yaml.safe_load(p.path("config.yaml").read_text())
    cfg["evaluation"].update(settings)
    cfg["personas"] = [{"type": "customer", "count": 1}]
    atomic(p.path("config.yaml"), yaml.safe_dump(cfg))


def test_no_dispatch_or_memory_mutation_in_preview(project):
    p = project
    configure(p, moderate_tokens=10, high_tokens=20, very_high_tokens=30)
    args = ["quick", "--kind", "fixture", "--evidence", "A.md"]
    plan = cli(p, *args, "--preview")
    assert plan["blocked"] == "approval_required"
    assert not list(p.path("runs").glob("*")) and not list(p.path("personas").glob("*.json"))
    q = cli(p, *args)
    rid = q["run_id"]
    assert q["preflight"] == plan and not dispatch(p, rid)["dispatch"]
    with pytest.raises(ValueError, match="queue"):
        transition(p, rid, "start", "a-001")
    assert not checkpoint(p, rid, "resume")["queue"]
    assert checkpoint(p, rid, "resume", approve_estimate=True)["queue"]
    checkpoint(p, rid, "pause", reason="Review")
    assert checkpoint(p, rid, "resume")["queue"]
    exact = plan["maximum_tokens"]
    assert cli(p, *args, "--token-budget", str(exact))["preflight"]["percentage"] == 100
    blocked = cli(p, *args, "--approve-estimate", "--token-budget", str(exact - 1))
    assert blocked["blocked"] == "token_budget" and not blocked["queue"]
    assert blocked["budget"]["limit"] == exact - 1
    configure(p, moderate_tokens=200000)
    with pytest.raises(ValueError, match="thresholds"):
        begin(p, "quick", kind="fixture")


def test_adversarial_ledger(project):
    p = project
    configure(p)
    args = {"agents": 1, "kind": "fixture", "bias": "adversarial"}
    plan = begin(p, "custom", preview=True, **args)
    assert plan["eligible"] == 1 and plan["reviewers"] == 5
    assert plan["maximum_tokens"] == plan["initial"]["tokens"] + plan["reviewer_tokens"]
    q = begin(p, "custom", token_budget=plan["initial"]["tokens"], **args)
    assert q["blocked"] == "token_budget"
    rid = q["run_id"]
    checkpoint(p, rid, "resume", token_budget=plan["maximum_tokens"])
    with pytest.raises(ValueError, match="Reviewer unavailable"):
        review_transition(p, rid, "review-start", "bias")
    req = transition(p, rid, "start", "a-001")
    worker = response(req)
    worker["tasks"][0]["bias"] = CHALLENGE
    transition(p, rid, "submit", "a-001", body=json.dumps(worker), tokens_used=731)
    for i, r in enumerate(PANEL):
        role = r["role"]
        args = (p, rid, "review-start", role)
        check = review_transition(*args)
        assert check["review_active"] == [role] and not check["review_queue"]
        if i == 0:
            assert check["budget"]["reserved"] * 5 == plan["reviewer_tokens"]
            checkpoint(p, rid, "pause", reason="Pause")
            for _ in range(2):
                assert checkpoint(p, rid, "resume")["budget"] == check["budget"]
            failed = review_transition(
                p, rid, "review-fail", role, error="No slot", not_started=True
            )
            assert failed["budget"]["used"] == 731
            review_transition(*args)
        if i == 1:
            with pytest.raises(ValueError, match="distinct"):
                review_transition(
                    p, rid, "review-submit", role, body=json.dumps({**r, "id": PANEL[0]["id"]})
                )
        review_transition(
            p, rid, "review-submit", role, body=json.dumps(r), tokens_used=None if not i else 100
        )
    finish(p, rid, REVIEW)
    data = load_run(p, rid)
    u = data["usage"]
    assert data["manifest"]["counts"]["completed"] == 1 and len(data["review"]["reviewers"]) == 5
    assert u["measured"] == 1131 and u["retries"] == u["unstarted"] == u["unknown_attempts"] == 1
    assert u["estimated"] == plan["reviewer_tokens"] // 5 and u["rows"][1]["measured"] is None
    assert data["manifest"]["budget"]["used"] == 1131 + u["estimated"]
    u["estimated"] = 0
    with pytest.raises(ValueError, match="usage"):
        audit(data)


def run_wave(p, rid, mode=None):
    q = queue(running(p, rid))
    count = 0
    while q["queue"]:
        aid = q["queue"][0]
        count += 1
        req = transition(p, rid, "start", aid)
        assert "adaptive" not in req and "review_jobs" not in req and "prior" not in req
        if mode == "failure" and count == 4:
            q = transition(p, rid, "fail", aid, error="Worker lost", final=True)
            continue
        worker = response(req, empty=mode == "unknown" and count == 2)
        t = worker["tasks"][0]
        if mode == "conflict" and count == 12:
            t["findings"] = []
            t["checks"][0]["passed"] = True
        if "Include business" in req["anti_bias"]:
            from test_business07 import decision, signal

            t["business"] = decision([signal("objection")] if count == 12 else [])
        q = transition(p, rid, "submit", aid, body=json.dumps(worker))
        assert "error" not in q
    assert not q["active"] and not q["blocked"]
    finish(p, rid, REVIEW)
    return load_run(p, rid)


@pytest.mark.parametrize(
    ("mode", "size", "reason"),
    [
        ("business", 16, "saturation"),
        ("conflict", 16, "saturation"),
        ("failure", 19, "failures"),
        ("unknown", 19, "failures"),
        ("quiet", 14, "saturation"),
    ],
)
def test_adaptive_stop_and_locked_retest(project, mode, size, reason):
    p = project
    configure(p, wave_size=2, quiet_waves=2)
    q = begin(
        p,
        "custom",
        agents=19,
        adaptive=True,
        kind="fixture",
        capacity=3,
        evidence=["A.md"],
        business=mode == "business",
    )
    assert (
        q["preflight"]["initial"]["personas"] == 10
        and q["preflight"]["next_increment"]["personas"] == 2
    )
    assert len(q["queue"]) == 3 and q["remaining"] == 10
    rid = q["run_id"]
    e = run_wave(p, rid, mode)
    m = e["manifest"]
    summary = m["adaptive"]["summary"]
    assert summary["released"] == size and summary["reason"] == m["admission"]["stop"] == reason
    assert m["counts"]["completed"] == size - int(mode == "failure")
    assert m["counts"]["skipped"] == 19 - size
    assert sum(w["estimated"] for w in summary["waves"]) == m["budget"]["used"]
    if reason == "saturation":
        assert m["status"] == "partial"
    if mode in ("business", "conflict"):
        assert summary["waves"][1]["novel"] == 1
    if mode == "business":
        assert len(e["business"]["opportunities"][0]["support"]) == 1
        newer = begin(p, "retest", baseline=rid, evidence=["B.md"], kind="fixture")
        assert newer["preflight"]["eligible"] == size
        other = run_wave(p, newer["run_id"])
        assert other["comparison"]["comparable"]
        assert other["manifest"]["counts"]["completed"] == size
        assert other["manifest"]["adaptive"]["locked"] == size
        changed = deepcopy(other)
        changed["manifest"]["adaptive"]["increment"] += 1
        assert all(v is None for v in compare(e, changed)["deltas"].values())
    summary["waves"][0]["novel"] += 1
    with pytest.raises(ValueError, match="Adaptive"):
        audit(e)


def test_uncovered_task_and_small_pool(project):
    p = project
    configure(p, wave_size=1, quiet_waves=1)
    q = begin(
        p,
        "custom",
        agents=13,
        scenario_ids=["concept-validation", "brand-consistency"],
        adaptive=True,
        kind="fixture",
    )
    e = run_wave(p, q["run_id"])
    assert e["manifest"]["admission"]["stop"] == "coverage_gap"
    assert e["manifest"]["adaptive"]["summary"]["waves"][-1]["missing_scenarios"] == [
        "brand-consistency"
    ]
    q = begin(p, "custom", agents=2, kind="fixture", adaptive=True)
    assert q["remaining"] == q["preflight"]["initial"]["personas"] == 2
    assert run_wave(p, q["run_id"])["manifest"]["admission"]["stop"] == "cohort_limit"


@pytest.mark.parametrize("manual", [True, False])
def test_adaptive_partial_stop(project, manual):
    p = project
    configure(p)
    q = begin(p, "custom", kind="fixture", adaptive=True, agents=12, token_budget=100000)
    rid = q["run_id"]
    req = transition(p, rid, "start", "a-001")
    transition(
        p,
        rid,
        "submit",
        "a-001",
        body=json.dumps(response(req)),
        tokens_used=50 if manual else 100001,
    )
    if manual:
        checkpoint(p, rid, "pause", reason="Review scope")
    finish(p, rid, REVIEW, "Operator closed the study")
    m = read(p.run(rid, "manifest.json"))
    assert m["status"] == "partial"
    assert m["admission"]["stop"] == ("manual_pause" if manual else "token_budget")


def test_study_overrun_protects_other_arm(project):
    from swarm import execute

    p = project
    spec = {
        "template": "Choose {option}.",
        "success": "Explain.",
        "roles": ["customer"],
        "factors": {"option": ["A", "B"]},
    }
    atomic(p.root / "choices.json", spec)
    opts = {"design": "choices.json", "language": "en", "kind": "fixture", "evidence": ["A.md"]}
    preview = execute("experiment", str(p.root), preview=True, **opts)
    plan = execute("experiment", str(p.root), token_budget=preview["maximum_tokens"], **opts)
    first, second = plan["variants"]
    rid = first["run_id"]
    req = transition(p, rid, "start", "a-001")
    worker = response(req)
    worker["tasks"][0]["measures"] = {
        "choice": "reject",
        "option": "visible",
        "offer": "Plus",
        "behavior": "unknown",
    }
    transition(
        p,
        rid,
        "submit",
        "a-001",
        body=json.dumps(worker),
        tokens_used=first["preflight"]["budget"] + 250,
    )
    finish(p, rid, REVIEW)
    q = checkpoint(p, second["run_id"])
    assert q["blocked"] == "token_budget" and q["preflight"]["other_arm_overrun"] == 250
    assert not dispatch(p, second["run_id"])["dispatch"]
    assert checkpoint(
        p, second["run_id"], "resume", token_budget=second["preflight"]["budget"] + 250
    )["queue"]


def test_adaptive_requires_segment_coverage(project):
    p = project
    configure(p, quiet_waves=1, wave_size=1)
    cfg = yaml.safe_load(p.path("config.yaml").read_text())
    cfg["personas"] = [{"type": "customer", "count": 15}]
    cfg["segments"] = [{"id": f"s-{i}", "label": f"Sample {i}"} for i in range(13)]
    atomic(p.path("config.yaml"), yaml.safe_dump(cfg))
    q = begin(p, "full", kind="fixture", adaptive=True)
    rid = q["run_id"]
    while q["queue"]:
        aid = q["queue"][0]
        req = transition(p, rid, "start", aid)
        w = response(req)
        w["tasks"][0]["choice"] = "defer"
        q = transition(p, rid, "submit", aid, body=json.dumps(w))
    waves = q["adaptive"]["summary"]["waves"]
    assert len(waves[0]["missing_segments"]) == 3
    assert waves[-1]["covered"] == waves[-1]["required"] == 13
    assert q["counts"]["completed"] == 13 and waves[-1]["reason"] == "saturation"


def test_cli_records_inbox_usage_and_independent_review(project):
    p = project
    configure(p)
    q = cli(p, "quick", "--kind", "fixture", "--bias", "adversarial")
    rid = q["run_id"]
    args = ["--run", rid]
    dispatch(p, rid)
    req = read(p.run(rid, "dispatch", "a-001-1.json"))["brief"]
    w = response(req)
    w["tasks"][0]["bias"] = CHALLENGE
    cli(p, "deliver", *args, "--assignment", "a-001", "--attempt", "1", body=w)
    assert "exactly one" in cli(p, "collect", *args, "--tokens-used", "20", ok=False)
    result = cli(p, "collect", *args, "--accept", "a-001", "--tokens-used", "20")
    assert result["budget"]["used"] == 20
    role = ["--role", "evidence"]
    cli(p, "review-start", *args, *role)
    cli(p, "review-fail", *args, *role, "--tokens-used", "30", "--error", "Attempt interrupted")
    cli(p, "review-start", *args, *role)
    q = cli(p, "review-submit", *args, *role, "--tokens-used", "40", body=PANEL[0])
    assert q["budget"]["used"] == 90 and q["budget"]["reported"] == 3
    assert checkpoint(p, rid)["usage"]["retries"] == 1


def test_tampering_with_cap_fails_closed(project):
    p = project
    q = begin(p, "quick", kind="fixture", token_budget=1)
    path = p.run(q["run_id"], "manifest.json")
    m = read(path)
    m["config"]["evaluation"]["token_budget"] = m["budget"]["remaining"] = m["budget"]["limit"] = (
        200000
    )
    atomic(path, m)
    with pytest.raises(ValueError, match="explicit resume"):
        dispatch(p, q["run_id"])


def test_documented_mode_estimates_recomputed(project):
    from conftest import REPO, run_fixture
    from swarm import parser

    p = project
    doc = (REPO / "README.md").read_text(encoding="utf8")
    commands = parser()._subparsers._group_actions[0].choices
    assert all(f"`{cmd}`" in doc for cmd in commands)
    opts = {"preview": True, "kind": "fixture", "language": "en", "evidence": ["A.md"]}
    for mode in [
        "quick",
        "standard",
        "full",
        "deep",
        "swarm",
        "custom",
        "pricing",
        "ux",
        "brand",
        "retest",
    ]:
        name = mode
        if mode == "retest":
            base = run_fixture(p, "quick", language="en")
            opts.update(baseline=base["manifest"]["run_id"], evidence=["B.md"], product_version="B")
        if mode == "custom":
            name = "custom --agents 24"
        estimate = begin(p, mode, agents=24 if mode == "custom" else None, **opts)
        assert (
            f"| {name} | {estimate['eligible']} | {len(estimate['scenarios'])} | {estimate['assignments']} | {estimate['maximum_tokens']:,} |"
            in doc
        )
    for bias in ("standard", "adversarial"):
        estimate = begin(
            p,
            "swarm",
            adaptive=True,
            bias=bias,
            preview=True,
            kind="fixture",
            language="en",
            evidence=["A.md"],
        )
        if bias == "standard":
            assert f"{estimate['initial']['tokens']:,}" in doc
            assert f"{estimate['next_increment']['tokens']:,}" in doc
        else:
            assert f"{estimate['reviewer_tokens']:,}" in doc
            assert f"{estimate['maximum_tokens'] - estimate['reviewer_tokens']:,}" in doc
