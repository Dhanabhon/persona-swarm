import re
import shutil
import subprocess
import sys
import tomllib

import pytest
import yaml
from conftest import REPO, TEN, cli
from profiles import config, generate, initialize, preset, role_data, scenario
from runs import plan
from storage import ROOT, Project, atomic, clean, parse, validate, validators


def test_all_resources_and_discovery(tmp_path):
    docs = (ROOT / "SKILL.md").read_text()
    meta = yaml.safe_load(docs.split("---")[1])
    project = tomllib.loads((REPO / "pyproject.toml").read_text())["project"]
    assert meta == {"name": project["name"], "description": project["description"]}
    ui = yaml.safe_load((ROOT / "agents/openai.yaml").read_text())["interface"]
    assert (
        ui["display_name"] == "Persona Swarm"
        and "$persona-swarm" in ui["default_prompt"]
        and 25 <= len(ui["short_description"]) <= 64
    )
    for cmd in (
        "init",
        "generate",
        "scenario-audit",
        "experiment",
        "experiment-report",
        "quick",
        "standard",
        "full",
        "deep",
        "swarm",
        "custom",
        "checkpoint",
        "pause",
        "resume",
        "pricing",
        "ux",
        "brand",
        "retest",
        "compare",
        "report",
        "video",
        "journey-review",
        "dashboard",
    ):
        assert f"$persona-swarm {cmd}" in docs
    for file in ROOT.rglob("*.md"):
        for href in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            assert (file.parent / href).is_file(), href
    assert {doc.stem for doc in (ROOT / "references").glob("*.md")} == {
        "anti-bias",
        "planning",
        "business",
        "autonomous",
        "video",
        "progressive",
        "visualization",
        "consensus-analysis",
        "evaluation-criteria",
        "orchestration",
        "persona-generation",
        "regression-testing",
        "scenario-intelligence",
        "scoring-system",
        "severity-levels",
    }
    assert len(list((ROOT / "assets/templates").glob("*"))) == 7
    assert {
        "agent",
        "worker",
        "scorecard",
        "session",
        "video",
        "frame-review",
        "manifest",
        "evaluation",
        "finding",
        "config",
        "persona",
    } <= validators().keys()
    for name, n in (("personas", 10), ("scenarios", 9), ("presets", 6)):
        assert len(list((ROOT / name).glob("*"))) == n
    p = Project(tmp_path)
    for doc in (ROOT / "personas").glob("*.md"):
        assert len(role_data(p, doc.stem)[1]) >= 2
    for doc in (ROOT / "scenarios").glob("*.md"):
        assert scenario(p, doc.stem)["success"]
    outcomes = set()
    for doc in (ROOT / "presets").glob("*.yaml"):
        cfg = preset(doc.stem)
        outcomes.add(cfg["product"]["success"])
        people = generate(p, cfg)
        tasks = [scenario(p, key) for key in cfg["scenarios"]]
        jobs, skips = plan(people, tasks, False)
        assert all(job["scenarios"] for job in jobs)
        assert {sid for job in jobs for sid in job["scenarios"]} == set(cfg["scenarios"])
        assert all(s["reason"] for s in skips)
    assert len(outcomes) == 6


def test_install_is_portable_and_exclusive(project):
    cmd = [sys.executable, str(REPO / "install.py"), "--project", str(project.root)]
    subprocess.run(cmd, check=True, cwd=project.root.parent)
    path = project.root / ".agents/skills/persona-swarm"
    assert cli(project, script="validate_config", skill=path)["product"]["type"] == "mobile-app"
    assert len(cli(project, "generate", skill=path)) == 3
    assert subprocess.run(cmd, check=False, capture_output=True).returncode
    assert (path / "SKILL.md").read_bytes() == (ROOT / "SKILL.md").read_bytes()


@pytest.mark.parametrize(
    "data,expected",
    [
        ("product: [", "YAML"),
        ("bad_option: 4", "bad_option"),
        ("version: 1\nversion: 2", "Duplicate"),
        ("evaluation: {max_concurrent_agents: 0}", "max_concurrent_agents"),
        ("evaluation: {max_concurrent_agents: true}", "max_concurrent_agents"),
        ("personas: [{type: buyer, count: -1}]", "count"),
        ("personas: [{type: bogus, count: 1}]", "bogus"),
        ("personas: [{type: buyer, count: 2}, {type: buyer, count: 1}]", "duplicate"),
        ("scenarios: [missing]", "missing"),
        ("product: {type: strange}", "preset"),
        ("safety: {allow_real_transactions: true}", "allow_real_transactions"),
        ("memory: {enabled: 'false'}", "enabled"),
        ("personas: !!python/object:bad {}", "YAML"),
        ("evaluation: {weights: {pricing: .nan}}", "YAML"),
        ("scenarios: [pricing, pricing]", "scenarios"),
    ],
)
def test_configuration_errors(project, data, expected):
    atomic(project.path("config.yaml"), data)
    with pytest.raises(ValueError, match=expected):
        config(project)


def test_init_idempotence_and_inheritance(project):
    before = {x: x.read_bytes() for x in project.home.iterdir() if x.is_file()}
    assert not initialize(project, "saas", "ignored")["missing"]
    assert all(k.read_bytes() == v for k, v in before.items())
    assert "*" in project.path(".gitignore").read_text()
    shutil.copy(TEN, project.path("config.yaml"))
    cfg = config(project)
    assert cfg["evaluation"]["mode"] == "full" and cfg["evaluation"]["language"] == "th"
    assert config(project, "enterprise", "en")["product"]["name"] == "Once"
    assert config(project, "enterprise", "en")["evaluation"]["language"] == "en"
    assert len(generate(project, cfg)) == 10
    assert (
        clean("token=example person@example.org 0812345678") == "[redacted] [redacted] [redacted]"
    )
    with pytest.raises(ValueError):
        parse('{"id":2,"id":3}')
    with pytest.raises(ValueError):
        validate("persona", {"id": "../../x"})


def test_custom_roles_and_scenarios(project):
    for name, src, dest in (
        ("personas", "buyer", "coordinator"),
        ("scenarios", "pricing", "quote"),
    ):
        body = (ROOT / name / (src + ".md")).read_text().replace("buyer", "coordinator")
        atomic(project.path("custom", name, dest + ".md"), body)
    atomic(
        project.path("config.yaml"), "personas: [{type: coordinator, count: 2}]\nscenarios: [quote]"
    )
    cfg = config(project)
    profiles = generate(project, cfg)
    assert profiles == generate(project, cfg) and profiles[0]["context"] != profiles[1]["context"]
    cfg["personas"][0]["context"] = "Short deadline"
    changed = generate(project, cfg)
    assert changed[0]["id"] == profiles[0]["id"] and changed[0]["revision"] == 2
    assert scenario(project, "quote")["roles"][0] == "coordinator"
