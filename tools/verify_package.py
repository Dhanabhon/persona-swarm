"""Relocate Manager resources and smoke-test the bundled CLI offline.

Use --compare-modeled in a test environment (pip install '.[test]') to compare
the bundled CLI against the checkout on identical synthetic Pocket Pages inputs.
"""

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath
from zipfile import ZipFile

from build_runtime import LOCKS, RESOURCES, ROOT, TAURI, host_target, sha256


def unpack(archive, dest, checksum, size):
    if archive.is_symlink() or sha256(archive) != checksum:
        raise ValueError(f"Invalid package digest: {archive.name}")
    with ZipFile(archive) as bundle:
        if sum(item.file_size for item in bundle.infolist()) != size:
            raise ValueError(f"Unexpected installed size: {archive.name}")
        for item in bundle.infolist():
            path = PureWindowsPath(item.filename)
            mode = item.external_attr >> 16
            if (
                path.anchor
                or ".." in path.parts
                or "\\" in item.filename
                or ":" in item.filename
                or not stat.S_ISREG(mode)
            ):
                raise ValueError(f"Unexpected package member: {item.filename}")
            leaf = dest / item.filename
            leaf.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(item) as src, leaf.open("xb") as out:
                shutil.copyfileobj(src, out)
            leaf.chmod(mode & 0o777)


def run(interpreter, project, *args, body=None):
    # Ignore inherited environments. No Python or Node on PATH, no user-site imports.
    env = {**os.environ, "PATH": "", "PYTHONHOME": str(project / "missing-home")}
    env.pop("VIRTUAL_ENV", None)
    result = subprocess.run(
        [str(interpreter), "-EsB", "-X", "utf8", *args],
        cwd=project,
        env=env,
        input=json.dumps(body) if body is not None else "",
        stdout=subprocess.PIPE,
        encoding="utf8",
        check=True,
        timeout=40,
    )
    return json.loads(result.stdout)


def smoke(work, interpreter, skill):
    version = run(
        interpreter,
        work,
        "-c",
        "import json, platform; print(json.dumps(platform.python_version()))",
    )
    if version != json.loads((LOCKS / "python.json").read_text())["version"]:
        raise ValueError(f"Unexpected interpreter version: {version}")
    for lang in ("en", "th"):
        project = work / f"ทดสอบ {lang}"
        project.mkdir()
        flags = ["--project", str(project)]
        info = run(interpreter, project, str(skill / "scripts/doctor.py"), *flags)
        if not info["ok"] or info["project_state"] != "needs_init":
            raise ValueError(f"Packaged doctor failed: {info}")
        cli = str(skill / "scripts/swarm.py")
        run(interpreter, project, cli, "init", "--language", lang, *flags)
        private = project / ".persona-swarm"
        (private / "product.md").write_text("Offline fixture. Read the plan.", encoding="utf8")
        (private / "evidence").mkdir(exist_ok=True)
        evidence = ".persona-swarm/evidence/A.md"
        (project / evidence).write_text("Example plan. ทดลอง 7 วัน", encoding="utf8")
        plan = run(
            interpreter,
            project,
            cli,
            "quick",
            "--kind",
            "fixture",
            "--evidence",
            evidence,
            "--preview",
            *flags,
        )
        if plan["maximum_tokens"] <= 0 or list((private / "runs").glob("*")):
            raise ValueError(f"Unexpected preview: {plan}")
        print(f"Offline {lang} fixture: doctor, init and preview passed.")


def modeled(work, interpreter, skill):
    # Generate the synthetic responses on the build host only, never in a shipped asset.
    from conftest import MOBILE, REVIEW, response

    def cli(command, *args, body=None):
        return run(
            interpreter,
            work,
            str(skill / "scripts/swarm.py"),
            command,
            *args,
            "--project",
            str(work),
            body=body,
        )

    work.mkdir()
    cli("init", "--preset", "mobile-app")
    for name in ("product.md", "brand.md", "config.yaml"):
        shutil.copyfile(MOBILE / name, work / ".persona-swarm" / name)
    scores = []
    args = ["full"]
    for version in ("A", "B"):
        filename = version + ".md"
        shutil.copyfile(MOBILE / filename, work / filename)
        plan = cli(*args, "--kind", "fixture", "--capacity", "3", "--evidence", filename)
        rid = plan["run_id"]
        if plan["counts"]["workers"] != 0 or len(plan["queue"]) != 3:
            raise ValueError("Expected the three-role offline fixture")
        for assignment in plan["queue"]:
            task = ["--run", rid, "--assignment", assignment]
            packet = cli("start", *task)
            cli("submit", *task, body=response(packet, version))
        cli("finish", "--run", rid, body=REVIEW)
        scores.append(cli("scores", "--run", rid))
        args = ["retest", "--baseline", rid, "--product-version", "B"]
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-modeled", action="store_true")
    args = parser.parse_args()
    metadata = json.loads((RESOURCES / "payload.json").read_text())
    version = json.loads((TAURI / "tauri.conf.json").read_text())["version"]
    executable = "python.exe" if sys.platform == "win32" else "bin/python3"
    if (
        metadata["version"] != version
        or metadata["target"] != host_target()
        or metadata["python"] != executable
    ):
        raise ValueError("Unexpected version, platform or executable for these payloads")
    with tempfile.TemporaryDirectory(prefix="Manager ชุดทดสอบ ") as tmp:
        work = Path(tmp).resolve()
        for key in ("python", "skill"):
            unpack(
                RESOURCES / f"{key}.zip",
                work / key,
                metadata[f"{key}_sha256"],
                metadata[f"{key}_bytes"],
            )
        python = work / "python" / executable
        smoke(work, python, work / "skill")
        if args.compare_modeled:
            manual_skill = ROOT / "skills/persona-swarm"
            sys.path[:0] = [str(manual_skill / "scripts"), str(ROOT / "tests")]
            manual = modeled(work / "manual", sys.executable, manual_skill)
            bundled = modeled(work / "bundled", python, work / "skill")
            if manual != bundled or [s["overall"] for s in bundled] != [5, 9]:
                raise ValueError("Pocket Pages synthetic fixture scorecards do not match")
            print("Identical A and B scorecards on the offline fixture. No AI workers started.")


if __name__ == "__main__":
    main()
