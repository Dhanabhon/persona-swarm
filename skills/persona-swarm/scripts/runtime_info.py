"""Standard-library runtime hints. Never infer live tools from installation paths."""

import json
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKERS = {
    "codex": ("CODEX_THREAD_ID", "CODEX_SESSION_ID", "CODEX_SHELL"),
    "claude-code": ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"),
    "gemini-cli": ("GEMINI_CLI",),
    "cursor": ("CURSOR_AGENT", "CURSOR_TRACE_ID"),
    "opencode": ("OPENCODE", "OPENCODE_SESSION_ID"),
    "github-copilot": ("COPILOT_CLI", "COPILOT_SESSION_ID"),
    "antigravity": ("ANTIGRAVITY_AGENT",),
    "windsurf": ("WINDSURF_AGENT",),
    "cline": ("CLINE_TASK_ID",),
    "roo": ("ROO_CODE_TASK_ID",),
}
MANUAL = {"claude-code": ".claude", "cline": ".cline", "roo": ".roo"}


def configure_streams():
    for stream, encoding in [
        (sys.stdin, "utf-8-sig"),
        (sys.stdout, "utf-8"),
        (sys.stderr, "utf-8"),
    ]:
        if hasattr(stream, "reconfigure") and stream.encoding.lower().replace("_", "-") != encoding:
            try:
                stream.reconfigure(encoding=encoding)
            except (ValueError, OSError):
                # Embedding applications may already have read from the stream.
                pass


def detect(requested="auto", env=None):
    env = os.environ if env is None else env
    matches = [
        name
        for name, keys in MARKERS.items()
        if any(env.get(k) not in (None, "", "0", "false") for k in keys)
    ]
    if requested != "auto":
        name, source = requested, "operator"
    elif len(matches) == 1:
        name, source = matches[0], "environment"
    else:
        name, source = "unknown", "ambiguous" if matches else "none"
    return {"name": name, "source": source, "candidates": matches}


def linked(path):
    if path.is_symlink():
        return True
    if os.name == "nt" and path.exists():
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def local_python(project):
    return (
        project
        / ".persona-swarm"
        / ".venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )


def manager_runtime(skill=ROOT, home=None):
    """Report interpreter provenance only. Never launch a path from a record."""
    home = Path.home() if home is None else home
    folders = {".agents": "codex", ".claude": "claude-code", ".cursor": "cursor"}
    for folder, agent in folders.items():
        if skill != home / folder / "skills/persona-swarm":
            continue
        marker = skill / "manager-runtime.json"
        if any(linked(p) for p in (home / folder, skill.parent, skill, marker)):
            return None
        if not marker.exists():
            return None
        try:
            if not marker.is_file() or marker.stat().st_size > 16384:
                raise ValueError
            record = json.loads(marker.read_text(encoding="utf8"))
            python = Path(record["python"])
            if (
                record["agent"] != agent
                or not isinstance(record["bundled"], bool)
                or not isinstance(record["version"], str)
                or not record["version"]
                or not python.is_absolute()
                or ".." in python.parts
                or "\0" in str(python)
            ):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            return {"state": "invalid"}
        return {
            "state": "active" if python == Path(sys.executable) else "different_python",
            "agent": agent,
            "version": record["version"],
            "bundled": record["bundled"],
        }
    return None
