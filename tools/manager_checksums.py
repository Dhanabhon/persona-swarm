"""Collect exactly one native preview per requested Tauri bundle format."""

import argparse
import hashlib
import shutil
from pathlib import Path

EXTENSIONS = {"dmg": ".dmg", "nsis": ".exe", "deb": ".deb", "appimage": ".AppImage"}


def collect(bundle, output, formats):
    sources = []
    for kind in formats:
        matches = list((bundle / kind).glob(f"*{EXTENSIONS[kind]}"))
        if len(matches) != 1 or matches[0].is_symlink() or not matches[0].is_file():
            raise ValueError(f"Expected one {kind} installer in {bundle / kind}")
        if not matches[0].stat().st_size:
            raise ValueError(f"Empty installer: {matches[0]}")
        sources.append(matches[0])

    output.mkdir(parents=True)
    with (output / "SHA256SUMS").open("x", encoding="utf8", newline="\n") as checksums:
        for source in sources:
            artifact = shutil.copy2(source, output)
            with Path(artifact).open("rb") as content:
                digest = hashlib.file_digest(content, "sha256").hexdigest()
            checksums.write(f"{digest}  {source.name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundles", help="Comma-separated Tauri bundle formats")
    parser.add_argument(
        "--bundle-dir", type=Path, default=Path("installer/src-tauri/target/release/bundle")
    )
    args = parser.parse_args()
    collect(
        args.bundle_dir,
        Path("build/manager-preview"),
        args.bundles.split(","),
    )
