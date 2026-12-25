"""Host-driven screen control. No network, driver, credentials or model dependency."""

import re
import secrets

import sessions
from storage import atomic, clean, digest, require, validate

DIRECT = ("computer-use", "browser")
MODES = ("auto", *DIRECT, "evidence", "simulation")


def plan(
    mode,
    inputs,
    target,
    stop_before,
    devices,
    require_direct,
    control_slots,
    max_actions,
    timeout_seconds,
):
    if mode is None:
        require(
            not any(
                v is not None
                for v in (target, stop_before, devices, control_slots, max_actions, timeout_seconds)
            )
            and not require_direct,
            "Choose --execution or --computer-use first",
        )
        return None
    require(mode in MODES, "Unknown execution mode")
    interactive = mode in DIRECT or (mode == "auto" and target is not None)
    require(not require_direct or interactive, "--require-direct needs an authorized target")
    if not interactive:
        require(
            all(
                x is None
                for x in (target, stop_before, control_slots, max_actions, timeout_seconds)
            ),
            "Offline modes cannot request controls",
        )
        if mode == "auto":
            mode = "evidence" if inputs else "simulation"
        require(mode != "evidence" or inputs, "Evidence mode requires a frozen input")
        require(
            mode != "simulation" or not inputs, "Simulation uses only the brief. Omit --evidence"
        )
    else:
        require(
            target and stop_before,
            "Specify one authorized --target host or app ID and --stop-before boundary",
        )
    policy = {
        "mode": mode,
        "require_direct": require_direct,
        "devices": (devices if devices is not None else "desktop").split(","),
    }
    if interactive:
        policy.update(
            target=target,
            stop_before=stop_before,
            control_slots=1 if control_slots is None else control_slots,
            max_actions=20 if max_actions is None else max_actions,
            timeout_seconds=300 if timeout_seconds is None else timeout_seconds,
        )
    validate("execution", policy)
    check_scope(policy)
    return policy


def check_scope(policy):
    if "target" in policy:
        from behavior import _check_text

        require(
            re.fullmatch(
                r"[a-zA-Z0-9][a-zA-Z0-9-]*(?:\.[a-zA-Z0-9][a-zA-Z0-9-]*)*", policy["target"]
            ),
            "Use one hostname or app ID",
        )
        _check_text([policy["target"], policy["stop_before"]])
        require(
            clean(policy) == policy
            and not re.search(r"[\r\n]|https?://", policy["stop_before"], re.IGNORECASE),
            "Use a plain, public stopping boundary",
        )


def device(policy, job):
    require(re.fullmatch(r"a-[0-9]{3}", job["id"]), "Invalid device assignment ID")
    devices = policy["devices"]
    return devices[(int(job["id"].split("-")[-1]) - 1) % len(devices)]


def challenge(p, m, job):
    """Only the newly reserved attempt may answer this single-use visual check."""
    job.pop("probe", None)
    code = secrets.token_hex(4).upper()
    path = p.run(m["run_id"], "control", f"{job['id']}-{job['attempts']}.html")
    job["challenge"] = digest(code)
    atomic(
        path,
        f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Persona Swarm capability check</title>
<style>body{{background:#103c37;color:white;text-align:center;font:20px sans-serif;padding:8vh 0}}
button{{appearance:none;font:inherit;padding:16px;border-radius:12px;border:0;background:#a5f6c7;color:#103c37}}
output{{display:block;font:bold 32px monospace;margin:1em}}</style>
<p>Persona Swarm · Local capability check</p>
<button onclick="document.querySelector('output').textContent='{code}';this.disabled=true">Reveal code</button>
<output aria-live="polite"></output></html>""",
    )
    return str(path)


def route(m, job):
    policy = m["execution"]
    if "target" not in policy:
        return policy["mode"]
    receipt = job.get("probe")
    if not receipt:
        return "pending"
    if receipt["status"] == "available":
        return receipt["channel"]
    if policy["require_direct"]:
        return "blocked"
    return "evidence" if m["inputs"] else "simulation"


def probe(p, rid, assignment, attempt, body):
    from runs import persist, running
    from storage import parse

    m = running(p, rid)
    job = next((a for a in m["assignments"] if a["id"] == assignment), None)
    require(
        job
        and job["attempts"] == attempt
        and job["status"] == "active"
        and "challenge" in job
        and not m["paused"],
        "No active screen challenge for this attempt",
    )
    require("probe" not in job, "Capability already recorded")
    data = parse(body)
    require(isinstance(data, dict), "Supply a probe object")
    if sessions.enabled(m):
        sessions.current(job, data.pop("session", None), "open")
    code = data.pop("code", None)
    validate("probe", data)
    if data["status"] == "available":
        require(
            isinstance(code, str) and digest(code) == job["challenge"], "Incorrect screen challenge"
        )
    else:
        require(code is None, "Unexpected proof for unavailable tool")
    job["probe"] = data
    verify(m)
    mode = route(m, job)
    grant = {
        "assignment": assignment,
        "attempt": attempt,
        "execution": mode,
        "direct": mode in DIRECT,
        "device": device(m["execution"], job),
    }
    # A new reservation replaces the current probe. Keep its predecessor locally.
    atomic(p.run(rid, "control", f"{assignment}-{attempt}.json"), {**grant, "probe": data})
    persist(p, m)
    return grant


def verify(m):
    sessions.verify(m)
    policy = m.get("execution")
    if not policy:
        require(
            not any("probe" in a or "challenge" in a for a in m["assignments"]),
            "Unexpected control metadata",
        )
        return
    check_scope(policy)
    interactive = "target" in policy
    require(
        m["version"] in ("0.6.1", "0.6.2", "0.6.3", "0.7.0", "0.7.1", "0.7.2")
        and m.get("behavioral")
        and bool(m.get("direct_browser")) == interactive,
        "Execution policy mismatch",
    )
    if interactive:
        require(
            m["capacity"] <= policy["control_slots"] and m["kind"] != "single-agent",
            "Exceeds isolated screen capacity",
        )
    else:
        require(bool(m["inputs"]) == (policy["mode"] == "evidence"), "Offline inputs mismatch")
    for job in m["assignments"]:
        require(("challenge" in job) == (interactive and job["attempts"] > 0), "Challenge mismatch")
        if "probe" in job:
            require("challenge" in job, "Unexpected probe")
            result = job["probe"]
            if result["status"] == "available":
                require(
                    policy["mode"] in ("auto", result["channel"]),
                    "Tool outside authorized execution mode",
                )
        if job["status"] == "complete":
            require(route(m, job) not in ("pending", "blocked"), "Missing required capability")


def check_tasks(m, job, tasks):
    policy = m.get("execution")
    if not policy:
        return
    mode = route(m, job)
    require(mode not in ("pending", "blocked"), "Record the probe first or fail the assignment")
    used = 0
    measured_ms = 0
    for task in tasks:
        require("journey" in task, "Supply journey for executed tasks")
        j = task["journey"]
        require(j["device"] == device(policy, job), "Wrong assigned device")
        if mode in DIRECT:
            if sessions.enabled(m):
                sessions.match(job, j)
            steps = j["steps"]
            require(
                j["source"] == "direct" and steps and steps[0]["action"] in ("open", "observe"),
                "Direct path requires an initial screen",
            )
            actions = [s for s in steps if s["action"] not in ("stop", "observe")]
            used += len(actions)
            require(
                any(s["action"] != "open" for s in actions)
                or (
                    sessions.enabled(m)
                    and steps[0]["action"] == "open"
                    and j["outcome"] in ("abandoned", "blocked", "safety-stop")
                ),
                "Record an actual control action or fail the assignment",
            )
            require(
                len({s["evidence_id"] for s in steps}) == len(steps),
                "Use distinct step evidence IDs",
            )
            require(used <= policy["max_actions"], "Action budget exceeded")
            if j["elapsed_ms"] is not None:
                measured_ms += j["elapsed_ms"]
            require(measured_ms <= 1000 * policy["timeout_seconds"], "Control timeout exceeded")
        elif mode == "evidence":
            require(j["source"] in ("shared", "unknown"), "Only shared evidence authorized")
        else:
            require(
                j["source"] in ("simulated", "unknown") and not task["evidence"],
                "Simulation cannot supply observations",
            )


def coverage(m):
    """Count finished assignments by the granted route, never by requested capability."""
    rows = []
    for a in m["assignments"]:
        status = a["status"]
        probe_result = a.get("probe", {})
        rows.append(
            {
                "assignment": a["id"],
                "device": device(m["execution"], a),
                "probe": probe_result.get("status", "not-run"),
                "tool": probe_result.get("tool", ""),
                "execution": route(m, a) if status == "complete" else status,
            }
        )
    return rows
