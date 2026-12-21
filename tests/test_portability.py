"""Exercise worker transport with local fixtures and a real helper process."""

import json
import os
import shlex
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from conftest import response
from handoff import _delivery, collect, dispatch
from runs import begin
from storage import Project, _reserved_windows_name, atomic, read


def _packet(project):
    p = Project(project.root.rename(project.root.with_name("Tom's $work & ทีม’s (test)")))
    rid = begin(p, "quick", kind="fixture")["run_id"]
    packet = read(Path(dispatch(p, rid)["dispatch"][0]["packet"]))
    reply = response(packet["brief"])
    reply["tasks"][0]["decision"] = "ฉันจะเลือก $HOME & 'Try free' ตามราคา ฿99 🎯"
    return p, rid, packet, reply


def _send(argv, body):
    return subprocess.run(
        argv,
        check=False,
        input=body,
        capture_output=True,
        timeout=30,
        env={**os.environ, "PYTHONUTF8": "0"},
    )


def test_return_argv_serializes_competing_deliveries(project):
    p, rid, packet, reply = _packet(project)
    body = json.dumps(reply, ensure_ascii=False).encode("utf8")
    with ThreadPoolExecutor(2) as pool:
        attempts = list(pool.map(lambda _: _send(packet["return_argv"], body), range(2)))
    passed, refused = sorted(attempts, key=lambda proc: proc.returncode)
    assert passed.returncode == 0, passed.stderr
    assert json.loads(passed.stdout) == {"delivered": "a-001", "attempt": 1}
    assert refused.returncode != 0 and b"No open inbox" in refused.stderr
    assert collect(p, rid, None)["review"] == {"a-001": reply}


def test_host_shell_delivery(project):
    p, rid, packet, reply = _packet(project)
    body = json.dumps(reply, ensure_ascii=False)
    if os.name == "nt":
        assert packet["return_shell"] == "powershell"
        executable = shutil.which("pwsh") or "powershell.exe"
        script = (
            "$OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n"
            f"@'\n{body}\n'@ | {packet['return_command']}"
        )
        run = _send([executable, "-NoProfile", "-NonInteractive", "-Command", script], b"")
    else:
        assert packet["return_shell"] == "posix-sh"
        assert shlex.split(packet["return_command"]) == packet["return_argv"]
        run = _send(["sh", "-c", packet["return_command"]], body.encode("utf8"))
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == {"delivered": "a-001", "attempt": 1}
    assert collect(p, rid, None)["review"] == {"a-001": reply}


def test_powershell_quotes_and_stream_encoding():
    shell, command, instructions = _delivery(
        ["python.exe", "Tom's $project", "Team’s & notes"], True
    )
    assert shell == "powershell"
    assert command == "& 'python.exe' 'Tom''s $project' ('Team' + [char]8217 + 's & notes')"
    assert "$OutputEncoding" in instructions


def test_portable_data_and_windows_components(tmp_path):
    for name in ("notes:stream", "aux.txt", "nul", ".. ", "data."):
        assert _reserved_windows_name(name)
    assert not _reserved_windows_name("ข้อมูล 01.md")
    path = tmp_path / "ข้อมูล 01.md"
    atomic(path, "หนึ่ง\nสอง\n")
    assert path.read_bytes() == "หนึ่ง\nสอง\n".encode()


def test_directory_aliases_stay_outside_run_storage(project):
    target = project.root / "other"
    target.mkdir()
    link = project.home / "shortcut"
    if os.name == "nt":
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)], check=True)
    else:
        link.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink or junction"):
        project.path("shortcut", "new-result.json")


def test_lock_releases_after_error_and_preserves_a_burst_of_updates(project):
    counter = project.path("counter.json")
    with pytest.raises(RuntimeError), project.lock():
        atomic(counter, 0)
        raise RuntimeError("Interrupted delivery")

    def increment(_):
        with project.lock():
            atomic(counter, read(counter) + 1)

    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(increment, range(100)))
    assert read(counter) == 100
