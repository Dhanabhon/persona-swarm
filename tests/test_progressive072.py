"""Offline contract and media tests for per-attempt disclosure. No human responses."""

import json
import wave
from copy import deepcopy

import pytest
from conftest import REVIEW, choose, cli, response
from handoff import collect, deliver, dispatch
from integrity import audit, load_run
from planning_render import progressive_view
from playwright.sync_api import Error, sync_playwright
from progressive import advance
from runs import begin, checkpoint, finish, transition
from storage import atomic, read
from test_video071 import MEDIA, OK, bundle, movie, text
from video import prepare
from video_media import probe

DOC = "Plus ฿99/month. Trial for 7 days.\n\nDo not open: middle\n\nFinal reveal"
AID = "a-001"


def run(p, mode="natural", source=None, baseline=None, **opts):
    if source is None:
        atomic(p.root / "copy.md", DOC)
        source = {"evidence": ["copy.md"]}
    args = (
        {"baseline": baseline}
        if baseline
        else {"agents": 1, "scenario_ids": ["concept-validation"], "language": "en"}
    )
    return begin(
        p,
        "retest" if baseline else "custom",
        kind="fixture",
        progressive=mode,
        **source,
        **args,
        **opts,
    )["run_id"]


def decide(index=1, action="continue", **extra):
    return json.dumps(
        {
            "index": index,
            "action": action,
            "locator": f"paragraph@{index}",
            "reason": "Want to check terms",
            "understanding": "A trial",
            "hook": "neutral",
            **extra,
        }
    )


def reply(brief, loc="paragraph@1"):
    worker = response(brief)
    for task in worker["tasks"]:
        task["checks"][0]["locator"] = task["evidence"][0]["locator"] = loc
        if not loc.startswith("paragraph"):
            task["video_used"] = [loc.split("@")[0]]
    return json.dumps(worker)


def test_document_freeze_and_stop(project):
    p = project
    rid = run(p)
    dispatch(p, rid)
    packet = read(p.run(rid, "dispatch", AID + "-1.json"))
    brief = packet["brief"]
    for secret in [
        "middle",
        "Final reveal",
        "copy.md",
        "return_command",
        "return_argv",
        str(p.root),
    ]:
        assert secret not in json.dumps(packet, ensure_ascii=False)
    assert set(brief).isdisjoint({"inputs", "brand", "scope", "product", "video"})
    assert brief["checkpoint"] == advance(p, rid, AID, 1)
    with pytest.raises(ValueError, match="Freeze"):
        deliver(p, rid, AID, 1, reply(brief))
    for bad in [
        decide(2),
        decide(1, "complete"),
        decide(locator="paragraph@3"),
        decide(reason="paragraph@2"),
        decide(reason="user@example.org"),
        decide(elapsed_ms=42),
        decide(locator=None),
        decide(reason="  "),
        decide(1.0),
    ]:
        with pytest.raises(ValueError):
            advance(p, rid, AID, 1, bad)
    assert advance(p, rid, AID, 1) == brief["checkpoint"]
    receipt = advance(p, rid, AID, 1, decide(1, "stop"))
    assert receipt["terminal"] and "items" not in receipt
    with pytest.raises(ValueError, match="closed"):
        advance(p, rid, AID, 1, decide())
    with pytest.raises(ValueError, match="disclosed"):
        deliver(p, rid, AID, 1, reply(brief, "paragraph@3"))
    bad = json.loads(reply(brief))
    bad["tasks"][0]["decision"] = "I saw paragraph@2"
    with pytest.raises(ValueError, match="disclosed"):
        deliver(p, rid, AID, 1, json.dumps(bad))
    deliver(p, rid, AID, 1, reply(brief))
    collect(p, rid, [AID])
    finish(p, rid, REVIEW)
    e = load_run(p, rid)
    rows = progressive_view(e, lambda en, th: en)[0]["rows"]
    assert [r[2] for r in rows] == [1, 0, 0] and rows[0][-2] == 1
    for name in ("REPORT.md", "DASHBOARD.html", "evaluation.json"):
        content = p.run(rid, name).read_text()
        assert "Final reveal" not in content and "middle\n" not in content
    altered = deepcopy(e)
    altered["manifest"]["progressive"]["records"][AID + "-1"][0]["decision"]["reason"] = "edited"
    with pytest.raises(ValueError, match="frozen"):
        audit(altered)
    (p.root / "copy.md").unlink()
    original = p.run(rid, "evaluation.json").read_bytes()
    cli(p, "report", "--run", rid)
    assert p.run(rid, "evaluation.json").read_bytes() == original


@pytest.mark.parametrize("mode", ["forced", "natural"])
def test_skip_replay_and_pause(project, mode):
    p = project
    rid = run(p, mode)
    brief = transition(p, rid, "start", AID)
    item = advance(p, rid, AID, 1, decide(1, "skip"))
    assert item["index"] == (2 if mode == "forced" else 3)
    checkpoint(p, rid, "pause", reason="break")
    with pytest.raises(ValueError, match="Paused"):
        advance(p, rid, AID, 1)
    checkpoint(p, rid, "resume")
    assert advance(p, rid, AID, 1) == item
    with pytest.raises(ValueError, match="Stale"):
        advance(p, rid, AID, 1, decide())
    if mode == "forced":
        item = advance(p, rid, AID, 1, decide(2, "stop"))
    assert item["last"] and item["items"][0]["text"] == "Final reveal"
    with pytest.raises(ValueError, match="complete"):
        advance(p, rid, AID, 1, decide(3))
    assert advance(p, rid, AID, 1, decide(3, "complete"))["terminal"]
    if mode == "natural":
        with pytest.raises(ValueError, match="disclosed"):
            transition(p, rid, "submit", AID, body=reply(brief, "paragraph@2"))
    transition(p, rid, "submit", AID, body=reply(brief))
    finish(p, rid, REVIEW)
    e = load_run(p, rid)
    rows = progressive_view(e, lambda en, th: en)[0]["rows"]
    assert [r[2] for r in rows] == [1, int(mode == "forced"), 1]
    with pytest.raises(ValueError, match="progressive"):
        run(p, "natural" if mode == "forced" else "forced", {"evidence": ["B.md"]}, rid)


def test_retry_missing_changed_and_attempt(project):
    p = project
    rid = run(p)
    transition(p, rid, "start", AID)
    atomic(p.root / "copy.md", DOC + "x")
    with pytest.raises(ValueError, match="changed"):
        advance(p, rid, AID, 1, decide())
    atomic(p.root / "copy.md", DOC)
    advance(p, rid, AID, 1, decide())
    with pytest.raises(ValueError, match="started"):
        transition(p, rid, "fail", AID, error="Lost", not_started=True)
    transition(p, rid, "fail", AID, error="Lost")
    brief = transition(p, rid, "start", AID)
    assert brief["checkpoint"]["index"] == 1
    with pytest.raises(ValueError, match="active"):
        advance(p, rid, AID, 1)
    advance(p, rid, AID, 2, decide(1, "stop", locator=None, hook="unknown", understanding=None))
    with pytest.raises(ValueError, match="disclosed"):
        transition(p, rid, "submit", AID, body=reply(brief))
    transition(p, rid, "submit", AID, body=json.dumps(response(brief, empty=True)))
    finish(p, rid, REVIEW)
    rows = progressive_view(load_run(p, rid), lambda en, th: en)[0]["rows"]
    assert rows[0][2:6] == [1, 1, 0, 1] and rows[1][2] == 0


@pytest.mark.parametrize(
    ("name", "body"),
    [
        ("x.pdf", "raw"),
        ("x.txt", ""),
        ("x.md", "A\n\n" * 129),
        ("x.txt", "A\x00B"),
        ("x.txt", "A\n\nme@example.com"),
        ("x.md", "a" * 524289),
    ],
)
def test_document_boundaries(project, name, body):
    atomic(project.root / name, body)
    with pytest.raises(ValueError):
        run(project, source={"evidence": [name]})


def test_cli_isolated_workers(project):
    p = project
    opts = [
        "quick",
        "--evidence",
        "A.md",
        "--progressive",
        "natural",
        "--capacity",
        "3",
        "--kind",
        "fixture",
    ]
    assert cli(p, *opts, "--preview")["progressive"]["checkpoints"] == 5
    rid = cli(p, *opts)["run_id"]
    dispatch(p, rid)
    cmd = ["--run", rid, "--assignment", AID, "--attempt", "1"]
    cli(p, "advance", *cmd, body=json.loads(decide()))
    assert cli(p, "reveal", *cmd)["index"] == 2
    assert advance(p, rid, "a-002", 1)["index"] == 1
    assert "requires" in cli(p, "quick", "--evidence", "A.md", "--step-ms", "3000", ok=False)
    for opts in [
        {"evidence": ["A.md", "B.md"]},
        {"evidence": ["A.md"], "step_ms": 3000},
        {"evidence": []},
        {"execution": "simulation", "evidence": ["A.md"]},
    ]:
        with pytest.raises(ValueError):
            run(p, source=opts)


def test_transcript_late_cue_and_stop(project):
    p = project
    key = bundle(
        p, "00:00:00,010 --> 00:00:00,500\nOffer\n\n2\n00:00:00,600 --> 00:00:01,200\nSecret reveal"
    )
    opts = {"video": key, "step_ms": 1000}
    rid = run(p, source=opts)
    brief = transition(p, rid, "start", AID)
    assert "Secret reveal" not in json.dumps(brief) and key not in json.dumps(brief)
    loc = "transcript@10-500ms"
    assert advance(p, rid, AID, 1, decide(1, "stop", locator=loc))["terminal"]
    with pytest.raises(ValueError, match="disclosed"):
        transition(p, rid, "submit", AID, body=reply(brief, "transcript@600-1200ms"))
    transition(p, rid, "submit", AID, body=reply(brief, loc))
    finish(p, rid, REVIEW)
    with pytest.raises(ValueError, match="progressive"):
        run(p, source={"video": key, "step_ms": 1500}, baseline=rid)


@MEDIA
@pytest.mark.parametrize("host", ["native", "frames", "audio"])
def test_real_segments(project, host):
    p = project
    key = prepare(p, file=movie(p, "mov", True), transcript=text(p), video_host=host, **OK)["video"]
    rid = run(p, source={"video": key, "step_ms": 1000}, approve_estimate=True)
    brief = transition(p, rid, "start", AID)
    assert key not in json.dumps(brief) and "99/month" not in json.dumps(brief)
    items = brief["checkpoint"]["items"]
    assert all("windows/" in i["file"] for i in items)
    if host == "native":
        assert probe(p.root / items[0]["file"]) == (1000, True)
    if host == "audio":
        with wave.open(
            str(p.root / next(i["file"] for i in items if i["locator"].startswith("audio")))
        ) as wav:
            assert wav.getnframes() == 16000
    first = items[0]["locator"]
    later = advance(p, rid, AID, 1, decide(1, "skip", locator=first))
    assert later["index"] == 3 and "99/month" not in json.dumps(later)
    advance(p, rid, AID, 1, decide(3, "complete", locator=later["items"][0]["locator"]))
    if host != "frames":
        with pytest.raises(ValueError, match="disclosed"):
            transition(p, rid, "submit", AID, body=reply(brief, "audio@950-1050ms"))
    transition(p, rid, "submit", AID, body=reply(brief, first))
    finish(p, rid, REVIEW)


def test_progressive_dashboard(project):
    p = project
    rid = run(p)
    brief = transition(p, rid, "start", AID)
    advance(p, rid, AID, 1, decide(1, "stop", reason="Less <script>interest</script>"))
    transition(p, rid, "submit", AID, body=reply(brief))
    finish(p, rid, REVIEW)
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        page.set_default_timeout(3000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(p.run(rid, "DASHBOARD.html").as_uri())
        for lang, title in [("en", "Progressive disclosure"), ("th", "การเปิดหลักฐานทีละช่วง")]:
            if lang == "th":
                page.set_viewport_size({"width": 1280, "height": 900})
                choose(page, "#language", lang)
            box = page.locator("#planning")
            assert title in box.inner_text()
            box.locator("summary").first.press("Enter")
            assert "paragraph@1" in box.inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors
        browser.close()


def test_partial_denominators_and_withheld_benchmark(project):
    p = project
    rid = begin(p, "quick", kind="fixture", progressive="natural", capacity=3, evidence=["A.md"])[
        "run_id"
    ]
    dispatch(p, rid)
    advance(p, rid, AID, 1, decide(1, "stop"))
    brief = read(p.run(rid, "dispatch", AID + "-1.json"))["brief"]
    transition(p, rid, "submit", AID, body=reply(brief))
    advance(p, rid, "a-002", 1, decide())
    transition(p, rid, "fail", "a-002", error="Lost session", final=True)
    brand = "a-003"
    advance(p, rid, brand, 1, decide(1, "stop"))
    packet = read(p.run(rid, "dispatch", brand + "-1.json"))["brief"]
    assert packet["persona"]["type"] == "brand"
    invalid = json.loads(reply(packet))
    invalid["tasks"][0]["scores"]["brand_consistency"] = 8
    invalid["tasks"][0]["reasons"]["brand_consistency"] = "Incorrect benchmark claim [[E1]]"
    with pytest.raises(ValueError, match="cannot rate"):
        transition(p, rid, "submit", brand, body=json.dumps(invalid))
    transition(p, rid, "fail", brand, error="Worker disconnected", final=True)
    finish(p, rid, REVIEW)
    rows = progressive_view(load_run(p, rid), lambda en, th: en)[0]["rows"]
    assert rows[0][2:5] == [3, 3, 0]
    assert rows[1][2:5] == [1, 0, 1]
    assert rows[2][2:5] == [0, 0, 0]


@pytest.mark.parametrize("changed", [True, False])
def test_retest_disclosed_positions(project, changed):
    p = project
    base = run(p)

    def submit(rid, more):
        brief = transition(p, rid, "start", AID)
        if more:
            advance(p, rid, AID, 1, decide())
        advance(p, rid, AID, 1, decide(2 if more else 1, "stop"))
        transition(p, rid, "submit", AID, body=reply(brief))
        finish(p, rid, REVIEW)

    submit(base, False)
    atomic(p.root / "next.md", DOC + "!")
    after = run(p, source={"evidence": ["next.md"]}, baseline=base)
    submit(after, changed)
    comparison = load_run(p, after)["comparison"]
    assert comparison["comparable"] is not changed
    if changed:
        assert "Disclosed checkpoints changed." in comparison["differences"]
        assert all(x is None for x in comparison["deltas"].values())


def test_checkpoint_committed_before_media_failure(project, monkeypatch):
    import progressive_media

    p = project
    video = bundle(
        p, "00:00:00,000 --> 00:00:01,000\nIntro\n\n2\n00:00:01,000 --> 00:00:02,000\nSecond"
    )
    rid = run(p, source={"video": video, "step_ms": 1000})
    transition(p, rid, "start", AID)
    decision = decide(locator="transcript@0-1000ms")

    def fail(*args):
        raise ValueError("transfer unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(progressive_media, "items", fail)
        with pytest.raises(ValueError, match="unavailable"):
            advance(p, rid, AID, 1, decision)
    assert advance(p, rid, AID, 1)["items"] == [
        {"locator": "transcript@1000-2000ms", "text": "Second"}
    ]
    with pytest.raises(ValueError, match="Stale"):
        advance(p, rid, AID, 1, decision)


@pytest.mark.parametrize(
    "route", ["quick", "standard", "full", "deep", "swarm", "custom", "pricing", "ux", "brand"]
)
@pytest.mark.parametrize("medium", ["video", "document"])
def test_all_routes_preview(project, route, medium):
    p = project
    options = {"agents": 100} if route in {"custom", "swarm"} else {}
    source = {"video": bundle(p), "step_ms": 1000} if medium == "video" else {"evidence": ["A.md"]}
    preview = begin(
        p,
        route,
        kind="fixture",
        progressive="natural",
        bias="adversarial",
        preview=True,
        **options,
        **source,
    )
    assert preview["progressive"]["source"] == medium
    assert preview["reviewers"] == 5
    if options:
        assert preview["eligible"] == 100 and preview["blocked"]
    assert not list(p.path("runs").glob("*/manifest.json"))


def test_preflight_accounting_and_tampering(project):
    p = project
    atomic(p.root / "one.md", "A")
    atomic(p.root / "two.md", "A\n\nB")

    def preview(name):
        return begin(
            p,
            "quick",
            kind="fixture",
            progressive="forced",
            evidence=[name],
            preview=True,
            bias="adversarial",
        )

    a, b = preview("one.md"), preview("two.md")
    assert b["reviewer_tokens"] - a["reviewer_tokens"] >= 3 * 400 * 5
    rid = run(p)
    transition(p, rid, "start", AID)
    path = p.run(rid, "manifest.json")
    original = read(path)
    changed = deepcopy(original)
    changed["progressive"]["mode"] = "forced"
    atomic(path, changed)
    with pytest.raises(ValueError, match="fingerprint"):
        advance(p, rid, AID, 1)
    original["progressive"]["records"].clear()
    atomic(path, original)
    with pytest.raises(ValueError, match="attempts"):
        advance(p, rid, AID, 1)


@MEDIA
def test_native_windows_need_encoder(project, monkeypatch):
    p = project
    key = prepare(p, file=movie(p), video_host="native", **OK)["video"]
    monkeypatch.setattr("video_tools.executable", lambda _: None)
    with pytest.raises(ValueError, match="FFmpeg"):
        run(p, source={"video": key, "step_ms": 1000})


@pytest.mark.parametrize("level", ["standard", "strict", "adversarial"])
def test_shared_behavioral_and_bias(project, level):
    from test_bias_engine import review_panel

    p = project
    rid = run(p, bias=level, behavioral=True, approve_estimate=True)
    brief = transition(p, rid, "start", AID)
    advance(p, rid, AID, 1, decide(1, "stop"))
    candidate = json.loads(reply(brief))
    task = candidate["tasks"][0]
    if level != "standard":
        task["bias"] = {
            "counterevidence": "A paid plan is listed.",
            "alternative": "Use paper.",
            "change": "Observe recovery.",
        }
    journey = {
        "source": "shared",
        "device": "unknown",
        "outcome": "partial",
        "stop": "End",
        "prediction": "Unknown",
        "elapsed_ms": None,
        "steps": [{"action": "observe", "target": "Plans", "evidence_id": "E1"}],
    }
    for change in [
        {"elapsed_ms": 10, "timing_evidence_id": "E1"},
        {"source": "direct"},
        {"source": "simulated"},
    ]:
        task["journey"] = {**journey, **change}
        with pytest.raises(ValueError, match=r"shared evidence|journey.source.*direct"):
            transition(p, rid, "submit", AID, body=json.dumps(candidate))
    task["journey"] = journey
    transition(p, rid, "submit", AID, body=json.dumps(candidate))
    review = dict(REVIEW)
    if level == "adversarial":
        review["reviewers"] = [
            {"id": "audit-" + role, "role": role, "assessment": f"Fixture review for {role}"}
            for role in ("evidence", "bias", "devil", "statistics", "business")
        ]
        review_panel(p, rid, review["reviewers"])
    finish(p, rid, review)
    e = load_run(p, rid)
    assert e["manifest"]["counts"]["completed"] == 1
    assert progressive_view(e, lambda en, th: en)[0]["rows"][0][2:4] == [1, 1]


def test_thai_utf8_single_checkpoint_and_budget(project):
    p = project
    atomic(p.root / "sample.txt", "\ufeffข้อความแรก\r\nเนื้อหา")
    opts = {
        "evidence": ["sample.txt"],
        "progressive": "natural",
        "kind": "fixture",
        "language": "th",
    }
    blocked = begin(p, "quick", token_budget=1, **opts)
    assert not blocked["queue"]
    rid = begin(p, "quick", **opts)["run_id"]
    brief = transition(p, rid, "start", AID)
    step = brief["checkpoint"]
    assert step["last"] and step["items"][0]["text"] == "ข้อความแรก\nเนื้อหา"
    assert advance(p, rid, AID, 1, decide(1, "complete", reason="อ่านจบแล้ว"))["terminal"]
    transition(p, rid, "submit", AID, body=reply(brief))
    finish(p, rid, REVIEW, skip_reason="ทดสอบเฉพาะงานแรก")
    md = p.run(rid, "REPORT.md").read_text(encoding="utf8")
    assert "การเปิดหลักฐานทีละช่วง" in md and "อ่านจบแล้ว" in md
    assert progressive_view(load_run(p, rid), lambda en, th: en)[0]["rows"][0][2:5] == [3, 1, 2]
