"""Diagnose a project without starting workers, installing packages or writing run data."""

import sys

# A direct CLI invocation must not add import caches to the managed skill.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import json
from importlib import metadata
from pathlib import Path

from runtime_info import MARKERS, ROOT, configure_streams, detect, local_python, manager_runtime
from video_tools import HOSTS, capabilities


def add_flags(parser):
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--runtime", choices=["auto", *MARKERS], default="auto")
    parser.add_argument(
        "--native",
        choices=["available", "unavailable", "unknown"],
        default="unknown",
        help="Current operator observation of an isolated subagent tool",
    )
    parser.add_argument("--slots", type=int, help="Free native worker slots excluding the operator")
    parser.add_argument(
        "--screen-control",
        choices=["available", "unavailable", "unknown"],
        default="unknown",
        help="Operator observation, never grants product access",
    )
    parser.add_argument("--screen-slots", type=int, help="Currently isolated surfaces")
    parser.add_argument("--video", action="store_true", help="Probe optional local media tools")
    parser.add_argument("--video-host", choices=HOSTS, help="Operator-checked host capability")
    return parser


def diagnose(
    project,
    runtime="auto",
    native="unknown",
    slots=None,
    screen_control="unknown",
    screen_slots=None,
    video=False,
    video_host=None,
):
    if screen_slots is not None and (screen_slots < 0 or screen_control != "available"):
        raise ValueError("Use --screen-slots with --screen-control available")
    if slots is not None and (slots < 0 or native != "available"):
        raise ValueError("Use --slots with --native available and a non-negative free slot count.")
    project = project.expanduser().resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Choose an existing project directory.")
    issues = []
    packages = {}
    if sys.version_info < (3, 11):  # noqa: UP036 - runs before installation
        issues.append("Use Python 3.11 or newer.")
    for spec in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        name, version = spec.split("==")
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            actual = None
        packages[name] = actual
        if actual != version:
            issues.append(f"Install {spec} in the selected virtual environment.")
    for leaf in (
        "SKILL.md",
        "scripts/swarm.py",
        "scripts/handoff.py",
        "scripts/control.py",
        "scripts/video.py",
        "scripts/video_tools.py",
        "scripts/video_media.py",
        "schemas/video.schema.json",
        "references/video.md",
        "scripts/sessions.py",
        "schemas/session.schema.json",
        "schemas/execution.schema.json",
        "schemas/probe.schema.json",
        "references/orchestration.md",
        "assets/templates/dashboard.html",
        "assets/fonts/latin.woff2",
        "assets/fonts/thai.woff2",
        "assets/fonts/OFL.txt",
        "schemas/manifest.schema.json",
    ):
        if not (ROOT / leaf).is_file():
            issues.append(f"Missing {leaf}. Reinstall the entire skill.")
    status = "unchecked"
    limit = None
    missing = []
    if not issues:
        try:
            from profiles import DEFAULTS, brief, config, preset
            from storage import Project, validators

            validators()
            for name in (
                "mobile-app",
                "saas",
                "e-commerce",
                "enterprise",
                "physical-product",
                "landing-page",
            ):
                preset(name)
            target = Project(project)
            limit = DEFAULTS["evaluation"]["max_concurrent_agents"]
            if not target.path("config.yaml").exists():
                status = "needs_init"
            else:
                status = "invalid"
                settings = config(target)
                limit = settings["evaluation"]["max_concurrent_agents"]
                missing = [name + ".md" for name in ("product", "brand") if not brief(target, name)]
                status = "needs_product" if "product.md" in missing else "configured"
        except (ImportError, ValueError, OSError, KeyError, TypeError) as error:
            issues.append(f"Check skill resources and project configuration. {error}")
    manager = manager_runtime()
    if manager and manager["state"] == "invalid":
        issues.append("Invalid Manager runtime record. Check the installed copy in Manager.")
    if native == "unavailable":
        capacity = 0
    elif slots is not None and limit is not None:
        capacity = min(limit, slots)
    else:
        capacity = None
    return {
        **({"video": capabilities(video_host)} if video or video_host else {}),
        **({"manager": manager} if manager else {}),
        "ok": not issues,
        "runtime": detect(runtime),
        "python": sys.executable,
        "packages": packages,
        "local_interpreter_exists": local_python(project).is_file(),
        "skill": str(ROOT),
        "project_state": status,
        "missing_briefs": missing,
        "native": {
            "tool": native,
            "source": "operator" if native != "unknown" else "unverified",
            "free_slots": slots,
            "configured_limit": limit,
            "capacity": capacity,
        },
        "computer_use": {
            "host": screen_control,
            "source": "operator" if screen_control != "unknown" else "unverified",
            "isolated_slots": screen_slots,
            "candidate_capacity": min(screen_slots or 0, capacity or 0)
            if not issues and status == "configured"
            else 0,
            "worker_check_required": True,
        },
        "ready_for_native_dispatch": not issues and status == "configured" and bool(capacity),
        "issues": issues,
    }


def main(argv=None):
    configure_streams()
    parser = add_flags(argparse.ArgumentParser(description=__doc__))
    try:
        result = diagnose(**vars(parser.parse_args(argv)))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
