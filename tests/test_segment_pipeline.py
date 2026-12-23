"""Offline synthetic segment coverage, validation and retest invariants."""

import json

import pytest
import yaml
from analytics import compatible
from conftest import REVIEW, response
from integrity import audit, check_worker
from runs import begin, finish, running, transition
from storage import atomic, read


def test_segment_pipeline(project):
    p = project
    cfg = yaml.safe_load(p.path("config.yaml").read_text())
    cfg["personas"] = [{"type": "customer", "count": 2}]
    cfg["segments"] = [
        {"id": key, "label": key, "weight": weight, "source": "Fixture assumption"}
        for key, weight in [("one", 0.8), ("two", 0.2)]
    ]
    atomic(p.path("config.yaml"), yaml.safe_dump(cfg))
    rid = begin(
        p,
        "custom",
        agents=2,
        scenario_ids=["concept-validation"],
        kind="fixture",
        evidence=["A.md"],
    )["run_id"]
    for i, choice in enumerate(["use", "defer"]):
        aid = f"a-{i + 1:03d}"
        request = transition(p, rid, "start", aid)
        assert "choice" in request["anti_bias"]
        assert "Fixture assumption" not in json.dumps(request)
        res = response(request)
        m = running(p, rid)
        with pytest.raises(ValueError, match="choice"):
            check_worker(m, m["assignments"][i], "customer", res)
        res["tasks"][0]["choice"] = choice
        assert "error" not in transition(p, rid, "submit", aid, body=json.dumps(res))
    finish(p, rid, REVIEW)
    e = read(p.run(rid, "evaluation.json"))
    metric = next(x for x in e["audience"]["metrics"] if x["key"] == "choice.use")
    assert metric["weighted"] == pytest.approx(0.8)
    assert metric["unweighted"] == 0.5
    metric["weighted"] = 0.55
    with pytest.raises(ValueError, match="Audience"):
        audit(e)
    changed = read(p.run(rid, "evaluation.json"))
    changed["manifest"]["config"]["segments"][0]["source"] = "Revised assumption"
    assert not compatible(e, changed)
