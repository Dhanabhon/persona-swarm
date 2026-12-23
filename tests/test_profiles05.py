"""Synthetic audience designs. These checks never invoke a worker."""

from collections import Counter
from copy import deepcopy

import pytest
import yaml
from profiles import AXES, config, diversity, generate
from storage import atomic, validate


def _save(project, segments):
    atomic(
        project.path("config.yaml"),
        yaml.safe_dump(
            {
                "personas": [
                    {"type": "buyer", "count": 5},
                    {"type": "brand", "count": 1},
                    {"type": "customer", "count": 5},
                ],
                "segments": segments,
            }
        ),
    )


def test_role_balance_source_and_revision(project):
    segments = [
        {
            "id": "solo",
            "label": "Individual",
            "weight": 0.75,
            "source": "Illustrative mix",
            "attributes": {
                "behavior": {
                    "value": "I use a checklist.",
                    "source": "Synthetic research excerpt.",
                },
                "digital_literacy": {"value": "I need familiar icons."},
            },
        },
        {"id": "team", "label": "Team", "weight": 0.25, "source": "Illustrative mix"},
    ]
    _save(project, segments)
    people = generate(project, config(project))
    assert people == generate(project, config(project))
    assert Counter(p.get("segment") for p in people) == {"solo": 5, "team": 5, None: 1}
    for p in people:
        if p["type"] == "brand":
            assert "attributes" not in p and "segment" not in p
            continue
        assert "weight" not in p
        assert p["attributes"].keys() == AXES.keys()
        if p["segment"] == "solo":
            assert p["attributes"]["behavior"] == segments[0]["attributes"]["behavior"]
            assert "source" not in p["attributes"]["digital_literacy"]
        else:
            assert all("source" not in attr for attr in p["attributes"].values())
    assert [p.get("segment") for p in people] == ["solo", "team"] * 2 + ["solo", None, "team"] + [
        "solo",
        "team",
    ] * 2
    segments[0]["attributes"]["behavior"]["value"] = "I ask someone else to verify my work."
    _save(project, segments)
    for profile in generate(project, config(project)):
        assert profile["revision"] == (2 if profile.get("segment") == "solo" else 1)


def test_independent_defaults_and_legacy(project):
    cfg = config(project)
    cfg["personas"] = [{"type": "buyer", "count": 8}]
    people = generate(project, cfg)
    assert all(p["segment"] == "all" for p in people)
    for axis, options in AXES.items():
        assert Counter(p["attributes"][axis]["value"] for p in people) == dict.fromkeys(options, 2)
    assert len({tuple(a["value"] for a in p["attributes"].values()) for p in people}) == 8
    legacy = deepcopy(people[0])
    legacy.pop("attributes")
    with pytest.raises(ValueError, match="attributes"):
        validate("persona", legacy)
    legacy.pop("segment")
    validate("persona", legacy)
    assert "similar" not in diversity([legacy])
    legacy["attributes"] = {"behavior": {"value": "I go first"}}
    legacy["segment"] = "all"
    with pytest.raises(ValueError, match="purchasing_power"):
        validate("persona", legacy)


def test_near_pairs_and_exact_legacy_signature(project):
    cfg = config(project)
    cfg["personas"] = [{"type": "buyer", "count": 2}]
    cfg["segments"] = [
        {
            "id": "similar",
            "label": "Shared traits",
            "attributes": {k: {"value": v[0]} for k, v in AXES.items() if k != "behavior"},
        }
    ]
    a, b = generate(project, cfg)
    report = diversity([a, b])
    assert report["similar"] == [[a["id"], b["id"]]]
    assert report["unique"] == 2
    b["attributes"]["risk_tolerance"]["value"] = "Prefer unlimited risk"
    assert not diversity([a, b])["similar"]
    b["context"] = a["context"]
    assert diversity([a, b])["duplicates"] == [[a["id"], b["id"]]]


@pytest.mark.parametrize(
    "change",
    [
        {"id": "team"},
        {"id": "Bad ID"},
        {"weight": 0},
        {"weight": -1},
        {"weight": 0.3},
        {"weight": True},
        {"source": "  "},
        {"label": " "},
        {"attributes": {"behavior": {"value": ""}}},
        {"attributes": {"unknown": {"value": "x"}}},
        {"attributes": {"risk_tolerance": {"value": "Risky", "source": " "}}},
    ],
)
def test_invalid_design(project, change):
    segments = [
        {"id": "solo", "label": "Individual", "weight": 0.5, "source": "Simulation", **change},
        {"id": "team", "label": "Team", "weight": 0.5, "source": "Simulation"},
    ]
    _save(project, segments)
    with pytest.raises(ValueError, match="segments"):
        config(project)


def test_missing_weights_sources_and_coverage(project):
    segments = [
        {"id": "solo", "label": "Individual", "weight": 0.5},
        {"id": "team", "label": "Team"},
    ]
    _save(project, segments)
    with pytest.raises(ValueError, match="source"):
        config(project)
    segments[0]["source"] = "Assumption"
    _save(project, segments)
    with pytest.raises(ValueError, match="weight every segment"):
        config(project)
    segments[0] = {"id": "solo", "label": "Individual"}
    _save(project, segments)
    with pytest.raises(ValueError, match="non-brand"):
        config(project, mode="custom", agents=1)
