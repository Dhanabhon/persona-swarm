"""Read bounded local containers and emit sampled frames and optional mono PCM."""

import json
import math
import re
import struct
import wave
import zlib

from behavior import validate_png
from storage import require
from video_tools import invoke

MAX_MS = 600_000
MAX_FRAMES = 24


def source_args(path):
    # Force a single local container. Never auto-detect a playlist or a URL.
    fmt = "matroska" if path.suffix == ".webm" else "mov"
    return ["-protocol_whitelist", "file", "-f", fmt, "-i", str(path)]


def probe(path):
    data, _ = invoke(
        "ffprobe",
        [
            "-v",
            "error",
            "-of",
            "json",
            "-show_entries",
            "format=duration:stream=codec_type,width,height:stream_disposition=attached_pic",
            *source_args(path),
        ],
        timeout=15,
    )
    try:
        info = json.loads(data)
        duration = math.ceil(float(info["format"]["duration"]) * 1000)
        videos = [s for s in info["streams"] if s["codec_type"] == "video"]
        audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
        width, height = videos[0]["width"], videos[0]["height"]
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        raise ValueError("A local video track and a finite duration are required") from None
    require(
        0 < duration <= MAX_MS and 0 < width * height <= 16_000_000,
        "Use a clip up to ten minutes and 16 megapixels",
    )
    require(
        len(videos) == 1
        and len(audio) <= 1
        and len(info["streams"]) == 1 + len(audio)
        and not videos[0].get("disposition", {}).get("attached_pic"),
        "Supply one video and at most one audio track. Remove extra tracks.",
    )
    return duration, bool(audio)


def png(raw):
    # FFmpeg outputs a single PPM header and 8-bit RGB samples. Encode only pixels.
    m = re.match(rb"P6\n(\d+) (\d+)\n255\n", raw)
    require(m, "Unexpected decoded frame")
    w, h = int(m[1]), int(m[2])
    stride = w * 3
    pixels = raw[m.end() :]
    require(w and h and len(pixels) == stride * h and max(w, h) <= 960, "Invalid frame size")

    def chunk(name, body):
        return (
            struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
        )

    rows = b"".join(b"\0" + pixels[i : i + stride] for i in range(0, len(pixels), stride))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
    validate_png(data)
    return data


def extract(path, directory, duration, audio):
    # Select real source frames. Do not duplicate a frame or assign the target seek time.
    step = max(1, duration / (1000 * MAX_FRAMES))
    vf = (
        f"select='isnan(prev_selected_t)+gte(t-prev_selected_t,{step})',"
        "scale='min(960,iw)':'min(960,ih)':force_original_aspect_ratio=decrease,"
        "format=rgb24,showinfo"
    )
    common = ["-hide_banner", "-nostdin", "-xerror", "-threads", "1", *source_args(path)]
    _, stderr = invoke(
        "ffmpeg",
        [
            *common,
            "-map",
            "0:v:0",
            "-vf",
            vf,
            "-an",
            "-fps_mode",
            "passthrough",
            "-frames:v",
            str(MAX_FRAMES),
            "-c:v",
            "ppm",
            "-f",
            "image2",
            str(directory).replace("%", "%%") + "/sample-%02d.ppm",
        ],
    )
    stamps = re.findall(
        rb"\[Parsed_showinfo_\d+ @ [^\]]+\]\s+n:\s*(\d+)\s+pts:\s*-?\d+\s+pts_time:\s*([-+\d.eE]+)",
        stderr,
    )
    pts = [round(float(t) * 1000) for _, t in stamps]
    files = sorted(directory.glob("sample-*.ppm"))
    require(
        0 < len(files) <= len(pts)
        and len(files) <= MAX_FRAMES
        and all(int(n) == i for i, (n, _) in enumerate(stamps)),
        "Cannot verify sample timestamps",
    )
    frames = []
    for i, (file, at) in enumerate(zip(files, pts, strict=False), 1):
        require(0 <= at < duration and (i == 1 or at > frames[-1][0]), "Unordered sample timestamp")
        output = directory / f"frame-{i:02}.redacted.png"
        output.write_bytes(png(file.read_bytes()))
        file.unlink()
        frames.append((at, output))
    track = None
    if audio:
        data, _ = invoke(
            "ffmpeg",
            [
                *common,
                "-v",
                "error",
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                "1",
                "-af",
                "aresample=16000:async=1:first_pts=0",
                "-ar",
                "16000",
                "-t",
                str(duration / 1000),
                "-f",
                "s16le",
                "pipe:1",
            ],
        )
        require(0 < len(data) <= duration * 32 and len(data) % 2 == 0, "Invalid decoded audio")
        output = directory / "audio.redacted.wav"
        with wave.open(str(output), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            wav.writeframes(data)
        track = (math.ceil(len(data) / 32), output)
    return frames, track
