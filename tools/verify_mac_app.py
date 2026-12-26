"""Match macOS app bytes to the checksummed runtime and validate Mach-O architectures."""

import argparse
import json
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path

from build_runtime import ARM_MAC, INTEL_MAC, RESOURCES, TAURI
from verify_package import unpack


def check_plist(info, version, minimum):
    if info.get("CFBundleShortVersionString") != version:
        raise ValueError("App version does not match the Manager config")
    if info.get("LSMinimumSystemVersion") != minimum:
        raise ValueError(f"Expected LSMinimumSystemVersion {minimum}")


def check_minimum(commands, minimum, name):
    # otool reports one of two different load commands, depending on the SDK.
    versions = re.findall(
        r"^\s*cmd LC_(?:BUILD_VERSION|VERSION_MIN_MACOSX)\s*\n"
        r"\s*cmdsize \d+\s*\n(?:\s*platform \S+\s*\n)?"
        r"\s*(?:minos|version) (\d+\.\d+(?:\.\d+)?)\s*$",
        commands,
        re.MULTILINE,
    )
    if len(versions) != 1:
        raise ValueError(f"Cannot identify macOS deployment target for {name}")

    def parts(value):
        return tuple(int(v) for v in value.split(".")) + (0,) * (2 - value.count("."))

    if parts(versions[0]) > parts(minimum):
        raise ValueError(f"{name} requires macOS {versions[0]}, above declared {minimum}")
    return versions[0]


def verify(app, resources, target):
    arch = {ARM_MAC: "arm64", INTEL_MAC: "x86_64"}[target]
    metadata = resources / "payload.json"
    info = json.loads(metadata.read_bytes())
    config = json.loads((TAURI / "tauri.conf.json").read_text())
    version = config["version"]
    minimum = config["bundle"]["macOS"]["minimumSystemVersion"]
    if info["target"] != target or info["version"] != version or info["python"] != "bin/python3":
        raise ValueError("Unexpected macOS runtime manifest")
    executable = app / "Contents/MacOS/persona-swarm-manager"
    image = executable.read_bytes()
    if metadata.read_bytes() not in image:
        raise ValueError("App does not contain the supplied runtime manifest")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for key in ("python", "skill"):
            archive = resources / f"{key}.zip"
            if archive.read_bytes() not in image:
                raise ValueError(f"App does not contain the supplied {key} archive")
            unpack(archive, work / key, info[f"{key}_sha256"], info[f"{key}_bytes"])
        plist = plistlib.loads((app / "Contents/Info.plist").read_bytes())
        check_plist(plist, version, minimum)
        print(f"Manager {version} declares macOS {minimum} or later")
        lib = work / "python/lib"
        packages = lib / "python3.11/site-packages"
        binaries = {
            executable,
            work / "python/bin/python3",
            lib / "libpython3.11.dylib",
            packages / "yaml/_yaml.cpython-311-darwin.so",
            packages / "rpds/rpds.cpython-311-darwin.so",
            *lib.rglob("*.dylib"),
            *lib.rglob("*.so"),
        }
        for binary in sorted(binaries):
            subprocess.run(["lipo", str(binary), "-verify_arch", arch], check=True)
            commands = subprocess.check_output(["otool", "-arch", arch, "-l", binary], text=True)
            required = check_minimum(commands, minimum, binary.name)
            print(f"{arch} verified in {binary.name} (macOS {required})")
    print("Both embedded archives match the manifest and supplied payload bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--target", required=True, choices=[ARM_MAC, INTEL_MAC])
    parser.add_argument("--resources", type=Path, default=RESOURCES)
    args = parser.parse_args()
    verify(args.app, args.resources, args.target)
