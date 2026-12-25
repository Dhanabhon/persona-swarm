"""Stage a native, relocatable Manager payload. No system Python packages are installed.

Build on the target OS. Intel Macs can also stage Apple Silicon without running
any ARM code. The default skill snapshot is the committed HEAD,
so an unrelated local edit, project directory or history cannot enter a package.
"""

import argparse
import hashlib
import io
import json
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LOCKS = ROOT / "installer/runtime"
TAURI = ROOT / "installer/src-tauri"
RESOURCES = TAURI / "resources"
CACHE = ROOT / "build/installer-cache"


def host_target():
    arch = {"amd64": "x86_64", "arm64": "aarch64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    system = {"darwin": "apple-darwin", "linux": "unknown-linux-gnu", "win32": "pc-windows-msvc"}
    if sys.platform not in system:
        raise ValueError(f"Unsupported OS: {sys.platform}")
    return f"{arch}-{system[sys.platform]}"


def sha256(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def fetch(cache, name, url, expected, offline):
    path = cache / name
    if path.is_symlink():
        raise ValueError(f"Unexpected cache link: {path}")
    if not path.exists():
        if offline:
            raise FileNotFoundError(f"Missing offline asset: {name}")
        with tempfile.TemporaryDirectory(dir=cache) as scratch:
            partial = Path(scratch) / name
            with urllib.request.urlopen(url, timeout=90) as src, partial.open("xb") as dest:
                shutil.copyfileobj(src, dest)
            if sha256(partial) != expected:
                raise ValueError(f"SHA-256 mismatch: {name}")
            partial.replace(path)
    elif sha256(path) != expected:
        raise ValueError(f"Cached SHA-256 mismatch: {name}")
    return path


ARM_MAC = "aarch64-apple-darwin"
INTEL_MAC = "x86_64-apple-darwin"


def build_mode(host, target):
    if host == target:
        return "native"
    if (host, target) == (INTEL_MAC, ARM_MAC):
        return "apple-silicon"
    raise ValueError("Use a matching native runner or stage Apple Silicon on an Intel Mac")


def prepare_python(work, target, cache, offline):
    cross = build_mode(host_target(), target) == "apple-silicon"
    pins = json.loads((LOCKS / "python.json").read_text())
    release = pins["release"]
    version = pins["version"]
    name = f"cpython-{version}+{release}-{target}-install_only_stripped.tar.gz"
    base = "https://github.com/astral-sh/python-build-standalone/releases/download"
    archive = fetch(
        cache,
        name,
        f"{base}/{release}/{name.replace('+', '%2B')}",
        pins["install_only_stripped"][target],
        offline,
    )
    source = fetch(
        cache,
        f"pbs-{release}.tar.gz",
        f"https://codeload.github.com/astral-sh/python-build-standalone/tar.gz/refs/tags/{release}",
        pins["source_sha256"],
        offline,
    )
    with tarfile.open(archive) as bundle:
        # Exclude C development files and the Unix terminfo symlink forest.
        omitted = ("python/include/", "python/share/", "python/libs/")
        bundle.extractall(
            work, members=(m for m in bundle if not m.name.startswith(omitted)), filter="data"
        )
    runtime = work / "python"
    licenses = runtime / "licenses"
    licenses.mkdir(exist_ok=True)
    with tarfile.open(source) as notices:
        for entry in notices:
            path = Path(entry.name)
            if (
                entry.isfile()
                and len(path.parts) == 2
                and (path.name.startswith("LICENSE") or path.name == "python-licenses.rst")
            ):
                (licenses / path.name).write_bytes(notices.extractfile(entry).read())
    if not (licenses / "LICENSE.cpython.txt").is_file():
        raise ValueError("Missing CPython notices")
    executable = "python.exe" if sys.platform == "win32" else "bin/python3"
    # Cross-staging uses host pip solely to unpack target wheels in a temporary tree.
    interpreter = sys.executable if cross else runtime / executable
    pip = [str(interpreter), "-I", "-B", "-m", "pip", "--isolated", "--disable-pip-version-check"]
    wheels = cache / "wheels"
    specs = ["--require-hashes", "--only-binary=:all:", "-r", str(LOCKS / "requirements.lock")]
    destination = []
    if cross:
        specs.extend(
            [
                "--platform",
                "macosx_11_0_arm64",
                "--implementation",
                "cp",
                "--python-version",
                "3.11",
                "--abi",
                "cp311",
            ]
        )
        destination = ["--target", str(work / "target-wheels")]
    if not offline:
        subprocess.run(
            [*pip, "download", "--dest", str(wheels), "--no-cache-dir", *specs], check=True
        )
    subprocess.run(
        [
            *pip,
            "install",
            "--no-index",
            "--find-links",
            str(wheels),
            "--no-cache-dir",
            "--no-compile",
            "--ignore-installed",
            *destination,
            *specs,
        ],
        check=True,
    )
    if cross:
        packages = runtime / "lib/python3.11/site-packages"
        for item in (work / "target-wheels").iterdir():
            if item.name != "bin":  # Console scripts contain a build-host shebang.
                item.rename(packages / item.name)
    return runtime, executable


def committed_skill(work):
    data = subprocess.check_output(
        ["git", "archive", "--format=tar", "HEAD", "skills/persona-swarm", "LICENSE"], cwd=ROOT
    )
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(work, filter="data")
    return work / "skills/persona-swarm"


def pack(directory, output, *, runtime=False):
    """Make reproducible ordinary-file zips; no target needs symlink privileges."""
    total = 0
    with ZipFile(output, "w") as bundle:
        for path in sorted(directory.rglob("*")):
            rel = path.relative_to(directory)
            if (
                "__pycache__" in rel.parts
                or path.suffix in {".pyc", ".pyo"}
                or path.name == ".DS_Store"
            ):
                continue
            if runtime:
                # Drop build-host pip entry points, versioned duplicates and development files.
                if rel.parts[0] == "Scripts":
                    continue
                if rel.parts[0] == "bin" and rel.as_posix() != "bin/python3":
                    continue
            if path.is_symlink() and (
                not runtime or not path.resolve(strict=True).is_relative_to(directory)
            ):
                raise ValueError(f"Unexpected link: {rel}")
            if not runtime and (
                {".git", ".persona-swarm", ".env", "manager-runtime.json"}.intersection(rel.parts)
            ):
                raise ValueError(f"Invalid payload source: {rel}")
            if path.is_dir():
                continue
            if not path.is_file():
                raise ValueError(f"Invalid payload source: {rel}")
            info = ZipInfo(rel.as_posix())
            info.create_system = 3
            mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            data = path.read_bytes()
            if runtime and path.name == "RECORD" and rel.parent.name.endswith(".dist-info"):
                # pip records host-dependent hashes for CLI launchers which we do
                # not distribute. Keep metadata for installed package files.
                data = b"".join(
                    row for row in data.splitlines(keepends=True) if not row.startswith(b"../")
                )
            bundle.writestr(info, data, compress_type=ZIP_DEFLATED)
            total += len(data)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=host_target())
    parser.add_argument("--offline", action="store_true", help="Use verified build cache only")
    parser.add_argument(
        "--skill-source", type=Path, help="Explicit clean skill directory instead of HEAD"
    )
    args = parser.parse_args()
    if args.target not in json.loads((LOCKS / "python.json").read_text())["install_only_stripped"]:
        parser.error("Unsupported target")
    try:
        mode = build_mode(host_target(), args.target)
    except ValueError as error:
        parser.error(str(error))
    print(f"Staging {args.target} ({mode})")
    CACHE.mkdir(parents=True, exist_ok=True)
    version = json.loads((TAURI / "tauri.conf.json").read_text())["version"]
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        work = Path(tmp)
        skill = (
            args.skill_source.resolve(strict=True) if args.skill_source else committed_skill(work)
        )
        if not (skill / "SKILL.md").is_file() or not (skill / "scripts/swarm.py").is_file():
            parser.error("Expected a complete Persona Swarm skill directory")
        runtime, python = prepare_python(work, args.target, CACHE, args.offline)
        shutil.copyfile(
            work / "LICENSE" if not args.skill_source else ROOT / "LICENSE",
            runtime / "licenses/Persona-Swarm.txt",
        )
        meta = {"version": version, "target": args.target, "python": python}
        for key, directory in [("python", runtime), ("skill", skill)]:
            path = work / f"{key}.zip"
            meta[f"{key}_bytes"] = pack(directory, path, runtime=key == "python")
            meta[f"{key}_sha256"] = sha256(path)
        (work / "payload.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")
        RESOURCES.mkdir(exist_ok=True)
        for name in ("python.zip", "skill.zip", "payload.json"):
            (work / name).replace(RESOURCES / name)
        print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
