"""Single-goal journeys. The host owns input permissions and the physical surface."""

import json
import re
import secrets
from collections import defaultdict
from contextlib import contextmanager

from behavior import _check_text
from storage import digest, require, validate

ENDINGS = {
    "voluntary": "abandoned",
    "boundary": "safety-stop",
    "blocked": "blocked",
    "timeout": "blocked",
    "limit": "blocked",
    "verified": "completed",
}


def enabled(m):
    return m.get("execution", {}).get("autonomous", False)


def reserve(job):
    row = {"id": secrets.token_hex(16), "state": "reserved"}
    job.setdefault("sessions", []).append(row)
    return row["id"]


def verify(m):
    active = enabled(m)
    if active:
        policy = m["execution"]
        require(
            m["version"] in ("0.6.2", "0.6.3", "0.7.0", "0.7.1", "0.7.2")
            and policy["require_direct"]
            and "target" in policy
            and len(m["config"]["scenarios"]) == 1
            and m["config"]["product"]["task"].strip(),
            "Autonomous journeys require one goal and direct execution",
        )
    seen = set()
    surfaces = set()
    for job in m["assignments"]:
        rows = job.get("sessions", [])
        require(
            ("sessions" in job) == bool(active and job["attempts"])
            and len(rows) == (job["attempts"] if active else 0),
            "Session history mismatch",
        )
        for index, row in enumerate(rows, 1):
            require(row["id"] not in seen, "Duplicate session")
            seen.add(row["id"])
            state = row["state"]
            latest = index == job["attempts"]
            if state != "closed":
                require(latest and job["status"] == "active", "Unclosed session")
            if "surface" in row:
                require(row["surface"] not in surfaces, "Surface already used")
                surfaces.add(row["surface"])
            if latest and "probe" in job:
                require("surface" in row, "Probe needs an open surface")
            if row.get("reason") in ENDINGS:
                require(
                    latest
                    and job["status"] in ("active", "complete")
                    and job.get("probe", {}).get("status") == "available",
                    "Invalid journey receipt",
                )
            if latest and job["status"] == "complete":
                require(row.get("reason") in ENDINGS, "Missing closed journey")


def current(job, key, state):
    rows = job.get("sessions")
    require(
        rows and rows[-1]["id"] == key and rows[-1]["state"] == state,
        "Stale, mismatched or unavailable session",
    )
    return rows[-1]


def fingerprint(j):
    # Optional annotations may be added by the worker after the surface is closed.
    return digest(
        json.dumps(
            [
                j["device"],
                j["source"],
                j["prediction"],
                j["outcome"],
                j["elapsed_ms"],
                j["stop"],
                [(s["action"], s["target"], s["evidence_id"]) for s in j["steps"]],
            ],
            ensure_ascii=False,
        )
    )


def change(p, rid, assignment, attempt, action, data):
    """Caller holds the project lock. A close receipt follows physical cleanup."""
    from runs import persist, running

    m = running(p, rid)
    job = next((a for a in m["assignments"] if a["id"] == assignment), None)
    require(
        enabled(m)
        and job
        and job["status"] == "active"
        and job["attempts"] == attempt
        and isinstance(data, dict),
        "No matching active autonomous attempt",
    )
    opening = action == "session-open"
    row = current(job, data.get("session"), "reserved" if opening else "open")
    if opening:
        require(
            not m["paused"] and set(data) == {"session", "surface", "prediction"},
            "Supply the isolated surface and prediction before opening",
        )
        prediction = data["prediction"]
        surface = data["surface"]
        require(
            isinstance(prediction, str)
            and prediction.strip()
            and isinstance(surface, str)
            and re.fullmatch("[a-zA-Z0-9_-]{8,96}", surface),
            "Use an opaque fresh surface ID and prediction",
        )
        _check_text([prediction])
        row.update(state="open", surface=digest(surface), prediction=digest(prediction))
    else:
        require(action == "session-close" and data.get("cleaned") is True, "Confirm cleanup first")
        reason = data.get("reason")
        require(isinstance(reason, str) and reason in (*ENDINGS, "failed"), "Unknown stop reason")
        keys = {"session", "reason", "cleaned"}
        if reason != "failed":
            keys.add("journey")
            j = validate("journey", data.get("journey"))
            require(
                job.get("probe", {}).get("status") == "available"
                and j["source"] == "direct"
                and j["outcome"] == ENDINGS[reason]
                and digest(j["prediction"]) == row["prediction"],
                "Journey, prediction or stop reason mismatch",
            )
            row["trace"] = fingerprint(j)
        require(set(data) == keys, "Unexpected closure fields")
        row.update(state="closed", reason=reason)
        if reason in ENDINGS:
            # Reject a malformed trace before committing an irreversible receipt.
            # The host can then correct it or close a failed attempt explicitly.
            from control import check_tasks

            check_tasks(m, job, [{"journey": j}])
    verify(m)
    persist(p, m)
    return {
        "assignment": assignment,
        "attempt": attempt,
        "session": row["id"],
        "state": row["state"],
    }


def before_transition(job, action, not_started):
    row = job["sessions"][-1]
    if action == "fail" and row["state"] == "reserved":
        row.update(state="closed", reason="unused")
    require(row["state"] == "closed", "Close and clean the session before releasing its slot")
    if action == "fail":
        require(not not_started or row["reason"] == "unused", "A session was opened")
        require(row["reason"] in ("unused", "failed"), "Do not discard a recorded journey")


def match(job, j):
    row = job["sessions"][-1]
    require(
        row["state"] == "closed"
        and row.get("trace") == fingerprint(j)
        and row.get("prediction") == digest(j["prediction"])
        and ENDINGS.get(row.get("reason")) == j["outcome"],
        "Journey does not match the closed session",
    )

    _check_text([j["stop"], *(s["target"] for s in j["steps"])])
    actions = [s["action"] for s in j["steps"]]
    expected = "observe" if row["reason"] == "verified" else "stop"
    require(
        actions and actions[-1] == expected and "stop" not in actions[:-1],
        "Invalid terminal observation or stop",
    )
    require(
        j["elapsed_ms"] is None
        or any(s["evidence_id"] == j["timing_evidence_id"] for s in j["steps"]),
        "Missing timing step",
    )


@contextmanager
def isolated_browser(browser, p, rid, assignment, attempt, session, prediction, **options):
    """Start a clean offline Playwright context. No browser library is imported here.

    A trusted host supplies a frozen route handler, enforces the action policy and
    sets result['reason'] and result['journey'] after the worker chooses to stop.
    """
    require(
        not {
            "storage_state",
            "extra_http_headers",
            "http_credentials",
            "permissions",
            "proxy",
            "client_certificates",
            "offline",
            "service_workers",
            "accept_downloads",
        }.intersection(options),
        "Do not inherit credentials, permissions or network state",
    )
    surface = secrets.token_hex(16)
    with p.lock():
        change(
            p,
            rid,
            assignment,
            attempt,
            "session-open",
            {"session": session, "surface": surface, "prediction": prediction},
        )
    context = None
    result = {}
    try:
        context = browser.new_context(
            offline=True, service_workers="block", accept_downloads=False, **options
        )
        yield context, result
    except BaseException:
        result.clear()
        raise
    finally:
        if context is not None:
            context.close()
        with p.lock():
            change(
                p,
                rid,
                assignment,
                attempt,
                "session-close",
                {**(result or {"reason": "failed"}), "session": session, "cleaned": True},
            )


def comparison(m, agents):
    """Group exact ordered controls within the same device. Keep minority paths."""
    groups = defaultdict(list)
    rows = [row for a in m["assignments"] for row in a.get("sessions", [])]
    endings = {
        a["id"]: a["sessions"][-1]["reason"] for a in m["assignments"] if a["status"] == "complete"
    }
    for a in agents:
        if a["status"] != "complete":
            continue
        j = a["result"]["tasks"][0]["journey"]
        path = tuple(
            (s["action"], " ".join(s["target"].split()))
            for s in j["steps"]
            if s["action"] not in ("stop", "open", "observe")
        )
        groups[j["device"], path, endings[a["assignment_id"]]].append(a["persona_id"])
    return {
        "attempts": len(rows),
        "opened": sum("surface" in r for r in rows),
        "cleaned": sum("surface" in r and r["state"] == "closed" for r in rows),
        "retries": sum(max(0, a["attempts"] - 1) for a in m["assignments"]),
        "paths": [
            {
                "device": d,
                "actions": [list(x) for x in actions],
                "reason": reason,
                "personas": sorted(ids),
            }
            for (d, actions, reason), ids in sorted(groups.items())
        ],
    }


class ActionBudget:
    """Host-side gate. Call immediately before each allowed input, including open."""

    def __init__(self, p, rid, assignment, attempt, session):
        import time

        self.p, self.rid, self.assignment, self.attempt, self.session = (
            p,
            rid,
            assignment,
            attempt,
            session,
        )
        self.clock = time.monotonic
        self.started = None
        self.used = 0
        self.stopped = False

    def admit(self, action):
        from storage import read

        require(not self.stopped, "Session stopped")
        require(
            action in ("open", "observe", "click", "scroll", "key", "type", "edit"),
            "Unknown action",
        )
        m = read(self.p.run(self.rid, "manifest.json"))
        job = next((a for a in m["assignments"] if a["id"] == self.assignment), None)
        require(
            enabled(m)
            and m["run_id"] == self.rid
            and m["status"] == "running"
            and job
            and job["attempts"] == self.attempt
            and job["status"] == "active"
            and job.get("probe", {}).get("status") == "available",
            "No active probe",
        )
        current(job, self.session, "open")
        policy = m["execution"]
        now = self.clock()
        if self.started is None:
            require(action == "open", "Open the approved target first")
            self.started = now
        reason = None
        if m["paused"]:
            reason = "blocked"
        elif now - self.started >= policy["timeout_seconds"]:
            reason = "timeout"
        elif action != "observe" and self.used >= policy["max_actions"]:
            reason = "limit"
        if reason:
            self.stopped = True
            return reason
        self.used += int(action != "observe")
        return None
