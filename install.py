"""Copy just the self-contained skill into one selected project."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "skills" / "persona-swarm" / "scripts"))
from runtime_info import MANUAL, MARKERS, configure_streams, linked


def install(project, runtime="codex"):
    project = project.resolve(strict=True)
    destination = project / MANUAL.get(runtime, ".agents") / "skills" / "persona-swarm"
    for folder in (destination.parent.parent, destination.parent, destination):
        if linked(folder) or not folder.resolve().is_relative_to(project):
            raise ValueError(f"Choose a project without links at {folder}")
    source = REPO / "skills" / "persona-swarm"
    if destination.is_relative_to(source):
        raise ValueError("Choose a target outside the distributable skill")
    if destination.exists():
        raise FileExistsError(f"Existing skill preserved at {destination}")
    return shutil.copytree(
        source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    )


def demo(project, example, runtime="codex"):
    """Populate only an empty demo directory. Keep the operator notes outside it."""
    if any(project.iterdir()):
        raise ValueError("--example needs an empty directory. Existing files preserved")
    skill = install(project, runtime)
    state = project / ".persona-swarm"
    state.mkdir(mode=0o700)
    for name in ("config.yaml", "product.md", "brand.md", "A.md", "B.md", "offers.json"):
        source = REPO / "examples" / example / name
        if source.is_file():
            target = state if name in {"config.yaml", "product.md", "brand.md"} else project
            shutil.copyfile(source, target / name)
    subprocess.run(
        [sys.executable, str(skill / "scripts/swarm.py"), "init", "--project", str(project)],
        check=True,
    )
    return skill


if __name__ == "__main__":
    configure_streams()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--runtime", choices=sorted(MARKERS), default="codex")
    parser.add_argument("--example", choices=["saas", "e-commerce", "mobile-app", "landing-page"])
    args = parser.parse_args()
    try:
        print(
            demo(args.project, args.example, args.runtime)
            if args.example
            else install(args.project, args.runtime)
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
