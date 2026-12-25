"""Read-only diagnostics, cross-client packaging and offline environment safeguards."""

import json
import subprocess
import sys
import tomllib

import pytest
from conftest import REPO, cli
from doctor import diagnose
from runtime_info import MANUAL, MARKERS, ROOT, detect
from setup_runtime import setup


def test_bundled_dependencies_match_checkout():
    spec = tomllib.loads((REPO / "pyproject.toml").read_text())
    assert spec["project"]["dependencies"] == (ROOT / "requirements.txt").read_text().splitlines()


@pytest.mark.parametrize("runtime", sorted(MARKERS))
def test_manual_install_and_runtime_guides(tmp_path, runtime):
    subprocess.run(
        [
            sys.executable,
            str(REPO / "install.py"),
            "--runtime",
            runtime,
            "--project",
            str(tmp_path),
        ],
        check=True,
    )
    root = tmp_path / MANUAL.get(runtime, ".agents") / "skills/persona-swarm"
    guide = (
        REPO / "docs/platforms" / (("roo-code" if runtime == "roo" else runtime) + ".md")
    ).read_text()
    assert f"-a {runtime}" in guide and f"--runtime {runtime}" in guide
    assert "scripts/doctor.py" in guide and "scripts/setup_runtime.py" in guide
    output = subprocess.check_output(
        [
            sys.executable,
            str(root / "scripts/doctor.py"),
            "--project",
            str(tmp_path),
            "--runtime",
            runtime,
        ],
        cwd=tmp_path.parent,
    )
    result = json.loads(output)
    assert result["ok"] and result["runtime"]["name"] == runtime
    assert result["project_state"] == "needs_init" and result["native"]["tool"] == "unknown"
    assert not result["ready_for_native_dispatch"] and not (tmp_path / ".persona-swarm").exists()
    assert not result["native"]["capacity"]


def test_ambiguous_host_never_guesses():
    hints = {"CODEX_THREAD_ID": "private-value", "CLAUDECODE": "1"}
    assert detect(env={})["name"] == "unknown"
    assert detect(env={"CODEX_THREAD_ID": "test"})["name"] == "codex"
    assert detect(env=hints)["source"] == "ambiguous"
    assert detect("claude-code", hints)["name"] == "claude-code"
    assert "private-value" not in json.dumps(detect(env=hints))


def test_capacity_requires_host_observation(project):
    initial = cli(project, "doctor", "--runtime", "codex")
    assert initial["native"]["capacity"] is None
    assert not initial["ready_for_native_dispatch"]
    assert not cli(project, "doctor", "--native", "unavailable")["ready_for_native_dispatch"]
    assert not diagnose(project.root, native="available", slots=0)["ready_for_native_dispatch"]
    ready = cli(project, "doctor", "--native", "available", "--slots", "99")
    assert ready["native"]["capacity"] == ready["native"]["configured_limit"]
    assert ready["ready_for_native_dispatch"]
    assert diagnose(project.root, native="available", slots=1)["native"]["capacity"] == 1
    assert "--slots" in cli(project, "doctor", "--slots", "2", ok=False)
    project.path("product.md").write_text("# Product brief\n", encoding="utf8")
    assert diagnose(project.root, native="available", slots=2)["project_state"] == "needs_product"
    project.path("config.yaml").write_text("broken: [", encoding="utf8")
    assert not diagnose(project.root)["ok"]


@pytest.mark.parametrize("script", ["swarm.py", "doctor.py"])
def test_doctor_before_installation(tmp_path, script):
    args = ["doctor"] if script == "swarm.py" else []
    result = subprocess.run(
        [sys.executable, "-S", str(ROOT / "scripts" / script), *args, "--project", str(tmp_path)],
        capture_output=True,
        check=False,
    )
    diagnostics = json.loads(result.stdout)
    assert result.returncode == 2 and not diagnostics["ok"]
    assert diagnostics["packages"] == {"PyYAML": None, "jsonschema": None}
    assert not list(tmp_path.iterdir())


def test_setup_preserves_existing_directory(tmp_path):
    target = tmp_path / ".persona-swarm" / ".venv"
    target.mkdir(parents=True)
    sentinel = target / "existing"
    sentinel.write_text("prior")
    with pytest.raises(ValueError, match="preserved"):
        setup(tmp_path)
    assert sentinel.read_text() == "prior"


def test_setup_rejects_linked_directory(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / ".persona-swarm").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match="local"):
        setup(project)
    assert not (tmp_path / ".venv").exists()


@pytest.mark.parametrize(
    "folder,agent", [(".agents", "codex"), (".claude", "claude-code"), (".cursor", "cursor")]
)
def test_managed_diagnostic_is_account_scoped(tmp_path, folder, agent):
    from runtime_info import manager_runtime

    skill = tmp_path / folder / "skills/persona-swarm"
    skill.mkdir(parents=True)
    marker = skill / "manager-runtime.json"
    assert manager_runtime(skill, tmp_path) is None
    record = {"agent": agent, "python": sys.executable, "bundled": True, "version": "0.8.0-dev.1"}
    marker.write_text(json.dumps(record))
    assert manager_runtime(skill, tmp_path)["state"] == "active"
    assert manager_runtime(skill, tmp_path.parent) is None
    marker.write_text(json.dumps({**record, "python": str(tmp_path / "other python")}))
    assert manager_runtime(skill, tmp_path)["state"] == "different_python"
    for invalid in (
        {"agent": "unknown"},
        {"python": "python"},
        {"python": str(tmp_path / "bin" / ".." / "python")},
        {"bundled": "true"},
    ):
        marker.write_text(json.dumps({**record, **invalid}))
        assert manager_runtime(skill, tmp_path) == {"state": "invalid"}
    marker.write_text("not JSON")
    assert manager_runtime(skill, tmp_path) == {"state": "invalid"}


def test_invalid_manager_record_cannot_pass_doctor(project, monkeypatch):
    monkeypatch.setattr("doctor.manager_runtime", lambda: {"state": "invalid"})
    report = diagnose(project.root, native="available", slots=3)
    assert not report["ok"] and not report["ready_for_native_dispatch"]
    assert any("Invalid Manager runtime record" in issue for issue in report["issues"])

    # Choosing another trusted interpreter remains a valid override.
    monkeypatch.setattr("doctor.manager_runtime", lambda: {"state": "different_python"})
    assert diagnose(project.root)["ok"]


def test_managed_worker_commands_keep_selected_interpreter(project, tmp_path, monkeypatch):
    import shutil

    import handoff

    skill = tmp_path / "Managed Skill"
    shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__"))
    (skill / "manager-runtime.json").write_text('{"python": "untrusted"}')
    monkeypatch.setattr(handoff, "ROOT", skill)
    packet = handoff.packet(
        project, "test", {"id": "a-001", "attempts": 1}, {"challenge": "fixture"}
    )
    for key, command in (("return_argv", "deliver"), ("probe_argv", "probe")):
        argv = packet[key]
        assert argv[:6] == [
            sys.executable,
            "-BEs",
            "-X",
            "utf8",
            str(skill / "scripts/swarm.py"),
            command,
        ]
        assert argv[6:] == packet["return_argv"][6:]
