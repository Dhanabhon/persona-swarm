"""Materialize only a single allowed video window for operator-mediated transfer."""

import os
import shutil
import tempfile
import wave
from pathlib import Path

from storage import read, require
from video import file_digest, locator
from video_media import source_args
from video_tools import invoke


def cut(source, out, left, right, audio):
    if source.suffix == ".wav":
        with wave.open(str(source), "rb") as src, wave.open(str(out), "wb") as dst:
            dst.setparams(src.getparams())
            src.setpos(left * 16)
            dst.writeframes(src.readframes((right - left) * 16))
        return
    # Decode and trim both streams by presentation time. Stream copying can include
    # previous keyframes, future reference pictures, subtitles or global metadata.
    bounds = f"start={left / 1000}:end={right / 1000}"
    args = [
        "-hide_banner",
        "-nostdin",
        "-xerror",
        "-threads",
        "1",
        *source_args(source),
        "-map",
        "0:v:0",
        "-vf",
        f"trim={bounds},setpts=PTS-STARTPTS",
        "-c:v",
        "mpeg4",
        "-q:v",
        "2",
        "-threads",
        "1",
        "-fps_mode",
        "vfr",
    ]
    if audio:
        args.extend(["-map", "0:a:0", "-af", f"atrim={bounds},asetpts=PTS-STARTPTS", "-c:a", "aac"])
    invoke(
        "ffmpeg",
        [
            *args,
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-abort_on",
            "empty_output_stream",
            str(out),
        ],
    )


def items(p, m, attempt, index, step):
    clip = m["video"]
    events = {locator(row): row for row in clip["timeline"]}
    tracks = {
        row["channel"]: row for row in events.values() if row["channel"] in ("audio", "native")
    }
    cues = {}
    result = []
    files = {}
    for loc in step["locators"]:
        channel = loc.split("@")[0]
        event = tracks.get(channel) or events[loc]
        source = p.root / m["inputs"][event["asset"]]["path"]
        if channel == "transcript":
            if not cues:
                cues = {c["start_ms"]: c for c in read(source)}
            cue = cues[event["start_ms"]]
            result.append({"locator": loc, "text": cue["text"]})
            continue
        if source not in files:
            name = "window.redacted.mp4" if clip["level"] == "native" else source.name
            path = p.run(m["run_id"], "windows", attempt, str(index), name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                out = Path(tmp) / name
                if channel == "frame":
                    shutil.copyfile(source, out)
                else:
                    cut(source, out, step["start_ms"], step["end_ms"], clip["audio_stream"])
                require(out.stat().st_size > 0, "Empty video window")
                os.replace(out, path)
            files[source] = {
                "file": path.relative_to(p.root).as_posix(),
                "sha256": file_digest(path),
            }
        result.append({"locator": loc, **files[source]})
    return result
