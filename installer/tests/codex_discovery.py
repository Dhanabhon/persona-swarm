"""Check skills/list for a disposable Manager installation. Never create a model thread."""

import json
import os
import subprocess
import sys
import threading
from pathlib import Path


def check(codex, home):
    skill = home / ".agents/skills/persona-swarm"
    projects = [home / "Product A", home / "โปรเจกต์ B"]
    for directory in [home / ".codex", *projects]:
        directory.mkdir()
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "TEMP", "TMP") if k in os.environ}
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        CODEX_HOME=str(home / ".codex"),
        XDG_CONFIG_HOME=str(home / ".config"),
        XDG_CACHE_HOME=str(home / ".cache"),
        XDG_DATA_HOME=str(home / ".local/share"),
        LANG="en_US.UTF-8",
    )
    with subprocess.Popen(
        [str(codex), "app-server", "--stdio"],
        cwd=home,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf8",
    ) as server:
        timeout = threading.Timer(30, server.kill)
        timeout.start()

        def send(method, params, request_id=None):
            message = {"method": method, "params": params}
            if request_id is not None:
                message["id"] = request_id
            print(json.dumps(message), file=server.stdin, flush=True)
            if request_id is None:
                return None
            for line in server.stdout:
                message = json.loads(line)
                if message.get("id") == request_id:
                    if "error" in message:
                        raise RuntimeError(message["error"])
                    return message["result"]
            raise RuntimeError(f"No response to {method}")

        try:
            send("initialize", {"clientInfo": {"name": "manager_test", "version": "1"}}, 1)
            send("initialized", {})
            result = send("skills/list", {"cwds": list(map(str, projects)), "forceReload": True}, 2)
            entries = result["data"]
            assert {Path(item["cwd"]).resolve() for item in entries} == set(projects)
            for entry in entries:
                matches = [item for item in entry["skills"] if item["name"] == "persona-swarm"]
                assert len(matches) == 1, f"Expected one user skill. Found {len(matches)}."
                assert Path(matches[0]["path"]).resolve() == skill / "SKILL.md"
                assert matches[0]["enabled"]
        finally:
            timeout.cancel()
            server.terminate()
    for project in projects:
        result = subprocess.run(
            [
                sys.executable,
                "-BEs",
                "-X",
                "utf8",
                str(skill / "scripts/doctor.py"),
                "--project",
                ".",
            ],
            cwd=project,
            env={**env, "PATH": ""},
            capture_output=True,
            check=True,
            timeout=30,
        )
        report = json.loads(result.stdout)
        assert report["ok"] and report["manager"]["state"] == "active"
        assert not (project / ".persona-swarm").exists()
    print("Codex discovered the same managed skill in two projects. Both doctor checks passed.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True), Path.cwd().resolve())
