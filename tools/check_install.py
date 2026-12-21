"""Opt-in release smoke test. Run npx in disposable, project-scoped directories."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "skills" / "persona-swarm"
sys.path.insert(0, str(SOURCE / "scripts"))
from runtime_info import MARKERS


def package(root):
    return {
        file.relative_to(root): file.read_bytes()
        for file in root.rglob("*")
        if file.is_file() and "__pycache__" not in file.parts and file.name != ".DS_Store"
    }


def verify(source, runtime, setup):
    npx = shutil.which("npx")
    if not npx:
        raise SystemExit("Install Node.js with npx first.")
    with tempfile.TemporaryDirectory(prefix="persona-swarm-") as folder:
        project = Path(folder)
        subprocess.run(
            [
                npx,
                "-y",
                "skills@1.12.1",
                "add",
                source,
                "--skill",
                "persona-swarm",
                "--project",
                "--agent",
                runtime,
                "--yes",
                "--no-config",
                "--quiet",
            ],
            cwd=project,
            env={**os.environ, "DISABLE_TELEMETRY": "1"},
            check=True,
            timeout=120,
        )
        skill = (
            project
            / (".claude" if runtime == "claude-code" else ".agents")
            / "skills"
            / "persona-swarm"
        )
        if package(skill) != package(SOURCE):
            raise RuntimeError(f"Incomplete or changed skill for {runtime}")
        python = sys.executable
        if setup:
            subprocess.run(
                [python, str(skill / "scripts/setup_runtime.py"), "--project", str(project)],
                cwd=project,
                check=True,
            )
            python = str(
                project
                / ".persona-swarm"
                / ".venv"
                / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            )
        cli = str(skill / "scripts/swarm.py")
        for args in [
            ["doctor", "--runtime", runtime],
            ["init", "--preset", "landing-page"],
            ["generate", "--mode", "swarm"],
        ]:
            output = subprocess.check_output(
                [python, cli, *args, "--project", str(project)], cwd=project.parent
            )
            result = json.loads(output)
            if args[0] == "doctor" and (not result["ok"] or result["native"]["tool"] != "unknown"):
                raise RuntimeError("Unexpected doctor result")
            if args[0] == "generate" and len({p["id"] for p in result}) != 100:
                raise RuntimeError("Expected 100 profiles")
        print(
            f"PASS {runtime} · package bytes, doctor, init, generate · no model calls", flush=True
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--github", action="store_true", help="Compare the public repository with this checkout"
    )
    parser.add_argument("--runtime", choices=sorted(MARKERS))
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Also install dependencies into each disposable project",
    )
    args = parser.parse_args()
    for runtime in [args.runtime] if args.runtime else MARKERS:
        verify("Dhanabhon/persona-swarm" if args.github else str(REPO), runtime, args.setup)
