"""Descriptive segment comparisons. Never change individual votes or the scorecard."""

import re
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from statistics import fmean

from analytics import BRAND, DIMENSIONS

CHOICES = ("use", "defer", "reject", "unknown")
FIELDS = ("decision", "interpretation", "condition")


def _signature(text):
    """Character trigrams also work for writing systems without space-delimited words."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"(?<![a-z0-9])e[0-9]+(?![a-z0-9])", "", text)
    text = "".join(c for c in text if unicodedata.category(c)[0] in "LMN")
    if len(text) < 24:
        return None
    return text, {text[i : i + 3] for i in range(len(text) - 2)}


def _similarity(a, b):
    if a is None or b is None:
        return 0
    if a[0] == b[0]:
        return 1
    left, right = a[1], b[1]
    # Reserve 1 for identical normalized text, even for reordered phrases.
    return min(0.9999, 2 * len(left & right) / (len(left) + len(right)))


def _repeated(scenario, tasks):
    """Report the strongest matching field per pair without clustering by agreement."""
    signatures = {
        pid: {key: _signature(task[key]) for key in FIELDS} for pid, task in tasks.items()
    }
    for left, right in combinations(sorted(tasks), 2):
        scores = {key: _similarity(signatures[left][key], signatures[right][key]) for key in FIELDS}
        best = max(scores, key=scores.get)
        if scores[best] >= 0.85:
            yield {
                "scenario_id": scenario,
                "left": left,
                "right": right,
                "field": best,
                "similarity": round(scores[best], 4),
            }


def _minority(scenario, tasks, choices):
    """Keep each less frequent known choice. Unknown is never a vote against adoption."""
    counts = Counter(c for c in choices.values() if c != "unknown")
    peak = max(counts.values(), default=0)
    for pid, choice in sorted(choices.items()):
        if choice != "unknown" and counts[choice] < peak:
            yield {
                "scenario_id": scenario,
                "persona_id": pid,
                "choice": choice,
                "decision": tasks[pid]["decision"],
                "condition": tasks[pid]["condition"],
            }


def _metric(key, values, segments, membership):
    # Average tasks within each person before applying population weights.
    grouped = defaultdict(list)
    votes = {pid: fmean(scores) for pid, scores in values.items()}
    for pid, value in votes.items():
        grouped[membership[pid]].append(value)
    pooled = fmean(votes.values()) if votes else None
    rows = []
    weights = {}
    for segment in segments:
        sid = segment["id"]
        group = grouped[sid]
        rows.append(
            {
                "id": sid,
                "count": len(group),
                "value": fmean(group) if group else None,
                "contribution": None,
            }
        )
        if group and segment["weight"] is not None:
            weights[sid] = Fraction(segment["weight"])
    weighted = None
    if segments and len(weights) == len(segments):
        # Do not redistribute missing segments' weights to those with data.
        total = sum(weights.values())
        # Keep bounded endpoints exact even when weights are fractional.
        weighted = float(sum(Fraction(r["value"]) * weights[r["id"]] for r in rows) / total)
        for row in rows:
            shift = float(weights[row["id"]] / total) - row["count"] / len(votes)
            row["contribution"] = shift * (row["value"] - pooled)
    return {
        "key": key,
        "count": len(votes),
        "unweighted": pooled,
        "weighted": weighted,
        "delta": weighted - pooled if weighted is not None else None,
        "segments": rows,
    }


def analyze_audience(m, people, agents):
    """Use complete non-brand responses. Each score uses only its rated tasks.

    Choice shares use explicit experiment measures or segmented concept-validation
    choices. Absent choices do not vote. An explicit unknown has its own share.
    A missing segment leaves the weighted statistic and contributions unavailable.
    """
    membership = {p["id"]: p.get("segment", "all") for p in people if p["type"] != "brand"}
    planned = Counter(membership.values())
    completed = Counter()
    segments = []
    scenarios = defaultdict(dict)
    choices = defaultdict(dict)
    values = {key: defaultdict(list) for key in DIMENSIONS if key != BRAND}
    for agent in sorted(agents, key=lambda a: a["persona_id"]):
        pid = agent["persona_id"]
        if agent["status"] != "complete" or pid not in membership:
            continue
        completed[membership[pid]] += 1
        for task in agent["result"]["tasks"]:
            scenario = task["scenario_id"]
            scenarios[scenario][pid] = task
            for key, score in task["scores"].items():
                if score is not None and key != BRAND:
                    values[key][pid].append(score)
            choice = task.get("measures", {}).get("choice")
            if choice is None and scenario == "concept-validation" and m["config"].get("segments"):
                choice = task.get("choice")
            if choice is not None:
                choices[scenario][pid] = choice
                for label in CHOICES:
                    values.setdefault("choice." + label, defaultdict(list))[pid].append(
                        int(choice == label)
                    )
    design = m["config"].get("segments") or [{"id": "all", "label": "All"}]
    if membership:
        for spec in design:
            sid = spec["id"]
            segments.append(
                {
                    "id": sid,
                    "label": spec["label"],
                    "weight": spec.get("weight"),
                    "source": spec.get("source"),
                    "planned": planned[sid],
                    "completed": completed[sid],
                }
            )
    return {
        "segments": segments,
        "metrics": [_metric(k, v, segments, membership) for k, v in values.items() if membership],
        "repeated": [pair for s in sorted(scenarios) for pair in _repeated(s, scenarios[s])],
        "minority": [
            voice for s in sorted(choices) for voice in _minority(s, scenarios[s], choices[s])
        ],
    }
