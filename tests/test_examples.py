"""Acceptance checks on the public, synthetic inputs. No model runs here."""

import json
import subprocess
import sys

import pytest
from conftest import REPO, cli
from storage import Project, read


@pytest.mark.parametrize("name", ["mobile-app", "saas", "e-commerce", "landing-page"])
def test_isolated_demo(tmp_path, name):
    p = Project(tmp_path)
    command = [
        sys.executable,
        str(REPO / "install.py"),
        "--example",
        name,
        "--project",
        str(tmp_path),
    ]
    subprocess.run(command, cwd=tmp_path.parent, check=True)
    assert not (tmp_path / "README.md").exists()
    skill = tmp_path / ".agents/skills/persona-swarm"
    cfg = cli(p, skill=skill, script="validate_config")
    assert cfg["product"]["type"] == name
    cohort = cli(p, "generate", skill=skill)
    assert cohort
    assert subprocess.run(command, capture_output=True, check=False).returncode
    if name == "mobile-app":
        a, b = [(tmp_path / file).read_text() for file in ("A.md", "B.md")]
        assert "automatically" not in a and "automatically" in b
        assert "## Backup setup" in a and "## Backup setup" not in b
    elif name == "saas":
        data = read(tmp_path / "offers.json")
        plan_a, plan_b = data["A"], data["B"]
        assert (
            data["people"] <= plan_a["included_people"]
            and data["branches"] <= plan_a["included_branches"]
        )
        annual_a = plan_a["monthly"] * data["months"]
        annual_b = (
            plan_b["person_monthly"] * data["people"] * data["months"]
            + max(0, data["branches"] - plan_b["included_branches"]) * plan_b["extra_branch_yearly"]
        )
        assert (annual_a, annual_b, annual_a - annual_b) == (17880, 17184, 696)
        assert "tax" not in json.dumps(data)
    elif name == "landing-page":
        assert cfg["scenarios"] == ["concept-validation"]
        assert len(cohort) == 100
        assert "Free for 10 notes" in p.path("product.md").read_text()
        assert "pressure-free" not in p.path("product.md").read_text()
    else:
        a, b = [(tmp_path / file).read_text() for file in ("A.md", "B.md")]
        assert a.index("shipping") < a.index("[Add to cart]") and b.index("shipping") > b.index(
            "[Add to cart]"
        )
        assert a.split("## Cart")[1] == b.split("## Cart")[1]
        assert "Stop before" in p.path("product.md").read_text()
        assert "hypothesis" in (skill / "scenarios/conversion.md").read_text()
