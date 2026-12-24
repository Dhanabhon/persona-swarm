"""Offline end-to-end coverage across every evaluation route and bias policy."""

import json

import pytest
from conftest import REVIEW, response
from integrity import load_run
from runs import begin, finish, queue, running, transition
from swarm import parser


@pytest.mark.parametrize(
    "mode",
    ["quick", "standard", "full", "deep", "swarm", "custom", "pricing", "ux", "brand", "retest"],
)
@pytest.mark.parametrize("level", ["standard", "strict", "adversarial"])
def test_bias_routes(project, mode, level):
    p = project

    def evaluate(route, baseline=None):
        version = "B" if baseline else "A"
        argv = [
            route,
            "--project",
            str(p.root),
            "--kind",
            "fixture",
            "--approve-estimate",
            "--evidence",
            version + ".md",
            "--language",
            "en",
        ]
        if route == "custom":
            argv += ["--agents", "7"]
        if baseline:
            argv += ["--baseline", baseline]
        else:
            argv += ["--bias", level]
        options = vars(parser().parse_args(argv))
        del options["project"]
        rid = begin(p, **options)["run_id"]
        while pending := queue(running(p, rid))["queue"]:
            for aid in pending:
                request = transition(p, rid, "start", aid)
                result = response(request, version)
                for task in result["tasks"]:
                    if level != "standard":
                        task["bias"] = {
                            "counterevidence": "E1 still lists a paid plan.",
                            "alternative": "Keep my existing journal.",
                            "change": "Test recovery.",
                        }
                transition(p, rid, "submit", aid, body=json.dumps(result))
        review = dict(REVIEW)
        if level == "adversarial":
            review["reviewers"] = [
                {"id": "audit-" + role, "role": role, "assessment": f"Fixture review for {role}"}
                for role in ("evidence", "bias", "devil", "statistics", "business")
            ]
            from test_bias_engine import review_panel

            review_panel(p, rid, review["reviewers"])
        finish(p, rid, review)
        e = load_run(p, rid)
        assert e["manifest"]["bias"] == level
        assert len(e["agents"]) == len(e["manifest"]["assignments"])
        for name in ("REPORT.md", "DASHBOARD.html"):
            output = p.run(rid, name).read_text(encoding="utf8")
            assert "Evaluation integrity" in output
            if level == "adversarial":
                assert "Fixture review for business" in output
        return rid

    evaluate(mode, evaluate("quick") if mode == "retest" else None)
