"""Create a new project-local Python environment for the installed skill."""

import sys

# A direct CLI invocation must not add import caches to the managed skill.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import os
import subprocess
import venv
from pathlib import Path

from runtime_info import ROOT, configure_streams, linked, local_python


def setup(project):
    if sys.version_info < (3, 11):  # noqa: UP036 - runs before installation
        raise ValueError("Use Python 3.11 or newer.")
    project = project.expanduser().resolve(strict=True)
    home = project / ".persona-swarm"
    if not project.is_dir() or linked(home):
        raise ValueError("Choose an existing project with a local .persona-swarm directory.")
    home.mkdir(mode=0o700, exist_ok=True)
    ignore = home / ".gitignore"
    if linked(ignore):
        raise ValueError("Refusing a linked ignore file.")
    if not ignore.exists():
        with ignore.open("x", encoding="utf-8") as f:
            f.write("*\n!.gitignore\n")
    target = home / ".venv"
    if linked(target) or target.exists():
        raise ValueError(
            "Existing .persona-swarm/.venv preserved. Use its interpreter if trusted or install requirements.txt in a fresh virtual environment."
        )
    target.mkdir(mode=0o700)
    # Match python -m venv. Some Unix builds need the interpreter linked to its libraries.
    venv.EnvBuilder(with_pip=True, symlinks=os.name != "nt").create(target)
    python = local_python(project)
    subprocess.run(
        [
            str(python),
            "-I",
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            str(ROOT / "requirements.txt"),
        ],
        check=True,
    )
    print(f"Persona Swarm interpreter: {python}")


if __name__ == "__main__":
    configure_streams()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    try:
        setup(parser.parse_args().project)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
