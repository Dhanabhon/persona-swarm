"""Opt-in journey validation and descriptive counts. No browser or network access."""

import re
import struct
import zlib
from collections import Counter, defaultdict

from storage import clean, require, validate


def validate_png(data):
    """Check the container, not visual redaction. Review every image before import."""
    require(
        len(data) <= 16 * 1024**2 and data.startswith(b"\x89PNG\r\n\x1a\n"),
        "Invalid or oversized PNG",
    )
    pos = 8
    compressed = bytearray()
    stride = height = 0
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        require(end + 4 <= len(data), "Truncated PNG chunk")
        require(
            zlib.crc32(data[pos + 4 : end]) == struct.unpack_from(">I", data, end)[0],
            "Invalid PNG checksum",
        )
        chunk = data[pos + 8 : end]
        if kind == b"IHDR":
            require(pos == 8 and length == 13, "Invalid PNG header")
            width, height, depth, color, comp, method, interlace = struct.unpack(">IIBBBBB", chunk)
            require(
                width
                and height
                and width * height <= 16_000_000
                and depth == 8
                and color in (2, 6)
                and not (comp or method or interlace),
                "Use non-interlaced 8-bit RGB or RGBA PNG up to 16 megapixels",
            )
            stride = width * (3 if color == 2 else 4) + 1
        elif kind == b"IDAT":
            require(stride, "Missing PNG header")
            compressed.extend(chunk)
        elif kind == b"IEND":
            require(
                not length and end + 4 == len(data) and compressed,
                "Invalid PNG end or trailing bytes",
            )
            expected = stride * height
            decoder = zlib.decompressobj()
            try:
                rows = decoder.decompress(compressed, expected + 1)
            except zlib.error as exc:
                raise ValueError("Invalid PNG image data") from exc
            require(
                len(rows) == expected
                and decoder.eof
                and not decoder.unused_data
                and max(rows[::stride]) <= 4,
                "Unexpected PNG image data",
            )
            return
        else:
            require(
                kind == b"sRGB" and stride and not compressed and length == 1 and chunk[0] <= 3,
                "Remove PNG metadata and ancillary chunks",
            )
        pos = end + 4
    raise ValueError("Missing PNG end")


_PRIVATE = re.compile(
    r"(?i)(?:https?://[^\s/]*@|(?:https?://|/)\S*[?#]|file://|/(?:users|home)/|(?<!\w)[a-z]:[\\/]|\b(?:cookie|set-cookie|session[_-]?id)\s*[:=])"
)


def _check_text(values):
    require(
        clean(values) == values and not any(_PRIVATE.search(v) for v in values),
        "Redact journey details, private paths and URL parameters",
    )


def validate_journey(m, task):
    enabled = m.get("behavioral", False)
    require(("journey" in task) == enabled, "Journey required only in behavioral runs")
    if not enabled:
        return
    j = validate("journey", task["journey"])
    source, outcome, steps = j["source"], j["outcome"], j["steps"]
    _check_text([j["prediction"], j["stop"]])
    if source in ("simulated", "unknown"):
        require(
            not steps and outcome == "unknown",
            "Untested predictions have no recorded steps or outcome",
        )
        return
    require(steps, "Supply observed steps or use unknown")
    actions = [s["action"] for s in steps]
    observed_only = set(actions) <= {"observe", "stop"}
    if source == "shared":
        require(
            observed_only and outcome not in ("completed", "abandoned"),
            "Shared observations cannot claim actions or personal completion or abandonment",
        )
    else:
        require(
            j["device"] != "unknown" and not observed_only,
            "Direct interaction needs a device and action",
        )
    if outcome == "completed":
        require(actions[-1] == "observe", "Observe the final result to mark a journey completed")
    if outcome in ("blocked", "safety-stop", "abandoned"):
        require(actions[-1] == "stop", "Record the final stop point")
    require("stop" not in actions[:-1], "Do not record steps after stopping")
    evidence = {e["id"]: e for e in task["evidence"]}
    inputs = {i["path"] for i in m.get("inputs", [])}
    unresolved = False
    for s in steps:
        item = evidence.get(s["evidence_id"])
        require(item, "Unknown step evidence_id")
        _check_text([*s.values(), item["locator"], item["observation"]])
        if "screenshot" in s:
            require(
                s["screenshot"] in inputs and s["screenshot"].endswith(".redacted.png"),
                "Use a frozen redacted screenshot input",
            )
        if "recovery" in s:
            require(unresolved, "Recovery needs a preceding error")
            unresolved = False
        if "error" in s:
            unresolved = True
    require(not unresolved or outcome != "completed", "Record recovery before marking completion")
    if j["elapsed_ms"] is not None:
        eid = j["timing_evidence_id"]
        ms = j["elapsed_ms"]
        require(
            type(ms) is int
            and any(s["evidence_id"] == eid for s in steps)
            and re.search(
                rf"(?<![\w.,+-]){ms}\s*ms\b", evidence[eid]["observation"], re.IGNORECASE
            ),
            "Cite a journey step with the measured elapsed time in ms",
        )


def _device(device, journeys):
    """All counts are journeys, except click totals and summed durations."""
    sources = Counter(j["source"] for j in journeys)
    outcomes = Counter(j["outcome"] for j in journeys)
    direct = [j for j in journeys if j["source"] == "direct"]
    timed = [j for j in direct if j["elapsed_ms"] is not None]
    completed = [j for j in timed if j["outcome"] == "completed"]
    return {
        "device": device,
        "reported": len(journeys),
        **{s: sources[s] for s in ("direct", "shared", "simulated", "unknown")},
        **{o: outcomes[o] for o in ("completed", "abandoned", "blocked", "partial")},
        "safety_stops": outcomes["safety-stop"],
        "untested": outcomes["unknown"],
        "timed": len(timed),
        "elapsed_ms": sum(j["elapsed_ms"] for j in timed) if timed else None,
        "completed_timed": len(completed),
        "completed_elapsed_ms": sum(j["elapsed_ms"] for j in completed) if completed else None,
        "clicks": sum(s["action"] == "click" for j in direct for s in j["steps"])
        if direct
        else None,
        **{
            key: sum(any(field in s for s in j["steps"]) for j in journeys)
            for key, field in (
                ("friction", "friction"),
                ("errors", "error"),
                ("recoveries", "recovery"),
            )
        },
    }


def analyze_behavior(m, agents):
    """Report conflicts within like observations only, without removing any votes."""
    by_device = defaultdict(list)
    groups = defaultdict(lambda: defaultdict(list))
    for a in agents:
        if a["status"] != "complete":
            continue
        for t in a["result"]["tasks"]:
            j = t["journey"]
            by_device[j["device"]].append(j)
            if j["outcome"] != "unknown":
                groups[t["scenario_id"], j["device"], j["source"]][j["outcome"]].append(
                    a["persona_id"]
                )
    contrasts = []
    for (sid, device, source), groups_by_outcome in sorted(groups.items()):
        if len(groups_by_outcome) < 2:
            continue
        largest = max(map(len, groups_by_outcome.values()))
        for outcome, ids in sorted(groups_by_outcome.items()):
            contrasts.append(
                {
                    "scenario_id": sid,
                    "device": device,
                    "source": source,
                    "outcome": outcome,
                    "persona_ids": sorted(ids),
                    "minority": len(ids) < largest,
                }
            )
    import sessions
    from control import coverage

    planned = sum(len(a["scenarios"]) for a in m["assignments"])
    reported = sum(map(len, by_device.values()))
    return {
        **({"autonomous": sessions.comparison(m, agents)} if sessions.enabled(m) else {}),
        **({"execution": coverage(m)} if "execution" in m else {}),
        "planned": planned,
        "reported": reported,
        "missing": planned - reported,
        "devices": [_device(d, by_device[d]) for d in ("desktop", "mobile", "unknown")],
        "contrasts": contrasts,
    }
