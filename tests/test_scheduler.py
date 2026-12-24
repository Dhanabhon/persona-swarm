"""Boundary and restart tests for the native operator's offline protocol."""

import json

import pytest
from conftest import REVIEW, cli, response
from handoff import collect, deliver, dispatch
from integrity import load_run
from runs import begin, checkpoint, finish, queue, running, transition
from storage import read


def test_dispatch_budget_and_pause(project):
    p = project
    first = begin(p, "custom", agents=5, capacity=3, kind="fixture", token_budget=5)
    rid = first["run_id"]
    assert first["blocked"] == "token_budget" and first["queue"] == []
    limit = first["next_estimate"]
    # A whole fixed plan must fit before even the first reservation.
    assert not checkpoint(p, rid, "resume", token_budget=limit)["queue"]
    assert not dispatch(p, rid)["dispatch"]
    assert checkpoint(p, rid, "resume", token_budget=first["budget"]["planned"], capacity=1)[
        "queue"
    ] == ["a-001"]
    doc = dispatch(p, rid)["dispatch"][0]
    assert doc["attempt"] == 1
    assert queue(running(p, rid))["budget"]["reserved"] == limit
    assert not dispatch(p, rid)["dispatch"]
    request = read(p.run(rid, "dispatch", "a-001-1.json"))
    assert "brand" not in request["brief"]
    check = checkpoint(p, rid, "pause", reason="Manual evidence check")
    assert check["active"] == ["a-001"] and not check["queue"]
    result = response(request["brief"])
    body = json.dumps(result)
    deliver(p, rid, "a-001", 1, body)
    with pytest.raises(ValueError):
        deliver(p, rid, "a-001", 1, body)
    assert collect(p, rid, None)["review"] == {"a-001": result}
    accepted = collect(p, rid, ["a-001"])
    assert accepted["budget"]["used"] == limit and accepted["budget"]["reserved"] == 0
    assert checkpoint(p, rid)["completed_ids"] == ["a-001"]
    with pytest.raises(ValueError):
        checkpoint(p, rid, "resume", token_budget=1)
    check = checkpoint(p, rid, "resume", capacity=2, token_budget=50000)
    assert check["queue"] == ["a-002", "a-003"] and not check["active"]
    assert check["budget"]["remaining"] == 50000 - limit
    with pytest.raises(ValueError):
        deliver(p, rid, "a-001", 1, body)


def test_retries_and_actual_usage(project):
    p = project
    rid = begin(p, "quick", capacity=1, kind="fixture", token_budget=50000)["run_id"]
    dispatch(p, rid)
    old = response(read(p.run(rid, "dispatch", "a-001-1.json"))["brief"])
    left = transition(p, rid, "fail", "a-001", not_started=True, error="no slot")
    assert left["budget"]["remaining"] == 50000 and left["retry"]
    dispatch(p, rid)
    with pytest.raises(ValueError, match="Stale"):
        deliver(p, rid, "a-001", 1, json.dumps(old))
    result = transition(p, rid, "submit", "a-001", body=json.dumps(old), tokens_used=50001)
    assert result["budget"]["used"] == 50001 and result["blocked"] == "token_budget"
    assert result["budget"]["reported"] == 1 and result["budget"]["remaining"] == 0
    finish(p, rid, REVIEW, "Budget exhausted")
    e = load_run(p, rid)
    assert e["manifest"]["status"] == "partial"
    assert e["scorecard"]["verdict"] == "INCONCLUSIVE"


def test_crash_recovery_and_idempotent_resume(project, monkeypatch):
    import runs

    p = project
    rid = begin(p, "quick", kind="fixture")["run_id"]
    req = transition(p, rid, "start", "a-001")

    def simulated_failure(*args):
        raise OSError("interrupted write")

    with monkeypatch.context() as scoped:
        scoped.setattr(runs, "persist", simulated_failure)
        with pytest.raises(OSError, match="interrupted"):
            transition(p, rid, "submit", "a-001", body=json.dumps(response(req)))
    assert p.run(rid, ".transition.json").is_file()
    check = checkpoint(p, rid, "resume")
    assert check["completed_ids"] == ["a-001"]
    assert check == checkpoint(p, rid, "resume")
    assert not p.run(rid, ".transition.json").exists()
    assert check["queue"] == ["a-002"]


def test_cli_dispatch_resume(project):
    p = project
    cli(p, "generate", "--mode", "custom", "--agents", "7")
    start = cli(p, "standard", "--kind", "fixture", "--capacity", "2")
    assert start["counts"]["requested"] == 10
    flags = ["--run", start["run_id"]]
    req = cli(p, "dispatch", *flags)
    assert len(req["dispatch"]) == 2
    cli(p, "pause", *flags, "--reason", "Operator break")
    for packet in req["dispatch"]:
        brief = read(p.run(start["run_id"], "dispatch", packet["assignment"] + "-1.json"))["brief"]
        cli(
            p,
            "deliver",
            *flags,
            "--assignment",
            packet["assignment"],
            "--attempt",
            "1",
            body=response(brief),
        )
    assert len(cli(p, "collect", *flags)["review"]) == 2
    assert not cli(p, "collect", *flags, "--accept", "a-001", "a-002")["queue"]
    assert cli(p, "checkpoint", *flags)["counts"]["completed"] == 2
    assert len(cli(p, "resume", *flags, "--capacity", "4")["queue"]) == 4
    assert "100" in cli(p, "custom", "--agents", "101", ok=False)


@pytest.mark.parametrize("file", ["PERSONAS.json", "context.json", "manifest.json", "A.md"])
def test_resume_rejects_modified_worker_inputs(project, file):
    p = project
    rid = begin(p, "quick", kind="fixture", evidence=["A.md"])["run_id"]
    checkpoint(p, rid, "pause", reason="Break")
    path = (p.root / file) if file == "A.md" else p.run(rid, file)
    before = path.read_bytes()
    if file == "A.md":
        path.write_text("new evidence")
    else:
        doc = read(path)
        if file == "PERSONAS.json":
            doc[0]["constraints"] += " changed"
        if file == "context.json":
            doc["guides"]["buyer"] += " changed"
        if file == "manifest.json":
            doc["config"]["product"]["task"] += " changed"
        path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="snapshot"):
        checkpoint(p, rid, "resume")
    path.write_bytes(before)
    assert checkpoint(p, rid)["blocked"] == "Break"
    assert checkpoint(p, rid, "resume")["queue"] == ["a-001"]


@pytest.mark.parametrize(
    ("mode", "expected"),
    [("quick", 3), ("standard", 10), ("full", 30), ("deep", 50), ("swarm", 100), ("custom", 24)],
)
def test_cli_size_and_ceiling(project, mode, expected):
    project.path("config.yaml").write_text("version: 1\nproduct:\n  type: landing-page\n")
    options = ["--agents", "24"] if mode == "custom" else []
    cmd = cli(
        project,
        mode,
        "--kind",
        "fixture",
        "--approve-estimate",
        "--capacity",
        "10",
        "--scenario",
        "concept-validation",
        *options,
    )
    assert cmd["counts"]["requested"] == expected
    assert cmd["capacity"] == 6
    assert len(cmd["queue"]) == min(expected, 6)


def test_long_response_charged_in_addition_to_input(project):
    from math import ceil

    p = project
    p.path("config.yaml").write_text("evaluation: {response_tokens: 10}\n")
    q = begin(p, "quick", kind="fixture")
    rid = q["run_id"]
    brief = transition(p, rid, "start", "a-001")
    body = json.dumps(response(brief))
    result = transition(p, rid, "submit", "a-001", body=body)
    assert result["budget"]["used"] == q["next_estimate"] - 10 + ceil(len(body.encode()) / 3)
    assert result["budget"]["reported"] == 0


@pytest.mark.parametrize(("mode", "size"), [("standard", 10), ("deep", 50)])
def test_batch_evaluation_and_replay(project, mode, size):
    p = project
    p.path("config.yaml").write_text("version: 1\nproduct:\n  type: mobile-app\n")
    q = begin(p, mode, kind="fixture", capacity=6, scenario_ids=["concept-validation"])
    rid = q["run_id"]
    ids = set()
    while q["remaining"]:
        packets = dispatch(p, rid)["dispatch"]
        assert len(packets) == min(6, size - len(ids))
        replies = []
        for packet in reversed(packets):
            aid = packet["assignment"]
            assert aid not in ids
            ids.add(aid)
            brief = read(p.run(rid, "dispatch", aid + "-1.json"))["brief"]
            deliver(p, rid, aid, 1, json.dumps(response(brief)))
            replies.append(aid)
        q = collect(p, rid, replies)
    assert not q["active"] and len(ids) == size
    finish(p, rid, REVIEW)
    e = load_run(p, rid)
    m = e["manifest"]
    assert m["counts"]["workers"] == 0
    assert m["counts"]["completed"] == e["insights"]["saturation"]["usable"] == size
    assert m["budget"]["reserved"] == 0
    assert len(e["insights"]["saturation"]["batches"]) == (size + 5) // 6
    assert all(
        p.run(rid, f).is_file()
        for f in ["REPORT.md", "SUMMARY.md", "REPORT.json", "BACKLOG.md", "DASHBOARD.html"]
    )
