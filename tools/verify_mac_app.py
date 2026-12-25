"""Match macOS app bytes to the checksummed runtime and validate Mach-O architectures."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from build_runtime import ARM_MAC, INTEL_MAC, RESOURCES, TAURI
from verify_package import unpack


def verify(app, resources, target):
    arch = {ARM_MAC: "arm64", INTEL_MAC: "x86_64"}[target]
    metadata = resources / "payload.json"
    info = json.loads(metadata.read_bytes())
    version = json.loads((TAURI / "tauri.conf.json").read_text())["version"]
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
        packages = work / "python/lib/python3.11/site-packages"
        for binary in (
            executable,
            work / "python/bin/python3",
            work / "python/lib/libpython3.11.dylib",
            packages / "yaml/_yaml.cpython-311-darwin.so",
            packages / "rpds/rpds.cpython-311-darwin.so",
        ):
            subprocess.run(["lipo", str(binary), "-verify_arch", arch], check=True)
            print(f"{arch} verified in {binary.name}")
    print("Both embedded archives match the manifest and supplied payload bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--target", required=True, choices=[ARM_MAC, INTEL_MAC])
    parser.add_argument("--resources", type=Path, default=RESOURCES)
    args = parser.parse_args()
    verify(args.app, args.resources, args.target)
