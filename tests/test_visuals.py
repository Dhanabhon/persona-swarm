"""Offline, fictional Pocket Pages interactions, including the same click twice."""

import json
from pathlib import Path

import pytest
from conftest import REVIEW, choose, cli, response
from playwright.sync_api import sync_playwright
from runs import begin, finish, transition
from storage import atomic, digest, read
from test_behavior import image, task
from visuals import build, draft


@pytest.fixture
def example(project):
    p = project
    rid = begin(
        p,
        "custom",
        kind="fixture",
        agents=2,
        language="en",
        scenario_ids=["concept-validation"],
        behavioral=True,
        direct_browser=True,
    )["run_id"]
    for aid in ["a-001", "a-002"]:
        packet = transition(p, rid, "start", aid)
        result = response(packet)
        t = result["tasks"][0]
        sample = task()
        t["evidence"].extend(sample["evidence"][1:])
        j = t["journey"] = sample["journey"]
        del j["steps"][1]["screenshot"]
        if aid == "a-001":
            j["steps"][2].update(action="click", target="Preview")
        transition(p, rid, "submit", aid, body=json.dumps(result), tokens_used=1250)
    finish(p, rid, REVIEW)
    e = read(p.run(rid, "evaluation.json"))
    f = draft(e)
    f.update(approved=True, timing_scope="agent-wall")
    png = image(width=2, raw=b"\0" * 7)
    path = p.path("evidence", "sample.redacted.png")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(png)
    for aid, n in [("a-001", 2), ("a-001", 3), ("a-002", 2)]:
        f["frames"].append(
            {
                "assignment_id": aid,
                "scenario_id": "concept-validation",
                "step": n,
                "evidence_id": f"E{n}",
                "screen": "editor",
                "width": 2,
                "height": 1,
                "point": [1, 0],
                "offset_ms": n * 50,
                "file": path.name,
                "sha256": digest(png),
            }
        )
    return e, f


def show(p, e, review):
    atomic(p.path("evidence", "review.json"), review)
    return build(p, e, "review.json")


def test_repeated_clicks_and_missing(project, example):
    e, r = example
    v = show(project, e, r)
    assert v["clicks"] == v["located"] == 3
    assert v["participants"] == v["located_participants"] == 2
    assert v["repeat_clicks"] == 1
    assert v["cost"] is None and v["reported_tokens"] == 2500
    assert v["steps"] - v["frames"] == 5
    assert v["funnel"]["concept-validation"] == {
        "planned": 2,
        "reported": 2,
        "direct": 2,
        "completed": 2,
    }
    (point,) = v["heatmaps"][0]["points"]
    assert point["participants"] == 2 and point["clicks"] == len(point["refs"]) == 3
    r["frames"].pop()
    r["frames"][1]["screen"] = "editor-modal"
    r["measured_cost"] = {"amount": "1234.50", "currency": "USD", "receipt_id": "bill-1"}
    v = show(project, e, r)
    assert len(v["heatmaps"]) == 2 and v["cost"] == "USD 1,234.50 · bill-1"
    assert v["located"] == 2 and v["located_participants"] == 1
    r["frames"] = []
    v = show(project, e, r)
    assert not v["heatmaps"] and not v["images"] and v["clicks"] == 3


@pytest.mark.parametrize(
    "bad",
    [
        {"file": "../raw.redacted.png"},
        {"file": "https://example.com/x.redacted.png"},
        {"file": "raw.png"},
        {"sha256": "1" * 64},
        {"width": 3},
        {"point": [2, 0]},
        {"point": [0, -1]},
        {"point": [True, 0]},
        {"assignment_id": "a-004"},
        {"scenario_id": "other"},
        {"step": 1, "evidence_id": "E1"},
        {"evidence_id": "E3"},
        {"offset_ms": 999},
        {"offset_ms": 179},
        {"screen": "password=secret"},
        {"unknown": 1},
    ],
)
def test_invalid_frames(project, example, bad):
    e, review = example
    review["frames"][0].update(bad)
    with pytest.raises(ValueError):
        show(project, e, review)


def test_private_review_guardrails(project, example):
    e, r = example
    for change in [
        {"approved": False},
        {"run_id": "2024-01-01_914"},
        {"evaluation_sha256": "a" * 64},
        {"frames": r["frames"] * 2},
        {"measured_cost": {"amount": "-1", "currency": "USD", "receipt_id": "a"}},
    ]:
        with pytest.raises(ValueError):
            show(project, e, {**r, **change})
    with pytest.raises(ValueError):
        build(project, e, "../review.json")
    e["agents"][0]["result"]["tasks"][0]["journey"]["source"] = "shared"
    r.update(evaluation_sha256=draft(e)["evaluation_sha256"])
    with pytest.raises(ValueError, match="direct journey"):
        show(project, e, r)
    r["frames"] = r["frames"][-1:]
    v = show(project, e, r)
    assert v["clicks"] == v["participants"] == 1
    path = project.path("evidence", "sample.redacted.png")
    path.write_bytes(b"bad")
    with pytest.raises(ValueError, match="hash"):
        show(project, e, r)


def test_export_and_accessible_replay(project, example):
    p = project
    e, r = example
    rid = e["manifest"]["run_id"]
    assert cli(p, "journey-review", "--run", rid) == draft(e)
    dashboard = p.run(rid, "DASHBOARD.html").read_bytes()
    assert b"data:image/png" not in dashboard
    atomic(p.path("evidence", "review.json"), r)
    args = ("dashboard", "--run", rid, "--journey-review", "review.json")
    path = Path(cli(p, *args)["path"])
    before = path.read_bytes()
    cli(p, *args)
    assert path.name == "JOURNEYS.html" and path.read_bytes() == before
    assert p.run(rid, "DASHBOARD.html").read_bytes() == dashboard
    assert read(p.run(rid, "evaluation.json")) == e
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(3000)
        page.goto(path.as_uri())
        assert not errors
        assert "No reviewed frame" in page.locator("#step-picture").inner_text()
        page.locator("#next-step").press("Enter")
        assert page.locator("#step-picture img").evaluate(
            "im => im.complete && im.naturalWidth===2"
        )
        assert page.locator("#heat-picture .hit").count() == 1
        assert "E3" in page.locator("#heat-text").inner_text()
        assert "2,500" in page.locator("#visual-facts").inner_text()
        page.locator("#inspect-click").press("Enter")
        assert page.locator("#heat-choice").evaluate("n=>document.activeElement===n")
        page.locator("#heat-text button").nth(1).press("Enter")
        assert "Click on target #2" in page.locator("#step-info").inner_text()
        assert page.locator("#route-steps [aria-current=step]").evaluate(
            "n=>document.activeElement===n"
        )
        page.locator("#back-step").click()
        page.locator("#play-steps").press("Enter")
        assert page.locator("#play-steps").inner_text() == "Pause"
        choose(page, "#language", "th")
        assert page.locator("#play-steps").inner_text() == "เล่น"
        assert "E2" in page.locator("#step-info").inner_text()
        choose(page, "#route-choice", "1")
        assert "E1" in page.locator("#step-info").inner_text()
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 820})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not page.locator("select,video,input[type=range]").count()
        assert not errors
        browser.close()


@pytest.mark.parametrize("difference", ["viewport", "pixels", "device"])
def test_incompatible_clicks_never_share_a_map(project, example, difference):
    e, r = example
    frame = r["frames"][-1]
    if difference == "device":
        e["agents"][-1]["result"]["tasks"][0]["journey"]["device"] = "desktop"
        r["evaluation_sha256"] = draft(e)["evaluation_sha256"]
    else:
        width = 3 if difference == "viewport" else 2
        body = image(width=width, raw=b"\x00" + b"\x01" * (3 * width))
        project.path("evidence", "other.redacted.png").write_bytes(body)
        frame.update(width=width, file="other.redacted.png", sha256=digest(body))
    groups = show(project, e, r)["heatmaps"]
    assert [(g["participants"], g["clicks"]) for g in groups] == [(1, 2), (1, 1)]


def test_frame_links_and_invalid_contents(project, example):
    e, r = example
    path = project.path("evidence", "sample.redacted.png")
    original = path.with_name("original.png")
    path.rename(original)
    try:
        path.symlink_to(original)
    except OSError:
        pytest.skip("Symlinks unavailable")
    with pytest.raises(ValueError, match="symlink"):
        show(project, e, r)
    path.unlink()
    body = b"<svg/>"
    path.write_bytes(body)
    for f in r["frames"]:
        f["sha256"] = digest(body)
    with pytest.raises(ValueError, match="PNG"):
        show(project, e, r)
