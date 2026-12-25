"""Prepare and audit an opt-in shared video evidence bundle."""

import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from behavior import _check_text
from storage import atomic, clean, confined, digest, read, require, validate
from video_media import MAX_FRAMES, MAX_MS, extract, probe
from video_tools import HOSTS, capabilities

MEDIA = {".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v", ".wav", ".mp3", ".srt", ".vtt"}
BUNDLE = re.compile(r"video-[a-f0-9]{64}")
TIME = re.compile(r"(?:(\d{2}):)?([0-5]\d):([0-5]\d)[.,](\d{3})")


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source(p, name, suffixes, limit):
    require(
        re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.redacted\.[a-z0-9]+", name)
        and Path(name).suffix in suffixes
        and clean(name) == name,
        "Use a reviewed basename such as demo.redacted.mp4 or demo.redacted.vtt under evidence",
    )
    path = p.path("evidence", name)
    require(
        path.is_file() and path.stat().st_nlink == 1 and 0 < path.stat().st_size <= limit,
        "Missing, linked, empty or oversized video input",
    )
    return path


def milliseconds(value):
    m = TIME.fullmatch(value)
    require(m, "Use HH:MM:SS.mmm timestamps")
    h, minute, second, ms = (int(n or 0) for n in m.groups())
    return ((h * 60 + minute) * 60 + second) * 1000 + ms


def cues(raw):
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    parts = re.split(r"\n[ \t]*\n", text)
    if parts[0] == "WEBVTT":
        parts.pop(0)
    require(0 < len(parts) <= 500, "Supply 1 to 500 timed cues")
    result = []
    for block in parts:
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        require(
            len(lines) >= 2 and lines[0].count(" --> ") == 1, "Use plain timed SRT or WebVTT cues"
        )
        start, end = map(milliseconds, lines[0].split(" --> "))
        body = " ".join(lines[1:]).strip()
        require(
            body
            and len(body) <= 2048
            and body.isprintable()
            and "-->" not in body
            and 0 <= start < end <= MAX_MS
            and (not result or start >= result[-1]["end_ms"]),
            "Empty, overlapping, oversized or invalid transcript cue",
        )
        _check_text([body])
        result.append({"start_ms": start, "end_ms": end, "text": body})
    return result


def route(host, requested, clip, transcript):
    require(host in HOSTS and requested in ("auto", *HOSTS), "Unknown video capability")
    level = host if requested == "auto" else requested
    # Native playback alone does not prove that a host can open images or WAV files.
    require(
        level in {host, "transcript"} or (host == "audio" and level == "frames"),
        "Requested level exceeds the checked video host capabilities",
    )
    reason = None
    if level != "transcript":
        if not clip:
            reason = "no-clip"
        else:
            tools = capabilities(host)
            if not tools["can_probe" if level == "native" else "can_extract"]:
                reason = "missing-tools"
        if reason:
            require(
                requested == "auto" and transcript,
                "Video route unavailable. Check the clip and local tools or supply a transcript.",
            )
            level = "transcript"
    if level == "transcript":
        require(transcript, "Transcript route requires --transcript. Check --video-host for media.")
    return level, reason


def identifier(video):
    return "video-" + digest(json.dumps(video, sort_keys=True))


def locator(item):
    start, end = item["start_ms"], item["end_ms"]
    return f"{item['channel']}@{start}" + (f"-{end}" if end != start else "") + "ms"


def prepare(
    p,
    *,
    file=None,
    transcript=None,
    video_host="transcript",
    level="auto",
    consent=False,
    reviewed=False,
    preview=False,
):
    require(consent and reviewed, "Confirm consent and de-identification with --consent --reviewed")
    require(file or transcript, "Supply --file or --transcript")
    clip = source(p, file, {".mp4", ".webm", ".mov"}, 128 * 1024**2) if file else None
    raw = source(p, transcript, {".vtt", ".srt"}, 256 * 1024).read_bytes() if transcript else None
    rows = cues(raw) if raw else []
    selected, reason = route(video_host, level, clip, rows)
    duration = rows[-1]["end_ms"] if rows else 0
    has_audio = None
    fingerprint = None
    if selected != "transcript":
        fingerprint = file_digest(clip)
        duration, has_audio = probe(clip)
        require(not rows or rows[-1]["end_ms"] <= duration, "Cue exceeds clip duration")
        if selected == "audio" and not has_audio:
            require(level == "auto", "Requested audio track is missing")
            selected, reason = "frames", "no-audio"
    plan = {
        "protocol": 1,
        "consent": True,
        "reviewed": True,
        "requested": level,
        "host": video_host,
        "level": selected,
        "duration_ms": duration,
        "duration_source": "container" if fingerprint else "last-cue",
        "audio_stream": has_audio,
        "source_sha256": fingerprint,
        "transcript_sha256": digest(raw) if raw else None,
        "fallback": reason,
    }
    if preview:
        return {**plan, "preview": True, "cues": len(rows), "saved": False}
    assets = []
    timeline = []

    def asset(path):
        assets.append({"name": path.name, "sha256": file_digest(path)})
        return len(assets) - 1

    def event(channel, index, start, end):
        timeline.append({"channel": channel, "asset": index, "start_ms": start, "end_ms": end})

    base = p.path("evidence")
    with tempfile.TemporaryDirectory(dir=base, prefix=".prepare-") as tmp:
        stage = Path(tmp)
        if rows:
            out = stage / "transcript.json"
            atomic(out, rows)
            index = asset(out)
            for row in rows:
                event("transcript", index, row["start_ms"], row["end_ms"])
        if selected in ("frames", "audio"):
            frames, track = extract(clip, stage, duration, selected == "audio")
            for at, image in frames:
                event("frame", asset(image), at, at)
            if track:
                end, out = track
                event("audio", asset(out), 0, end)
        elif selected == "native":
            out = stage / ("clip.redacted" + clip.suffix)
            shutil.copyfile(clip, out)
            index = asset(out)
            event("native", index, 0, duration)
            if has_audio:
                event("audio", index, 0, duration)
        if fingerprint:
            require(file_digest(clip) == fingerprint, "Clip changed during preparation")
        plan.update(assets=assets, timeline=sorted(timeline, key=order))
        verify(plan)
        key = identifier(plan)
        target = p.path("evidence", key)
        atomic(stage / "video.json", plan)
        if not target.exists():
            stage.rename(target)
        load(p, key)
    return {
        "video": key,
        "level": selected,
        "fallback": reason,
        "duration_ms": duration,
        "channels": channels(plan),
        "events": len(timeline),
        "saved": True,
    }


def order(item):
    return item["start_ms"], item["channel"]


def channels(plan):
    return sorted({i["channel"] for i in plan["timeline"]})


def protocol(plan):
    if plan:
        return plan["protocol"], plan["level"], channels(plan)


def verify(plan):
    validate("video", plan)
    level = plan["level"]
    events = plan["timeline"]
    duration = plan["duration_ms"]
    assets = plan["assets"]
    require(
        level == plan["host"]
        or level == "transcript"
        or (level == "frames" and plan["host"] == "audio"),
        "Invalid host capability",
    )
    require(plan["requested"] in ("auto", level), "Explicit video level changed")
    fallback = plan["fallback"]
    require(
        (fallback is None and (plan["requested"] != "auto" or level == plan["host"]))
        or (
            plan["requested"] == "auto"
            and level != plan["host"]
            and (
                (fallback == "no-audio" and level == "frames" and plan["audio_stream"] is False)
                or (level == "transcript" and fallback in {"missing-tools", "no-clip"})
            )
        ),
        "Inconsistent video fallback",
    )
    require(
        (plan["duration_source"] == "container")
        == bool(plan["source_sha256"])
        == (level != "transcript")
        and (plan["audio_stream"] is None) == (level == "transcript"),
        "Invalid media provenance",
    )
    expected = {"transcript"} if plan["transcript_sha256"] else set()
    if level != "transcript":
        expected.add("native" if level == "native" else "frame")
    if level == "audio" or (level == "native" and plan["audio_stream"]):
        require(plan["audio_stream"], "Missing audio stream")
        expected.add("audio")
    require(
        set(channels(plan)) == expected and events == sorted(events, key=order),
        "Invalid video channels or order",
    )
    require(
        len({a["name"] for a in assets}) == len(assets)
        and {i["asset"] for i in events} == set(range(len(assets))),
        "Invalid video assets",
    )
    last = {}
    frame_count = 0
    for item in events:
        ch = item["channel"]
        start, end = item["start_ms"], item["end_ms"]
        a = assets[item["asset"]]
        name = a["name"]
        require(start <= end <= duration and (start == end) == (ch == "frame"), "Invalid timestamp")
        if ch == "transcript":
            require(name == "transcript.json" and start >= last.get(ch, 0), "Invalid cue range")
        elif ch == "frame":
            frame_count += 1
            require(
                frame_count <= MAX_FRAMES
                and name == f"frame-{frame_count:02}.redacted.png"
                and last.get(ch, -1) < start < duration,
                "Invalid frame timestamp",
            )
        else:
            require(ch not in last and start == 0, "Invalid track range")
            if level == "native":
                require(
                    name.startswith("clip.redacted.")
                    and a["sha256"] == plan["source_sha256"]
                    and end == duration,
                    "Invalid native video",
                )
            else:
                require(name == "audio.redacted.wav", "Invalid audio asset")
        last[ch] = end
    require(sum(x["channel"] == "transcript" for x in events) <= 500, "Too many transcript cues")
    if level == "transcript":
        require(last.get("transcript") == duration, "Missing cue duration")


def inputs(plan):
    key = identifier(plan)
    return [
        {"path": f".persona-swarm/evidence/{key}/{a['name']}", "sha256": a["sha256"]}
        for a in plan["assets"]
    ]


def load(p, key):
    require(BUNDLE.fullmatch(key), "Use the video ID returned by video")
    path = p.path("evidence", key, "video.json")
    require(path.is_file() and path.stat().st_size <= 256 * 1024, "Missing video bundle")
    plan = read(path)
    verify(plan)
    require(identifier(plan) == key, "Changed video timeline")
    for item in inputs(plan):
        path = confined(p.root, item["path"])
        require(
            path.is_file()
            and path.stat().st_nlink == 1
            and path.stat().st_size <= 128 * 1024**2
            and file_digest(path) == item["sha256"],
            "Changed video asset",
        )
    return plan


def verify_manifest(m):
    if "video" in m:
        plan = m["video"]
        verify(plan)
        require(
            m["version"] in ("0.7.1", "0.7.2")
            and m["inputs"] == inputs(plan)
            and not m.get("direct_browser")
            and m.get("execution", {}).get("mode", "evidence") == "evidence",
            "Video requires shared evidence",
        )
    elif m["version"] in ("0.7.1", "0.7.2"):
        require(not any(is_media(x["path"]) for x in m["inputs"]), "Use the video route for media")


def is_media(name):
    path = Path(name)
    return path.suffix.lower() in MEDIA or any(
        BUNDLE.fullmatch(part.lower()) for part in path.parts
    )


def check_task(plan, task):
    require(("video_used" in task) == bool(plan), "Supply video_used only for video tasks")
    if not plan:
        return
    journey = task.get("journey")
    if journey:
        require(
            journey["source"] in ("shared", "unknown") and journey["elapsed_ms"] is None,
            "Video is shared evidence without personal timing",
        )
    cited = set()
    fixed = {
        locator(row): row for row in plan["timeline"] if row["channel"] in ("transcript", "frame")
    }
    tracks = {
        row["channel"]: row["end_ms"]
        for row in plan["timeline"]
        if row["channel"] in ("native", "audio")
    }
    for item in task["evidence"]:
        _check_text([item["observation"]])
        loc = item["locator"]
        if loc in fixed:
            cited.add(fixed[loc]["channel"])
        else:
            match = re.fullmatch(r"(audio|native)@(\d{1,6})-(\d{1,6})ms", loc)
            require(
                match and int(match[2]) < int(match[3]) <= tracks.get(match[1], 0),
                "Cite an available video channel and exact timestamp or valid track range",
            )
            cited.add(match[1])
    require(cited == set(task["video_used"]), "video_used must match cited video channels")
    if journey:
        evidence = {item["id"]: item["locator"] for item in task["evidence"]}
        files = inputs(plan)
        screenshots = {
            locator(row): files[row["asset"]]["path"]
            for row in plan["timeline"]
            if row["channel"] == "frame"
        }
        for step in journey["steps"]:
            if "screenshot" in step:
                require(
                    screenshots.get(evidence.get(step["evidence_id"])) == step["screenshot"],
                    "Match the screenshot to its cited video frame",
                )
