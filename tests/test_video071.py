"""Synthetic Pocket Pages evidence. No customer media or network calls."""

import json
import shutil
import subprocess
import sys
import wave
from copy import deepcopy

import pytest
from behavior import validate_png
from conftest import REVIEW, choose, cli, response
from handoff import collect, deliver, dispatch
from integrity import audit
from playwright.sync_api import Error, sync_playwright
from runs import begin, finish, running, transition
from storage import ROOT, atomic, read
from swarm import execute
from video import check_task, cues, identifier, load, prepare, verify
from video_tools import executable

CAPTION = "00:00:00,100 --> 00:00:01,500\nPlus ฿99/month. Trial for 7 days."
OK = {"consent": True, "reviewed": True}
MEDIA = pytest.mark.skipif(
    not (executable("ffprobe") and executable("ffmpeg")),
    reason="Optional local FFmpeg suite unavailable",
)


def text(p, body=CAPTION):
    name = "demo.redacted.srt"
    atomic(p.path("evidence", name), "1\n" + body + "\n")
    return name


def bundle(p, body=CAPTION):
    return prepare(p, transcript=text(p, body), **OK)["video"]


def movie(p, ext="mp4", audio=False):
    path = p.path("evidence", "test.redacted." + ext)
    path.parent.mkdir(exist_ok=True)
    args = [
        executable("ffmpeg"),
        "-v",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=96x64:r=7:d=3",
    ]
    if audio:
        args += ["-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=3", "-c:a", "pcm_s16le"]
    args += ["-c:v", "libvpx-vp9" if ext == "webm" else "mpeg4", str(path)]
    subprocess.run(args, check=True, timeout=15)
    return path.name


def test_detection_is_optional(project, monkeypatch):
    p = project
    monkeypatch.setenv("PATH", "")
    assert "video" not in cli(p, "doctor")
    info = cli(p, "doctor", "--video")
    assert info["ok"] and info["video"]["host"] == "unknown"
    assert not info["video"]["can_extract"] and not info["video"]["can_probe"]
    check = subprocess.run(
        [
            sys.executable,
            "-S",
            str(ROOT / "scripts/doctor.py"),
            "--project",
            str(p.root),
            "--video",
            "--video-host",
            "native",
        ],
        check=False,
        capture_output=True,
        timeout=10,
    )
    assert json.loads(check.stdout)["video"]["source"] == "operator"
    name = "demo.redacted.mp4"
    atomic(p.path("evidence", name), "unusable input")
    opts = dict(transcript=text(p), file=name, video_host="frames", **OK)
    assert prepare(p, **opts)["fallback"] == "missing-tools"
    with pytest.raises(ValueError, match="unavailable"):
        prepare(p, level="frames", **opts)
    with pytest.raises(ValueError):
        prepare(p, file=name, video_host="frames", **OK)


def test_cli_transcript_preview(project):
    p = project
    args = ["video", "--transcript", text(p), "--reviewed", "--consent", "--video-host", "native"]
    before = set(p.home.rglob("*"))
    pre = cli(p, *args, "--preview")
    assert pre["fallback"] == "no-clip" and pre["saved"] is False
    assert set(p.home.rglob("*")) == before
    result = cli(p, *args)
    assert result == cli(p, *args)
    key = result["video"]
    assert result["channels"] == ["transcript"]
    assert load(p, key)["duration_source"] == "last-cue"
    preview = cli(p, "quick", "--video", key, "--preview", "--business", "--adaptive")
    assert preview["video"]["channels"] == ["transcript"] and preview["eligible"] == 3
    assert not list(p.path("runs").glob("*"))
    assert "not allowed" in cli(p, "quick", "--video", key, "--evidence", "A.md", ok=False)
    assert "shared" in cli(p, "quick", "--video", key, "--computer-use", ok=False)
    with pytest.raises(ValueError, match="exceeds"):
        prepare(p, transcript=text(p), level="native", **OK)


@pytest.mark.parametrize(
    "bad",
    [
        "bad",
        "01:03.100 --> 00:00.300\noops",
        "00:00.001 --> 00:00.001\nempty",
        "00:00.001 --> 10:00.001\nlong",
        CAPTION + "\n\n" + CAPTION,
        CAPTION + "\nreader@example.org",
        CAPTION + "\nhttps://example.org/?account=123",
        CAPTION + "\n/Users/example/private",
        CAPTION + "\ntoken=abcdef",
        CAPTION + "\x00",
        "00:00.000 --> 00:02.000\n" + "a" * 2049,
    ],
)
def test_invalid_cues(bad):
    with pytest.raises(ValueError):
        cues(bad.encode())


def test_vtt_thai():
    raw = "\ufeffWEBVTT\r\n\r\n00:00.100 --> 00:01.008\r\nสวัสดี\r\nสมุดบันทึก"
    assert cues(raw.encode()) == [{"start_ms": 100, "end_ms": 1008, "text": "สวัสดี สมุดบันทึก"}]


@pytest.mark.parametrize(
    "name",
    [
        "../private.redacted.srt",
        "https://x.invalid/clip.redacted.srt",
        "demo.srt",
        "raw.mp4",
        "file:///etc/clip.redacted.srt",
        "C:\\clip.redacted.vtt",
        "demo.redacted.json",
    ],
)
def test_confined_inputs(project, name):
    with pytest.raises(ValueError, match="basename"):
        prepare(project, transcript=name, **OK)


def test_review_boundary(project):
    p = project
    for key in OK:
        with pytest.raises(ValueError, match="consent"):
            prepare(p, transcript=text(p), **{key: True})
    linked = p.path("evidence", "linked.redacted.vtt")
    linked.hardlink_to(p.path("evidence", text(p)))
    with pytest.raises(ValueError, match="linked"):
        prepare(p, transcript=linked.name, **OK)
    with pytest.raises(ValueError, match="video"):
        begin(p, "quick", evidence=["raw.MP4"])
    with pytest.raises(ValueError, match="video"):
        begin(p, "quick", video="../unexpected")
    with pytest.raises(ValueError, match="video"):
        begin(
            p, "quick", evidence=[".persona-swarm/evidence/video-" + "a" * 64 + "/transcript.json"]
        )


def test_changed_asset_and_manifest(project):
    p = project
    key = bundle(p)
    plan = load(p, key)
    rid = begin(p, "quick", video=key, kind="fixture")["run_id"]
    path = p.path("evidence", key, "transcript.json")
    saved = path.read_bytes()
    atomic(path, "edited")
    with pytest.raises(ValueError, match="Changed video asset"):
        transition(p, rid, "start", "a-001")
    path.write_bytes(saved)
    manifest = running(p, rid)
    manifest["video"]["timeline"][0]["start_ms"] = 84
    atomic(p.run(rid, "manifest.json"), manifest)
    with pytest.raises(ValueError):
        running(p, rid)
    plan["timeline"][0]["start_ms"] = 90
    atomic(path.parent / "video.json", plan)
    with pytest.raises(ValueError, match="Changed video timeline"):
        load(p, key)


@MEDIA
@pytest.mark.parametrize("ext", ["mp4", "webm", "mov"])
def test_real_clip_and_routes(project, ext):
    p = project
    with_audio = ext == "mov"
    file = movie(p, ext, with_audio)
    opts = dict(file=file, transcript=text(p), video_host="audio", **OK)
    out = prepare(p, **opts)
    assert out["level"] == ("audio" if with_audio else "frames")
    assert out["fallback"] == (None if with_audio else "no-audio")
    plan = load(p, out["video"])
    assert identifier(plan) == out["video"]
    frames = [i for i in plan["timeline"] if i["channel"] == "frame"]
    assert [i["start_ms"] for i in frames] == [0, 1000, 2000]
    folder = p.path("evidence", out["video"])
    for i in frames:
        validate_png((folder / plan["assets"][i["asset"]]["name"]).read_bytes())
    if with_audio:
        with wave.open(str(folder / "audio.redacted.wav"), "rb") as wav:
            assert (wav.getnchannels(), wav.getframerate(), wav.getnframes()) == (1, 16000, 48000)
        check_task(
            plan,
            {
                "video_used": ["audio"],
                "evidence": [{"locator": "audio@1-800ms", "observation": "Silence"}],
            },
        )
    else:
        with pytest.raises(ValueError, match="audio track"):
            prepare(p, level="audio", **opts)
    native = prepare(p, file=file, video_host="native", level="native", **OK)
    record = load(p, native["video"])
    assert record["assets"][0]["sha256"] == record["source_sha256"]
    for where in ("native@0-1000ms", "native@2800-3100ms"):
        t = {"video_used": ["native"], "evidence": [{"locator": where, "observation": "Test card"}]}
        if where.startswith("native@0"):
            check_task(record, t)
        else:
            with pytest.raises(ValueError):
                check_task(record, t)
    assert not list(p.path("evidence").glob(".prepare-*"))


@MEDIA
def test_bad_media_no_silent_substitution(project):
    p = project
    opts = dict(
        file=movie(p),
        transcript=text(p, CAPTION.replace("01,500", "05,000")),
        video_host="frames",
        **OK,
    )
    with pytest.raises(ValueError, match="exceeds clip"):
        prepare(p, **opts)
    atomic(p.path("evidence", opts["file"]), "not a clip")
    with pytest.raises(ValueError, match="ffprobe"):
        prepare(p, **opts)
    assert not list(p.path("evidence").glob("video-*"))


def run_video(p, key, baseline=None):
    opts = (
        {"baseline": baseline}
        if baseline
        else {"agents": 1, "scenario_ids": ["concept-validation"], "language": "en"}
    )
    rid = begin(
        p, "retest" if baseline else "custom", kind="fixture", behavioral=True, video=key, **opts
    )["run_id"]
    job = dispatch(p, rid)["dispatch"][0]
    packet = read(p.run(rid, "dispatch", "a-001-1.json"))
    brief = packet["brief"]
    assert "video_used" in brief["anti_bias"]
    assert brief["video"]["timeline"] == [{"locator": "transcript@100-1500ms", "input_index": 0}]
    result = response(brief)
    t = result["tasks"][0]
    loc = t["evidence"][0]["locator"] = t["checks"][0]["locator"] = "transcript@100-1500ms"
    t["video_used"] = ["transcript"]
    t["journey"] = {
        "source": "shared",
        "device": "unknown",
        "outcome": "partial",
        "stop": "End",
        "prediction": "Unknown",
        "elapsed_ms": None,
        "steps": [{"action": "observe", "target": "Plans", "evidence_id": "E1"}],
    }

    def send(worker):
        return deliver(p, rid, job["assignment"], 1, json.dumps(worker))

    for where in ["frame@100ms", "transcript@101-1500ms", "audio@100-200ms"]:
        t["evidence"][0]["locator"] = where
        with pytest.raises(ValueError, match="timestamp"):
            send(result)
    t["evidence"][0]["locator"] = loc
    for change in [
        {"video_used": ["frame"]},
        {"journey": {**t["journey"], "source": "direct"}},
        {"journey": {**t["journey"], "elapsed_ms": 1400}},
    ]:
        with pytest.raises(ValueError):
            send({**result, "tasks": [{**t, **change}]})
    send(result)
    collect(p, rid, [job["assignment"]])
    finish(p, rid, REVIEW)
    return rid


def test_frozen_run_retest_and_regeneration(project):
    p = project
    key = bundle(p)
    rid = run_video(p, key)
    with pytest.raises(ValueError, match="video protocol"):
        begin(p, "retest", kind="fixture", evidence=["B.md"], baseline=rid, behavioral=True)
    new = bundle(p, CAPTION + " Extra terms.")
    second = run_video(p, new, rid)
    assert read(p.run(second, "evaluation.json"))["comparison"]
    original = p.run(rid, "evaluation.json").read_bytes()
    doc = read(p.run(rid, "evaluation.json"))
    invalid = deepcopy(doc)
    invalid["manifest"]["video"]["level"] = "native"
    with pytest.raises(ValueError):
        audit(invalid)
    invalid = deepcopy(doc)
    invalid["manifest"]["video"]["timeline"][0]["end_ms"] = 5000
    with pytest.raises(ValueError):
        verify(invalid["manifest"]["video"])
    shutil.rmtree(p.path("evidence"))
    files = {
        name: p.run(rid, name).read_bytes()
        for name in ["REPORT.md", "SUMMARY.md", "DASHBOARD.html"]
    }
    execute("report", str(p.root), run=rid)
    assert original == p.run(rid, "evaluation.json").read_bytes()
    for name, saved in files.items():
        assert saved == p.run(rid, name).read_bytes()
        assert b"demo.redacted.srt" not in saved
    assert b"Shared video evidence" in files["REPORT.md"]
    assert b"transcript@100-1500ms" in files["REPORT.md"]


def test_offline_dashboard(project):
    p = project
    rid = run_video(p, bundle(p, CAPTION + " Private cue excluded from exports."))
    path = p.run(rid, "DASHBOARD.html")
    assert "Private cue" not in path.read_text(encoding="utf8")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        page.set_default_timeout(3500)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(path.as_uri())
        for lang, title in [("en", "Shared video evidence"), ("th", "หลักฐานวิดีโอร่วม")]:
            if lang == "th":
                page.set_viewport_size({"width": 1280, "height": 900})
                choose(page, "#language", lang)
            box = page.locator("#video")
            assert title in box.inner_text() and "1/1" in box.inner_text()
            box.locator("summary").press("Enter")
            box.locator("details table").wait_for()
            assert "transcript@100-1500ms" in box.inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors
        browser.close()


@pytest.mark.parametrize(
    "mode", ["quick", "standard", "full", "deep", "swarm", "custom", "ux", "pricing", "brand"]
)
def test_video_modes_and_cost_gate(project, mode):
    p = project
    key = bundle(p)
    opts = {"agents": 4} if mode == "custom" else {}
    preview = begin(p, mode, video=key, preview=True, bias="adversarial", token_budget=1, **opts)
    assert preview["reviewers"] == 5 and preview["blocked"]
    assert preview["video"]["channels"] == ["transcript"]
    assert not list(p.path("runs").glob("*"))


@MEDIA
def test_channel_changes_screenshots_and_missing_data(project):
    from analytics import compare
    from video import inputs

    p = project
    package = prepare(p, file=movie(p), transcript=text(p), video_host="frames", **OK)
    clip = load(p, package["video"])
    check_task(clip, {"video_used": [], "evidence": []})
    sample = {"id": "E1", "locator": "frame@0ms", "observation": "Color bars"}
    path = next(f["path"] for f in inputs(clip) if f["path"].endswith("01.redacted.png"))
    step = {"evidence_id": "E1", "screenshot": path}
    task = {
        "video_used": ["frame"],
        "evidence": [sample],
        "journey": {"source": "shared", "elapsed_ms": None, "steps": [step]},
    }
    check_task(clip, task)
    step["screenshot"] = path.replace("01.redacted.png", "02.redacted.png")
    with pytest.raises(ValueError, match="screenshot"):
        check_task(clip, task)
    key = bundle(p)
    rid = run_video(p, key)
    base = read(p.run(rid, "evaluation.json"))
    changed = deepcopy(base)
    changed["manifest"]["video"] = clip
    result = compare(base, changed)
    assert not result["comparable"] and any("Video route" in d for d in result["differences"])
    current = deepcopy(changed)
    current["agents"][0]["result"]["tasks"][0]["video_used"] = ["frame"]
    delta = compare(changed, current)
    assert not delta["comparable"] and any("Cited video" in d for d in delta["differences"])


@MEDIA
def test_variable_timestamps_and_metadata(project):
    # A timestamp-like tag must not influence the showinfo sequence.
    p = project
    file = p.path("evidence", "uneven.redacted.mp4")
    file.parent.mkdir(exist_ok=True)
    subprocess.run(
        [
            executable("ffmpeg"),
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=80x60:r=10:d=3",
            "-vf",
            "select='eq(n,0)+eq(n,13)+eq(n,27)'",
            "-fps_mode",
            "vfr",
            "-c:v",
            "mpeg4",
            "-metadata",
            "comment=pts_time:12345",
            str(file),
        ],
        check=True,
        timeout=15,
    )
    out = prepare(p, file=file.name, video_host="frames", **OK)
    plan = load(p, out["video"])
    assert [t["start_ms"] for t in plan["timeline"]] == [0, 1300, 2700]
    assert not any(f["name"].endswith(".mp4") for f in plan["assets"])


def test_link_and_size_guards(project):
    p = project
    source = p.path("evidence", text(p))
    source.write_bytes(b"x" * (256 * 1024 + 1))
    with pytest.raises(ValueError, match="oversized"):
        prepare(p, transcript=source.name, **OK)
    link = source.with_name("alias.redacted.srt")
    try:
        link.symlink_to(source)
    except OSError:
        pytest.skip("Host does not grant symlink permission")
    with pytest.raises(ValueError, match="symlink"):
        prepare(p, transcript=link.name, **OK)
