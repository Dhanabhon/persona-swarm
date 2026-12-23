"""Invented Pocket Pages logs test the protocol only. No live browser calls."""

import struct
import zlib
from copy import deepcopy

import pytest
from behavior import analyze_behavior, validate_journey, validate_png
from storage import clean, validate

SHOT = ".persona-swarm/evidence/mobile/review-1.redacted.png"
M = {"behavioral": True, "direct_browser": True, "inputs": [{"path": SHOT}]}


def task():
    return {
        "scenario_id": "onboarding",
        "outcome": "pass",
        "evidence": [
            {"id": "E1", "locator": "Home", "observation": "New journal"},
            {"id": "E2", "locator": "Review", "observation": "Blank title error"},
            {"id": "E3", "locator": "Review", "observation": "Valid title"},
            {"id": "E4", "locator": "Draft", "observation": "Draft visible. Clock elapsed 230 ms"},
        ],
        "journey": {
            "source": "direct",
            "device": "mobile",
            "outcome": "completed",
            "elapsed_ms": 230,
            "timing_evidence_id": "E4",
            "stop": "Preview reached",
            "prediction": "I might pause to check privacy",
            "steps": [
                {"action": "open", "target": "Home", "evidence_id": "E1"},
                {
                    "action": "click",
                    "target": "Preview",
                    "evidence_id": "E2",
                    "friction": "No inline hint",
                    "error": "Title required",
                    "confidence": "high",
                    "screenshot": SHOT,
                },
                {
                    "action": "edit",
                    "target": "Title",
                    "evidence_id": "E3",
                    "recovery": "Added title",
                    "confidence": "medium",
                },
                {"action": "observe", "target": "Draft preview", "evidence_id": "E4"},
            ],
        },
    }


def transcript():
    t = task()
    j = t["journey"]
    j.update(
        source="shared",
        outcome="safety-stop",
        stop="Before saving",
        elapsed_ms=None,
        steps=[
            {"action": "observe", "target": "Preview", "evidence_id": "E4", "screenshot": SHOT},
            {"action": "stop", "target": "Save", "evidence_id": "E4"},
        ],
    )
    del j["timing_evidence_id"]
    return t


def test_behavior_opt_in():
    validate_journey({}, {})
    with pytest.raises(ValueError, match="Journey"):
        validate_journey({}, task())
    with pytest.raises(ValueError, match="Journey"):
        validate_journey(M, {})
    public = task()
    public["journey"]["steps"][0]["target"] = "https://example.invalid/fiction"
    validate_journey(M, public)
    validate_journey(M, transcript())


@pytest.mark.parametrize(
    "bad",
    [
        {"source": "shared"},
        {"source": "simulated"},
        {"source": "unknown"},
        {"device": "unknown"},
        {"outcome": "safety-stop"},
        {"outcome": "abandoned"},
        {"outcome": "blocked"},
        {"stop": " "},
        {"prediction": ""},
        {"steps": []},
        {"elapsed_ms": True},
        {"elapsed_ms": 3.5},
        {"elapsed_ms": -20},
        {"elapsed_ms": 30},
        {"elapsed_ms": None},
        {"timing_evidence_id": "E1"},
        {"stop": "file:///tmp/buffer"},
        {"prediction": "Bearer abcdefghijklmnop"},
        {"prediction": "https://example.invalid/p?uid=103"},
    ],
)
def test_bad_direct_record(bad):
    t = task()
    t["journey"].update(bad)
    with pytest.raises(ValueError):
        validate_journey(M, t)


@pytest.mark.parametrize(
    "bad",
    [
        {"action": "stop"},
        {"action": "send"},
        {"evidence_id": "E0"},
        {"screenshot": ".persona-swarm/evidence/mobile/../review-1.redacted.png"},
        {"screenshot": ".persona-swarm/evidence/mobile/missing.redacted.png"},
        {"screenshot": "raw.png"},
        {"target": "/review?user=alice"},
        {"target": "https://alice:private@example.invalid/notes"},
        {"target": "test@example.invalid"},
        {"target": "/Users/operator/private"},
        {"target": "Cookie: secret"},
        {"recovery": "Too soon"},
        {"confidence": "certain"},
    ],
)
def test_invalid_observation(bad):
    t = task()
    t["journey"]["steps"][1].update(bad)
    with pytest.raises(ValueError):
        validate_journey(M, t)


def test_secret_scrub_and_unresolved_error():
    t = task()
    t["journey"]["steps"][1]["target"] = "token=private"
    t = clean(t)
    validate_journey(M, t)
    assert t["journey"]["steps"][1]["target"] == "[redacted]"
    del t["journey"]["steps"][2]
    with pytest.raises(ValueError, match="recovery"):
        validate_journey(M, t)
    del t["journey"]["steps"][1]["confidence"]
    with pytest.raises(ValueError, match="confidence"):
        validate_journey(M, t)


def test_shared_cannot_claim_click_time_or_completion():
    for change in [
        {"elapsed_ms": 230, "timing_evidence_id": "E4"},
        {"outcome": "completed"},
        {"outcome": "abandoned"},
    ]:
        t = transcript()
        t["journey"].update(change)
        with pytest.raises(ValueError):
            validate_journey(M, t)
    t = transcript()
    t["journey"]["steps"][0]["action"] = "click"
    with pytest.raises(ValueError):
        validate_journey(M, t)
    for source in ("unknown", "simulated"):
        t = transcript()
        t["journey"].update(source=source, outcome="unknown")
        with pytest.raises(ValueError):
            validate_journey(M, t)
        t["journey"]["steps"] = []
        validate_journey(M, t)


def summarize(tasks):
    agents = []
    for index, t in enumerate(tasks):
        validate_journey(M, t)
        agents.append(
            {"persona_id": f"user-{index}", "status": "complete", "result": {"tasks": [t]}}
        )
    agents.append({"persona_id": "missing", "status": "skipped", "result": None})
    m = {**M, "assignments": [{"scenarios": ["onboarding"]} for _ in agents]}
    result = analyze_behavior(m, agents)
    assert analyze_behavior(m, list(reversed(agents))) == result
    return validate("behavior", result)


def test_shared_clock_in_transcript_is_never_a_measurement():
    summary = summarize([transcript(), transcript()])
    assert (summary["planned"], summary["reported"], summary["missing"]) == (3, 2, 1)
    device = summary["devices"][1]
    assert device["shared"] == device["safety_stops"] == 2
    assert device["clicks"] is device["elapsed_ms"] is device["completed_elapsed_ms"] is None
    assert device["completed"] == device["timed"] == 0


def test_counts_split_direct_stops_from_completion_and_keep_dissent():
    completed = task()
    stopped = deepcopy(completed)
    j = stopped["journey"]
    j.update(outcome="abandoned", stop="Left the editor")
    j["steps"][-1]["action"] = "stop"
    untimed = task()
    del untimed["journey"]["timing_evidence_id"]
    untimed["journey"]["elapsed_ms"] = None
    summary = summarize([completed, stopped, untimed, transcript()])
    mobile = summary["devices"][1]
    assert mobile["direct"] == 3 and mobile["shared"] == 1
    assert mobile["completed"] == 2 and mobile["abandoned"] == 1 and mobile["safety_stops"] == 1
    assert mobile["clicks"] == mobile["errors"] == mobile["friction"] == mobile["recoveries"] == 3
    assert mobile["elapsed_ms"] == 460 and mobile["timed"] == 2
    assert mobile["completed_elapsed_ms"] == 230 and mobile["completed_timed"] == 1
    assert len(summary["contrasts"]) == 2
    dissent, majority = summary["contrasts"]
    assert dissent["minority"] and dissent["persona_ids"] == ["user-1"]
    assert not majority["minority"] and majority["persona_ids"] == ["user-0", "user-2"]


def test_real_zero_is_distinct_from_missing():
    t = task()
    t["journey"].update(steps=t["journey"]["steps"][::3], elapsed_ms=0)
    t["evidence"][-1]["observation"] = "Elapsed 0 ms"
    mobile = summarize([t])["devices"][1]
    assert mobile["clicks"] == mobile["elapsed_ms"] == 0


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def image(extra=b"", width=1, raw=b"\x00\x00\x00\x00"):
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 1, 8, 2, 0, 0, 0))
        + extra
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def test_frozen_png_container():
    validate_png(image())
    validate_png(image(chunk(b"sRGB", b"\x00")))
    for invalid in (
        b"",
        b"<svg/>",
        image()[:-1],
        image() + b"trailer",
        image(width=100000000),
        image(raw=b"\0" * 22222),
        image(raw=b"\xff\x00\x00\x00"),
        image(chunk(b"tEXt", b"Comment\0Private")),
        image(chunk(b"eXIf", b"GPS")),
    ):
        with pytest.raises(ValueError):
            validate_png(invalid)
