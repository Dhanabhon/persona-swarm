"""Stage the bilingual manual and only the public assets it needs."""

from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "guide": (
        "index.html",
        "robot.svg",
        "style.css",
        "guide.js",
        "start.js",
        "manager.js",
        "cases.js",
        "validation.js",
        "reference.js",
    ),
    "docs/assets": ("persona-swarm.jpg", "pocket-pages-scores.png", "pocket-pages-retest.png"),
    "skills/persona-swarm/assets/fonts": ("latin.woff2", "thai.woff2", "OFL.txt"),
}


def build(destination):
    for folder, names in FILES.items():
        target = destination if folder == "guide" else destination / "assets"
        target.mkdir(exist_ok=True, parents=True)
        for name in names:
            source = ROOT / folder / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Missing public file or symlink: {source}")
            copyfile(source, target / name)


if __name__ == "__main__":
    build(ROOT / "build/guide")
