"""Persona Swarm local protocol. Only opt-in media processing runs local tools. No model clients."""

import sys

# A direct CLI invocation must not add import caches to the managed skill.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import json

import doctor
from runtime_info import configure_streams


def parser():
    root = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = root.add_subparsers(dest="command", required=True)
    doctor.add_flags(commands.add_parser("doctor", allow_abbrev=False))

    def sub(name):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("--project", required=True, help="Existing target product directory")
        return command

    from video_tools import HOSTS

    clip = sub("video")
    clip.add_argument("--file", help="Reviewed clip basename under .persona-swarm/evidence")
    clip.add_argument("--transcript", help="Reviewed SRT or WebVTT basename under evidence")
    clip.add_argument("--consent", action="store_true")
    clip.add_argument("--reviewed", action="store_true")
    clip.add_argument(
        "--preview", action="store_true", help="Inspect input and select a route without saving"
    )
    clip.add_argument(
        "--video-host",
        choices=HOSTS,
        default="transcript",
        help="Operator-checked input capability",
    )
    clip.add_argument("--level", choices=("auto", *HOSTS), default="auto")

    def plan_flags(cmd):
        cmd.add_argument(
            "--approve-estimate",
            action="store_true",
            help="Record explicit approval for this estimate",
        )
        cmd.add_argument(
            "--preview", action="store_true", help="Estimate only without saving a run"
        )
        cmd.add_argument("--business", action="store_true")
        cmd.add_argument("--adaptive", action="store_true")
        cmd.add_argument("--token-budget", type=int)

    for name in ("init", "generate", "validate-config"):
        cmd = sub(name)
        cmd.add_argument("--preset")
        cmd.add_argument("--language", choices=["th", "en"])
        if name == "init":
            cmd.add_argument("--name")
        else:
            cmd.add_argument(
                "--mode",
                choices=[
                    "quick",
                    "standard",
                    "full",
                    "deep",
                    "swarm",
                    "custom",
                    "pricing",
                    "ux",
                    "brand",
                    "comprehensive",
                ],
            )
            cmd.add_argument("--agents", type=int)
    for name in (
        "quick",
        "standard",
        "full",
        "deep",
        "swarm",
        "custom",
        "pricing",
        "ux",
        "brand",
        "retest",
    ):
        cmd = sub(name)
        if name == "retest":
            cmd.add_argument("--baseline", required=True)
        else:
            cmd.add_argument("--preset")
            cmd.add_argument("--scenario", dest="scenario_ids", action="append")
        cmd.add_argument("--language", choices=["th", "en"])
        sources = cmd.add_mutually_exclusive_group(required=name == "retest")
        cmd.add_argument(
            "--progressive",
            choices=["natural", "forced"],
            help="Reveal video windows or document paragraphs sequentially",
        )
        cmd.add_argument(
            "--step-ms", type=int, help="Progressive video window in ms (default 5000)"
        )
        sources.add_argument("--video", help="Reviewed bundle ID from the video command")
        sources.add_argument(
            "--evidence",
            action="append",
            help="Project-relative product file, repeat as needed",
        )
        cmd.add_argument("--bias", choices=["standard", "strict", "adversarial"])
        cmd.add_argument("--product-version")
        cmd.add_argument("--kind", choices=["native", "single-agent", "fixture"], default="native")
        cmd.add_argument("--capacity", type=int, default=1)
        cmd.add_argument("--accept-single", action="store_true")
        cmd.add_argument("--method")
        cmd.add_argument(
            "--behavioral",
            action="store_true",
            help="Collect journey records without granting browser access",
        )
        cmd.add_argument(
            "--direct-browser",
            action="store_true",
            help="Allow isolated workers to use an explicitly authorized read-only browser with --behavioral",
        )
        modes = cmd.add_mutually_exclusive_group()
        modes.add_argument(
            "--computer-use",
            dest="execution",
            action="store_const",
            const="computer-use",
            help="Explicit screenshot-driven control with a worker probe",
        )
        modes.add_argument(
            "--execution", choices=("auto", "computer-use", "browser", "evidence", "simulation")
        )
        cmd.add_argument("--target", help="One approved public hostname or isolated app ID")
        cmd.add_argument("--stop-before", help="Mandatory pre-submit boundary")
        cmd.add_argument("--devices", help="desktop,mobile in assignment order")
        cmd.add_argument(
            "--control-slots", type=int, help="Independent isolated surfaces, default one"
        )
        cmd.add_argument("--max-actions", type=int)
        cmd.add_argument("--timeout-seconds", type=int)
        cmd.add_argument("--require-direct", action="store_true")
        cmd.add_argument(
            "--autonomous",
            action="store_true",
            help="One goal with independent direct sessions and verified cleanup",
        )
        plan_flags(cmd)
        if name in ("custom", "swarm"):
            cmd.add_argument("--agents", type=int)
    for name in (
        "checkpoint",
        "pause",
        "resume",
        "dispatch",
        "advance",
        "reveal",
        "deliver",
        "probe",
        "session-open",
        "session-close",
        "collect",
    ):
        cmd = sub(name)
        cmd.add_argument("--run", required=True)
        if name == "pause":
            cmd.add_argument("--reason", required=True)
        if name == "resume":
            cmd.add_argument("--approve-estimate", action="store_true")
            cmd.add_argument("--capacity", type=int)
            cmd.add_argument("--token-budget", type=int)
        if name in ("advance", "reveal", "deliver", "probe", "session-open", "session-close"):
            cmd.add_argument("--assignment", required=True)
            cmd.add_argument("--attempt", type=int, required=True)
        if name == "collect":
            cmd.add_argument("--accept", nargs="+")
            cmd.add_argument("--tokens-used", type=int, help="Measured total for one accepted ID")
    for name in (
        "start",
        "fail",
        "submit",
        "queue",
        "finish",
        "report",
        "dashboard",
        "scores",
        "validate-results",
    ):
        cmd = sub(name)
        cmd.add_argument("--run", required=name in {"start", "submit", "fail", "queue", "finish"})
        if name in {"start", "fail", "submit"}:
            cmd.add_argument("--assignment", required=True)
        if name in ("submit", "fail"):
            cmd.add_argument("--tokens-used", type=int)
        if name == "fail":
            cmd.add_argument("--error", required=True)
            cmd.add_argument("--not-started", action="store_true")
            cmd.add_argument("--final", action="store_true")
        if name == "dashboard":
            cmd.add_argument(
                "--journey-review", help="Approved JSON filename under .persona-swarm/evidence"
            )
        if name == "finish":
            cmd.add_argument("--skip-reason")
    draft_cmd = sub("review-draft")
    draft_cmd.add_argument("--run", required=True)
    draft_cmd.add_argument(
        "--preview-review", action="store_true", help="Read proposed finish JSON on stdin"
    )
    for name in ("review-start", "review-submit", "review-fail"):
        cmd = sub(name)
        cmd.add_argument("--run", required=True)
        cmd.add_argument("--role", required=True)
        if name != "review-start":
            cmd.add_argument("--tokens-used", type=int)
        if name == "review-fail":
            cmd.add_argument("--error", required=True)
            cmd.add_argument("--not-started", action="store_true")
    for name in ("scenario-audit", "experiment"):
        cmd = sub(name)
        cmd.add_argument("--design", required=name == "experiment")
        cmd.add_argument("--language", choices=["th", "en"])
        if name == "scenario-audit":
            cmd.add_argument("--scenario", dest="scenario_ids", action="append")
            cmd.add_argument(
                "--bias", choices=["standard", "strict", "adversarial"], default="standard"
            )
        else:
            plan_flags(cmd)
            cmd.add_argument("--evidence", action="append", required=True)
            cmd.add_argument(
                "--bias", choices=["standard", "strict", "adversarial"], default="standard"
            )
            cmd.add_argument("--kind", choices=["fixture", "native"], default="native")
            cmd.add_argument("--capacity", type=int, default=1)
            cmd.add_argument("--product-version")
    sub("journey-review").add_argument("--run", required=True)
    sub("experiment-report").add_argument("--id", required=True)
    sub("compare").add_argument("ids", nargs="*")
    return root


def execute(command, project, **args):
    if command == "doctor":
        return doctor.diagnose(project, **args)
    # Leave help and diagnostics available before the runtime has been installed.
    from handoff import collect, deliver, dispatch
    from profiles import config, generate, initialize
    from runs import (
        begin,
        checkpoint,
        compare_runs,
        export,
        finish,
        queue,
        running,
        select,
        transition,
    )
    from storage import Project, parse, require

    p = Project(project)
    if command == "video":
        from video import prepare

        require(p.home.is_dir(), "Run init first in the target project")
        if args["preview"]:
            return prepare(p, **args)
        with p.lock():
            return prepare(p, **args)
    if command == "validate-config":
        return config(p, args["preset"], args["language"], mode=args["mode"], agents=args["agents"])
    if command == "journey-review":
        from visuals import draft

        return draft(select(p, args["run"]))
    if command in {"validate-results", "scores", "report", "dashboard"}:
        data = select(p, args["run"])
        if command == "validate-results":
            return {"valid": True, "run_id": data["manifest"]["run_id"]}
        if command == "scores":
            return data["scorecard"]
        if command == "dashboard":
            from render import dashboard
            from storage import atomic

            settings = data["manifest"]["config"]["output"]
            require(
                settings["generate_dashboard"] and "html" in settings["formats"],
                "Dashboard disabled in this snapshot",
            )
            visuals = None
            if args.get("journey_review") is not None:
                from visuals import build

                require(args["run"], "Pass --run for a private review")
                visuals = build(p, data, args["journey_review"])
            path = p.run(
                data["manifest"]["run_id"], "JOURNEYS.html" if visuals else "DASHBOARD.html"
            )
            atomic(path, dashboard(data, visuals))
            return {"path": str(path)}
        return export(p, data)
    body = (
        sys.stdin.read()
        if command
        in {
            "advance",
            "review-submit",
            "submit",
            "finish",
            "deliver",
            "probe",
            "session-open",
            "session-close",
        }
        else ""
    )
    require(command == "init" or p.home.is_dir(), "Run init first in the target project")
    with p.lock():
        if command in ("scenario-audit", "experiment", "experiment-report"):
            from experiments import handle

            return handle(p, command, **args)
        if command == "review-draft":
            from runs import review_draft

            return review_draft(
                p, args["run"], sys.stdin.read() if args.get("preview_review") else None
            )
        if command.startswith("review-"):
            from runs import review_transition

            return review_transition(p, args.pop("run"), command, body=body, **args)
        if command in ("advance", "reveal"):
            from progressive import advance

            return advance(
                p,
                args["run"],
                args["assignment"],
                args["attempt"],
                body if command == "advance" else None,
            )
        if command == "queue":
            return queue(running(p, args["run"]))
        if command in ("checkpoint", "pause", "resume"):
            return checkpoint(p, args.pop("run"), command, **args)
        if command == "dispatch":
            return dispatch(p, args["run"])
        if command in ("session-open", "session-close"):
            from sessions import change

            return change(p, args["run"], args["assignment"], args["attempt"], command, parse(body))
        if command == "probe":
            from control import probe

            return probe(p, args["run"], args["assignment"], args["attempt"], body)
        if command == "deliver":
            return deliver(p, args["run"], args["assignment"], args["attempt"], body)
        if command == "collect":
            return collect(p, args["run"], args["accept"], args.get("tokens_used"))
        if command == "init":
            return initialize(p, args["preset"], args["name"], args["language"])
        if command == "generate":
            return generate(
                p,
                config(
                    p, args["preset"], args["language"], mode=args["mode"], agents=args["agents"]
                ),
            )
        if command == "compare":
            return compare_runs(p, args["ids"])
        if command == "finish":
            return finish(p, args["run"], parse(body), args["skip_reason"])
        if command in {"start", "submit", "fail"}:
            return transition(p, args.pop("run"), command, body=body, **args)
        return begin(p, command, **args)


def main(alias=None):
    configure_streams()
    args = vars(parser().parse_args(([alias] if alias else []) + sys.argv[1:]))
    if args["command"] == "doctor":
        return doctor.main(sys.argv[2:])
    try:
        result = execute(**args)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        if args["command"] == "submit" and "error" in result:
            return 2
        return 0
    except ModuleNotFoundError:
        print("Check Python dependencies with scripts/doctor.py --project PATH", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        from storage import clean

        print(f"Persona Swarm: {clean(str(exc))}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
