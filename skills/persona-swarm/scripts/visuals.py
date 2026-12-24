"""Build private replay data from reviewed, run-bound local evidence only."""

import base64
import json
import re
import struct
from collections import Counter, defaultdict
from decimal import Decimal

from behavior import validate_png
from storage import clean, digest, read, require, validate


def draft(e):
    require(e.get("behavior"), "Choose a behavioral evaluation")
    return {
        "schema_version": 1,
        "run_id": e["manifest"]["run_id"],
        "evaluation_sha256": digest(json.dumps(e, sort_keys=True, separators=(",", ":"))),
        "approved": False,
        "timing_scope": "unknown",
        "frames": [],
    }


def _file(p, name, limit):
    path = p.path("evidence", name)
    require(path.is_file() and path.stat().st_nlink == 1, "Use a regular, unlinked review file")
    require(path.stat().st_size <= limit, "Reviewed file exceeds size limit")
    return path


def _index(p, e, review_name):
    expected = draft(e)
    require(re.fullmatch(r"[\w-]+\.json", review_name, re.ASCII), "Use a review filename")
    review = read(_file(p, review_name, 4 * 1024**2))
    validate("frame-review", review)
    require(clean(review) == review, "Remove sensitive review metadata")
    for key in ("run_id", "evaluation_sha256"):
        require(review[key] == expected[key], "Review does not match this evaluation")
    index = {}
    for frame in review["frames"]:
        key = frame["assignment_id"], frame["scenario_id"], frame["step"]
        require(key not in index, "Duplicate frame for step")
        index[key] = frame
    return review, index


def _load_frame(p, f, images, step, j, last_ms):
    require(step["evidence_id"] == f["evidence_id"], "Frame evidence mismatch")
    # A click is plotted on the viewport immediately BEFORE that action.
    if "point" in f:
        require(step["action"] == "click", "Only a direct click can have a position")
        x, y = f["point"]
        require(x < f["width"] and y < f["height"], "Click outside viewport")
    if "offset_ms" in f:
        require(
            j["elapsed_ms"] is not None and last_ms <= f["offset_ms"] <= j["elapsed_ms"],
            "Frame time out of order or outside measured journey",
        )
    path = _file(p, f["file"], 16 * 1024**2)
    body = path.read_bytes()
    sha = f["sha256"]
    require(digest(body) == sha, "Frame hash mismatch")
    if sha not in images:
        validate_png(body)
        require(sum(map(len, images.values())) + len(body) <= 64 * 1024**2, "Frame budget exceeded")
        images[sha] = body
    require(struct.unpack_from(">II", body, 16) == (f["width"], f["height"]), "Viewport mismatch")
    return {
        k: v
        for k, v in f.items()
        if k not in ("file", "assignment_id", "scenario_id", "step", "evidence_id")
    }


def build(p, e, name):
    """Never infer a location, a missing step, personal interaction or billing."""
    review, index = _index(p, e, name)
    images, routes, groups = {}, [], {}
    totals = Counter()
    heat_index = {}
    participants = set()
    placed_people = set()
    planned = Counter(s for a in e["manifest"]["assignments"] for s in a["scenarios"])
    funnel = {
        s: {"planned": n, "reported": 0, "direct": 0, "completed": 0}
        for s, n in sorted(planned.items())
    }
    for a in e["agents"]:
        if a["status"] != "complete":
            continue
        for task in a["result"]["tasks"]:
            sid, person = task["scenario_id"], a["persona_id"]
            j = task["journey"]
            counts = funnel[sid]
            counts["reported"] += 1
            if j["source"] != "direct":
                continue
            counts["direct"] += 1
            counts["completed"] += int(j["outcome"] == "completed")
            totals["timed"] += int(j["elapsed_ms"] is not None)
            route = {
                "assignment": a["assignment_id"],
                "persona": person,
                "scenario": sid,
                "device": j["device"],
                "elapsed_ms": j["elapsed_ms"],
                "outcome": j["outcome"],
                "steps": [],
            }
            target_clicks = Counter()
            last_ms = 0
            for n, step in enumerate(j["steps"], 1):
                totals["steps"] += 1
                item = {k: step[k] for k in ("evidence_id", "target", "action")}
                route["steps"].append(item)
                if step["action"] == "click":
                    totals["clicks"] += 1
                    participants.add(person)
                    target_clicks[step["target"]] += 1
                    item["occurrence"] = target_clicks[step["target"]]
                    totals["repeat_clicks"] += int(item["occurrence"] > 1)
                f = index.pop((a["assignment_id"], sid, n), None)
                if f is None:
                    continue
                item["frame"] = _load_frame(p, f, images, step, j, last_ms)
                last_ms = f.get("offset_ms", last_ms)
                if "point" not in f:
                    continue
                totals["located"] += 1
                placed_people.add(person)
                key = j["device"], f["screen"], f["width"], f["height"], f["sha256"]
                item["frame"]["heatmap"] = heat_index.setdefault(key, len(heat_index))
                points = groups.setdefault(key, defaultdict(list))
                points[tuple(f["point"])].append(
                    [person, sid, n, step["evidence_id"], step["target"]]
                )
            routes.append(route)
    require(not index, "Frame requires an existing direct journey step")
    heatmaps = []
    for (device, screen, width, height, sha), points in groups.items():
        heatmaps.append(
            {
                "device": device,
                "screen": screen,
                "width": width,
                "height": height,
                "sha256": sha,
                "clicks": sum(map(len, points.values())),
                "participants": len({r[0] for rows in points.values() for r in rows}),
                "points": [
                    {
                        "x": x,
                        "y": y,
                        "clicks": len(rows),
                        "participants": len({r[0] for r in rows}),
                        "refs": rows,
                    }
                    for (x, y), rows in sorted(points.items())
                ],
            }
        )
    cost = review.get("measured_cost")
    return {
        "evaluation_sha256": review["evaluation_sha256"],
        "timing_scope": review["timing_scope"],
        "cost": f"{cost['currency']} {Decimal(cost['amount']):,f} · {cost['receipt_id']}"
        if cost
        else None,
        "reported_tokens": sum(
            c["tokens"]
            for a in e["manifest"]["assignments"] + e["manifest"].get("review_jobs", [])
            for c in a.get("charges", [])
            if c["source"] == "reported"
        ),
        "reported_attempts": sum(
            c["source"] == "reported"
            for a in e["manifest"]["assignments"] + e["manifest"].get("review_jobs", [])
            for c in a.get("charges", [])
        ),
        "clicks": totals["clicks"],
        "repeat_clicks": totals["repeat_clicks"],
        "participants": len(participants),
        "located": totals["located"],
        "located_participants": len(placed_people),
        "timed": totals["timed"],
        "steps": totals["steps"],
        "frames": len(review["frames"]),
        "funnel": funnel,
        "routes": routes,
        "heatmaps": heatmaps,
        "images": {key: base64.b64encode(data).decode("ascii") for key, data in images.items()},
    }
