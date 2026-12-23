"""Codex metadata invariants, independent of local Codex installation or credentials."""

import re

import yaml
from storage import ROOT


def test_codex_explicit_invocation_policy():
    metadata = yaml.safe_load((ROOT / "agents/openai.yaml").read_text(encoding="utf-8"))
    # The string "false" would be truthy in a plain YAML consumer.
    assert metadata["policy"]["allow_implicit_invocation"] is False


def test_codex_suggests_one_quick_task_without_extra_modes():
    metadata = yaml.safe_load((ROOT / "agents/openai.yaml").read_text(encoding="utf-8"))
    prompt = metadata["interface"]["default_prompt"]
    assert re.findall(r"\$persona-swarm\s+(\S+)", prompt) == ["quick"]
    assert not re.search(r"\b(full|deep|custom|adversarial|behavioral)\b|--", prompt, re.IGNORECASE)
