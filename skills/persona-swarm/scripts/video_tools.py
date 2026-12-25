"""Optional local media tools. No imports from the installed runtime for doctor."""

import os
import re
import shutil
import subprocess
from pathlib import Path

HOSTS = ("transcript", "frames", "audio", "native")


def executable(tool):
    path = shutil.which(tool)
    if not path or Path(path).parent.resolve() == Path.cwd():
        return None
    if os.name == "nt" and Path(path).suffix.lower() != ".exe":
        return None
    return str(Path(path).absolute())


def invoke(tool, args, *, timeout=60):
    binary = executable(tool)
    if not binary:
        raise ValueError(f"Missing {tool}. Install locally or choose transcript.")
    try:
        result = subprocess.run(
            [binary, *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env={
                k: v for k, v in os.environ.items() if k not in {"FFREPORT", "AV_LOG_FORCE_COLOR"}
            },
            timeout=timeout,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError(
            f"{tool} failed or timed out. Check local media and codec support."
        ) from None
    return result.stdout, result.stderr


def capabilities(host=None):
    versions = {}
    for name in ("ffprobe", "ffmpeg"):
        try:
            output, _ = invoke(name, ["-version"], timeout=5)
            match = re.match(rb"(?:ffmpeg|ffprobe) version ([\w.+-]+)", output)
            versions[name] = match[1].decode("ascii") if match else None
        except ValueError:
            versions[name] = None
    return {
        "tools": versions,
        "host": host or "unknown",
        "source": "operator" if host else "unverified",
        "can_probe": bool(versions["ffprobe"]),
        "can_extract": all(versions.values()),
        "worker_check_required": True,
    }
