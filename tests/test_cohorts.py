"""Cohort planning, reusable profiles and display text without any model calls."""

from copy import deepcopy

import pytest
from localize import localized
from profiles import config, diversity, generate, initialize, preset
from storage import ROOT, Project, atomic


@pytest.fixture
def empty(tmp_path):
    p = Project(tmp_path)
    initialize(p, "mobile-app")
    return p


@pytest.mark.parametrize(
    ("mode", "size"),
    [
        ("quick", 3),
        ("standard", 10),
        ("full", 30),
        ("comprehensive", 30),
        ("deep", 50),
        ("swarm", 100),
    ],
)
def test_mode_sizes_and_mix(empty, mode, size):
    cfg = config(empty, mode=mode)
    settings = cfg["evaluation"]
    assert settings["max_agents"] == 100
    assert settings["max_concurrent_agents"] == 6
    assert settings["default_agents"] == 30
    assert settings["response_tokens"] == 900
    assert settings["saturation_window"] == 10
    assert "token_budget" not in settings
    cohort = generate(empty, cfg)
    result = diversity(cohort)
    assert result["total"] == result["unique"] == size
    assert not result["duplicates"]
    if mode == "quick":
        assert result["roles"] == {"buyer": 1, "customer": 1, "brand": 1}
    elif mode == "standard":
        assert len(result["roles"]) == 10 and set(result["roles"].values()) == {1}
    elif mode == "swarm":
        assert result["roles"] == {
            "buyer": 15,
            "customer": 15,
            "brand": 3,
            "first-time-user": 15,
            "power-user": 10,
            "price-sensitive": 10,
            "privacy-conscious": 10,
            "accessibility": 7,
            "churned-customer": 8,
            "decision-maker": 7,
        }
    assert generate(empty, cfg) == cohort


def test_project_mode_defaults_and_focused_routing(empty):
    atomic(
        empty.path("config.yaml"),
        "product: {type: mobile-app}\nevaluation: {default_agents: 17, token_budget: 50000, response_tokens: 500, saturation_window: 4}",
    )
    cfg = config(empty)
    assert len(generate(empty, cfg)) == 17 and cfg["evaluation"]["token_budget"] == 50000
    for mode in ["pricing", "ux", "brand"]:
        assert config(empty, mode=mode)["personas"] == preset("mobile-app")["personas"]


def test_explicit_roles_and_custom_size(project):
    atomic(
        project.path("config.yaml"),
        """evaluation: {mode: custom}
personas:
  - {type: buyer, count: 1}
  - {type: customer, count: 3, context: Keep THIS text}
""",
    )
    for mode in (None, "full", "custom"):
        assert len(generate(project, config(project, mode=mode))) == 4
    assert [row["count"] for row in config(project, mode="deep")["personas"]] == [13, 37]
    assert [row["count"] for row in config(project, mode="swarm")["personas"]] == [25, 75]
    assert [row["count"] for row in config(project, mode="standard")["personas"]] == [3, 7]
    assert config(project, agents=1)["personas"] == [
        {"type": "customer", "count": 1, "context": "Keep THIS text"}
    ]
    for size in (1, 4, 13, 100):
        assert len(generate(project, config(project, agents=size))) == size


@pytest.mark.parametrize("value", [0, -1, True, 1.0, 101])
def test_invalid_custom_sizes(empty, value):
    with pytest.raises(ValueError, match="--agents"):
        config(empty, mode="custom", agents=value)
    assert not empty.path("personas").exists()


def test_custom_mode_without_size_and_wrong_flag(empty):
    with pytest.raises(ValueError, match="--agents"):
        config(empty, mode="custom")
    with pytest.raises(ValueError, match="custom"):
        config(empty, mode="deep", agents=4)
    assert config(empty, mode="custom", agents=1)["personas"] == [{"type": "buyer", "count": 1}]


@pytest.mark.parametrize(
    "setting",
    [
        "max_agents: 0",
        "max_agents: 101",
        "max_agents: 29",
        "max_concurrent_agents: 101",
        "default_agents: 101",
        "response_tokens: 0",
        "token_budget: false",
        "token_budget: 0",
        "saturation_window: 1",
        "saturation_window: 2.0",
    ],
)
def test_invalid_boundaries_before_profile_writes(empty, setting):
    atomic(empty.path("config.yaml"), "evaluation: {" + setting + "}")
    with pytest.raises(ValueError, match=setting.split(":")[0]):
        config(empty, mode="full")
    assert not empty.path("personas").exists()


def test_overflowing_role_counts_rejected_even_for_requested_downsampling(empty):
    atomic(
        empty.path("config.yaml"),
        "personas: [{type: buyer, count: 70}, {type: customer, count: 31}]",
    )
    with pytest.raises(ValueError, match="100"):
        config(empty, mode="standard")
    assert not empty.path("personas").exists()


def test_one_hundred_distinct_same_role_profiles(empty):
    atomic(
        empty.path("config.yaml"),
        "personas: [{type: customer, count: 100, context: Keep THIS text}]",
    )
    cfg = config(empty)
    people = generate(empty, cfg)
    assert diversity(people)["unique"] == 100
    contexts = [localized(person["context"], "th") for person in people]
    assert len(set(contexts)) == 100
    assert all("Keep THIS text" in text and "ฉัน" in text and "I " not in text for text in contexts)
    cfg["memory"]["reuse_personas"] = False
    fresh = generate(empty, cfg)
    assert diversity(fresh)["unique"] == 100
    assert all(
        a["id"] == b["id"] and b["revision"] == 2 and a["context"] != b["context"]
        for a, b in zip(people, fresh)
    )


def test_duplicate_profiles_detected_without_writes(empty):
    cfg = config(empty, mode="quick")
    cfg["memory"]["enabled"] = False
    cohort = generate(empty, cfg)
    clone = deepcopy(cohort[0])
    clone.update(id="copy-2", revision=3, source="other", context=clone["context"].upper() + "! 3.")
    assert diversity(cohort + [clone])["duplicates"] == [[cohort[0]["id"], "copy-2"]]
    # A renamed custom role with the same substance is still the same participant.
    atomic(empty.path("custom", "personas", "other.md"), (ROOT / "personas/buyer.md").read_text())
    atomic(
        empty.path("config.yaml"), "personas: [{type: buyer, count: 1}, {type: other, count: 1}]"
    )
    with pytest.raises(ValueError, match="Duplicate personas"):
        generate(empty, config(empty))
    assert not empty.path("personas").exists()
