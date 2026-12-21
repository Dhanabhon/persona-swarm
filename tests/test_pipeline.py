import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml
from conftest import REVIEW, TEN, cli, response, run_fixture
from integrity import load_run
from profiles import config, generate
from runs import begin, compare_runs, export, finish, select, transition
from storage import Project, atomic, digest, read


def raw_hash(p, rid):
    return {
        x: digest(x.read_bytes()) for x in p.run(rid).rglob("*.json") if x.name != "REPORT.json"
    }


def test_cli_pipeline(project):
    p = project
    assert not cli(p, "init")["missing"]
    cohort = cli(p, "generate")
    assert not p.path("runs").exists()
    assert "invalid choice" in cli(p, "nonsense", ok=False)

    def evaluate(command, *args, version):
        data = cli(
            p, command, "--capacity", "3", "--kind", "fixture", "--evidence", version + ".md", *args
        )
        rid = data["run_id"]
        assert data["counts"]["workers"] == 0
        for aid in data["queue"]:
            flags = ["--run", rid, "--assignment", aid]
            request = cli(p, "start", *flags)
            assert ("brand" in request) == (request["persona"]["type"] == "brand")
            assert "PS-001" not in str(request)
            cli(p, "submit", *flags, body=response(request, version))
        assert not cli(p, "queue", "--run", rid)["remaining"]
        output = cli(p, "finish", "--run", rid, body=REVIEW)
        assert output["status"] == "complete" and output["counts"]["completed"] == 3
        return rid

    a = evaluate("full", "--preset", "mobile-app", "--language", "th", version="A")
    saved = raw_hash(p, a)
    assert cli(p, "report")["verdict"] == "CONDITIONAL GO"
    assert cli(p, script="validate_results")["valid"]
    assert cli(p, script="calculate_scores")["overall"] == 5
    assert Path(cli(p, script="generate_dashboard")["path"]).is_file()
    assert "REPORT.md" in cli(p, script="generate_report")["exports"]
    atomic(p.path("config.yaml"), "scenarios: [usability]\nevaluation: {language: en}")
    b = evaluate("retest", "--baseline", a, "--product-version", "B", version="B")
    assert a != b and a.split("_")[0] == b.split("_")[0]
    assert read(p.run(b, "PERSONAS.json")) == cohort
    assert load_run(p, b)["scenarios"] == load_run(p, a)["scenarios"]
    result = cli(p, "compare", a, b)
    assert cli(p, script="compare_runs") == result
    assert result["issues"][0]["status"] == "resolved" and result["deltas"]["overall"] == 4
    assert result["deltas"]["accessibility"] is None
    assert saved == raw_hash(p, a)
    assert "no finalized" in cli(
        p, "retest", "--baseline", "2026-01-01_999", "--evidence", "B.md", ok=False
    )
    assert "new evidence" in cli(
        p, "retest", "--baseline", a, "--evidence", "A.md", "--kind", "fixture", ok=False
    )


@pytest.mark.parametrize(
    ("command", "tasks"),
    [
        ("quick", ["concept-validation"]),
        ("pricing", ["pricing"]),
        ("brand", ["brand-consistency"]),
        ("ux", ["onboarding", "usability"]),
    ],
)
def test_focused_runs(project, command, tasks):
    e = run_fixture(project, command)
    assert e["manifest"]["config"]["scenarios"] == tasks
    assert e["scorecard"]["coverage"]["completed"] == e["scorecard"]["coverage"]["planned"] > 0
    assert e["manifest"]["counts"]["workers"] == 0
    if command == "quick":
        assert len(e["personas"]) == 3
    if command == "brand":
        assert e["manifest"]["counts"]["skipped"] == 2
        assert e["manifest"]["skipped"][0]["reason"]
    if command == "ux":
        assert len(run_fixture(project, command, scenario_ids=["onboarding"])["scenarios"]) == 1


def test_ten_with_six_slots(project):
    p = project
    shutil.copy(TEN, p.path("config.yaml"))
    start = begin(p, "full", kind="fixture", capacity=9)
    rid = start["run_id"]
    assert len(start["queue"]) == start["capacity"] == 6
    requests = []
    for aid in start["queue"]:
        requests.append(transition(p, rid, "start", aid))
    with pytest.raises(ValueError, match="slot"):
        transition(p, rid, "start", "a-007")
    peak = 0
    while requests:
        peak = max(peak, len(requests))
        item = requests.pop()
        data = transition(p, rid, "submit", item["assignment_id"], body=json.dumps(response(item)))
        for aid in data["queue"]:
            requests.append(transition(p, rid, "start", aid))
    result = finish(p, rid, REVIEW)
    assert result["counts"] == {
        "requested": 10,
        "started": 10,
        "completed": 10,
        "skipped": 0,
        "failed": 0,
        "workers": 0,
    }
    m = load_run(p, rid)["manifest"]
    assert (
        peak == 6 and sum(len(a["scenarios"]) for a in m["assignments"]) + len(m["skipped"]) == 50
    )


def test_retry_partial_no_spawn(project):
    p = project
    rid = begin(p, "quick", kind="fixture")["run_id"]
    transition(p, rid, "start", "a-001")
    assert transition(p, rid, "submit", "a-001", body="{}")["retry"]
    transition(p, rid, "start", "a-001")
    assert not transition(p, rid, "fail", "a-001", error="timed out")["retry"]
    req = transition(p, rid, "start", "a-002")
    transition(p, rid, "submit", "a-002", body=json.dumps(response(req)))
    with pytest.raises(ValueError, match="Pending"):
        finish(p, rid, REVIEW)
    assert finish(p, rid, REVIEW, "No remaining slots")["status"] == "partial"
    e = load_run(p, rid)
    assert e["scorecard"]["verdict"] == "INCONCLUSIVE" and e["findings"][0]["eligible"] == 1
    assert len(e["agents"][0]["errors"]) == 2
    with pytest.raises(ValueError, match="consent"):
        begin(p, "quick", kind="single-agent")
    assert begin(p, "quick", kind="single-agent", capacity=10, accept_single=True)["capacity"] == 1
    rid = begin(p, "quick", kind="native")["run_id"]
    transition(p, rid, "start", "a-001")
    transition(p, rid, "fail", "a-001", not_started=True, final=True, error="No spawn tool")
    result = finish(p, rid, REVIEW, "No spawn tool")
    assert (
        result["status"] == "failed"
        and result["counts"]["workers"] == result["counts"]["started"] == 0
    )
    assert result["counts"]["failed"] == 1 and result["counts"]["skipped"] == 2
    with pytest.raises(ValueError, match="No complete"):
        select(p)


def test_controls_and_memory(project):
    p = project
    atomic(
        p.path("config.yaml"),
        "memory: {enabled: false}\noutput: {formats: [], generate_backlog: false, generate_dashboard: false}",
    )
    first, second = run_fixture(p, "quick"), run_fixture(p, "quick")
    assert not p.path("personas").exists() and second["manifest"]["baseline"] is None
    assert first["manifest"]["run_id"] != second["manifest"]["run_id"]
    assert not export(p, second)["exports"] and select(p) == second
    atomic(p.path("config.yaml"), "output: {formats: [markdown], generate_backlog: false}")
    third = run_fixture(p, "quick")
    assert set(export(p, third)["exports"]) == {
        "SUMMARY.md",
        "REPORT.md",
        "COMPARISON.md",
        "RADAR.svg",
        "BEFORE-AFTER.svg",
    }
    atomic(p.path("config.yaml"), "output: {formats: [json, html], generate_dashboard: false}")
    assert export(p, run_fixture(p, "quick"))["exports"] == ["REPORT.json"]
    p.path("product.md").unlink()
    assert "SUMMARY.md" in export(p, third)["exports"]
    with pytest.raises(ValueError, match="product.md"):
        begin(p, "quick")


def test_config_changes_and_default_selection(project):
    p = project
    a = run_fixture(p)["manifest"]["run_id"]
    b = run_fixture(p)["manifest"]["run_id"]
    c = run_fixture(p, "pricing")["manifest"]["run_id"]
    failed = begin(p, "quick", kind="fixture")["run_id"]
    finish(p, failed, REVIEW, "No worker")
    assert select(p)["manifest"]["run_id"] == c
    pair = compare_runs(p, [])
    assert pair["current"] == b and pair["baseline"] == a
    other = compare_runs(p, [a, c])
    assert not other["comparable"] and all(x is None for x in other["deltas"].values())
    assert Path(pair["path"], "BEFORE-AFTER.svg").is_file()
    assert not Path(other["path"], "BEFORE-AFTER.svg").exists()
    assert Path(pair["path"], "COMPARISON.md").is_file() and pair["path"] != other["path"]


def test_bad_results_and_cross_file_totals(project):
    p = project
    for error in ["id", "scenario", "score", "evidence", "brand", "reason"]:
        rid = begin(p, "quick", kind="fixture")["run_id"]
        request = transition(p, rid, "start", "a-001")
        worker = response(request)
        task = worker["tasks"][0]
        if error == "id":
            worker["persona_id"] = "other"
        elif error == "scenario":
            worker["tasks"].append(task)
        elif error == "score":
            task["scores"]["pricing"] = 11
        elif error == "evidence":
            task["findings"][0]["evidence_id"] = "E2"
        elif error == "brand":
            task["scores"]["brand_consistency"] = 5
            task["reasons"]["brand_consistency"] = "E1"
        else:
            task["reasons"] = {}
        assert transition(p, rid, "submit", "a-001", body=json.dumps(worker))["retry"]
    e = run_fixture(p)
    rid = e["manifest"]["run_id"]
    e["scorecard"]["overall"] = 1
    atomic(p.run(rid, "evaluation.json"), e)
    with pytest.raises(ValueError, match="scorecard"):
        load_run(p, rid)


def test_paths_and_concurrency(project, tmp_path):
    p = project
    outside = tmp_path / "outside"
    outside.write_text("untouched")
    (p.root / "alias").symlink_to(outside)
    for path in ("../outside", str(outside), "alias", ".persona-swarm/brand.md"):
        with pytest.raises(ValueError):
            begin(p, "quick", evidence=[path])
    (p.root / "ไทย มีช่องว่าง.md").write_text("ข้อความเพื่อทดสอบ")

    def reserve(_):
        with p.lock():
            return begin(p, "quick", kind="fixture", evidence=["ไทย มีช่องว่าง.md"])["run_id"]

    with ThreadPoolExecutor(4) as pool:
        assert len(set(pool.map(reserve, range(4)))) == 4
    with pytest.raises(ValueError):
        load_run(p, "../outside")
    e = run_fixture(p)
    output = p.run(e["manifest"]["run_id"], "REPORT.md")
    output.unlink()
    output.symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        export(p, e)
    assert outside.read_text() == "untouched"
    other = tmp_path / "linked"
    other.mkdir()
    (other / ".persona-swarm").symlink_to(p.home, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        Project(other)


def test_no_benchmark_and_incomplete_evidence(project):
    project.path("brand.md").unlink()
    job = run_fixture(project, "brand", version="B")
    assert job["scorecard"]["overall"] is None
    assert job["scorecard"]["verdict"] == "INCONCLUSIVE"
    cfg = config(project)
    cfg["memory"]["enabled"] = False
    assert generate(project, cfg)
    assert yaml.safe_load(project.path("config.yaml").read_text())["version"] == 1


def test_memory_rotation_and_alias_validation(project):
    p = project
    cfg = config(p)
    original = generate(p, cfg)[0]
    cfg["memory"]["reuse_personas"] = False
    new = generate(p, cfg)[0]
    assert original["id"] == new["id"] and original["context"] != new["context"]
    assert new["revision"] == 2
    rid = begin(p, "quick", kind="fixture")["run_id"]
    with pytest.raises(ValueError, match="Alias"):
        finish(
            p,
            rid,
            {**REVIEW, "aliases": [{"locator": "not-here", "from_key": "x", "to_key": "y"}]},
            "fixture",
        )


def test_input_integrity(project):
    p = project
    rid = begin(p, "quick", kind="fixture", evidence=["A.md"])["run_id"]
    req = transition(p, rid, "start", "a-001")
    original = (p.root / "A.md").read_bytes()
    atomic(p.root / "A.md", "different")
    with pytest.raises(ValueError, match="Evidence"):
        transition(p, rid, "submit", "a-001", body=json.dumps(response(req)))
    (p.root / "A.md").write_bytes(original)
    e = run_fixture(p)
    rid = e["manifest"]["run_id"]
    ctx = p.run(rid, "context.json")
    atomic(ctx, {**read(ctx), "product": "edited"})
    with pytest.raises(ValueError, match="fingerprint"):
        load_run(p, rid)


def test_transcript_and_numeric_reason(project):
    p = project
    leaf = ".persona-swarm/evidence/session 1.md"
    atomic(p.path("evidence", "session 1.md"), "Stage transcript")
    rid = begin(p, "quick", kind="fixture", evidence=[leaf])["run_id"]
    req = transition(p, rid, "start", "a-001")
    assert req["inputs"][0]["path"] == leaf
    worker = response(req)
    worker["tasks"][0]["reasons"]["pricing"] = "E11 from a different task"
    assert transition(p, rid, "submit", "a-001", body=json.dumps(worker))["retry"]
    with pytest.raises(ValueError, match="one task"):
        begin(p, "quick", kind="fixture", scenario_ids=["conversion", "pricing"])


def test_redaction_and_explicit_conflict(project):
    p = project
    atomic(p.path("product.md"), "Contact example@example.org. token=fake-value")
    rid = begin(p, "quick", kind="fixture")["run_id"]
    for aid in ("a-001", "a-002", "a-003"):
        req = transition(p, rid, "start", aid)
        assert req["product"].count("[redacted]") == 2
        transition(p, rid, "submit", aid, body=json.dumps(response(req)))
    review = {**REVIEW, "synthesis": "Buyer and Customer agree about Plans."}
    finish(p, rid, review)
    report = p.run(rid, "REPORT.md").read_text()
    assert review["synthesis"] in report and "ข้อสังเกตร่วม" in report
    assert not any(
        "example@example.org" in file.read_text() or "fake-value" in file.read_text()
        for file in p.run(rid).rglob("*")
        if file.is_file()
    )
